"""Turn dose rows into a DHIS2 data value set, using mapping.json.

Usage:
  python3 build_report.py --period 202611 [--engine python|cql] [--out out/dvs.json]

Doses that cannot be placed in a cell (unknown facility, session type or age)
are not sent. They are listed on stderr, so someone can fix the source records.
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import doses

HERE = Path(__file__).parent


def month_bounds(period):
    """'202611' -> ('2026-11-01', '2026-12-01'). Monthly periods only."""
    if len(period) != 6 or not period.isdigit():
        sys.exit(f"Only monthly periods like 202611 are supported, got {period!r}")
    year, month = int(period[:4]), int(period[4:])
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    return start.isoformat(), end.isoformat()


def rows_from(engine, start, end):
    if engine == "python":
        bundles = json.loads((HERE / "fhir" / "records.json").read_text())
        return doses.dose_rows(bundles, *doses.period_bounds(start, end))
    out = subprocess.run(["node", "compute_cql.mjs", start, end], cwd=HERE,
                         check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


def build(rows, period, mapping):
    cells = {(c["session"], c["ageGroup"]): c for c in mapping["cells"]}
    counts, unplaced = Counter(), []
    for r in rows:
        org_unit = mapping["orgUnits"].get(r["facility"])
        cell = cells.get((r["session"], r["ageGroup"]))
        if org_unit and cell:
            counts[(org_unit, cell["coc"])] += 1
        else:
            unplaced.append(r)

    data_values = []
    # Every facility in the mapping and every cell, zeros included, so that a
    # resend replaces last run's numbers completely (Part 13).
    for org_unit in mapping["orgUnits"].values():
        for cell in mapping["cells"]:
            data_values.append({
                "dataElement": mapping["dataElement"],
                "categoryOptionCombo": cell["coc"],
                "value": str(counts[(org_unit, cell["coc"])]),
                "orgUnit": org_unit,
            })
    dvs = {
        "dataSet": mapping["dataSet"],
        "period": period,
        "attributeOptionCombo": mapping["attributeOptionCombo"],
        "dataValues": data_values,
    }
    return dvs, unplaced


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", required=True)
    ap.add_argument("--engine", choices=["python", "cql"], default="python")
    ap.add_argument("--out")
    args = ap.parse_args()

    mapping = json.loads((HERE / "mapping.json").read_text())
    start, end = month_bounds(args.period)
    dvs, unplaced = build(rows_from(args.engine, start, end), args.period, mapping)

    text = json.dumps(dvs, indent=2) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
    else:
        print(text, end="")
    for r in unplaced:
        print(f"not sent: {r['immunization']} (facility={r['facility']}, "
              f"session={r['session']}, ageGroup={r['ageGroup']})", file=sys.stderr)


if __name__ == "__main__":
    main()

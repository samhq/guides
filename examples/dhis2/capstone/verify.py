"""Offline check: the Python and CQL versions agree, and both give the expected report.

Usage: python3 verify.py      (needs `npm ci` in ../../cql first)
Talks to no DHIS2 server.
"""
import json
import subprocess
import sys
from pathlib import Path

import build_report
import doses

HERE = Path(__file__).parent
PERIOD, START, END = "202611", "2026-11-01", "2026-12-01"


def main():
    failures = 0
    bundles = json.loads((HERE / "fhir" / "records.json").read_text())
    mapping = json.loads((HERE / "mapping.json").read_text())
    expected_rows = json.loads((HERE / "expected" / "dose-rows-202611.json").read_text())
    expected_dvs = json.loads((HERE / "expected" / "dvs-202611.json").read_text())

    py_rows = doses.dose_rows(bundles, *doses.period_bounds(START, END))
    cql = subprocess.run(["node", "compute_cql.mjs", START, END], cwd=HERE,
                         capture_output=True, text=True)
    if cql.returncode != 0:
        print(cql.stderr)
        sys.exit("FAIL CQL run")
    cql_rows = json.loads(cql.stdout)

    for name, rows in (("python", py_rows), ("cql", cql_rows)):
        if rows != expected_rows:
            failures += 1
            print(f"FAIL {name} dose rows differ from expected/dose-rows-202611.json")
        else:
            print(f"ok   {name} dose rows ({len(rows)})")
        dvs, unplaced = build_report.build(rows, PERIOD, mapping)
        if dvs != expected_dvs:
            failures += 1
            print(f"FAIL {name} data value set differs from expected/dvs-202611.json")
        else:
            print(f"ok   {name} data value set ({len(dvs['dataValues'])} values, {len(unplaced)} not sent)")

    if failures:
        sys.exit(f"\n{failures} failure(s)")
    print("\nPython and CQL agree on the measles report.")


if __name__ == "__main__":
    main()

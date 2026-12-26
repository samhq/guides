"""Run every view with both viewrun.py and pysof, and check they give the same rows.

    python3 tests/compare_runners.py

pysof is an independent implementation of SQL on FHIR (Rust, with Python bindings).
Needs the data from generate.py.
"""
import json
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

import pysof

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import viewrun  # noqa: E402
from load import SOURCES, decimal_columns  # noqa: E402


def key(row, decimals):
    """A row as text, with each decimal written by its value: pysof writes 1.10 as 1.1 and
    120.0 as the text "120.0", and the table stores both as DECIMAL, so only the value counts."""
    for name in decimals:
        if row.get(name) is not None:
            row[name] = Decimal(str(row[name])).normalize()
    return viewrun.dumps(dict(sorted(row.items())))


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, files in SOURCES.items():
            view = json.loads((HERE / "views" / f"{name}.json").read_text())
            decimals = decimal_columns(view)
            mine, theirs = [], []
            for f in files:
                src = HERE / "data" / "synthea" / f
                # Decimals are compared exactly, by value, never as floats.
                mine += [key(r, decimals) for r in viewrun.run_ndjson(view, src)]
                pysof.process_ndjson_to_file(view, str(src), f"{tmp}/out.ndjson", "ndjson")
                theirs += [key(json.loads(line, parse_float=Decimal), decimals)
                           for line in open(f"{tmp}/out.ndjson")]
            same = sorted(mine) == sorted(theirs)
            bad += not same
            print(f"{'ok  ' if same else 'FAIL'} {name:<15} viewrun {len(mine):>6} rows, pysof {len(theirs):>6} rows")
    print(f"\npysof {pysof.get_version()}: {'all views agree' if not bad else f'{bad} views differ'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

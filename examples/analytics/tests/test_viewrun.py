"""Run the official SQL on FHIR test suite against viewrun.py.

    python3 tests/test_viewrun.py

First checks that decimals stay exact: 1.10 in a resource comes back from viewrun.py as 1.10,
is written by load.py as 1.10 and stored as exactly 1.10, and a value with more decimal places
than load.py keeps is refused, not rounded. Then clones the test suite (the sql-on-fhir.js
repository, at a pinned commit) into data/sql-on-fhir.js the first time. 136 of the 144 tests pass; the 8 that do not use
lowBoundary() and highBoundary(), FHIRPath functions that fhirpathpy does not implement.
The script fails if any other test fails.
"""
import glob
import json
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import viewrun  # noqa: E402
from load import SQL_TYPES, exact  # noqa: E402

REPO = "https://github.com/FHIR/sql-on-fhir.js.git"
COMMIT = "7fba790"
SUITE = HERE / "data" / "sql-on-fhir.js"
KNOWN_FAILURES = {"fn_boundary.json"}  # needs lowBoundary()/highBoundary(), missing in fhirpathpy


def fetch():
    if not SUITE.exists():
        subprocess.run(["git", "clone", "--quiet", REPO, str(SUITE)], check=True)
    subprocess.run(["git", "-C", str(SUITE), "checkout", "--quiet", COMMIT], check=True)


def same(rows, expected):
    key = lambda r: viewrun.dumps(dict(sorted(r.items())))  # noqa: E731
    return sorted(map(key, rows)) == sorted(map(key, expected))


def decimals_stay_exact():
    """The standard negative test for decimals: 1.10 must come back as 1.10, never via a float."""
    view = {"resourceType": "https://sql-on-fhir.org/ig/StructureDefinition/ViewDefinition",
            "resource": "Observation", "status": "draft",
            "select": [{"column": [{"name": "value", "path": "value.ofType(Quantity).value", "type": "decimal"}]}]}
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "Observation.ndjson"
        source.write_text('{"resourceType": "Observation", "id": "a", "valueQuantity": {"value": 1.10}}\n')
        row = next(viewrun.run_ndjson(view, source))
        assert isinstance(row["value"], Decimal) and str(row["value"]) == "1.10", row
        line = viewrun.dumps(exact(row, {"value"}))
        assert line == '{"value": 1.10}', line
        rows = Path(tmp) / "rows.ndjson"
        rows.write_text(line + "\n")
        stored = duckdb.sql(f"SELECT value FROM read_json('{rows}', columns = {{'value': '{SQL_TYPES['decimal']}'}})").fetchall()[0][0]
        assert stored == Decimal("1.10"), stored
    # pysof writes some decimals as text, such as "120.0": exact() turns them into Decimal.
    assert exact({"value": "120.0"}, {"value"}) == {"value": Decimal("120.0")}
    for too_many in (Decimal("1.2345"), "1.2345"):
        try:
            exact({"value": too_many}, {"value"})
        except ValueError:
            pass
        else:
            raise AssertionError(f"{too_many!r}: a decimal with too many places was not refused")
    print("ok   1.10 comes back as 1.10, is stored as exactly 1.10, and 1.2345 is refused, not rounded")


def main():
    decimals_stay_exact()
    fetch()
    passed, failed, unexpected = 0, 0, []
    for path in sorted(glob.glob(str(SUITE / "tests" / "*.json"))):
        suite = json.load(open(path), parse_float=Decimal)
        name = Path(path).name
        for test in suite["tests"]:
            try:
                rows = viewrun.run(test["view"], suite["resources"])
                ok = not test.get("expectError") and same(rows, test.get("expect", []))
            except Exception:
                ok = bool(test.get("expectError"))
            if ok:
                passed += 1
            else:
                failed += 1
                if name not in KNOWN_FAILURES:
                    unexpected.append(f"{name}: {test['title']}")
    print(f"{passed} passed, {failed} failed, of {passed + failed} official tests")
    for u in unexpected:
        print(f"  unexpected failure: {u}")
    return 1 if unexpected else 0


if __name__ == "__main__":
    sys.exit(main())

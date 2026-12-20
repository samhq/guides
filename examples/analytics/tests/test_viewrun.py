"""Run the official SQL on FHIR test suite against viewrun.py.

    python3 tests/test_viewrun.py

Clones the test suite (the sql-on-fhir.js repository, at a pinned commit) into
data/sql-on-fhir.js the first time. 136 of the 144 tests pass; the 8 that do not use
lowBoundary() and highBoundary(), FHIRPath functions that fhirpathpy does not implement.
The script fails if any other test fails.
"""
import glob
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import viewrun  # noqa: E402

REPO = "https://github.com/FHIR/sql-on-fhir.js.git"
COMMIT = "7fba790"
SUITE = HERE / "data" / "sql-on-fhir.js"
KNOWN_FAILURES = {"fn_boundary.json"}  # needs lowBoundary()/highBoundary(), missing in fhirpathpy


def fetch():
    if not SUITE.exists():
        subprocess.run(["git", "clone", "--quiet", REPO, str(SUITE)], check=True)
    subprocess.run(["git", "-C", str(SUITE), "checkout", "--quiet", COMMIT], check=True)


def same(rows, expected):
    key = lambda r: json.dumps(r, sort_keys=True)  # noqa: E731
    return sorted(map(key, rows)) == sorted(map(key, expected))


def main():
    fetch()
    passed, failed, unexpected = 0, 0, []
    for path in sorted(glob.glob(str(SUITE / "tests" / "*.json"))):
        suite = json.load(open(path))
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

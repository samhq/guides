"""Set up a hypertension reporting programme in DHIS2 from scratch (DHIS2 guide, Part 15).

    python3 setup.py [base URL]                  # default http://localhost:8080, user admin:district
    python3 setup.py URL --validate-only         # check the metadata without changing anything

Against an empty DHIS2 (see README.md), it imports metadata.json, assigns the user to the new
org units, enters a month of data, runs the validation rule, builds the analytics tables and
reads the indicator back, with a check at every step. --validate-only imports the metadata with
importMode=VALIDATE: safe on a shared server such as the public demo. Without --validate-only it
refuses any server that is not on localhost.

Credentials come from DHIS2_AUTH (user:password), default admin:district, the published login
of DHIS2's demo databases and of a new empty instance. Needs Python 3.11 or later; standard
library only.
"""
import base64
import json
from decimal import Decimal
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = (args[0] if args else "http://localhost:8080").rstrip("/")
VALIDATE_ONLY = "--validate-only" in sys.argv
if not VALIDATE_ONLY and urllib.parse.urlparse(BASE).hostname not in ("localhost", "127.0.0.1", "::1"):
    # Everything but --validate-only creates metadata, users' access and data: only on a DHIS2 of your own.
    sys.exit(f"{BASE} is not on this computer. setup.py changes the server: run it against your own "
             "empty DHIS2 on localhost, or add --validate-only, which only checks the metadata.")
AUTH = "Basic " + base64.b64encode(os.environ.get("DHIS2_AUTH", "admin:district").encode()).decode()
PERIOD = "202611"
failures = 0


def api(method, path, body=None):
    req = urllib.request.Request(f"{BASE}/api/{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Authorization", AUTH)
    req.add_header("Accept", "application/json")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def step(title):
    print(f"\n== {title}")


def import_metadata(mode):
    """POST /api/metadata. Returns (status, stats, error messages)."""
    metadata = json.loads((HERE / "metadata.json").read_text())
    _, report = api("POST", f"metadata?importMode={mode}&importStrategy=CREATE_AND_UPDATE&atomicMode=ALL", metadata)
    report = report.get("response", report)
    errors = [f"{t['klass'].split('.')[-1]}: {e['message']}"
              for t in report.get("typeReports", []) for o in t.get("objectReports", [])
              for e in o.get("errorReports", [])]
    return report.get("status"), report.get("stats", {}), errors


def wait_for_server():
    for _ in range(90):
        try:
            if api("GET", "system/info")[0] == 200:
                return
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        time.sleep(5)
    sys.exit(f"no DHIS2 at {BASE}")


def main():
    wait_for_server()
    _, info = api("GET", "system/info?fields=version")
    print(f"DHIS2 {info['version']} at {BASE}")

    step("Check the metadata (importMode=VALIDATE)")
    status, stats, errors = import_metadata("VALIDATE")
    check("the metadata is valid", status == "OK" and not errors, "; ".join(errors) or json.dumps(stats))
    if VALIDATE_ONLY or failures:
        sys.exit(1 if failures else 0)

    step("Import the metadata")
    status, stats, errors = import_metadata("COMMIT")
    check("imported", status == "OK" and not errors, json.dumps(stats))
    status, stats, _ = import_metadata("COMMIT")
    check("importing again changes nothing new", stats.get("created") == 0, json.dumps(stats))

    # Category option combos: the import above includes them, with fixed UIDs. DHIS2 also
    # generates any that are missing when this maintenance task runs; it must find none missing.
    api("POST", "maintenance/categoryOptionComboUpdate")
    _, cocs = api("GET", "categoryOptionCombos?fields=id,name&filter=categoryCombo.id:eq:HdgCcPType1")
    ids = sorted(c["id"] for c in cocs["categoryOptionCombos"])
    check("two category option combos, with the UIDs from metadata.json", ids == ["HdgCocNew01", "HdgCocRet01"], str(ids))

    step("Give the user access to the new org units")
    _, me = api("GET", "me?fields=id")
    for collection in ("organisationUnits", "dataViewOrganisationUnits"):
        status, _ = api("POST", f"users/{me['id']}/{collection}/HdgCountry1")
        check(f"user assigned to Example Country ({collection})", status in (200, 204), f"HTTP {status}")

    step(f"Enter data for {PERIOD}")
    dvs = json.loads((HERE / "values-202611.json").read_text())   # the eight values the page shows
    _, report = api("POST", "dataValueSets", dvs)
    report = report.get("response", report)
    counts = report.get("importCount", {})
    check("eight values stored", counts.get("imported", 0) + counts.get("updated", 0) == 8 and not report.get("conflicts"),
          json.dumps(counts))

    step("Run the validation rule")
    _, violations = api("POST", "dataAnalysis/validationRules",
                        {"ou": "HdgCountry1", "startDate": "2026-11-01", "endDate": "2026-11-30", "persist": False, "notification": False})
    found = [(v["organisationUnitDisplayName"], v["leftSideValue"], v["operator"], v["rightSideValue"]) for v in violations]
    for f in found:
        print("    ", *f)
    check("one violation, at Hilltop Clinic (26 controlled, 25 seen)", found == [("Hilltop Clinic", 26.0, "<=", 25.0)], str(found))

    step("Build the analytics tables and read the indicator")
    _, job = api("POST", "resourceTables/analytics?skipEvents=true&skipEnrollment=true&skipTrackedEntities=true&lastYears=1")
    job_id = job["response"]["id"]
    for _ in range(120):
        _, notes = api("GET", f"system/tasks/ANALYTICS_TABLE/{job_id}")
        if any(n.get("completed") for n in notes or []):
            break
        time.sleep(5)
    _, result = api("GET", "analytics?dimension=dx:HdgInCtrl01;HdgDeSeen01;HdgDeCtrl01"
                           f"&dimension=ou:HdgRiverCl1;HdgHillCl01;HdgNorthDst&dimension=pe:{PERIOD}")
    names = {k: v["name"] for k, v in result["metaData"]["items"].items()}
    # Analytics sends numbers as text ("104.0"); Decimal keeps them exact (never a binary float).
    table = {(names[r[0]], names[r[1]]): Decimal(r[3]) for r in result["rows"]}
    for (dx, ou), v in sorted(table.items()):
        print(f"     {dx:42} {ou:20} {v.normalize():f}")
    check("control rate at Riverside Clinic: 35 / 60 = 58.3%", table.get(("Hypertension control rate", "Riverside Clinic")) == Decimal("58.3"))
    check("control rate at Hilltop Clinic: 26 / 25 = 104%", table.get(("Hypertension control rate", "Hilltop Clinic")) == Decimal("104"))
    check("control rate for Northbrook District: 61 / 85 = 71.8%", table.get(("Hypertension control rate", "Northbrook District")) == Decimal("71.8"))

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

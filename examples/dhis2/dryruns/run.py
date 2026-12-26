"""Send each payload in this folder as a dry run and print what DHIS2 says (DHIS2 guide, Parts 3, 4, 6 and 9).

    python3 run.py            # DHIS2 and AUTH from the environment, as in the guide

Every data value set request has dryRun=true and every tracker request importMode=VALIDATE, so
nothing is stored: safe on the public demo. The answers are checked against the error codes the
pages print. p4-current-month.json is sent for the current month, whatever period the file holds,
because Part 4's exercise asks about the month you are in. Standard library only.
"""
import base64
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
BASE = os.environ["DHIS2"].rstrip("/")
AUTH = "Basic " + base64.b64encode(os.environ["AUTH"].encode()).decode()
# file: (extra query parameters, expected HTTP status, expected conflict codes)
EXPECTED = {
    "p3-closed-facility.json": ("", 409, ["E8031"]),
    # Child Health is assigned to Bo district but not to Bombali; the assignment check (E8022)
    # stops the superuser that run.py logs in as, too.
    "p3-assigned-district.json": ("", 200, []),
    "p3-unassigned-district.json": ("", 409, ["E8022"]),
    "p4-not-a-number.json": ("", 409, ["E8122"]),
    "p4-negative.json": ("", 200, []),
    "p4-empty-value.json": ("", 409, ["E8120"]),
    "p4-weekly-period.json": ("", 409, ["E8021"]),
    "p4-option-valid.json": ("", 200, []),
    "p4-option-invalid.json": ("", 409, ["E8123"]),
    "p4-current-month.json": ("", 409, ["E8030"]),
    "ex1-code-typo.adx.xml": ("idScheme=CODE", 409, ["E8108"]),
    "ex1b-options-by-name.adx.xml": ("idScheme=CODE&categoryOptionIdScheme=NAME", 200, []),
    "ex2a-by-age-0-11m.json": ("", 200, []),
    "ex2b-by-age-no-coc.json": ("", 409, ["E8024"]),
    "ex2c-plain-set-0-11m.json": ("", 409, ["E8024"]),
    "ex2d-no-data-set.json": ("", 409, ["E8002"]),
    "ex4-default-coc.json": ("", 409, ["E8024"]),
    "ex5-one-bad-coc.json": ("", 409, ["E8024"]),
    "ex6a-no-aoc.json": ("", 409, ["E8023"]),
    "ex6b-expired-aoc.json": ("", 409, ["E8032"]),
}

# Sent with the current month in place of the file's period (Part 4, "Things to try" 1).
CURRENT_MONTH = {"p4-current-month.json"}

# Part 9: tracker imports, validated only. A tracked entity that already exists is accepted when no
# importStrategy is given (2.43.3 defaults to CREATE_AND_UPDATE, although the 2.43 documentation
# says CREATE) and refused with E1002 when importStrategy=CREATE.
# (file, extra query parameters, expected HTTP status, expected status, expected error codes)
TRACKER = [
    ("p9-existing-entity.json", "", 200, "OK", []),
    ("p9-existing-entity.json", "importStrategy=CREATE", 409, "ERROR", ["E1002"]),
]


def post(url, body, kind):
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": AUTH, "Content-Type": kind, "Accept": "application/json",
        "X-Requested-With": "XMLHttpRequest"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


failures = 0
for name, (extra, want_status, want_codes) in EXPECTED.items():
    body = (HERE / name).read_bytes()
    if name in CURRENT_MONTH:
        payload = json.loads(body)
        payload["period"] = datetime.date.today().strftime("%Y%m")
        body = json.dumps(payload).encode()
    kind = "application/adx+xml" if name.endswith(".xml") else "application/json"
    url = f"{BASE}/api/dataValueSets?dryRun=true" + (f"&{extra}" if extra else "")
    status, answer = post(url, body, kind)
    report = answer.get("response", answer)
    conflicts = report.get("conflicts", [])
    codes = sorted({c.get("errorCode") for c in conflicts})
    ok = status == want_status and codes == want_codes
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name:28} {status} {report.get('status')}")
    for c in conflicts:
        print(f"       {c.get('errorCode')}: {c.get('value')}")
    if report.get("rejectedIndexes"):
        print(f"       rejectedIndexes: {report['rejectedIndexes']}")

for name, extra, want_status, want_state, want_codes in TRACKER:
    body = (HERE / name).read_bytes()
    url = f"{BASE}/api/tracker?importMode=VALIDATE&async=false" + (f"&{extra}" if extra else "")
    status, answer = post(url, body, "application/json")
    errors = answer.get("validationReport", {}).get("errorReports", [])
    codes = sorted({e.get("errorCode") for e in errors})
    ok = status == want_status and answer.get("status") == want_state and codes == want_codes
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name:28} {status} {answer.get('status')} ({extra or 'no importStrategy'})")
    for e in errors:
        print(f"       {e.get('errorCode')}: {e.get('message')}")
sys.exit(1 if failures else 0)

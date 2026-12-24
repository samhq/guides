"""Send each payload in this folder as a dry run and print what DHIS2 says (DHIS2 guide, Parts 3, 4 and 6).

    python3 run.py            # DHIS2 and AUTH from the environment, as in the guide

Every request has dryRun=true, so nothing is stored: safe on the public demo. The answers are
checked against the error codes the pages print. Standard library only.
"""
import base64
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
    "p4-not-a-number.json": ("", 409, ["E8122"]),
    "p4-negative.json": ("", 200, []),
    "p4-empty-value.json": ("", 409, ["E8120"]),
    "p4-weekly-period.json": ("", 409, ["E8021"]),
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

failures = 0
for name, (extra, want_status, want_codes) in EXPECTED.items():
    body = (HERE / name).read_bytes()
    kind = "application/adx+xml" if name.endswith(".xml") else "application/json"
    url = f"{BASE}/api/dataValueSets?dryRun=true" + (f"&{extra}" if extra else "")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": AUTH, "Content-Type": kind, "Accept": "application/json",
        "X-Requested-With": "XMLHttpRequest"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            status, answer = r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        status, answer = e.code, json.loads(e.read())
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
sys.exit(1 if failures else 0)

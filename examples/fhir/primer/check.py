"""Check every example on the site page "FHIR for the other guides" (src/content/docs/fhir-primer.md)
against a FHIR server: the transaction with a conditional create, the search, the error and the
operation. Safe to run more than once on the same server.

  python3 check.py [base]        # default http://localhost:8080/fhir
"""
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
HERE = pathlib.Path(__file__).parent
MRN = "http://example.org/riverside/mrn|P-0001"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(method, url, body=None):
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"})
    try:
        with opener.open(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        sys.exit(1)


bundle = json.loads((HERE / "transaction.json").read_text())
call("POST", BASE, bundle)  # the first post: 201 on an empty server, 200 if run before
status, resp = call("POST", BASE, bundle)
check(status == 200 and resp["type"] == "transaction-response", "transaction answered with a transaction-response")
pat, obs = (e["response"] for e in resp["entry"])
check(pat["status"].startswith("200"), f"second post: the patient matched and was not created again ({pat['status']})")
check(obs["status"].startswith("201"), f"second post: the observation, with no condition, was created again ({obs['status']})")
pid = pat["location"].split("/")[1]

q = urllib.parse.urlencode({"subject.identifier": MRN, "code": "http://loinc.org|4548-4"})
# safety-ok: counts what this check itself stored, to show the search syntax; nothing is shown as a result
status, found = call("GET", f"{BASE}/Observation?{q}")
check(found["type"] == "searchset" and found["total"] >= 2, f"search by identifier and code found {found['total']} results")
check(found["entry"][0]["search"]["mode"] == "match", "each entry is a match")

status, oo = call("POST", f"{BASE}/Patient", {"resourceType": "Patient", "birthDate": "12/04/1988"})
check(status == 400 and oo["resourceType"] == "OperationOutcome", "a bad date is refused with an OperationOutcome")
check('Invalid date/time format: "12/04/1988"' in oo["issue"][0]["diagnostics"], "the diagnostics name the bad value")

status, everything = call("GET", f"{BASE}/Patient/{pid}/$everything")
types = {e["resource"]["resourceType"] for e in everything["entry"]}
check(everything["type"] == "searchset" and {"Patient", "Observation"} <= types, "$everything returned the patient and her observations")
print("all primer checks passed")

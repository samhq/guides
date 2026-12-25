"""Checks the gateway from the FHIR guide's "Securing a server" part.

    python3 gateway/run.py [launcher URL, default http://localhost:9000] [FHIR base, default http://localhost:8080/fhir]

Loads Part 22's test patients, starts the gateway, gets patient tokens from the SMART
launcher, and tries requests that must work and requests that must be refused.
Exits non-zero if a check fails.
"""
import base64
import json
import pathlib
import sys
import threading
from urllib.parse import parse_qs, urlparse

import requests

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "smart-launch"))
import gateway  # noqa: E402
import smart  # noqa: E402

LAUNCHER = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:9000").rstrip("/")
FHIR = (sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8080/fhir").rstrip("/")
GW = gateway.PUBLIC
REDIRECT = "http://localhost:8071/callback"
failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def launch_options(patient):
    """The SMART launcher's own encoding of a patient standalone launch that skips its login
    and consent pages (Part 22 explains it)."""
    values = [3, patient, "", "", 1, 1, 0, "", "", "", "", "", "", "", 0, 1, ""]
    return base64.urlsafe_b64encode(json.dumps(values, separators=(",", ":")).encode()).rstrip(b"=").decode()


def token_for(patient, scope):
    """A standalone launch for one patient: authorize, then exchange the code (Part 22)."""
    iss = f"{LAUNCHER}/v/r4/sim/{launch_options(patient)}/fhir"
    config = smart.discover(iss)
    verifier, challenge = smart.pkce_pair()
    url = smart.authorize_url(config, client_id="gateway-lab", redirect_uri=REDIRECT, scope=scope, aud=iss,
                              state="s", code_challenge=challenge, nonce="n")
    code = parse_qs(urlparse(requests.get(url, allow_redirects=False, timeout=60).headers["Location"]).query)["code"][0]
    return smart.exchange_code(config, code=code, code_verifier=verifier, client_id="gateway-lab",
                               redirect_uri=REDIRECT)["access_token"]


def call(method, path, token=None, **kwargs):
    headers = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return requests.request(method, f"{GW}/{path}", headers=headers, timeout=60, **kwargs)


def reason(r):
    try:
        return r.json()["issue"][0]["diagnostics"]
    except (ValueError, KeyError, IndexError):
        return f"HTTP {r.status_code}"


def reading(patient, systolic):
    mm = {"unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}
    return {"resourceType": "Observation", "status": "final",
            "code": {"coding": [{"system": "http://loinc.org", "code": "85354-9"}]},
            "subject": {"reference": f"Patient/{patient}"}, "effectiveDateTime": "2026-12-24T10:00:00+06:00",
            "component": [{"code": {"coding": [{"system": "http://loinc.org", "code": "8480-6"}]}, "valueQuantity": {"value": systolic, **mm}},
                          {"code": {"coding": [{"system": "http://loinc.org", "code": "8462-4"}]}, "valueQuantity": {"value": 85, **mm}}]}


print("== Setup: Part 22's patients on the server, and the gateway in front of it")
seed = json.loads((HERE.parent / "smart-launch" / "seed.json").read_text())
r = requests.post(FHIR, json=seed, headers={"Content-Type": "application/fhir+json"}, timeout=120)
r.raise_for_status()


def remove_lab_readings():
    """Readings this lab adds would change Part 22's counts: remove them before and after."""
    for e in requests.get(f"{FHIR}/Observation?patient=smart-tomas&_tag=gateway-lab&_elements=id",
                          headers={"Cache-Control": "no-cache"}, timeout=60).json().get("entry", []):
        requests.delete(f"{FHIR}/Observation/{e['resource']['id']}", timeout=60)


remove_lab_readings()
server = gateway.serve()
threading.Thread(target=server.serve_forever, daemon=True).start()
tomas = token_for("smart-tomas", "launch/patient patient/Patient.rs patient/Observation.rs")
print(f"     gateway on {GW}; a token for Tomás with patient/Patient.rs patient/Observation.rs")

print("\n== Who may come in")
r = call("GET", "metadata")
check("the CapabilityStatement is open to all", r.status_code == 200)
r = call("GET", "Patient/smart-tomas")
check("no token: 401, with a WWW-Authenticate header", r.status_code == 401 and "Bearer" in r.headers.get("WWW-Authenticate", ""), reason(r))
r = call("GET", "Patient/smart-tomas", tomas[:-4] + "AAAA")
check("a tampered token: 401", r.status_code == 401, reason(r))

print("\n== Tomás's token: his own record only")
r = call("GET", "Patient/smart-tomas", tomas)
check("he can read his own Patient", r.status_code == 200 and r.json()["id"] == "smart-tomas")
r = call("GET", "Patient/smart-grace", tomas)
check("Grace's Patient is not found, not forbidden: the gateway does not confirm she exists", r.status_code == 404, reason(r))
r = call("GET", "Observation?code=http://loinc.org|85354-9", tomas)
found = r.json().get("entry", [])
check("a search for readings returns only his", r.status_code == 200 and len(found) == 2 and
      all(e["resource"]["subject"]["reference"] == "Patient/smart-tomas" for e in found), f"{len(found)} readings")
r = call("GET", "Observation?patient=smart-grace", tomas)
check("asking for Grace's readings is refused", r.status_code == 403, reason(r))
grace_obs = requests.get(f"{FHIR}/Observation?patient=smart-grace&_elements=id", timeout=60).json()["entry"][0]["resource"]["id"]
r = call("GET", f"Observation/{grace_obs}", tomas)
check("reading one of Grace's Observations by its id: not found", r.status_code == 404, reason(r))
for name, path in (("_revinclude", "Patient?_revinclude=Observation:subject"), ("a chained search", "Observation?subject.name=Okafor"),
                   ("_has", "Patient?_has:Observation:subject:code=85354-9"), ("an operation", "Patient/smart-tomas/$everything")):
    r = call("GET", path, tomas)
    check(f"{name} is refused", r.status_code == 403, reason(r))
r = call("POST", "", tomas, json={"resourceType": "Bundle", "type": "batch", "entry": [{"request": {"method": "GET", "url": "Patient/smart-grace"}}]})
check("a batch, which could read anyone, is refused", r.status_code == 403, reason(r))

print("\n== Scopes decide what he may do")
r = call("POST", "Observation", tomas, json=reading("smart-tomas", 140))
check("his token has no c scope: he cannot record a reading", r.status_code == 403, reason(r))
r = call("GET", "Condition", tomas)
check("nor search Conditions, which his scopes do not name", r.status_code == 403, reason(r))
writer = token_for("smart-tomas", "launch/patient patient/Observation.crs")
new = reading("smart-tomas", 138)
new["meta"] = {"tag": [{"system": "https://healthdataguides.com/tags", "code": "gateway-lab"}]}
r = call("POST", "Observation", writer, json=new)
check("with patient/Observation.crs he records a reading of his own", r.status_code == 201, f"HTTP {r.status_code}")
r = call("POST", "Observation", writer, json=reading("smart-grace", 190))
check("but not one for Grace", r.status_code == 403, reason(r))

print("\n== Paging")
r = call("GET", "Observation?_count=1", tomas)
nxt = next((l["url"] for l in r.json().get("link", []) if l["relation"] == "next"), "")
check("the next link points at the gateway, not at the server behind it", nxt.startswith(GW), nxt[:60])
grace = token_for("smart-grace", "launch/patient patient/Observation.rs")
r2 = requests.get(nxt, headers={"Authorization": f"Bearer {tomas}"}, timeout=60)
check("Tomás can follow it", r2.status_code == 200 and len(r2.json().get("entry", [])) == 1)
r3 = requests.get(nxt, headers={"Authorization": f"Bearer {grace}"}, timeout=60)
check("Grace's token cannot use Tomás's page", r3.status_code == 403, reason(r3))

server.shutdown()
remove_lab_readings()
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

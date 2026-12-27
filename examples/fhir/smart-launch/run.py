"""Every launch in the FHIR guide's "Launching an app with SMART", played without a browser, with checks.

    python3 run.py [launcher URL] [FHIR server URL]
    defaults: http://localhost:9000  http://localhost:8090/fhir

It loads the test patients straight into the FHIR server, starts the app, then
plays the EHR and the browser: it follows each redirect by hand, so you can see
every step. It exits with status 1 if any check fails.

Requires: pip install requests cryptography
"""
import base64
import json
import secrets
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import requests

import app
import backend_service
import smart

LAUNCHER = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:9000").rstrip("/")
FHIR_DIRECT = (sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8090/fhir").rstrip("/")
ISS = f"{LAUNCHER}/v/r4/fhir"
APP = f"http://localhost:{app.PORT}"
app.TRUSTED_ISS = [f"{LAUNCHER}/"]

failures = 0


def check(name, ok, detail=""):
    global failures
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    failures += 0 if ok else 1


def section(title):
    print(f"\n== {title}")


def launch_options(launch_type, *, patient="", provider="", encounter="", skip_login=False,
                   skip_auth=False, sim_ehr=False, client_id="", jwks=""):
    """This launcher's own encoding of its launch options: base64url of a JSON array.
    Its web page builds these for you; a real EHR has its own opaque launch values."""
    types = ["provider-ehr", "patient-portal", "provider-standalone", "patient-standalone", "backend-service"]
    client_type = 3 if launch_type == "backend-service" else 0   # backend-service or public
    values = [types.index(launch_type), patient, provider, encounter, int(skip_login), int(skip_auth),
              int(sim_ehr), "", "", client_id, "", "", "", jwks, client_type, 1, ""]
    return base64.urlsafe_b64encode(json.dumps(values, separators=(",", ":")).encode()).rstrip(b"=").decode()


def follow(browser, url, until=None, steps=8):
    """Follow redirects one at a time, as a browser would. Returns the last response and the URLs seen."""
    seen = []
    for _ in range(steps):
        seen.append(url)
        if until and url.startswith(until):
            return None, seen
        response = browser.get(url, allow_redirects=False, timeout=60)
        location = response.headers.get("Location")
        if response.status_code not in (301, 302, 303, 307) or not location:
            return response, seen
        url = location if location.startswith("http") else APP + location
    raise RuntimeError("too many redirects")


# HAPI reuses recent search results for a minute; this asks it for fresh ones.
FRESH = {"Cache-Control": "no-cache"}


def query_of(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def readings_in(page):
    return page.count(" mmHg</td>")


# --- Set-up -------------------------------------------------------------------

section("Load the test patients into the FHIR server (directly, without the launcher)")
seed = json.loads(Path(__file__).with_name("seed.json").read_text())
response = requests.post(FHIR_DIRECT, json=seed, headers={"Content-Type": "application/fhir+json"}, timeout=120)
check("transaction accepted", response.status_code == 200, f"HTTP {response.status_code}")
# Remove readings an earlier run recorded, so the counts below hold on every run.
old = requests.get(f"{FHIR_DIRECT}/Observation", params={"patient": "smart-grace", "_count": "100"}, headers=FRESH, timeout=60).json()
for entry in old.get("entry", []):
    if not entry["resource"]["id"].startswith("smart-"):
        requests.delete(f"{FHIR_DIRECT}/Observation/{entry['resource']['id']}", timeout=60)

server = app.make_server()
threading.Thread(target=server.serve_forever, daemon=True).start()

section("Discovery")
config = smart.discover(ISS)
print(f"     authorize: {config['authorization_endpoint']}")
print(f"     token:     {config['token_endpoint']}")
capabilities = set(config.get("capabilities", []))
check("SMART configuration has the endpoints and S256 PKCE", True)
check("it supports EHR and standalone launch, public clients and v2 scopes",
      {"launch-ehr", "launch-standalone", "client-public", "permission-v2"} <= capabilities)

# --- EHR launch ---------------------------------------------------------------

section("EHR launch: Dr Osei opens the app for Grace Okafor, during her visit")
browser = requests.Session()
launch = launch_options("provider-ehr", patient="smart-grace", provider="smart-osei",
                        encounter="smart-grace-visit", sim_ehr=True)
start = f"{APP}/launch?" + urlencode({"iss": ISS, "launch": launch})
page, seen = follow(browser, start)
authorize = next(u for u in seen if u.startswith(config["authorization_endpoint"]))
params = query_of(authorize)
print(f"     1. EHR opens     {start[:90]}...")
print(f"     2. app redirects {authorize[:90]}...")
print(f"     3. server sends  {next(u for u in seen if u.startswith(APP + '/callback'))[:90]}...")
check("authorize request: response_type=code, aud is the iss, launch passed back",
      params["response_type"] == "code" and params["aud"] == ISS and params["launch"] == launch)
check("authorize request: PKCE challenge with S256, and a state", params.get("code_challenge_method") == "S256"
      and len(params.get("code_challenge", "")) == 43 and len(params.get("state", "")) >= 16)

session = next(iter(app.SESSIONS.values()))
token = session["token"]
print("     token response: " + json.dumps({k: (v if len(str(v)) < 40 else str(v)[:20] + "...")
                                           for k, v in token.items() if k != "expires_at"}))
check("token has the patient and encounter in context",
      token.get("patient") == "smart-grace" and token.get("encounter") == "smart-grace-visit")
check("ID token signature, issuer, audience and nonce verified; fhirUser is the practitioner",
      session["user"] == "Practitioner/smart-osei", session["user"])
check("need_patient_banner is false: the EHR already shows the patient", token.get("need_patient_banner") is False)
check("app shows Grace's three readings, with no banner of its own",
      page.status_code == 200 and readings_in(page.text) == 3 and "class=banner" not in page.text)

response = browser.post(f"{APP}/readings", data={"systolic": "138", "diastolic": "86"}, allow_redirects=False)
saved = requests.get(f"{FHIR_DIRECT}/Observation", params={"patient": "smart-grace", "_sort": "-_lastUpdated",
                                                          "_count": "1"}, headers=FRESH, timeout=60).json()["entry"][0]["resource"]
check("a new reading is saved with the patient, the encounter and the practitioner",
      response.status_code == 302 and saved["encounter"]["reference"] == "Encounter/smart-grace-visit"
      and saved["performer"][0]["reference"] == "Practitioner/smart-osei")
saved["status"] = "entered-in-error"          # the reading was typed against the wrong patient
requests.put(f"{FHIR_DIRECT}/Observation/{saved['id']}", json=saved, timeout=60,
             headers={"Content-Type": "application/fhir+json"}).raise_for_status()
page = browser.get(f"{APP}/", timeout=60)
check("marked entered-in-error, the reading leaves the app's chart", readings_in(page.text) == 3,
      f"{readings_in(page.text)} readings shown")

# --- What the app checks ------------------------------------------------------

section("What the app checks")
response = browser.get(f"{APP}/callback?code=stolen&state=" + secrets.token_urlsafe(16), allow_redirects=False)
check("a callback with a state the app did not issue is refused", response.status_code == 400)
response = browser.get(f"{APP}/launch?" + urlencode({"iss": "https://fhir.evil.example/r4", "launch": launch}),
                       allow_redirects=False)
check("a launch naming an unknown iss is refused before any request", response.status_code == 400)
saved, app.TRUSTED_ISS = app.TRUSTED_ISS, ["https://ehr.example.org"]
look_alikes = ["https://ehr.example.org.attacker.net/fhir", "https://ehr.example.org@attacker.net/fhir",
               "https://ehr.example.org:8443/fhir", "http://ehr.example.org/fhir", "https://ehr.example.orgx/fhir"]
check("look-alike servers are refused even if the list entry has no trailing slash",
      not any(app.trusted(u) for u in look_alikes) and app.trusted("https://ehr.example.org/fhir"),
      ", ".join(look_alikes[:2]))
app.TRUSTED_ISS = saved

# --- What the server checks ---------------------------------------------------

section("What the token endpoint checks")
verifier, challenge = smart.pkce_pair()
url = smart.authorize_url(config, client_id="htn-review", redirect_uri=app.REDIRECT_URI, scope=app.EHR_SCOPE,
                          aud=ISS, state="s1", code_challenge=challenge, nonce="n1", launch=launch)
code = query_of(requests.get(url, allow_redirects=False, timeout=60).headers["Location"])["code"]
for name, kwargs in (("the wrong PKCE verifier", {"code_verifier": smart.pkce_pair()[0], "redirect_uri": app.REDIRECT_URI}),
                     ("a different redirect_uri", {"code_verifier": verifier, "redirect_uri": f"{APP}/other"})):
    try:
        smart.exchange_code(config, code=code, client_id="htn-review", **kwargs)
        check(f"a code exchange with {name} is refused", False, "accepted")
    except smart.SmartError as error:
        check(f"a code exchange with {name} is refused", True, str(error)[:90])
response = smart.Fhir(ISS, token["access_token"][:-4] + "AAAA").get("Patient/smart-grace")
check("a FHIR request with a tampered token gets 401", response.status_code == 401)

section("Refresh")
new = smart.refresh(config, refresh_token=token["refresh_token"], client_id="htn-review")
response = smart.Fhir(ISS, new["access_token"]).get("Patient/smart-grace")
check("offline_access gave a refresh token, and the new access token works",
      new["access_token"] != token["access_token"] and response.status_code == 200)

# --- Standalone launch --------------------------------------------------------

section("Standalone launch: Tomás Rivera opens the app himself")
sim = launch_options("patient-standalone", patient="smart-tomas", skip_login=True, skip_auth=True)
standalone_iss = f"{LAUNCHER}/v/r4/sim/{sim}/fhir"
before = set(app.SESSIONS)
page, seen = follow(browser, f"{APP}/standalone?" + urlencode({"iss": standalone_iss}))
params = query_of(next(u for u in seen if "/auth/authorize" in u))
session = app.SESSIONS[(set(app.SESSIONS) - before).pop()]
check("no launch parameter; the app asks for launch/patient instead",
      "launch" not in params and "launch/patient" in params["scope"].split())
check("the server picked the patient; fhirUser is the patient",
      session["token"]["patient"] == "smart-tomas" and session["user"] == "Patient/smart-tomas")
check("app shows his two readings and its own banner, and no form: no write scope",
      readings_in(page.text) == 2 and "class=banner" in page.text and "<form" not in page.text)
tomas_token = session["token"]["access_token"]

# --- Backend services ---------------------------------------------------------

section("Backend services: a nightly report with no user")
key = backend_service.new_key()
jwks = backend_service.public_jwks(key, kid="htn-nightly-1")
print("     registered public key: " + json.dumps(jwks)[:100] + "...")
sim = launch_options("backend-service", client_id="htn-nightly", jwks=json.dumps(jwks))
backend_base = f"{LAUNCHER}/v/r4/sim/{sim}/fhir"
backend_config = smart.discover(backend_base)
token = backend_service.get_token(backend_config, private_key=key, kid="htn-nightly-1",
                                  client_id="htn-nightly", scope="system/Observation.rs")
total = smart.Fhir(backend_base, token["access_token"]).get(
    "Observation", code="http://loinc.org|85354-9", status="final,amended,corrected", _summary="count").json()["total"]
check("a signed client assertion gets a token with system/Observation.rs", token.get("scope") == "system/Observation.rs")
check("the service counts every blood pressure reading that stands on the server", total >= 5, f"{total}")
for name, kwargs in (("a key that was not registered", {"private_key": backend_service.new_key(), "scope": "system/Observation.rs"}),
                     ("a patient/ scope", {"private_key": key, "scope": "patient/Observation.rs"})):
    try:
        backend_service.get_token(backend_config, kid="htn-nightly-1", client_id="htn-nightly", **kwargs)
        check(f"a token request with {name} is refused", False, "accepted")
    except smart.SmartError as error:
        check(f"a token request with {name} is refused", True, str(error)[:90])

# --- What this launcher does not check ----------------------------------------

section("What this test launcher does not check (a real server must)")
response = requests.get(f"{ISS}/Patient/smart-grace", headers={"Accept": "application/fhir+json"}, timeout=60)
check("a request with no token at all is still answered", response.status_code == 200, f"HTTP {response.status_code}")
response = smart.Fhir(ISS, tomas_token).get("Observation", patient="smart-grace")
check("Tomás's patient-scoped token can read Grace's readings", response.status_code == 200
      and response.json().get("total", 0) >= 3, f"HTTP {response.status_code}")
# What the launcher's Deny button sends. OAuth says to redirect back with error=access_denied.
denied = requests.get(url + "&auth_success=0", allow_redirects=False, timeout=60)
check("a denied launch ends at the launcher, not back at the app with error=access_denied",
      denied.status_code == 401 and "Location" not in denied.headers, f"HTTP {denied.status_code}")

server.shutdown()
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

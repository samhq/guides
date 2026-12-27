"""Tests the API design of the example IG in ig-design/ (FHIR guide, "Designing an IG for a real setting") on a real server.

Start a local HAPI FHIR server first, for example:

    docker run -d --name fhir -p 127.0.0.1:8080:8080 hapiproject/hapi:v9.0.0-1

then, after SUSHI has compiled ig-design/ (check_ig.py does that):

    python3 check_api.py [base URL, default http://localhost:8080/fhir]

It loads the IG's search parameter and examples, runs each use case from the IG's
Requirements page as real requests, and compares the server's CapabilityStatement with
the IG's requirements CapabilityStatement. Prints each check, and exits non-zero if any
fails. Use a fresh server: the checks count results.
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "ig-design/fsh-generated/resources"
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
POSITIONS = "https://healthdataguides.com/ig/clinic/CodeSystem/measurement-position"
FHIR_JSON = "application/fhir+json"
failures = 0


def request(method, path, body=None, headers=None, want_headers=False):
    """Returns (status, parsed JSON body or None), plus the response headers if asked."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + "/" + path.lstrip("/"), data=data, method=method)
    req.add_header("Accept", FHIR_JSON)
    if data is not None:
        req.add_header("Content-Type", FHIR_JSON)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw, status, hdrs = r.read(), r.status, r.headers
    except urllib.error.HTTPError as e:
        raw, status, hdrs = e.read(), e.code, e.headers
    body = json.loads(raw) if raw else None
    return (status, body, hdrs) if want_headers else (status, body)


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def search(query):
    status, bundle = request("GET", query)
    if status != 200:
        return status, []
    return status, [e["resource"] for e in bundle.get("entry", [])]


def load(name):
    return json.loads((RES / name).read_text())


def wait_for_server():
    for _ in range(60):
        try:
            if request("GET", "metadata")[0] == 200:
                return
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        time.sleep(5)
    sys.exit(f"no FHIR server at {BASE}")


def server_search_params(capability, resource_type):
    for rest in capability.get("rest", []):
        for res in rest.get("resource", []):
            if res["type"] == resource_type:
                return res, {p["name"] for p in res.get("searchParam", [])}
    return None, set()


def main():
    wait_for_server()

    # The IG's search parameter is a draft; servers only use active ones, so a test
    # server gets an active copy. New search parameters apply to data loaded after them.
    sp = load("SearchParameter-observation-position.json")
    sp["status"] = "active"
    status, _ = request("PUT", f"SearchParameter/{sp['id']}", sp)
    check("load the search parameter 'position'", status in (200, 201), f"HTTP {status}")
    for _ in range(36):  # HAPI picks up new search parameters in the background
        # safety-ok: only asks whether the server knows the parameter; the result is not used
        if request("GET", "Observation?position=x&_summary=count")[0] == 200:
            break
        time.sleep(5)

    # The examples, in one transaction. PUT keeps their ids, so references between them hold.
    names = ["Practitioner-practitioner-nurse.json", "Patient-patient-rina.json",
             "Observation-bp-rina.json", "Observation-bp-rina-standing.json",
             "Condition-hypertension-rina.json"]
    entries = []
    for n in names:
        r = load(n)
        entries.append({"resource": r, "request": {"method": "PUT", "url": f"{r['resourceType']}/{r['id']}"}})
    status, _ = request("POST", "", {"resourceType": "Bundle", "type": "transaction", "entry": entries})
    check("load the examples in a transaction", status == 200, f"HTTP {status}")

    # UC1: register a patient, or find the one already registered (conditional create).
    new = load("Patient-patient-rina.json")
    new.pop("id")
    new["identifier"][0]["value"] = "CN-000456"
    new["name"][0]["given"] = ["Karim"]
    ifne = {"If-None-Exist": f"identifier={CLINIC_NUMBER}|CN-000456"}
    # An earlier run registered him already: remove him, so the first registration creates him again.
    request("DELETE", f"Patient?identifier={urllib.parse.quote(CLINIC_NUMBER + '|CN-000456')}")
    s1, _, h1 = request("POST", "Patient", new, ifne, want_headers=True)
    s2, _, h2 = request("POST", "Patient", new, ifne, want_headers=True)
    id1 = (h1.get("Location") or "").split("/_history")[0]
    id2 = (h2.get("Location") or "").split("/_history")[0]
    check("UC1 first registration creates the patient", s1 == 201, f"HTTP {s1}")
    check("UC1 registering again finds the same patient", s2 == 200 and id1 and id1 == id2,
          f"HTTP {s2}, {id2.rsplit('/', 2)[-2:] if id2 else 'no Location'}")
    status, found = search(f"Patient?identifier={urllib.parse.quote(CLINIC_NUMBER + '|CN-000123')}")
    check("UC1 find a patient by clinic number", "patient-rina" in [p["id"] for p in found],
          f"{len(found)} found")      # the capstone registers its own Rina with the same clinic number

    # UC3: review a patient's readings over time, newest first.
    _, obs = search("Observation?patient=Patient/patient-rina&status=final,amended,corrected"
                    "&code=http://loinc.org|85354-9&_sort=-date")
    dates = [o["effectiveDateTime"][:10] for o in obs]
    check("UC3 a patient's readings, newest first", dates == ["2027-01-05", "2026-12-01"], str(dates))
    _, recent = search("Observation?patient=Patient/patient-rina&status=final,amended,corrected&date=ge2027-01-01")
    check("UC3 readings since a date", [o["id"] for o in recent] == ["bp-rina-standing"],
          str([o["id"] for o in recent]))
    _, standing = search(f"Observation?status=final,amended,corrected&position={urllib.parse.quote(POSITIONS + '|standing')}")
    # The capstone stores standing readings for its own Rina: the IG's example must be among them.
    check("UC3 standing readings, with the IG's own search parameter",
          "bp-rina-standing" in [o["id"] for o in standing], f"{len(standing)} found")

    # UC4: list patients with hypertension, by searching patients who have such a condition.
    _, patients = search("Patient?_has:Condition:patient:code=http://snomed.info/sct|59621000")
    # Other labs may have stored patients with this diagnosis on the same server: Rina must be among them.
    ids = [p["id"] for p in patients]
    check("UC4 patients with essential hypertension include Rina", "patient-rina" in ids, f"{len(ids)} found")

    # Does the server support everything the IG requires of it? First by what its
    # CapabilityStatement says; a search parameter it does not list is then tried for real.
    required = load("CapabilityStatement-district-server.json")
    _, cap = request("GET", "metadata")
    for res in required["rest"][0]["resource"]:
        have, params = server_search_params(cap, res["type"])
        if have is None:
            check(f"server supports {res['type']}", False)
            continue
        interactions = {i["code"] for i in have.get("interaction", [])}
        missing = [i["code"] for i in res.get("interaction", []) if i["code"] not in interactions]
        unlisted = [p["name"] for p in res.get("searchParam", []) if p["name"] not in params]
        for name in unlisted:
            if request("GET", f"{res['type']}?{name}=x&_summary=count")[0] == 200:
                print(f"note {res['type']} search '{name}' works, but the server's CapabilityStatement does not list it")
            else:
                missing.append(f"search {name}")
        if res.get("conditionalCreate") and not have.get("conditionalCreate"):
            missing.append("conditional create")
        check(f"server supports what the IG requires for {res['type']}", not missing,
              "missing " + ", ".join(missing) if missing else "")

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

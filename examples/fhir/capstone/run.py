"""The FHIR guide's capstone (Part 20): a day at the clinic, against a real FHIR server.

Start a local HAPI FHIR server with the packages the IG builds on (see README.md), compile
the Part 13 IG (python3 check_ig.py ig-design), then:

    python3 capstone/run.py [base URL, default http://localhost:8080/fhir]

Each step prints what happened, and checks it. Exits non-zero if any check fails. The
checks count results, so the script first removes what an earlier run left: it can run again
on the same server, and on a server the labs use too.
"""
import json
import pathlib
import sys
import time

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from clinic_client import CLINIC_NUMBER, ClinicClient, FhirError, PROFILE  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
IG = HERE.parent / "ig-design/fsh-generated/resources"
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir"
SNOMED = "http://snomed.info/sct"
failures = 0


def step(title):
    print(f"\n== {title}")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def ig(name):
    return json.loads((IG / name).read_text())


def wait_for_server():
    for _ in range(72):
        try:
            if requests.get(f"{BASE}/metadata", timeout=10).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    sys.exit(f"no FHIR server at {BASE}")


def load_ig_definitions():
    """What a server administrator does once: load the IG's profiles, terminology and
    search parameter. Search parameters must be active to be used."""
    count = 0
    for f in sorted(IG.glob("*.json")):
        r = json.loads(f.read_text())
        if r["resourceType"] in ("StructureDefinition", "ValueSet", "CodeSystem", "SearchParameter", "NamingSystem"):
            if r["resourceType"] == "SearchParameter":
                r["status"] = "active"
            requests.put(f"{BASE}/{r['resourceType']}/{r['id']}", json=r, timeout=120,
                         headers={"Content-Type": "application/fhir+json"}).raise_for_status()
            count += 1
    # Wait until the server has picked up the new search parameter.
    for _ in range(36):
        if requests.get(f"{BASE}/Observation?position=x&_summary=count", timeout=30).status_code == 200:
            break
        time.sleep(5)
    return count


def remove_earlier_run():
    """Delete Rina's record and everything recorded for her by an earlier run. Her readings
    and diagnoses go first: the server refuses to delete a patient other resources refer to."""
    removed = 0
    identifier = f"{CLINIC_NUMBER}|CN-000123"
    fresh = {"Cache-Control": "no-cache", "Accept": "application/fhir+json"}
    for search in (f"Observation?subject:Patient.identifier={identifier}",
                   f"Condition?subject:Patient.identifier={identifier}",
                   f"Patient?identifier={identifier}"):
        bundle = requests.get(f"{BASE}/{search}&_count=200&_elements=id", headers=fresh, timeout=60).json()
        for entry in bundle.get("entry", []):
            r = entry["resource"]
            requests.delete(f"{BASE}/{r['resourceType']}/{r['id']}", timeout=60).raise_for_status()
            removed += 1
    return removed


def main():
    wait_for_server()
    app = ClinicClient(BASE)

    step("Setup: remove what an earlier run left")
    print(f"     {remove_earlier_run()} resources removed")

    step("Setup: load the IG into the server")
    n = load_ig_definitions()
    check("IG definitions loaded", n == 11, f"{n} resources")

    step("Is this the right server?")
    problems = app.check_server(ig("CapabilityStatement-district-server.json"))
    check("the server supports what the clinic app needs", not problems, "; ".join(problems))

    step("UC1: register a patient")
    pid, created = app.register_patient("CN-000123", "Rina", "Akter", "female", "1990-04-12", "Beng")
    check("first registration creates the patient", created, f"Patient/{pid}")
    pid2, created2 = app.register_patient("CN-000123", "Rina", "Akter", "female", "1990-04-12", "Beng")
    check("registering again finds the same patient", not created2 and pid2 == pid, f"Patient/{pid2}")

    nurse = requests.post(f"{BASE}/Practitioner", timeout=30, headers={"Content-Type": "application/fhir+json"},
                          json={"resourceType": "Practitioner", "name": [{"given": ["Selim"], "family": "Hossain"}]})
    nurse_ref = "Practitioner/" + nurse.headers["Location"].split("/Practitioner/")[1].split("/")[0]

    step("Check before sending")
    patient, _ = app.read(f"Patient/{pid}")
    errors = app.validate(patient)
    check("the registered patient is a valid Clinic Patient", not errors, "; ".join(errors))
    good = app.blood_pressure("2026-12-01T09:30:00+06:00", 128, 82, "sitting", nurse_ref, f"Patient/{pid}")
    errors = app.validate(good)
    check("a 128/82 reading is valid", not errors, "; ".join(errors))
    swapped = app.blood_pressure("2026-12-01T09:30:00+06:00", 82, 128, "sitting", nurse_ref, f"Patient/{pid}")
    errors = app.validate(swapped)
    check("an 82/128 reading is rejected before it is sent",
          any("clinic-bp-1" in e for e in errors), errors[0][:110] if errors else "no errors")

    value_set = ig("ValueSet-hypertension.json")
    essential = {"system": SNOMED, "code": "59621000", "display": "Essential hypertension"}
    diabetes = {"system": SNOMED, "code": "44054006", "display": "Diabetes mellitus type 2"}
    ok1, _ = app.code_in_value_set(essential, value_set)
    check("59621000 Essential hypertension is in the hypertension value set", ok1)
    ok2, msg = app.code_in_value_set(diabetes, value_set)
    check("44054006 Diabetes mellitus type 2 is not", not ok2, msg[:110])

    step("UC2: record two visits, in one transaction each")
    first = app.record_visit("CN-000123", good)
    check("visit 1: the reading", len(first) == 1, ", ".join(first))
    diagnosis = {
        "resourceType": "Condition",
        "meta": {"profile": [PROFILE["Condition"]]},
        "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                                       "code": "active"}]},
        "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                                           "code": "confirmed"}]},
        "code": {"coding": [essential]},
        "onsetDateTime": "2027-01-05",
    }
    standing = app.blood_pressure("2027-01-05T10:15:00+06:00", 142, 92, "standing", nurse_ref, f"Patient/{pid}")
    second = app.record_visit("CN-000123", standing, diagnosis)
    check("visit 2: the reading and the new diagnosis", len(second) == 2, ", ".join(second))
    cond, _ = app.read(second[1])
    check("the diagnosis refers to Rina's record", cond["subject"]["reference"] == f"Patient/{pid}",
          cond["subject"]["reference"])
    try:
        app.record_visit("CN-999999", good)
        check("a visit for an unknown clinic number is refused", False, "accepted")
    except FhirError as e:
        check("a visit for an unknown clinic number is refused", e.status in (400, 404, 412, 422),
              f"HTTP {e.status}")

    step("Correct a reading safely")
    reading, etag = app.read(first[0])          # two people open the same reading
    reading_b, etag_b = app.read(first[0])
    reading["component"][1]["valueQuantity"]["value"] = 84
    new_etag = app.update(reading, etag)
    check("the first correction is saved", new_etag != etag, f"{etag} -> {new_etag}")
    reading_b["component"][1]["valueQuantity"]["value"] = 80
    try:
        app.update(reading_b, etag_b)
        check("a correction to an old version is refused", False, "saved anyway")
    except FhirError as e:
        check("a correction to an old version is refused", e.status in (409, 412), f"HTTP {e.status}")

    step("UC3: review readings, a page at a time")
    for month, (s, d) in enumerate([(138, 88), (134, 86), (130, 84), (128, 82), (126, 80)], start=2):
        app.record_visit("CN-000123", app.blood_pressure(
            f"2027-{month:02d}-05T10:00:00+06:00", s, d, "sitting", nurse_ref, f"Patient/{pid}"))
    rows = app.readings(pid, page_size=3)
    for row in rows:
        print("    ", *row)
    check("all seven readings, across pages of three", len(rows) == 7, f"{len(rows)} readings")
    check("newest first", [r[0] for r in rows] == sorted((r[0] for r in rows), reverse=True))
    check("the corrected value is the one stored", rows[-1][1:3] == (128, 84), f"{rows[-1][1]}/{rows[-1][2]}")

    step("When the server says no")
    bad = dict(good, effectiveDateTime="yesterday")
    try:
        app.record_visit("CN-000123", bad)
        check("a malformed date is refused", False, "accepted")
    except FhirError as e:
        check("a malformed date is refused, with the server's reason", e.status == 400, str(e)[:120])

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

"""The FHIR guide's "Patient summaries: IPS": a patient summary for a referral.

    python3 ips/run.py [FHIR base URL, default http://localhost:8080/fhir]

The server must have IPS generation switched on (HAPI FHIR: hapi.fhir.ips_enabled=true) and the
IPS 2.0.1 package installed; the workbench's fhir profile has both. The script records a
patient's history, asks the server for her International Patient Summary, checks it against
the IPS profile, fixes what fails, reads it as a receiving system would, and stores it.
Exits non-zero if a check fails. It removes what an earlier run left first. Decimals stay
exact all the way: JSON is read with Decimal and written with simplejson, so the creatinine
recorded as 1.40 is 1.40 in the stored document, not 1.4.
"""
import json
import pathlib
import sys
import time
from decimal import Decimal

import requests
import simplejson

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ips  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
JSON = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"}
FRESH = {"Accept": "application/fhir+json", "Cache-Control": "no-cache"}
SCT, LOINC, ATC = "http://snomed.info/sct", "http://loinc.org", "http://www.whocc.no/atc"
OUT = HERE / "out"
TAG = {"system": "https://healthdataguides.com/examples/tag", "code": "fhir-patient-summaries"}   # to find what this script stored
failures = 0


def step(title):
    print(f"\n== {title}")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def loads(response):
    """A response's JSON, with decimals kept exact (1.40 stays 1.40, not the float 1.4)."""
    return json.loads(response.content, parse_float=Decimal)


def dumps(resource, **kwargs):
    """JSON to send or save; simplejson writes a Decimal exactly, the json module cannot."""
    return simplejson.dumps(resource, use_decimal=True, **kwargs)


def search(path):
    r = requests.get(f"{BASE}/{path}", headers=FRESH, timeout=60)
    r.raise_for_status()
    return [e["resource"] for e in loads(r).get("entry", [])]


def post(resource):
    r = requests.post(f"{BASE}/{resource['resourceType']}", data=dumps(resource), headers=JSON, timeout=60)
    r.raise_for_status()
    return loads(r)


def wait_for_server():
    for _ in range(72):
        try:
            if requests.get(f"{BASE}/metadata", timeout=10).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    sys.exit(f"no FHIR server at {BASE}")


def remove_earlier_run():
    removed = 0
    for number in ("CN-000402", "CN-000403"):
        who = f"{CLINIC_NUMBER}|{number}"
        for kind, param in (("Observation", "subject"), ("Condition", "subject"), ("MedicationStatement", "subject"),
                            ("AllergyIntolerance", "patient"), ("Immunization", "patient")):
            # safety-ok: clean-up must find every record, whatever its status
            for r in search(f"{kind}?{param}:Patient.identifier={who}&_count=200&_elements=id"):
                requests.delete(f"{BASE}/{kind}/{r['id']}", timeout=60).raise_for_status()
                removed += 1
        for r in search(f"Patient?identifier={who}&_elements=id"):
            requests.delete(f"{BASE}/Patient/{r['id']}", timeout=60).raise_for_status()
            removed += 1
    for r in search(f"Bundle?_tag={TAG['system']}|{TAG['code']}"):   # (_elements confuses Bundle searches)
        requests.delete(f"{BASE}/Bundle/{r['id']}", timeout=60).raise_for_status()
        removed += 1
    return removed


def record_history(ref):
    """What the clinic's record holds about the patient."""
    vital = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}
    lab = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}
    mmhg = {"unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}
    for resource in [
        {"resourceType": "Condition", "subject": {"reference": ref}, "onsetDateTime": "2023-06-12",
         "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
         "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
         "code": {"coding": [{"system": SCT, "code": "59621000", "display": "Essential hypertension"}]}},
        {"resourceType": "AllergyIntolerance", "patient": {"reference": ref}, "criticality": "high",
         "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active"}]},
         "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification", "code": "confirmed"}]},
         "code": {"coding": [{"system": SCT, "code": "764146007", "display": "Penicillin"}]},
         "reaction": [{"manifestation": [{"coding": [{"system": SCT, "code": "39579001", "display": "Anaphylaxis"}]}]}]},
        {"resourceType": "MedicationStatement", "status": "active", "subject": {"reference": ref},
         "effectivePeriod": {"start": "2023-06-12"},
         "medicationCodeableConcept": {"coding": [{"system": ATC, "code": "C08CA01", "display": "amlodipine"}]},
         "dosage": [{"text": "5 mg by mouth once a day"}]},
        {"resourceType": "Immunization", "status": "completed", "patient": {"reference": ref}, "occurrenceDateTime": "2025-02-03",
         "vaccineCode": {"coding": [{"system": ATC, "code": "J07AM51", "display": "tetanus toxoid, combinations with diphtheria toxoid"}]}},
        {"resourceType": "Observation", "status": "final", "category": [vital], "subject": {"reference": ref},
         "effectiveDateTime": "2026-12-20T10:00:00+06:00", "code": {"coding": [{"system": LOINC, "code": "85354-9"}], "text": "Blood pressure"},
         "component": [{"code": {"coding": [{"system": LOINC, "code": "8480-6"}]}, "valueQuantity": {"value": 152, **mmhg}},
                       {"code": {"coding": [{"system": LOINC, "code": "8462-4"}]}, "valueQuantity": {"value": 96, **mmhg}}]},
        {"resourceType": "Observation", "status": "final", "category": [lab], "subject": {"reference": ref},
         "effectiveDateTime": "2026-12-18T08:00:00+06:00",
         "code": {"coding": [{"system": LOINC, "code": "2160-0", "display": "Creatinine [Mass/volume] in Serum or Plasma"}]},
         "valueQuantity": {"value": Decimal("1.40"), "unit": "mg/dL", "system": "http://unitsofmeasure.org", "code": "mg/dL"}},
    ]:
        post(resource)


def summary(patient_id):
    r = requests.get(f"{BASE}/Patient/{patient_id}/$summary", headers=FRESH, timeout=120)
    r.raise_for_status()
    return loads(r)


def validate(bundle):
    r = requests.post(f"{BASE}/Bundle/$validate?profile={ips.IPS_BUNDLE}", data=dumps(bundle), headers=JSON, timeout=300)
    issues = loads(r).get("issue", [])
    return [i.get("diagnostics", "") for i in issues if i["severity"] in ("error", "fatal")]


def main():
    wait_for_server()
    OUT.mkdir(exist_ok=True)
    step("Setup: remove what an earlier run left, and record a patient's history")
    print(f"     {remove_earlier_run()} resources removed")
    patient = post({"resourceType": "Patient", "identifier": [{"system": CLINIC_NUMBER, "value": "CN-000402"}],
                    "name": [{"given": ["Farida"], "family": "Yasmin"}], "gender": "female", "birthDate": "1962-11-30"})
    record_history(f"Patient/{patient['id']}")
    print(f"     Patient/{patient['id']} Farida Yasmin: hypertension, a penicillin allergy, amlodipine, "
          "a vaccination, a blood pressure and a creatinine result")

    step("Generate: ask the server for her patient summary")
    doc = summary(patient["id"])
    composition = doc["entry"][0]["resource"]
    check("a document Bundle that starts with a Composition",
          doc["type"] == "document" and composition["resourceType"] == "Composition")
    check("the Composition is a patient summary (LOINC 60591-5)", composition["type"]["coding"][0]["code"] == "60591-5")
    titles = [s["title"] for s in composition["section"]]
    check("the three required sections are there", {"Allergies and Intolerances", "Medication List", "Problem List"} <= set(titles))
    print("     sections: " + ", ".join(titles))
    check("every section has a narrative for people to read", all(s.get("text", {}).get("div") for s in composition["section"]))
    check("the document has its own identifier and timestamp", bool(doc.get("identifier") and doc.get("timestamp")))

    step("Validate against the IPS profile")
    errors = validate(doc)
    check("as generated, references inside the document do not resolve", len(errors) > 0 and "Can't find" in errors[0],
          f"{len(errors)} errors, such as: {errors[0][:110] if errors else ''}")
    fixed = ips.portable(doc)
    errors = validate(fixed)
    check("with urn:uuid full URLs and references, it validates", not errors, "; ".join(errors)[:300])

    step("Read it as the receiving hospital would")
    lines = ips.summarize(fixed)
    print("     " + "\n     ".join(lines))
    check("the allergy is there, for the doctor who might prescribe penicillin",
          any("Allergies" in line and "Penicillin" in line for line in lines))
    (OUT / "summary.json").write_text(dumps(fixed, indent=2))
    (OUT / "summary.html").write_text(ips.to_html(fixed))
    print(f"     saved {OUT.name}/summary.json and {OUT.name}/summary.html")

    step("A patient the clinic knows nothing about")
    empty = post({"resourceType": "Patient", "identifier": [{"system": CLINIC_NUMBER, "value": "CN-000403"}],
                  "name": [{"given": ["Imran"], "family": "Ali"}], "gender": "male", "birthDate": "1985-04-02"})
    doc2 = ips.portable(summary(empty["id"]))
    lines = ips.summarize(doc2)
    print("     " + "\n     ".join(lines))
    allergy_line = next(line for line in lines if "Allergies" in line)
    check("the required sections say there is no information, not that there are no allergies",
          "No information about allergies" in allergy_line, allergy_line.strip())
    old_codes = [e["resource"] for e in doc2["entry"]
                 if (ips.concept_of(e["resource"]).get("coding") or [{}])[0].get("system") == ips.ABSENT_1X]
    check("but HAPI says so with IPS 1.x codes, which IPS 2.0 removed", len(old_codes) == 3,
          ", ".join(ips.concept_of(r)["coding"][0]["code"] for r in old_codes))

    step("Say it the IPS 2.0 way")
    doc3, changes = ips.to_ips2(doc2)
    print("     " + "\n     ".join(changes))
    lines = ips.summarize(doc3)
    print("     " + "\n     ".join(lines))
    required = [s for s in doc3["entry"][0]["resource"]["section"] if s["title"] in
                ("Allergies and Intolerances", "Medication List", "Problem List")]
    check("each required section has no entries and an emptyReason",
          all(not s.get("entry") and s.get("emptyReason") for s in required))
    check("the IPS 2.0 form validates", not validate(doc3))

    step("Store the document as it was received")
    doc_id = {"system": "https://healthdataguides.com/ig/clinic/sid/summary", "value": fixed["identifier"]["value"]}
    stored = dict(fixed, identifier=doc_id, meta={"tag": [TAG]})
    r = requests.post(f"{BASE}/Bundle", data=dumps(stored), headers=JSON, timeout=120)
    check("the server stores the document Bundle unchanged", r.status_code == 201, r.headers.get("Location", "").split("/_history")[0])
    back = loads(requests.get(r.headers["Location"].split("/_history")[0], headers=FRESH, timeout=60))
    check("and gives it back with every entry", len(back["entry"]) == len(fixed["entry"]), f"{len(back['entry'])} entries")
    values = [str(e["resource"]["valueQuantity"]["value"]) for e in back["entry"]
              if e["resource"].get("code", {}).get("coding", [{}])[0].get("code") == "2160-0"]
    check("the creatinine recorded as 1.40 is still 1.40 in the stored document", values == ["1.40"], ", ".join(values))

    print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

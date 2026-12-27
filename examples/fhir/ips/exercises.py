"""Checks the answers to "Things to try" in the FHIR guide's "Patient summaries: IPS":

1. a patient with no known allergies, recorded with SNOMED CT 716186003, keeps that entry through
   to_ips2(), while the sections with no information get an emptyReason;
2. a resolved Condition goes to the History of Past Illness section, not the Problem List;
3. a DocumentReference for a stored summary is found by patient and type.

    python3 ips/exercises.py [FHIR base URL, default http://localhost:8080/fhir]

Each run makes a new test patient, tagged so it can be found.
"""
import pathlib
import sys

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ips  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
H = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json", "Cache-Control": "no-cache"}
TAG = {"system": "https://healthdataguides.com/examples/tag", "code": "fhir-patient-summaries-exercises"}


def post(resource):
    resource["meta"] = {"tag": [TAG]}
    r = requests.post(f"{BASE}/{resource['resourceType']}", json=resource, headers=H, timeout=60)
    r.raise_for_status()
    return r.json()


patient = post({"resourceType": "Patient", "name": [{"given": ["Imran"], "family": "Ali"}], "birthDate": "1985-04-02"})
post({"resourceType": "AllergyIntolerance", "patient": {"reference": f"Patient/{patient['id']}"},
      "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active"}]},
      "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification", "code": "confirmed"}]},
      "code": {"coding": [{"system": ips.SCT, "code": "716186003", "display": "No known allergy"}]}})
summary = ips.portable(requests.get(f"{BASE}/Patient/{patient['id']}/$summary", headers=H, timeout=120).json())
doc, changes = ips.to_ips2(summary)
lines = dict(line.strip().split(": ", 1) for line in ips.summarize(doc)[1:])
ok = (lines.get("Allergies and Intolerances") == "[No known allergy]"
      and lines.get("Medication List") == "(empty: No information available)"
      and lines.get("Problem List") == "(empty: No information available)"
      and not any(c.startswith("Allergies") for c in changes))
print("\n".join(f"  {k}: {v}" for k, v in lines.items()))
print("exercise 1: ok" if ok else "exercise 1: FAIL")
failures = not ok

# 2. A resolved problem.
post({"resourceType": "Condition", "subject": {"reference": f"Patient/{patient['id']}"},
      "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "resolved"}]},
      "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
      "code": {"coding": [{"system": ips.SCT, "code": "59621000", "display": "Essential hypertension"}]},
      "onsetDateTime": "2020-03-01", "abatementDateTime": "2023-05-01"})
summary = ips.portable(requests.get(f"{BASE}/Patient/{patient['id']}/$summary", headers=H, timeout=120).json())
lines = dict(line.strip().split(": ", 1) for line in ips.summarize(summary)[1:])
ok = (lines.get("History of Past Illness") == "Essential hypertension"
      and "Essential hypertension" not in lines.get("Problem List", ""))
print(f"  Problem List: {lines.get('Problem List')}")
print(f"  History of Past Illness: {lines.get('History of Past Illness')}")
print("exercise 2: ok" if ok else "exercise 2: FAIL")
failures |= not ok

# 3. A DocumentReference for the stored summary.
stored = post(dict(summary, resourceType="Bundle"))
post({"resourceType": "DocumentReference", "status": "current", "subject": {"reference": f"Patient/{patient['id']}"},
      "type": {"coding": [{"system": "http://loinc.org", "code": "60591-5", "display": "Patient summary Document"}]},
      "date": summary["timestamp"],
      "content": [{"attachment": {"contentType": "application/fhir+json", "url": f"Bundle/{stored['id']}"}}]})
found = requests.get(f"{BASE}/DocumentReference", headers=H, timeout=60,
                     params={"patient": patient["id"], "type": "http://loinc.org|60591-5"}).json()
url = found["entry"][0]["resource"]["content"][0]["attachment"]["url"] if found.get("entry") else None
ok = found.get("total") == 1 and url == f"Bundle/{stored['id']}"
print(f"  DocumentReference?patient=...&type=http://loinc.org|60591-5: {found.get('total')} found, pointing at {url}")
print("exercise 3: ok" if ok else "exercise 3: FAIL")
failures |= not ok
sys.exit(1 if failures else 0)

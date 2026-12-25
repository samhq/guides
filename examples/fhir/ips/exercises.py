"""Checks the answer to "Things to try" 1 in the FHIR guide's Part 29: a patient with no known
allergies, recorded with SNOMED CT 716186003, keeps that entry through to_ips2(), while the
sections with no information get an emptyReason.

    python3 ips/exercises.py [FHIR base URL, default http://localhost:8080/fhir]
"""
import pathlib
import sys

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ips  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
H = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json", "Cache-Control": "no-cache"}
TAG = {"system": "https://healthdataguides.com/examples/tag", "code": "fhir-part-26-exercises"}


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
sys.exit(0 if ok else 1)

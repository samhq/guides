"""The medication exercise from the FHIR guide's "Anatomy of a resource": one medicine, four resources.

    python3 try/medications.py [FHIR base URL, default http://localhost:8080/fhir]

Stores Amina's amlodipine as a prescription, a dispense and her own statement, two ways of
naming the medicine (a code, and a reference to a Medication), then shows which searches find
which. Removes what an earlier run left first. Exits non-zero if a check fails.
"""
import sys

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
H = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json", "Cache-Control": "no-cache"}
ATC = "http://www.whocc.no/atc"
ID = "http://example.org/national-id|1988000000003"
AMLODIPINE = {"coding": [{"system": ATC, "code": "C08CA01", "display": "amlodipine"}]}
failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def post(resource):
    r = requests.post(f"{BASE}/{resource['resourceType']}", json=resource, headers=H, timeout=60)
    r.raise_for_status()
    return r.json()["id"]


def count(query):
    return requests.get(f"{BASE}/{query}&_summary=count", headers=H, timeout=60).json()["total"]


# Clean up an earlier run: everything that points at the patient, then the patient.
for p in requests.get(f"{BASE}/Patient?identifier={ID}&_elements=id", headers=H, timeout=60).json().get("entry", []):
    pid = p["resource"]["id"]
    for kind in ("MedicationStatement", "MedicationDispense", "MedicationRequest"):
        for e in requests.get(f"{BASE}/{kind}?subject=Patient/{pid}", headers=H, timeout=60).json().get("entry", []):
            requests.delete(f"{BASE}/{kind}/{e['resource']['id']}", timeout=60).raise_for_status()
            med = e["resource"].get("medicationReference", {}).get("reference")
            if med:
                requests.delete(f"{BASE}/{med}", timeout=60).raise_for_status()
    requests.delete(f"{BASE}/Patient/{pid}", timeout=60).raise_for_status()

system, value = ID.split("|")
pid = post({"resourceType": "Patient", "identifier": [{"system": system, "value": value}],
            "name": [{"family": "Rahman", "given": ["Amina"]}], "birthDate": "1988-04-12"})
patient = {"reference": f"Patient/{pid}"}

# 1. The doctor prescribes: amlodipine 5 mg once a day.
request_id = post({
    "resourceType": "MedicationRequest", "status": "active", "intent": "order",
    "medicationCodeableConcept": AMLODIPINE, "subject": patient, "authoredOn": "2026-11-03",
    "dosageInstruction": [{"text": "5 mg once a day", "timing": {"repeat": {"frequency": 1, "period": 1, "periodUnit": "d"}},
                           "doseAndRate": [{"doseQuantity": {"value": 5, "unit": "mg", "system": "http://unitsofmeasure.org", "code": "mg"}}]}]})
# 2. The pharmacy hands over 30 tablets, against that prescription.
post({"resourceType": "MedicationDispense", "status": "completed", "medicationCodeableConcept": AMLODIPINE,
      "subject": patient, "authorizingPrescription": [{"reference": f"MedicationRequest/{request_id}"}],
      "quantity": {"value": 30, "unit": "tablet"}, "whenHandedOver": "2026-11-03"})
# 3. At the next visit she says she stopped after two weeks: a statement, from her.
post({"resourceType": "MedicationStatement", "status": "stopped", "medicationCodeableConcept": AMLODIPINE,
      "subject": patient, "effectivePeriod": {"start": "2026-11-03", "end": "2026-11-17"},
      "informationSource": patient, "basedOn": [{"reference": f"MedicationRequest/{request_id}"}],
      "statusReason": [{"text": "Ankle swelling"}]})
# 4. A second prescription that names the medicine by a reference to a Medication resource.
med_id = post({"resourceType": "Medication", "code": AMLODIPINE, "form": {"text": "tablet"}})
post({"resourceType": "MedicationRequest", "status": "active", "intent": "order",
      "medicationReference": {"reference": f"Medication/{med_id}"}, "subject": patient, "authoredOn": "2026-12-01"})

check("one prescription, one dispense, one statement for the first medicine",
      [count(f"{k}?subject=Patient/{pid}&code={ATC}|C08CA01") for k in ("MedicationRequest", "MedicationDispense", "MedicationStatement")] == [1, 1, 1])
check("but there are two prescriptions", count(f"MedicationRequest?subject=Patient/{pid}") == 2)
by_code = count(f"MedicationRequest?subject=Patient/{pid}&code={ATC}|C08CA01")
by_chain = count(f"MedicationRequest?subject=Patient/{pid}&medication.code={ATC}|C08CA01")
check("code= finds only the one written with a code", by_code == 1, f"{by_code} found by code")
check("medication.code= follows the reference and finds the other", by_chain == 1, f"{by_chain} found by medication.code")
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

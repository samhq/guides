"""Load the example patients, value sets and the PlanDefinition into the FHIR server.

    python3 seed.py [--fhir http://localhost:8080/fhir]

Dates are set relative to today, so the "past year" rules always see the same picture.
Running it again resets the patients: orders and other records that earlier runs created
for them are removed, and the service's feedback log (service/feedback.jsonl) is deleted.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent
LOINC, UCUM, RXNORM = "http://loinc.org", "http://unitsofmeasure.org", "http://www.nlm.nih.gov/research/umls/rxnorm"
HEADERS = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json", "Cache-Control": "no-cache"}

PATIENTS = {
    "cds-asha": ("Pillai", "Asha", "female", "1968-04-12"),   # raised twice, no treatment: bp card
    "cds-ben": ("Okafor", "Ben", "male", "1959-09-30"),         # raised twice, on amlodipine: no card
    "cds-chen": ("Wei", "Chen", "female", "1951-02-03"),        # eGFR 24: critical NSAID card
    "cds-dara": ("Islam", "Dara", "male", "1972-11-21"),        # eGFR 45: warning NSAID card
    "cds-eli": ("Haddad", "Eli", "male", "1980-06-15"),         # one raised reading, eGFR 85: no cards
    "cds-fay": ("Mensah", "Fay", "female", "1963-08-09"),       # raised twice, on lisinopril by reference: no card
}


def when(days_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).replace(microsecond=0).isoformat()


def bp(pid: str, n: int, days_ago: int, systolic: int, diastolic: int) -> dict:
    def part(code, display, value):
        return {"code": {"coding": [{"system": LOINC, "code": code, "display": display}]},
                "valueQuantity": {"value": value, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"}}
    return {
        "resourceType": "Observation", "id": f"{pid}-bp-{n}", "status": "final",
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
        "code": {"coding": [{"system": LOINC, "code": "85354-9", "display": "Blood pressure panel with all children optional"}]},
        "subject": {"reference": f"Patient/{pid}"}, "effectiveDateTime": when(days_ago),
        "component": [part("8480-6", "Systolic blood pressure", systolic), part("8462-4", "Diastolic blood pressure", diastolic)],
    }


def egfr(pid: str, days_ago: int, value: int) -> dict:
    return {
        "resourceType": "Observation", "id": f"{pid}-egfr", "status": "final",
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}],
        "code": {"coding": [{"system": LOINC, "code": "98979-8", "display": "eGFR (CKD-EPI 2021)"}]},
        "subject": {"reference": f"Patient/{pid}"}, "effectiveDateTime": when(days_ago),
        "valueQuantity": {"value": value, "unit": "mL/min/1.73m2", "system": UCUM, "code": "mL/min/{1.73_m2}"},
    }


def resources() -> list[dict]:
    out = [{"resourceType": "Practitioner", "id": "cds-dr-lee", "name": [{"family": "Lee", "given": ["Sam"], "prefix": ["Dr"]}]}]
    for pid, (family, given, gender, birth) in PATIENTS.items():
        out.append({"resourceType": "Patient", "id": pid, "name": [{"family": family, "given": [given]}],
                    "gender": gender, "birthDate": birth})
    out += [bp("cds-asha", 1, 200, 128, 80), bp("cds-asha", 2, 40, 152, 94), bp("cds-asha", 3, 10, 148, 91)]
    out += [bp("cds-ben", 1, 60, 150, 92), bp("cds-ben", 2, 20, 146, 88),
            {"resourceType": "MedicationRequest", "id": "cds-ben-amlodipine", "status": "active", "intent": "order",
             "medicationCodeableConcept": {"coding": [{"system": RXNORM, "code": "197361", "display": "amlodipine 5 MG Oral Tablet"}]},
             "subject": {"reference": "Patient/cds-ben"}, "authoredOn": when(55)[:10],
             "dosageInstruction": [{"text": "5 mg by mouth once a day"}]}]
    out += [bp("cds-chen", 1, 30, 126, 78), egfr("cds-chen", 30, 24)]
    out += [bp("cds-dara", 1, 45, 132, 84), egfr("cds-dara", 60, 45)]
    out += [bp("cds-eli", 1, 15, 158, 96), egfr("cds-eli", 90, 85)]
    # Fay's medicine is recorded the way many EHRs record it: the order points at a Medication
    # resource instead of carrying the code itself.
    out += [bp("cds-fay", 1, 50, 150, 95), bp("cds-fay", 2, 12, 144, 92),
            {"resourceType": "Medication", "id": "cds-lisinopril-10",
             "code": {"coding": [{"system": RXNORM, "code": "314076", "display": "lisinopril 10 MG Oral Tablet"}]}},
            {"resourceType": "MedicationRequest", "id": "cds-fay-lisinopril", "status": "active", "intent": "order",
             "medicationReference": {"reference": "Medication/cds-lisinopril-10"},
             "subject": {"reference": "Patient/cds-fay"}, "authoredOn": when(40)[:10],
             "dosageInstruction": [{"text": "10 mg by mouth once a day"}]}]
    return out


def knowledge() -> list[dict]:
    """The value sets, the CQL Library and the PlanDefinition the knowledge server needs."""
    out = [json.loads(f.read_text()) for f in sorted((EXAMPLES / "terminology").glob("*.json"))]
    cql = (EXAMPLES / "service" / "cql" / "BloodPressureFollowUp.cql").read_bytes()
    # The Library carries the version written in the CQL's first line, so the two cannot disagree.
    version = re.match(rb"library BloodPressureFollowUp version '([^']+)'", cql).group(1).decode()
    out.append({
        "resourceType": "Library", "id": "BloodPressureFollowUp",
        "url": "http://example.org/fhir/Library/BloodPressureFollowUp", "version": version,
        "name": "BloodPressureFollowUp", "status": "active",
        "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/library-type", "code": "logic-library"}]},
        "content": [{"contentType": "text/cql", "data": base64.b64encode(cql).decode()}],
    })
    out.append(json.loads((EXAMPLES / "plandefinition" / "bp-follow-up.json").read_text()))
    return out


def remove_earlier_runs(fhir: str, keep: set[str]) -> int:
    """Delete orders, service requests and detected issues that earlier runs created."""
    removed = 0
    for pid in PATIENTS:
        for resource_type, param in (("MedicationRequest", "subject"), ("ServiceRequest", "subject"), ("DetectedIssue", "patient")):
            bundle = requests.get(f"{fhir}/{resource_type}", params={param: f"Patient/{pid}", "_count": 100},
                                  headers=HEADERS, timeout=30).json()
            for entry in bundle.get("entry", []):
                key = f"{resource_type}/{entry['resource']['id']}"
                if key not in keep:
                    requests.delete(f"{fhir}/{key}", timeout=30).raise_for_status()
                    removed += 1
    return removed


def seed(fhir: str) -> None:
    fhir = fhir.rstrip("/")
    items = resources() + knowledge()
    for r in items:
        requests.put(f"{fhir}/{r['resourceType']}/{r['id']}", json=r, headers=HEADERS, timeout=30).raise_for_status()
    removed = remove_earlier_runs(fhir, {f"{r['resourceType']}/{r['id']}" for r in items})
    print(f"Loaded {len(items)} resources into {fhir}" + (f"; removed {removed} left by earlier runs" if removed else ""))
    # Start the service's feedback log afresh too, so it shows only what happens from now on.
    log = EXAMPLES / "service" / "feedback.jsonl"
    if log.exists():
        log.unlink()
        print("Emptied the service's feedback log")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fhir", default="http://localhost:8080/fhir")
    seed(parser.parse_args().fhir)

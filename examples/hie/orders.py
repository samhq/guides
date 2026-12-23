"""Workflow across facilities: a laboratory order and a referral, each tracked by a FHIR Task.

    python3 orders.py

Laboratory order
  1. Riverside Clinic orders a creatinine test: a ServiceRequest, and a Task owned by the
     district laboratory (found in the facility registry, Part 10).
  2. The laboratory looks for Tasks it owns that are waiting, accepts the order, does the test,
     and completes the Task with the DiagnosticReport as its output.
  3. Riverside reads the Task: completed, with the result.
Referral
  4. Riverside refers Nasrin to Northbrook District Hospital: a ServiceRequest and a Task owned
     by the hospital.
  5. The hospital accepts, and when she is discharged completes the Task with its discharge
     letter (the DocumentReference from Part 12) as the output.
Each run places a new order and a new referral: they are events, and the SHR keeps them all.
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

from common import CLINIC_NUMBER, HIM, ORG_SYSTEM, client

SNOMED, LOINC = "http://snomed.info/sct", "http://loinc.org"
RECORD = "https://healthdataguides.com/hie/sid/record"
JSON = {"Content-Type": "application/fhir+json"}


def organization(s, code: str) -> str:
    """Organization/<id> of a facility, from the facility registry."""
    r = s.get(f"{HIM}/fhir/Organization", params={"identifier": f"{ORG_SYSTEM}|{code}"}).json()
    return f"Organization/{r['entry'][0]['resource']['id']}"


def place(clinic, request: dict, owner: str, key: str) -> tuple[str, str]:
    """POST a ServiceRequest and its Task in one transaction; return their references."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    nasrin = {"identifier": {"system": CLINIC_NUMBER, "value": "CN-000512"}}
    riverside = organization(clinic, "RIVERSIDE")
    request.update({"resourceType": "ServiceRequest", "identifier": [{"system": RECORD, "value": f"sr-{key}"}],
                    "status": "active", "intent": "order", "subject": dict(nasrin), "authoredOn": now,
                    "requester": {"reference": riverside}, "performer": [{"reference": owner}]})
    task = {"resourceType": "Task", "identifier": [{"system": RECORD, "value": f"task-{key}"}],
            "status": "requested", "intent": "order", "priority": "routine",
            "focus": {"reference": f"urn:uuid:{uuid.uuid4()}"}, "for": dict(nasrin), "authoredOn": now,
            "requester": {"reference": riverside}, "owner": {"reference": owner}}
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": [
        {"fullUrl": task["focus"]["reference"], "resource": request, "request": {"method": "POST", "url": "ServiceRequest"}},
        {"fullUrl": f"urn:uuid:{uuid.uuid4()}", "resource": task, "request": {"method": "POST", "url": "Task"}}]}
    r = clinic.post(f"{HIM}/fhir", json=bundle, headers=JSON)
    r.raise_for_status()
    sr, t = (e["response"]["location"].split("/_history")[0] for e in r.json()["entry"][-2:])
    return sr, t


def waiting(s, owner: str) -> list[dict]:
    r = s.get(f"{HIM}/fhir/Task", params={"owner": owner, "status": "requested", "_sort": "authored-on"})
    return [e["resource"] for e in r.json().get("entry", [])]


def update_task(s, task: dict, status: str, **fields) -> dict:
    task = {**task, "status": status, "lastModified": datetime.now(timezone.utc).isoformat(timespec="seconds"), **fields}
    task.pop("meta", None)
    r = s.put(f"{HIM}/fhir/Task/{task['id']}", json=task, headers=JSON)
    r.raise_for_status()
    return r.json()


def main() -> None:
    clinic, lab, hospital = client("riverside-clinic"), client("northbrook-lab"), client("northbrook-dh")
    key = time.strftime("%Y%m%d%H%M%S")
    lab_org, dh_org = organization(clinic, "NORTHBROOK-LAB"), organization(clinic, "NORTHBROOK-DH")

    sr, task_ref = place(clinic, {
        "category": [{"coding": [{"system": SNOMED, "code": "108252007", "display": "Laboratory procedure"}]}],
        "code": {"coding": [{"system": LOINC, "code": "2160-0", "display": "Creatinine [Mass/volume] in Serum or Plasma"}]},
        "reasonCode": [{"coding": [{"system": SNOMED, "code": "59621000", "display": "Essential hypertension"}]}]},
        lab_org, f"creat-{key}")
    print(f"Riverside orders a creatinine test: {sr}, {task_ref} owned by the district laboratory")

    todo = [t for t in waiting(lab, lab_org) if f"{t['resourceType']}/{t['id']}" == task_ref]
    print(f"the laboratory's waiting tasks include it: {bool(todo)}")
    task = update_task(lab, todo[0], "accepted", businessStatus={"text": "Specimen received"})
    print(f"the laboratory accepts: status {task['status']} ({task['businessStatus']['text']})")

    obs = f"urn:uuid:{uuid.uuid4()}"
    result = {"resourceType": "Bundle", "type": "transaction", "entry": [
        {"fullUrl": obs, "request": {"method": "POST", "url": "Observation"}, "resource": {
            "resourceType": "Observation", "status": "final", "basedOn": [{"reference": sr}],
            "identifier": [{"system": RECORD, "value": f"lab-obs-{key}"}],
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}],
            "code": {"coding": [{"system": LOINC, "code": "2160-0", "display": "Creatinine [Mass/volume] in Serum or Plasma"}]},
            "subject": task["for"], "effectiveDateTime": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "valueQuantity": {"value": 1.2, "unit": "mg/dL", "system": "http://unitsofmeasure.org", "code": "mg/dL"},
            "referenceRange": [{"text": "0.5-1.1 mg/dL"}]}},
        {"fullUrl": f"urn:uuid:{uuid.uuid4()}", "request": {"method": "POST", "url": "DiagnosticReport"}, "resource": {
            "resourceType": "DiagnosticReport", "status": "final", "basedOn": [{"reference": sr}],
            "identifier": [{"system": RECORD, "value": f"lab-report-{key}"}],
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "LAB"}]}],
            "code": {"coding": [{"system": LOINC, "code": "2160-0", "display": "Creatinine [Mass/volume] in Serum or Plasma"}]},
            "subject": task["for"], "issued": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "performer": [{"reference": lab_org}], "result": [{"reference": obs}],
            "conclusion": "Creatinine slightly above the reference range."}},
    ]}
    r = lab.post(f"{HIM}/fhir", json=result, headers=JSON)
    report = r.json()["entry"][-1]["response"]["location"].split("/_history")[0]
    task = update_task(lab, task, "completed", businessStatus={"text": "Result reported"},
                       output=[{"type": {"text": "Result"}, "valueReference": {"reference": report}}])
    print(f"the laboratory reports {report} and completes the task")

    seen = clinic.get(f"{HIM}/fhir/{task_ref}").json()
    out = seen["output"][0]["valueReference"]["reference"]
    shown = clinic.get(f"{HIM}/fhir/{out}", params={}).json()
    print(f"Riverside reads {task_ref}: {seen['status']}, output {out}: {shown['conclusion']}")

    sr, task_ref = place(clinic, {
        "category": [{"coding": [{"system": SNOMED, "code": "3457005", "display": "Patient referral"}]}],
        "code": {"text": "Referral to the medical ward: blood pressure 190/120 at the clinic"},
        "priority": "urgent"}, dh_org, f"ref-{key}")
    print(f"\nRiverside refers Nasrin to Northbrook DH: {sr}, {task_ref}")
    todo = [t for t in waiting(hospital, dh_org) if f"{t['resourceType']}/{t['id']}" == task_ref]
    task = update_task(hospital, todo[0], "accepted", businessStatus={"text": "Admitted"})
    letter = hospital.get(f"{HIM}/fhir/DocumentReference", params={"identifier": "urn:oid:2.25.302458160174561327715963431526814271904"}).json()
    letter_ref = f"DocumentReference/{letter['entry'][0]['resource']['id']}" if letter.get("entry") else None
    task = update_task(hospital, task, "completed", businessStatus={"text": "Discharged"},
                       output=[{"type": {"text": "Discharge letter"}, "valueReference": {"reference": letter_ref}}] if letter_ref else [])
    seen = clinic.get(f"{HIM}/fhir/{task_ref}").json()
    print(f"the hospital accepts, admits, discharges: {seen['status']} ({seen['businessStatus']['text']}), "
          f"output {seen.get('output', [{}])[0].get('valueReference', {}).get('reference', 'none')}")


if __name__ == "__main__":
    main()

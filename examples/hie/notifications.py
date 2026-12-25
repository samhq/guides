"""Notifications: Riverside Clinic hears about Nasrin's hospital results without asking.

    python3 notifications.py

1. Starts Riverside Clinic's inbox (receiver.py) if it is not running.
2. Riverside subscribes, through the exchange, to final DiagnosticReports for CN-000512. The
   mediator resolves the patient and points the notification at Riverside's inbox, through OpenHIM.
3. The SHR activates the subscription.
4. Northbrook District Hospital reports an HbA1c result for DH-80431.
5. The notification arrives in Riverside's inbox, and OpenHIM has logged its delivery.
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone

from common import CLINIC_NUMBER, DH_MRN, HERE, HIM, OUT, admin, client, HIM_API
from setup import RECEIVERS

RECORD = "https://healthdataguides.com/hie/sid/record"


def listening(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("localhost", port)) == 0


def main() -> None:
    inbox = OUT / "notifications" / "riverside-clinic.jsonl"
    if not listening(RECEIVERS["riverside-clinic"]):
        subprocess.Popen([sys.executable, "receiver.py", "riverside-clinic"], cwd=HERE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        time.sleep(1)
    seen = len(inbox.read_text().splitlines()) if inbox.exists() else 0

    clinic = client("riverside-clinic")
    headers = {"Content-Type": "application/fhir+json"}
    old = clinic.get(f"{HIM}/fhir/Subscription", params={"url": f"{HIM}/notify/riverside-clinic"}).json()
    for e in old.get("entry", []):
        clinic.delete(f"{HIM}/fhir/Subscription/{e['resource']['id']}")
    subscription = {
        "resourceType": "Subscription", "status": "requested",
        "reason": "Riverside Clinic follows its patients' results from other facilities",
        "criteria": f"DiagnosticReport?patient.identifier={CLINIC_NUMBER}|CN-000512&status=final",
        "channel": {"type": "rest-hook", "endpoint": "https://wherever-i-like.example/", "payload": "application/fhir+json"},
    }
    r = clinic.post(f"{HIM}/fhir/Subscription", json=subscription, headers=headers)
    created = r.json()
    print(f"Riverside subscribes: HTTP {r.status_code}")
    print(f"  Riverside asked for criteria {subscription['criteria']}")
    print(f"                    endpoint {subscription['channel']['endpoint']}")
    print(f"  the exchange stored:")
    print(f"  criteria  {created['criteria']}")
    print(f"  endpoint  {created['channel']['endpoint']}  (set by the exchange, not by Riverside)")

    for _ in range(30):
        status = clinic.get(f"{HIM}/fhir/Subscription/{created['id']}").json()
        if status.get("status") == "active":
            break
        time.sleep(1)
    print(f"  status    {status['status']}; header shown to Riverside: {'header' in status['channel']}")

    report = {
        "resourceType": "DiagnosticReport", "status": "final",
        "identifier": [{"system": RECORD, "value": "dh-hba1c-2026-11-21"}],
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "LAB"}]}],
        "code": {"coding": [{"system": "http://loinc.org", "code": "4548-4", "display": "Hemoglobin A1c/Hemoglobin.total in Blood"}]},
        "subject": {"identifier": {"system": DH_MRN, "value": "DH-80431"}},
        "effectiveDateTime": "2026-11-21T07:15:00+06:00",
        "issued": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "conclusion": "HbA1c 6.1%: in the prediabetes range.",
    }
    r = client("northbrook-dh").put(f"{HIM}/fhir/DiagnosticReport", params={"identifier": f"{RECORD}|dh-hba1c-2026-11-21"},
                                    json=report, headers=headers)
    print(f"\nNorthbrook DH reports an HbA1c for DH-80431: HTTP {r.status_code}")

    for _ in range(30):
        lines = inbox.read_text().splitlines() if inbox.exists() else []
        if len(lines) > seen:
            break
        time.sleep(1)
    else:
        sys.exit("no notification arrived")
    note = json.loads(lines[-1])
    print(f"Riverside's inbox: {note['method']} {note['path']}")
    print(f"  {note['resource']['code']['coding'][0]['display']}: {note['resource']['conclusion']}")

    log = admin().get(f"{HIM_API}/transactions", params={"filterLimit": 1, "filters": json.dumps(
        {"request.path": {"$regex": "^/notify/riverside-clinic"}})}).json()
    if log:
        print(f"OpenHIM logged the delivery: {log[0]['request']['method']} {log[0]['request']['path']} -> "
              f"{log[0]['response']['status']} ({log[0]['status']})")


if __name__ == "__main__":
    main()

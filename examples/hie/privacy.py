"""Consent at the exchange: who sees Nasrin's mental-health record, and what happens in an emergency.

    python3 privacy.py

1. Northbrook DH records a depressive disorder for Nasreen, labelled PSY (mental health).
2. Under the exchange's default policy, Riverside does not see it; the hospital, which wrote it, does.
3. Nasrin consents, at Riverside: Riverside may see her mental-health records; Southfield General
   Hospital may see nothing at all.
4. Riverside now sees the diagnosis. Southfield sees none of her records, and her summary from
   Southfield has every section marked "withheld".
5. Southfield's emergency department breaks the glass. A header alone is refused; a doctor's
   signed user token with the purpose ETREAT (userauth.py) shows everything about Nasrin, and an
   AuditEvent records who looked, from where, when and why.
6. The mediator's "enforceConsent" setting, changed through OpenHIM's API, switches enforcement off
   and on again: the mediator picks it up from its next heartbeat.
7. Nasrin withdraws her consent, and the default policy applies again.
"""
from __future__ import annotations

import time

from common import CLINIC_NUMBER, DH_MRN, HIM, HIM_API, ORG_SYSTEM, admin, client
from userauth import issue

RECORD = "https://healthdataguides.com/hie/sid/record"
JSON = {"Content-Type": "application/fhir+json"}
URN = "urn:mediator:northbrook-hie"


def conditions(s, extra: dict | None = None) -> list[str]:
    r = s.get(f"{HIM}/fhir/Condition", params={"patient.identifier": f"{CLINIC_NUMBER}|CN-000512"}, headers=extra or {})
    return sorted(c["resource"]["code"]["coding"][0]["display"] for c in r.json().get("entry", []))


def consent(status: str) -> dict:
    org = lambda code: {"identifier": {"system": ORG_SYSTEM, "value": code}}  # noqa: E731
    return {
        "resourceType": "Consent", "status": status,
        "identifier": [{"system": RECORD, "value": "rv-consent-nasrin"}],
        "scope": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/consentscope", "code": "patient-privacy"}]},
        "category": [{"coding": [{"system": "http://loinc.org", "code": "59284-0", "display": "Consent Document"}]}],
        "patient": {"identifier": {"system": CLINIC_NUMBER, "value": "CN-000512"}},
        "dateTime": "2026-12-01T10:00:00+06:00", "organization": [org("RIVERSIDE")],
        "policyRule": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "OPTIN"}]},
        "provision": {"type": "permit", "provision": [
            {"type": "permit", "actor": [{"role": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType",
                                                               "code": "IRCP"}]}, "reference": org("RIVERSIDE")}],
             "securityLabel": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY"}]},
            {"type": "deny", "actor": [{"role": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType",
                                                             "code": "IRCP"}]}, "reference": org("SOUTHFIELD-GH")}]},
        ]},
    }


def set_enforcement(on: bool) -> None:
    admin().put(f"{HIM_API}/mediators/{URN}/config", json={"enforceConsent": on}).raise_for_status()


def main() -> None:
    clinic, hospital, southfield = client("riverside-clinic"), client("northbrook-dh"), client("southfield-gh")
    diagnosis = {
        "resourceType": "Condition", "identifier": [{"system": RECORD, "value": "dh-depression"}],
        "meta": {"security": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY",
                               "display": "psychiatry disorder information sensitivity"}]},
        "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
        "code": {"coding": [{"system": "http://snomed.info/sct", "code": "35489007", "display": "Depressive disorder"}]},
        "subject": {"identifier": {"system": DH_MRN, "value": "DH-80431"}}, "recordedDate": "2026-11-21"}
    r = hospital.put(f"{HIM}/fhir/Condition", params={"identifier": f"{RECORD}|dh-depression"}, json=diagnosis, headers=JSON)
    print(f"Northbrook DH records a depressive disorder, labelled PSY: HTTP {r.status_code}")
    clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=consent("inactive"), headers=JSON)

    print("\nno consent on file: the exchange's default policy")
    print(f"  Riverside sees     {conditions(clinic)}")
    print(f"  Northbrook DH sees {conditions(hospital)}")

    r = clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=consent("active"), headers=JSON)
    print(f"\nNasrin consents at Riverside (HTTP {r.status_code}): Riverside may see PSY records; Southfield may see nothing")
    print(f"  Riverside sees     {conditions(clinic)}")
    print(f"  Southfield sees    {conditions(southfield)}")
    euid = clinic.get(f"{HIM}/fhir/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000512"}).json()["entry"][0]["resource"]["id"]
    doc = southfield.get(f"{HIM}/fhir/Patient/{euid}/$summary").json()
    sections = doc["entry"][0]["resource"]["section"]
    withheld = [s["title"] for s in sections if s.get("emptyReason", {}).get("coding", [{}])[0].get("code") == "withheld"]
    print(f"  her summary, asked for by Southfield: {len(doc['entry'])} entries; sections withheld: {', '.join(withheld)}")

    reason = {"X-Purpose-Reason": "Unconscious on arrival at the emergency department"}
    print(f"\nSouthfield's emergency department breaks the glass:")
    r = southfield.get(f"{HIM}/fhir/Condition", params={"patient.identifier": f"{CLINIC_NUMBER}|CN-000512"},
                       headers={"X-Purpose-Of-Use": "ETREAT", **reason})
    print(f"  with a header only: HTTP {r.status_code}, {r.json()['issue'][0]['diagnostics']}")
    token = issue("sg-dr-farhan", "Dr Farhan Kabir", "southfield-gh", "doctor", purpose="ETREAT")
    print(f"  with Dr Farhan Kabir's token (doctor, ETREAT): Southfield sees {conditions(southfield, {'X-User-Token': token, **reason})}")
    audit = clinic.get(f"{HIM}/fhir/AuditEvent", params={"entity": f"Patient/{euid}", "_sort": "-date", "_count": 1}).json()
    event = audit["entry"][0]["resource"]
    user, facility = event["agent"][0], event["agent"][1]
    print(f"  AuditEvent {event['id']}: {user['who']['display']} ({user['role'][0]['coding'][0]['code']}) at "
          f"{facility['altId']} read her record at {event['recorded'][:19]},")
    print(f"    purpose {event['purposeOfEvent'][0]['coding'][0]['code']}: {event['purposeOfEvent'][0]['text']}")

    set_enforcement(False)
    for _ in range(30):                      # the mediator hears of it at its next heartbeat
        seen = conditions(southfield)
        if "Depressive disorder" in seen:
            break
        time.sleep(1)
    print(f"\nconsent enforcement switched off in OpenHIM: Southfield sees {seen}")
    set_enforcement(True)
    for _ in range(30):
        seen = conditions(southfield)
        if "Depressive disorder" not in seen:
            break
        time.sleep(1)
    print(f"and on again: Southfield sees {seen}")

    clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=consent("inactive"), headers=JSON)
    print(f"\nNasrin withdraws her consent: Riverside sees {conditions(clinic)}")


if __name__ == "__main__":
    main()

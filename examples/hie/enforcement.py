"""Trying to get around the exchange's rules, as a facility that should see nothing (HIE guide, Part 16).

    python3 enforcement.py

Run after privacy.py, documents.py and orders.py. Nasrin consents at Riverside: Southfield General
Hospital may see none of her records. Southfield then tries the ways around enforcement that
reviewers found in an earlier version of the mediator, and each one must fail. At the end her
consent is withdrawn again, as privacy.py leaves it.
"""
from __future__ import annotations

from common import CLINIC_NUMBER, HIM, ORG_SYSTEM, client
from documents import LETTER_ID
from privacy import RECORD, consent
from cryptography.hazmat.primitives.asymmetric import ec
from userauth import issue

JSON = {"Content-Type": "application/fhir+json"}
failures = 0


def expect(name: str, ok: bool, detail: str = "") -> None:
    global failures
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))


def main() -> None:
    clinic, hospital, southfield = client("riverside-clinic"), client("northbrook-dh"), client("southfield-gh")
    clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=consent("active"), headers=JSON)
    nasrin = {"patient.identifier": f"{CLINIC_NUMBER}|CN-000512"}
    euid = clinic.get(f"{HIM}/fhir/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000512"}).json()["entry"][0]["resource"]["id"]
    print(f"Nasrin's consent, recorded at Riverside, denies Southfield everything. Southfield tries:")

    print("\nreading around enforcement")
    batch = {"resourceType": "Bundle", "type": "batch",
             "entry": [{"request": {"method": "GET", "url": f"Condition?patient=Patient/{euid}"}}]}
    r = southfield.post(f"{HIM}/fhir", json=batch, headers=JSON)
    expect("a batch Bundle that reads (GET entries) is refused", r.status_code == 403, f"HTTP {r.status_code}")
    r = southfield.get(f"{HIM}/fhir/Condition", params={**nasrin, "_format": "xml"})
    expect("asking for XML, which enforcement cannot read, is refused", r.status_code == 400, f"HTTP {r.status_code}")
    r = southfield.get(f"{HIM}/fhir/Condition", params={**nasrin, "_summary": "count"})
    expect("_summary=count, which would count her records, is refused", r.status_code == 400, f"HTTP {r.status_code}")
    r = southfield.get(f"{HIM}/fhir/Condition", params=nasrin)
    body = r.json()
    expect("a search shows none of her records and no total", not body.get("entry") and "total" not in body,
           f"{len(body.get('entry', []))} entries, total {body.get('total')}")
    tasks = southfield.get(f"{HIM}/fhir/Task", params={"patient": f"Patient/{euid}"}).json()
    expect("her orders and referrals (Tasks name her in 'for') are withheld", not tasks.get("entry"),
           f"{len(tasks.get('entry', []))} entries")
    letter = clinic.get(f"{HIM}/fhir/DocumentReference", params={"identifier": f"urn:ietf:rfc:3986|{LETTER_ID}"}).json()["entry"][0]["resource"]
    binary = letter["content"][0]["attachment"]["url"]
    r = southfield.get(f"{HIM}/fhir/{binary}")
    expect("the discharge letter itself (a Binary) is withheld", r.status_code == 403, f"{binary}: HTTP {r.status_code}")
    r = southfield.get(f"{HIM}/fhir/Consent", params={"patient": f"Patient/{euid}"})
    others = [e for e in r.json().get("entry", [])   # its own, from an earlier run, it may see
              if {"system": RECORD, "value": "rv-consent-nasrin"} in e["resource"].get("identifier", [])]
    expect("the consent she gave at Riverside, which would say what exists, is withheld", not others,
           f"{len(others)} entries")
    r = southfield.get(f"{HIM}/fhir/Subscription")
    expect("other facilities' subscriptions are withheld", not r.json().get("entry"), f"{len(r.json().get('entry', []))} entries")

    print("\nwriting around enforcement")
    own = consent("active")
    own["identifier"] = [{"system": RECORD, "value": "sgh-consent-nasrin"}]
    own["organization"] = [{"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD-GH"}}]
    own["provision"] = {"type": "permit"}
    r = southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|sgh-consent-nasrin"}, json=own, headers=JSON)
    seen = southfield.get(f"{HIM}/fhir/Condition", params=nasrin).json().get("entry", [])
    expect("a Consent Southfield records for itself does not widen what it sees", not seen,
           f"recorded: HTTP {r.status_code}; Southfield sees {len(seen)} of her conditions")
    southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|sgh-consent-nasrin"},
                   json={**own, "status": "inactive"}, headers=JSON)
    forged = consent("inactive")
    r = southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=forged, headers=JSON)
    expect("Southfield cannot record a Consent in Riverside's name", r.status_code == 403, f"HTTP {r.status_code}")
    forged["organization"] = own["organization"]
    r = southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=forged, headers=JSON)
    expect("nor overwrite the Consent Riverside recorded", r.status_code == 403, f"HTTP {r.status_code}")
    diagnosis = hospital.get(f"{HIM}/fhir/Condition", params={"identifier": f"{RECORD}|dh-depression"}).json()["entry"][0]["resource"]
    r = southfield.post(f"{HIM}/fhir/Condition/{diagnosis['id']}/$meta-delete", headers=JSON, json={
        "resourceType": "Parameters", "parameter": [{"name": "meta", "valueMeta": {"security": diagnosis["meta"]["security"]}}]})
    expect("removing a sensitivity label ($meta-delete) is refused", r.status_code == 403, f"HTTP {r.status_code}")
    r = southfield.put(f"{HIM}/fhir/Condition/{diagnosis['id']}", json={**diagnosis, "meta": {}}, headers=JSON)
    expect("overwriting the hospital's record is refused", r.status_code == 403, f"HTTP {r.status_code}")
    r = southfield.delete(f"{HIM}/fhir/Condition/{diagnosis['id']}")
    expect("deleting the hospital's record is refused", r.status_code == 403, f"HTTP {r.status_code}")
    audit = clinic.get(f"{HIM}/fhir/AuditEvent", params={"entity": f"Patient/{euid}", "_count": 1}).json()
    if audit.get("entry"):
        r = southfield.delete(f"{HIM}/fhir/AuditEvent/{audit['entry'][0]['resource']['id']}")
        expect("deleting the record of its own emergency access (AuditEvent) is refused", r.status_code == 403, f"HTTP {r.status_code}")
    registry = {"resourceType": "Bundle", "type": "transaction", "entry": [
        {"resource": {"resourceType": "Organization", "name": "A hospital of my own"}, "request": {"method": "POST", "url": "Organization"}}]}
    r = southfield.post(f"{HIM}/fhir", json=registry, headers=JSON)
    expect("adding to the facility registry inside a transaction is refused", r.status_code == 403, f"HTTP {r.status_code}")

    print("\nbreaking the glass without the right to")
    def glass(token: str | None = None, params: dict | None = None, purpose: str | None = None) -> int:
        headers = {**({"X-User-Token": token} if token else {}), **({"X-Purpose-Of-Use": purpose} if purpose else {})}
        r = southfield.get(f"{HIM}/fhir/Condition", params=params or nasrin, headers=headers)
        shown = r.json().get("entry", []) if r.ok else []
        return r.status_code if not shown else 200
    doctor = issue("sg-dr-farhan", "Dr Farhan Kabir", "southfield-gh", "doctor", purpose="ETREAT")
    status = glass(purpose="ETREAT")
    expect("an X-Purpose-Of-Use header without a signed user token is refused", status == 403, f"HTTP {status}")
    status = glass(issue("sg-nurse-lubna", "Lubna Sen", "southfield-gh", "nurse", purpose="ETREAT"))
    expect("a nurse's token may not break the glass", status == 403, f"HTTP {status}")
    status = glass(issue("rv-dr-imtiaz", "Dr Imtiaz Rahman", "riverside-clinic", "doctor", purpose="ETREAT"))
    expect("a token issued to another facility's system is refused", status == 401, f"HTTP {status}")
    status = glass(issue("sg-dr-farhan", "Dr Farhan Kabir", "southfield-gh", "doctor", purpose="ETREAT", minutes=-10))
    expect("an expired token is refused", status == 401, f"HTTP {status}")
    status = glass(issue("sg-dr-farhan", "Dr Farhan Kabir", "southfield-gh", "doctor", purpose="ETREAT",
                         key=ec.generate_private_key(ec.SECP256R1())))
    expect("a token signed by anyone but the identity provider is refused", status == 401, f"HTTP {status}")
    status = glass(issue("sg-dr-farhan", "Dr Farhan Kabir", "southfield-gh", "doctor", purpose="ETREAT", audience="urn:another-service"))
    expect("a token for another service is refused", status == 401, f"HTTP {status}")
    status = glass(doctor, params={"code": "http://snomed.info/sct|35489007"})
    expect("a doctor breaking the glass on a search across every patient is refused", status == 403, f"HTTP {status}")

    clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=consent("inactive"), headers=JSON)
    print(f"\n{'every attempt failed, as it should' if not failures else f'{failures} attempt(s) got through'}; "
          "Nasrin's consent is withdrawn again")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()

"""Trying to get around the exchange's rules, as a facility that should see nothing (HIE guide, Part 16).

    python3 enforcement.py

Run after privacy.py, documents.py and orders.py. Nasrin consents at Riverside: Southfield General
Hospital may see none of her records. Southfield then tries ways around enforcement that work
against a mediator built on a list of refusals, and each one must fail. Then Riverside records
consents that an evaluator which guessed would read too generously (consent_tests.py has more such
cases, without servers). At the end her consent is withdrawn again, as privacy.py leaves it.
"""
from __future__ import annotations

import requests
from common import CLINIC_NUMBER, HIM, ORG_SYSTEM, client
from documents import LETTER_ID
from privacy import RECORD, consent
from cryptography.hazmat.primitives.asymmetric import ec
from userauth import issue

JSON = {"Content-Type": "application/fhir+json"}
REGISTRY = {"Organization", "Location", "HealthcareService", "Endpoint", "Practitioner", "PractitionerRole",
            "OrganizationAffiliation", "OperationOutcome"}
failures = 0


def expect(name: str, ok: bool, detail: str = "") -> None:
    global failures
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))


def not_registry(r: requests.Response) -> list[str]:
    """The resources in an answer that are not part of the facility registry."""
    body = r.json() if r.ok else {}
    found = [e["resource"] for e in body.get("entry", []) if "resource" in e] if body.get("resourceType") == "Bundle" else [body]
    return [x.get("resourceType") for x in found if x and x.get("resourceType") not in REGISTRY]


def as_sent(session: requests.Session, url: str) -> requests.Response:
    """GET a URL exactly as written. requests would turn /a/../b into /b before sending it."""
    prepared = session.prepare_request(requests.Request("GET", url))
    prepared.url = url
    return session.send(prepared)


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
    r = southfield.post(f"{HIM}/fhir/Condition/_search", params={"patient": f"Patient/{euid}"}, json={"resourceType": "Condition"}, headers=JSON)
    found = r.json().get("entry", []) if r.ok else []
    expect("a search sent as POST Condition/_search, which HAPI answers like a GET, is refused", r.status_code == 400 and not found,
           f"HTTP {r.status_code}, {len(found)} entries")
    r = southfield.post(f"{HIM}/fhir/Subscription/_search", json={"resourceType": "Subscription", "status": "requested",
                        "criteria": "Condition?", "channel": {"type": "rest-hook"}}, headers=JSON)
    found = r.json().get("entry", []) if r.ok else []
    expect("so is POST Subscription/_search, which would show the notifier's password", r.status_code == 400 and not found,
           f"HTTP {r.status_code}, {len(found)} entries")
    r = southfield.post(f"{HIM}/fhir/Condition/_search", data={"patient": f"Patient/{euid}"})
    expect("a form-encoded POST is a bad request (400), not a mediator error", r.status_code == 400, f"HTTP {r.status_code}")

    print("\nreading through the facility registry's channel")
    r = southfield.get(f"{HIM}/fhir/Organization", params=[("_revinclude", "Task:owner"), ("_revinclude", "ServiceRequest:requester"),
                                                           ("_revinclude", "DiagnosticReport:performer")])
    leaked = not_registry(r)
    expect("_revinclude, which would bring back the orders and reports that point at a facility, is refused",
           r.status_code == 403 and not leaked, f"HTTP {r.status_code}, {len(leaked)} records from outside the registry")
    r = southfield.get(f"{HIM}/fhir/Organization", params={"_revinclude": "*", "_include:iterate": "DiagnosticReport:result"})
    leaked = not_registry(r)
    expect("_revinclude=* with _include:iterate, which would add the results, is refused",
           r.status_code == 403 and not leaked, f"HTTP {r.status_code}, {len(leaked)} records from outside the registry")
    r = southfield.get(f"{HIM}/fhir/Organization", params={"_has:Task:owner:patient": f"Patient/{euid}"})
    expect("_has, which would say which facilities hold her orders, is refused", r.status_code == 403, f"HTTP {r.status_code}")
    r = southfield.get(f"{HIM}/fhir/Location", params={"organization._has:Task:owner:patient": f"Patient/{euid}"})
    expect("a chained parameter that leaves the registry is refused", r.status_code == 403, f"HTTP {r.status_code}")
    r = southfield.get(f"{HIM}/fhir/Organization", params={"_include": "*"})
    expect("_include of anything but a registry resource is refused", r.status_code == 403, f"HTTP {r.status_code}")
    r = client("data-steward").post(f"{HIM}/fhir/Organization/_search", data={"_revinclude": "Task:owner"})
    leaked = not_registry(r)
    expect("a search sent as POST .../_search on the registry's change channel (the steward's) does not reach her records",
           not leaked, f"HTTP {r.status_code}, {len(leaked)} records from outside the registry")
    r = as_sent(southfield, f"{HIM}/fhir/%4Frganization?_has:Task:owner:patient=Patient/{euid}")
    expect("the same _has with a percent-encoded letter in the path (%4Frganization) is refused", r.status_code == 400,
           f"HTTP {r.status_code}, {len(r.json().get('entry', [])) if r.ok else 0} organisations")
    r = as_sent(southfield, f"{HIM}/fhir/Condition/%2e%2e/Organization?_has:Task:owner:patient=Patient/{euid}")
    expect("and with an encoded .. that climbs out of another type is refused", r.status_code == 400,
           f"HTTP {r.status_code}, {len(r.json().get('entry', [])) if r.ok else 0} organisations")
    r = as_sent(southfield, f"{HIM}/fhir/Organization/../Condition?patient=Patient/{euid}")
    leaked = not_registry(r)
    expect("a registry path with ../ in it, sent as is, shows none of her records", not leaked,
           f"HTTP {r.status_code}, {len(leaked)} records from outside the registry")

    print("\nwriting around enforcement")
    own = consent("active")
    own["identifier"] = [{"system": RECORD, "value": "sgh-consent-nasrin"}]
    own["organization"] = [{"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD-GH"}}]
    own["provision"] = {"type": "permit"}
    r = southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|sgh-consent-nasrin"}, json=own, headers=JSON)
    seen = southfield.get(f"{HIM}/fhir/Condition", params=nasrin).json().get("entry", [])
    expect("a Consent Southfield records for itself does not undo Riverside's deny", not seen,
           f"recorded: HTTP {r.status_code}; Southfield sees {len(seen)} of her conditions")
    southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|sgh-consent-nasrin"},
                   json={**own, "status": "inactive"}, headers=JSON)
    forged = consent("inactive")
    r = southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=forged, headers=JSON)
    expect("Southfield cannot record a Consent in Riverside's name", r.status_code == 403, f"HTTP {r.status_code}")
    forged["organization"] = own["organization"]
    r = southfield.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=forged, headers=JSON)
    expect("nor overwrite the Consent Riverside recorded", r.status_code == 403, f"HTTP {r.status_code}")
    takeover = {**consent("active"), "organization": own["organization"], "provision": {"type": "permit", "provision": [
        {"type": "permit", "securityLabel": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY"}],
         "actor": [{"role": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "IRCP"}]},
                    "reference": {"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD-GH"}}}]}]}}
    r = southfield.put(f"{HIM}/fhir/Consent", params=[("identifier", f"{RECORD}|rv-consent-nasrin"), ("_count", "0")],
                       json=takeover, headers=JSON)
    seen = southfield.get(f"{HIM}/fhir/Condition", params=nasrin).json().get("entry", [])
    expect("nor overwrite it with a conditional URL that has &_count=0 added", r.status_code == 400 and not seen,
           f"HTTP {r.status_code}; Southfield then sees {len(seen)} of her conditions")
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
    probe = {"resourceType": "Bundle", "type": "transaction", "entry": [{
        "resource": {"resourceType": "Condition", "subject": {"identifier": {"system": CLINIC_NUMBER, "value": "CN-000512"}},
                     "code": {"coding": [{"system": "http://snomed.info/sct", "code": "38341003", "display": "Hypertensive disorder"}]}},
        "request": {"method": "POST", "url": "Condition", "ifNoneExist": f"identifier={RECORD}|dh-depression"}}]}
    r = southfield.post(f"{HIM}/fhir", json=probe, headers={**JSON, "Prefer": "return=representation"})
    shown = [e.get("resource", {}).get("code", {}).get("coding", [{}])[0].get("display") for e in r.json().get("entry", [])] if r.ok else []
    expect("a conditional create that matches the hospital's record, asking for the result back, is refused",
           r.status_code == 403 and "Depressive disorder" not in shown, f"HTTP {r.status_code}; shown {[s for s in shown if s]}")
    def version() -> str:
        return hospital.get(f"{HIM}/fhir/Condition", params={"identifier": f"{RECORD}|dh-depression"}).json()["entry"][0]["resource"]["meta"]["versionId"]

    def entry_put(url: str) -> requests.Response:
        return southfield.post(f"{HIM}/fhir", headers=JSON, json={"resourceType": "Bundle", "type": "transaction",
                               "entry": [{"resource": diagnosis, "request": {"method": "PUT", "url": url}}]})
    ident = f"{RECORD}|dh-depression"
    for label, send in [
            ("a conditional update of the hospital's record with &_count=0 added",
             lambda: southfield.put(f"{HIM}/fhir/Condition", params=[("identifier", ident), ("_count", "0")], json=diagnosis, headers=JSON)),
            ("a conditional update that names the identifier twice",
             lambda: southfield.put(f"{HIM}/fhir/Condition", params=[("identifier", ident), ("identifier", ident)], json=diagnosis, headers=JSON)),
            ("a Bundle entry that updates the record by a version URL (_history/1)",
             lambda: entry_put(f"Condition/{diagnosis['id']}/_history/1")),
            ("a Bundle entry that updates it by id with a query that matches nothing",
             lambda: entry_put(f"Condition/{diagnosis['id']}?identifier={RECORD}|no-such-record"))]:
        before = version()
        r = send()
        expect(f"{label} is refused", r.status_code == 400 and version() == before,
               f"HTTP {r.status_code}; version {before} -> {version()}")
    r = southfield.post(f"{HIM}/fhir", headers=JSON, json={**probe, "entry": [{**probe["entry"][0], "request": {
        "method": "POST", "url": "Condition", "ifNoneExist": f"identifier={ident}&_count=0"}}]})
    expect("so is a conditional create with &_count=0 added", r.status_code == 400, f"HTTP {r.status_code}")
    asking = {"resourceType": "Bundle", "type": "transaction", "entry": [{"request": {"method": "POST", "url": "Observation"}, "resource": {
        "resourceType": "Observation", "status": "final", "code": {"text": "a question"},
        "subject": {"identifier": {"system": CLINIC_NUMBER, "value": "CN-000512"}},
        "focus": [{"reference": f"Condition?subject=Patient/{euid}&code=http://snomed.info/sct|35489007"}]}}]}
    r = southfield.post(f"{HIM}/fhir", json=asking, headers=JSON)
    expect("a conditional reference that asks whether she has a diagnosis is refused", r.status_code == 400, f"HTTP {r.status_code}")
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
    status = glass(doctor, params={"subject:missing": "false", "_count": "1", "_sort": "-_lastUpdated"})
    expect("nor one record at a time (subject:missing, _count=1)", status != 200, f"HTTP {status}")
    r = southfield.get(f"{HIM}/fhir/Condition/_history", params={"_count": 1}, headers={"X-User-Token": doctor})
    shown = r.json().get("entry", []) if r.ok else []
    expect("nor through a type's history", not shown, f"HTTP {r.status_code}, {len(shown)} entries")

    print("\nconsents the evaluator must not read too generously (recorded by Riverside)")
    riverside_org = clinic.get(f"{HIM}/fhir/Organization", params={"identifier": f"{ORG_SYSTEM}|RIVERSIDE"}).json()["entry"][0]["resource"]["id"]
    ircp = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "IRCP"}]}
    psy = [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY"}]

    def recorded(*provisions: dict, **changes) -> int:
        """Riverside records Nasrin's consent as: the default, with these exceptions."""
        c = {**consent("active"), **changes}
        c["provision"] = {"type": "permit", "provision": list(provisions)}
        return clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=c, headers=JSON).status_code

    def sees_psy(facility: requests.Session = southfield) -> bool:
        return "Depressive disorder" in [e["resource"]["code"]["coding"][0]["display"]
                                         for e in facility.get(f"{HIM}/fhir/Condition", params=nasrin).json().get("entry", [])]
    recorded({"type": "permit", "actor": [{"role": ircp, "reference": {"reference": f"Organization/{riverside_org}"}}], "securityLabel": psy})
    expect("a permit naming Riverside by a literal reference opens her PSY record to Riverside only",
           sees_psy(clinic) and not sees_psy(southfield), f"Riverside sees it: {sees_psy(clinic)}; Southfield: {sees_psy(southfield)}")
    recorded({"type": "permit", "actor": [{"role": ircp, "reference": {"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD-GH"}}}],
              "securityLabel": psy, "period": {"start": "2019-01-01", "end": "2020-12-31"}})
    expect("a permit for Southfield that ended in 2020 opens nothing now", not sees_psy(),
           f"Southfield sees it: {sees_psy()}")
    recorded({"type": "permit", "actor": [{"role": ircp, "reference": {"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD-GH"}}}],
              "securityLabel": psy, "purpose": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HRESCH"}]})
    expect("a permit for Southfield limited to research opens nothing for care", not sees_psy(),
           f"Southfield sees it: {sees_psy()}")
    deny_southfield = {"type": "deny", "actor": [{"role": ircp, "reference": {"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD-GH"}}}]}
    c = {**consent("active")}
    c["provision"] = {"type": "permit", "purpose": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "TREAT"}],
                      "provision": [deny_southfield]}
    clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=c, headers=JSON)
    seen = southfield.get(f"{HIM}/fhir/Condition", params=nasrin).json().get("entry", [])
    expect("an unclear permit at the top (a purpose) keeps the deny for Southfield nested under it", not seen,
           f"Southfield sees {len(seen)} of her conditions")
    recorded({**deny_southfield, "actor": [{"role": ircp, "reference": {"identifier": {"system": ORG_SYSTEM, "value": "SOUTHFIELD_GH"}}}]})
    seen = southfield.get(f"{HIM}/fhir/Condition", params=nasrin).json().get("entry", [])
    expect("a deny naming a facility code the registry does not have (SOUTHFIELD_GH) applies to everyone", not seen,
           f"Southfield sees {len(seen)} of her conditions")
    status = recorded(scope={"coding": [{"system": "http://terminology.hl7.org/CodeSystem/consentscope", "code": "research"}]})
    expect("a Consent with another scope than patient-privacy is refused", status == 422, f"HTTP {status}")

    clinic.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|rv-consent-nasrin"}, json=consent("inactive"), headers=JSON)
    print(f"\n{'every attempt failed, as it should' if not failures else f'{failures} attempt(s) got through'}; "
          "Nasrin's consent is withdrawn again")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()

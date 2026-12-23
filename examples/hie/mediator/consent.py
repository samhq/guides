"""Consent, enforced at the exchange: what each facility may see of a patient's shared record.

The exchange's policy, before any patient has said anything:
  - a facility always sees the records it wrote itself;
  - every other record is shared for care, except records labelled sensitive (mental health,
    HIV, substance use), which are shared only if the patient's Consent permits it.
A patient's active Consent in the SHR can narrow or widen that (FHIR Part 27 explains the
Consent resource). In an emergency a clinician can "break the glass": the request carries
X-Purpose-Of-Use: ETREAT, everything is shown, and the mediator writes an AuditEvent.

The mediator's "enforceConsent" setting, changed in OpenHIM's console, turns this off and on.
"""
from __future__ import annotations

from common import ORG_SYSTEM, SHR
from exchange import Exchange, now

SOURCE_TAG = "https://healthdataguides.com/hie/sid/source-facility"
SENSITIVE = {"PSY", "HIV", "ETH", "SUD"}           # v3 ActCode sensitivity labels used here
ORG_OF_CLIENT = {"riverside-clinic": "RIVERSIDE", "northbrook-dh": "NORTHBROOK-DH",
                 "southfield-gh": "SOUTHFIELD-GH", "northbrook-lab": "NORTHBROOK-LAB"}


def labels(resource: dict) -> set[str]:
    return {s.get("code") for s in resource.get("meta", {}).get("security", [])}


def source_of(resource: dict) -> str | None:
    return next((t["code"] for t in resource.get("meta", {}).get("tag", []) if t.get("system") == SOURCE_TAG), None)


def patient_of(resource: dict) -> str | None:
    for key in ("subject", "patient"):
        ref = resource.get(key)
        if isinstance(ref, dict) and ref.get("reference", "").startswith("Patient/"):
            return ref["reference"].split("/")[1]
    if resource.get("resourceType") == "Patient":
        return resource.get("id")
    return None


def actors(provision: dict) -> set[str]:
    found = set()
    for actor in provision.get("actor", []):
        ident = actor.get("reference", {}).get("identifier", {})
        if ident.get("system") == ORG_SYSTEM:
            found.add(ident.get("value"))
    return found


def applies(provision: dict, org: str, resource: dict) -> bool:
    who = actors(provision)
    if who and org not in who:
        return False
    wanted = {s.get("code") for s in provision.get("securityLabel", [])}
    if wanted and not wanted & labels(resource):
        return False
    classes = {c.get("code") for c in provision.get("class", [])}
    if classes and resource.get("resourceType") not in classes:
        return False
    return True


def decide(resource: dict, consent: dict | None, org: str) -> bool:
    """True if this facility may see this resource."""
    if source_of(resource) == org:
        return True
    if resource.get("resourceType") in ("Patient", "Consent", "OperationOutcome", "Bundle", "Composition"):
        return True
    if consent is None:
        return not labels(resource) & SENSITIVE
    # The most specific provision that applies wins: the base, then nested exceptions.
    decision = consent.get("provision", {}).get("type", "permit") == "permit" and not labels(resource) & SENSITIVE

    def walk(provision: dict, depth: int) -> None:
        nonlocal decision
        for inner in provision.get("provision", []):
            if applies(inner, org, resource):
                decision = inner.get("type") == "permit"
                walk(inner, depth + 1)

    walk(consent.get("provision", {}), 0)
    return decision


def consent_for(ex: Exchange, euid: str, cache: dict) -> dict | None:
    if euid not in cache:
        r = ex.call("Shared health record: the patient's consent", "GET", f"{SHR}/Consent",
                    params={"patient": f"Patient/{euid}", "status": "active", "_sort": "-_lastUpdated", "_count": 1})
        found = [e["resource"] for e in r.json().get("entry", [])] if r.ok else []
        cache[euid] = found[0] if found else None
    return cache[euid]


def audit_break_glass(ex: Exchange, euids: set[str], reason: str) -> None:
    event = {
        "resourceType": "AuditEvent",
        "type": {"system": "http://dicom.nema.org/resources/ontology/DCM", "code": "110110", "display": "Patient Record"},
        "action": "R", "recorded": now(), "outcome": "0",
        "purposeOfEvent": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "ETREAT",
                                        "display": "Emergency Treatment"}], "text": reason}],
        "agent": [{"who": {"identifier": {"system": ORG_SYSTEM, "value": ORG_OF_CLIENT.get(ex.client_id, ex.client_id)}},
                   "requestor": True, "altId": ex.client_id}],
        "source": {"observer": {"display": "Northbrook HIE mediator"}},
        "entity": [{"what": {"reference": f"Patient/{e}"}} for e in sorted(euids)]
                  + [{"what": {"identifier": {"value": ex.transaction_id}}, "description": "OpenHIM transaction"}],
    }
    ex.call("Shared health record: record the emergency access", "POST", f"{SHR}/AuditEvent", json=event)


def enforce(ex: Exchange, body: dict) -> dict:
    if not ex.config.get("enforceConsent", True):
        ex.properties["consent"] = "not enforced (mediator setting)"
        return body
    org = ORG_OF_CLIENT.get(ex.client_id)
    if org is None:
        return body
    resources = [e["resource"] for e in body.get("entry", []) if "resource" in e] if body.get("resourceType") == "Bundle" else [body]
    euids = {p for p in map(patient_of, resources) if p}
    if ex.purpose == "ETREAT":
        audit_break_glass(ex, euids, ex.purpose_reason or "emergency")
        ex.properties["consent"] = "break the glass: everything shown, AuditEvent written"
        return body
    cache: dict = {}
    allowed = []
    withheld = 0
    for resource in resources:
        euid = patient_of(resource)
        ok = decide(resource, consent_for(ex, euid, cache) if euid else None, org)
        allowed.append(ok)
        withheld += not ok
    ex.properties["consent"] = f"{withheld} withheld" if withheld else "all shown"
    if body.get("resourceType") != "Bundle":
        if allowed[0]:
            return body
        return {"resourceType": "OperationOutcome", "issue": [{"severity": "error", "code": "suppressed",
                "diagnostics": "Not available to your organisation under the patient's consent."}]}
    keep = iter(allowed)
    kept, removed = [], []
    for entry in body.get("entry", []):
        (kept if "resource" not in entry or next(keep) else removed).append(entry)
    body["entry"] = kept
    if body.get("type") == "document" and removed:
        tidy_document(body, removed)
    return body


def tidy_document(document: dict, removed: list[dict]) -> None:
    """A summary document with entries withheld: drop the Composition's references to them, and
    replace the narrative of each section that changed, since the old narrative still shows them."""
    gone = set()
    for entry in removed:
        r = entry["resource"]
        gone |= {entry.get("fullUrl", ""), f"{r['resourceType']}/{r.get('id')}"}
    composition = document["entry"][0]["resource"]
    for section in composition.get("section", []):
        before = section.get("entry", [])
        after = [ref for ref in before if not any(ref.get("reference", "").endswith(g) and g for g in gone)]
        if len(after) != len(before):
            section["entry"] = after
            section["text"] = {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">'
                               "Some entries are not shown, under the patient's consent.</div>"}
            if not after:
                section.pop("entry", None)
                section["emptyReason"] = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/list-empty-reason",
                                                      "code": "withheld", "display": "Information Withheld"}]}

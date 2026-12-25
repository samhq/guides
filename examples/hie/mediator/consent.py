"""Consent, enforced at the exchange: what each facility may see of a patient's shared record.

The exchange's policy, before any patient has said anything:
  - a facility always sees the records it wrote itself;
  - the directory (organisations, locations, services) and patients' demographics are shared;
  - every other record about a patient is shared for care, except records labelled sensitive
    (mental health, HIV, substance use), which are shared only if the patient's Consent permits it;
  - a record whose patient cannot be found, a Subscription, and a Consent are shown only to the
    facility that wrote them (a Consent also to the facilities it names as its recorders).
A patient's active Consent in the SHR can narrow or widen that (FHIR guide, Part 30, explains the
Consent resource). If the patient has several active Consents, recorded at different facilities,
a record is shown only if all of them allow it.

In an emergency a doctor can "break the glass": the request carries a signed user token
(userauth.py) whose role is one allowed to break the glass and whose purpose of use is ETREAT.
Then one patient's records are shown in full, and the mediator writes an AuditEvent naming the
user, the facility and the reason. Breaking the glass is refused for a search across patients,
for a role that may not, and without a token.

The mediator's "enforceConsent" setting, changed in OpenHIM's console, turns this off and on. It
is there to show how a mediator takes settings from OpenHIM; a real mediator would not offer
a switch that turns patients' privacy off.

What this example does not do: no time limit on an emergency grant, no alert sent to the
patient's facility or a privacy officer (they can search the AuditEvents), no review workflow,
and demographics are shared with every facility whatever the consent says (identity.py).
"""
from __future__ import annotations

from common import ORG_SYSTEM, SHR
from exchange import Exchange, Problem, now

SOURCE_TAG = "https://healthdataguides.com/hie/sid/source-facility"
SENSITIVE = {"PSY", "HIV", "ETH", "SUD"}           # v3 ActCode sensitivity labels used here
BREAK_GLASS_ROLES = {"doctor"}                     # roles (userauth.ROLE_SYSTEM) that may break the glass
ORG_OF_CLIENT = {"riverside-clinic": "RIVERSIDE", "northbrook-dh": "NORTHBROOK-DH",
                 "southfield-gh": "SOUTHFIELD-GH", "northbrook-lab": "NORTHBROOK-LAB"}


def labels(resource: dict) -> set[str]:
    return {s.get("code") for s in resource.get("meta", {}).get("security", [])}


def source_of(resource: dict) -> str | None:
    return next((t["code"] for t in resource.get("meta", {}).get("tag", []) if t.get("system") == SOURCE_TAG), None)


# Where each kind of resource names its patient. A resource whose patient cannot be found is
# shown only to the facility that wrote it (decide), so a missing entry here fails closed.
PATIENT_PATHS = ("subject", "patient", "for", "beneficiary", "securityContext")
DIRECTORY = {"Organization", "Location", "HealthcareService", "Endpoint", "Practitioner", "PractitionerRole"}


def patient_of(resource: dict) -> str | None:
    if resource.get("resourceType") == "Patient":
        return resource.get("id")
    refs = [resource.get(key) for key in PATIENT_PATHS]
    if resource.get("resourceType") == "AuditEvent":
        refs += [e.get("what") for e in resource.get("entity", [])]
    for ref in refs:
        if isinstance(ref, dict) and ref.get("reference", "").startswith("Patient/"):
            return ref["reference"].split("/")[1]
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


def decide(resource: dict, consent: dict | None, org: str, has_patient: bool = True) -> bool:
    """True if this facility may see this resource."""
    rtype = resource.get("resourceType")
    if source_of(resource) == org:
        return True
    if rtype in ("Patient", "OperationOutcome") or rtype in DIRECTORY:
        return True
    if rtype == "Consent":    # a patient's consent tells others what exists: only its recorders see it
        return org in {o.get("identifier", {}).get("value") for o in resource.get("organization", [])}
    if rtype == "Subscription" or not has_patient:
        return False          # someone else's, or no patient to judge it by: fail closed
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


def consents_for(ex: Exchange, euid: str, cache: dict) -> list[dict] | None:
    """Every active Consent of the patient, or None if there is none. More than one can exist: a
    patient may consent at several facilities. Fails closed: if the SHR cannot answer, raise."""
    if euid not in cache:
        r = ex.call("Shared health record: the patient's consents", "GET", f"{SHR}/Consent",
                    params={"patient": f"Patient/{euid}", "status": "active", "_count": 100})
        if not r.ok:
            raise Problem(502, "The exchange could not read the patient's consent, so it shows nothing.")
        cache[euid] = [e["resource"] for e in r.json().get("entry", [])] or None
    return cache[euid]


def allowed_by_all(resource: dict, consents: list[dict] | None, org: str, has_patient: bool) -> bool:
    """With more than one active Consent, a record is shown only if every one of them allows it:
    a facility cannot widen what it sees by recording a Consent of its own."""
    if not consents:
        return decide(resource, None, org, has_patient)
    return all(decide(resource, c, org, has_patient) for c in consents)


def audit_break_glass(ex: Exchange, euids: set[str], reason: str) -> None:
    iua = ex.user["extensions"]["ihe_iua"]
    event = {
        "resourceType": "AuditEvent",
        "type": {"system": "http://dicom.nema.org/resources/ontology/DCM", "code": "110110", "display": "Patient Record"},
        "action": "R", "recorded": now(), "outcome": "0",
        "purposeOfEvent": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "ETREAT",
                                        "display": "Emergency Treatment"}], "text": reason}],
        "agent": [{"who": {"identifier": {"system": ex.user["iss"], "value": ex.user["sub"]}, "display": iua["subject_name"]},
                   "role": [{"coding": [iua["subject_role"]]}], "requestor": True},
                  {"who": {"identifier": {"system": ORG_SYSTEM, "value": ORG_OF_CLIENT.get(ex.client_id, ex.client_id)}},
                   "requestor": False, "altId": ex.client_id}],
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
        role = ex.user["extensions"]["ihe_iua"]["subject_role"]["code"] if ex.user else None
        if role not in BREAK_GLASS_ROLES:
            raise Problem(403, f"A {role or 'request without a user'} may not break the glass.", code="forbidden")
        if not ex.patient_scoped or len(euids) > 1:
            raise Problem(403, "Breaking the glass is for one patient's records at a time.", code="forbidden")
        audit_break_glass(ex, euids, ex.purpose_reason or "emergency")
        ex.properties["consent"] = "break the glass: everything shown, AuditEvent written"
        return body
    cache: dict = {}
    allowed = []
    withheld = 0
    document = body.get("resourceType") == "Bundle" and body.get("type") == "document"
    for i, resource in enumerate(resources):
        euid = patient_of(resource)
        if document and i == 0 and resource.get("resourceType") == "Composition":
            ok = True         # a document's header stays; tidy_document fixes its sections
        else:
            ok = allowed_by_all(resource, consents_for(ex, euid, cache) if euid else None, org, bool(euid))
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
    body.pop("total", None)   # a count of everything matched would tell a facility what it cannot see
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

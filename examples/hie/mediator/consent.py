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

The evaluator is small on purpose, and it denies what it cannot evaluate (HIE guide, Part 16):
  - it reads a Consent only if its scope is patient-privacy and nothing else, its policyRule (if
    any) is OPTIN and nothing else, and it has no policy documents, no implicit rules and no
    modifier extensions. Any other Consent withholds every record the facility did not write itself;
  - in a provision it reads type, period, actor, securityLabel, class and the nested provisions.
    An actor must be only an information recipient (IRCP), with nothing but a role and a
    reference, naming an Organization in the facility registry by its facility code or by a
    literal reference. A provision with anything else (a
    purpose, an action, a code, data, an actor it cannot find in the registry) is unclear: an
    unclear deny applies, and an unclear permit opens nothing, though the denies nested under it
    still count;
  - a permit opens a sensitive record only if it names every sensitive label the record carries;
  - among nested provisions that apply side by side, a deny wins over a permit.

In an emergency a doctor can "break the glass": the request carries a signed user token
(userauth.py) whose role is one allowed to break the glass and whose purpose of use is ETREAT.
Then one patient's records are shown in full, and the mediator writes an AuditEvent naming the
user, the facility and the reason; if that AuditEvent cannot be stored, nothing is shown (503).
Breaking the glass is refused for a search across patients, for a role that may not, and
without a token.

A person merged by the data steward keeps every EUID they had: records and Consents stored under
an EUID that was merged away still belong to them (person_of).

What this example does not do: no purposes of use, actions, codes or data references in
provisions (a provision that has them is unclear, as above); no Consent scope but
patient-privacy (policy.py refuses to record another); no policy documents; no time limit on an
emergency grant, no alert sent to the patient's facility or a privacy officer (they can search
the AuditEvents), no review workflow; and demographics are shared with every facility whatever
the consent says (identity.py).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from common import ORG_SYSTEM, SHR
from exchange import Exchange, Problem, now

SOURCE_TAG = "https://healthdataguides.com/hie/sid/source-facility"
SENSITIVE = {"PSY", "HIV", "ETH", "SUD"}           # v3 ActCode sensitivity labels used here
BREAK_GLASS_ROLES = {"doctor"}                     # roles (userauth.ROLE_SYSTEM) that may break the glass
ORG_OF_CLIENT = {"riverside-clinic": "RIVERSIDE", "northbrook-dh": "NORTHBROOK-DH",
                 "southfield-gh": "SOUTHFIELD-GH", "northbrook-lab": "NORTHBROOK-LAB"}

PRIVACY = ("http://terminology.hl7.org/CodeSystem/consentscope", "patient-privacy")
OPTIN = ("http://terminology.hl7.org/CodeSystem/v3-ActCode", "OPTIN")
IRCP = ("http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "IRCP")
ACT_CODE = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
RESOURCE_TYPES = "http://hl7.org/fhir/resource-types"
READ_IN_PROVISION = {"id", "type", "period", "actor", "securityLabel", "class", "provision"}
LITERAL_ORG = re.compile(r"Organization/[A-Za-z0-9\-.]{1,64}")


class Unclear(Exception):
    """A provision with something this evaluator cannot evaluate."""


def facility(ex: Exchange) -> str:
    """The facility code of the client asking. A client without one is refused: the exchange
    could not tell what it may see, or whose name to put on what it writes."""
    org = ORG_OF_CLIENT.get(ex.client_id)
    if org is None:
        raise Problem(403, f"The client {ex.client_id or '(none)'} has no facility code at the exchange "
                           "(consent.ORG_OF_CLIENT), so it may not use the shared record.", code="forbidden")
    return org


def labels(resource: dict) -> set[str]:
    return {s.get("code") for s in resource.get("meta", {}).get("security", [])}


def source_of(resource: dict) -> str | None:
    """The facility that wrote the resource. None if it carries no source tag, or more than one
    (HAPI keeps old tags on an update): then nobody owns it, and nobody may change it."""
    found = {t.get("code") for t in resource.get("meta", {}).get("tag", []) if t.get("system") == SOURCE_TAG}
    return found.pop() if len(found) == 1 else None


# Where each kind of resource names its patient. A resource whose patient cannot be found is
# shown only to the facility that wrote it (decide), so a missing entry here fails closed.
PATIENT_PATHS = ("subject", "patient", "for", "beneficiary", "securityContext")
DIRECTORY = {"Organization", "Location", "HealthcareService", "Endpoint", "Practitioner", "PractitionerRole",
             "OrganizationAffiliation"}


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


def has_coding(concept, wanted: tuple[str, str]) -> bool:
    return isinstance(concept, dict) and any((c.get("system"), c.get("code")) == wanted for c in concept.get("coding", []))


def only_coding(concept, wanted: tuple[str, str]) -> bool:
    """The concept has this one coding and no other: a second coding could change what it means."""
    return isinstance(concept, dict) and [(c.get("system"), c.get("code")) for c in concept.get("coding", [])] == [wanted]


def readable(consent: dict) -> bool:
    """Can the evaluator read this Consent at all?"""
    rule = consent.get("policyRule")
    return (consent.get("status") == "active" and only_coding(consent.get("scope"), PRIVACY)
            and (rule is None or only_coding(rule, OPTIN))
            and not consent.get("policy") and not consent.get("implicitRules") and not consent.get("modifierExtension"))


def bound(value, end: bool) -> datetime:
    """A period's start, or the first instant after its end (in FHIR, an end of 2020-12-31
    includes that whole day). Dates without a time are read in UTC."""
    if not isinstance(value, str):
        raise Unclear("a period that is not a date")
    date = re.fullmatch(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", value)
    try:
        if date:
            year, month, day = int(date[1]), int(date[2] or 1), int(date[3] or 1)
            first = datetime(year, month, day, tzinfo=timezone.utc)
            if not end:
                return first
            if date[3]:
                return first + timedelta(days=1)
            if date[2]:
                return datetime(year + month // 12, month % 12 + 1, 1, tzinfo=timezone.utc)
            return datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise Unclear(f"a period it cannot read: {value}")
    if instant.tzinfo is None:
        raise Unclear(f"a time without a time zone: {value}")
    return instant + timedelta(microseconds=1) if end else instant


def in_period(period, at: datetime | None = None) -> bool:
    if not isinstance(period, dict) or set(period) - {"id", "start", "end"}:
        raise Unclear("a period with more than a start and an end")
    at = at or datetime.now(timezone.utc)
    return ("start" not in period or bound(period["start"], end=False) <= at) and \
           ("end" not in period or at < bound(period["end"], end=True))


def facility_code(ref: dict, names: dict) -> str | None:
    """An Organization reference's facility code, by identifier or by literal reference, if
    names_of() found that Organization in the facility registry. None if it cannot tell: a code
    with a typo names nobody, so its provision is unclear."""
    ident, literal = ref.get("identifier"), ref.get("reference")
    code = ident.get("value") if isinstance(ident, dict) and ident.get("system") == ORG_SYSTEM else None
    by_identifier = code if code and names.get(f"{ORG_SYSTEM}|{code}") == code else None
    by_reference = names.get(literal) if isinstance(literal, str) else None
    if ident is not None and literal is not None:
        return by_identifier if by_identifier == by_reference else None
    return by_identifier if ident is not None else by_reference


def actors(provision: dict, names: dict) -> set[str]:
    found = set()
    for actor in provision.get("actor", []):
        if not isinstance(actor, dict) or set(actor) - {"id", "role", "reference"}:
            raise Unclear("an actor with more than a role and a reference")
        if not only_coding(actor.get("role"), IRCP):
            raise Unclear("an actor that is not only an information recipient (IRCP)")
        ref = actor.get("reference") or {}
        if not isinstance(ref, dict) or set(ref) - {"reference", "identifier", "display", "type"} \
                or ref.get("type", "Organization") != "Organization":
            raise Unclear("an actor that is not plainly an Organization")
        code = facility_code(ref, names)
        if not code:
            raise Unclear(f"an actor it cannot resolve: {actor.get('reference')}")
        found.add(code)
    return found


def codes(codings: list[dict], system: str) -> set[str]:
    if any(c.get("system") != system or not c.get("code") for c in codings):
        raise Unclear(f"a code from a system other than {system}")
    return {c["code"] for c in codings}


def applies(provision: dict, org: str, resource: dict, names: dict) -> bool:
    """Does this provision cover this facility and this record? Raises Unclear if it cannot tell."""
    other = set(provision) - READ_IN_PROVISION
    if other:
        raise Unclear(f"a provision with {', '.join(sorted(other))}")
    if "period" in provision and not in_period(provision["period"]):
        return False
    who = actors(provision, names)
    if who and org not in who:
        return False
    wanted = codes(provision.get("securityLabel", []), ACT_CODE)
    if wanted and not wanted & labels(resource):
        return False
    classes = codes(provision.get("class", []), RESOURCE_TYPES)
    if classes and resource.get("resourceType") not in classes:
        return False
    return True


def outcome(provision: dict, org: str, resource: dict, names: dict) -> bool | None:
    """True (shown) or False (withheld) if the provision applies, None if it does not."""
    if not isinstance(provision, dict) or not isinstance(provision.get("provision", []), list):
        return False                                   # not a provision it can read: deny on doubt
    kind = provision.get("type")
    try:
        if kind not in ("permit", "deny"):
            raise Unclear(f"a provision of type {kind}")
        if not applies(provision, org, resource, names):
            return None
    except Unclear:
        if kind != "permit":
            return False                               # deny on doubt
        # An unclear permit opens nothing, but every deny nested under it still counts.
        nested = [outcome(p, org, resource, names) for p in provision.get("provision", [])]
        return False if False in nested else None
    named = {s.get("code") for s in provision.get("securityLabel", [])}
    decision = kind == "permit" and not (labels(resource) & SENSITIVE) - named
    inner = [o for o in (outcome(p, org, resource, names) for p in provision.get("provision", [])) if o is not None]
    return all(inner) if inner else decision           # nested provisions that apply have the last word


def recorders(consent: dict) -> set[str]:
    """The facility codes in Consent.organization: identifiers in the facility code system only."""
    return {o["identifier"].get("value") for o in consent.get("organization", [])
            if isinstance(o, dict) and isinstance(o.get("identifier"), dict) and o["identifier"].get("system") == ORG_SYSTEM}


def decide(resource: dict, consent: dict | None, org: str, has_patient: bool = True, names: dict | None = None) -> bool:
    """True if this facility may see this resource."""
    rtype = resource.get("resourceType")
    if source_of(resource) == org:
        return True
    if rtype in ("Patient", "OperationOutcome") or rtype in DIRECTORY:
        return True
    if rtype == "Consent":    # a patient's consent tells others what exists: only its recorders see it
        return org in recorders(resource)
    if rtype == "Subscription" or not has_patient:
        return False          # someone else's, or no patient to judge it by: fail closed
    default = not labels(resource) & SENSITIVE
    if consent is None:
        return default
    if not readable(consent):
        return False          # a Consent it cannot read withholds the record
    found = outcome(consent["provision"], org, resource, names or {}) if "provision" in consent else None
    return default if found is None else found


def person_of(ex: Exchange, euid: str) -> tuple[str, ...]:
    """Every EUID of the person, the surviving one first. After a steward merges two people, the
    shared record still holds records, and Consents, under the EUID that was merged away."""
    from identity import euids_of     # identity.py is in this folder; imported here, as feed.py does
    return euids_of(ex, euid)


def consents_for(ex: Exchange, euids: tuple[str, ...], cache: dict) -> list[dict] | None:
    """Every active Consent of the person, under any of their EUIDs, or None if there is none. More
    than one can exist: a patient may consent at several facilities. Fails closed: if the SHR
    cannot answer, raise."""
    if euids not in cache:
        r = ex.call("Shared health record: the patient's consents", "GET", f"{SHR}/Consent",
                    params={"patient": ",".join(f"Patient/{e}" for e in euids), "status": "active", "_count": 100})
        body = r.json() if r.ok else {}
        if not r.ok or any(link.get("relation") == "next" for link in body.get("link", [])):
            # Not every Consent was read (or none could be): a deny on a page not read would be missed.
            raise Problem(502, "The exchange could not read all of the patient's consents, so it shows nothing.")
        cache[euids] = [e["resource"] for e in body.get("entry", [])] or None
    return cache[euids]


def names_of(ex: Exchange, consents: list[dict] | None, names: dict) -> dict:
    """Look up, in the facility registry, each Organization a Consent names: by a literal reference
    (Organization/<id>) or by its facility code. One it cannot find stays None, and its provision is
    unclear. Only relative references are looked up: an address found in data is never followed."""
    def walk(provision: dict):
        for actor in provision.get("actor", []):
            ref = actor.get("reference") or {}
            ident = ref.get("identifier") or {}
            if isinstance(ref.get("reference"), str) and LITERAL_ORG.fullmatch(ref["reference"]):
                yield ref["reference"], {}
            if isinstance(ident, dict) and ident.get("system") == ORG_SYSTEM and isinstance(ident.get("value"), str):
                yield f"{ORG_SYSTEM}|{ident['value']}", {"identifier": f"{ORG_SYSTEM}|{ident['value']}"}
        for inner in provision.get("provision", []):
            yield from walk(inner)
    for c in consents or []:
        for key, params in walk(c.get("provision") or {}):
            if key in names:
                continue
            path = "Organization" if params else key
            r = ex.call("Facility registry: who does the consent name?", "GET", f"{SHR}/{path}", params=params or None)
            found = (r.json() if r.ok else {})
            if params:     # a search: exactly one Organization with that code
                hits = [e["resource"] for e in found.get("entry", []) if "resource" in e]
                found = hits[0] if len(hits) == 1 else {}
            names[key] = next((i.get("value") for i in found.get("identifier", [])
                               if i.get("system") == ORG_SYSTEM and found.get("resourceType") == "Organization"), None)
    return names


def allowed_by_all(resource: dict, consents: list[dict] | None, org: str, has_patient: bool,
                   names: dict | None = None) -> bool:
    """With more than one active Consent, a record is shown only if every one of them allows it: a
    Consent a facility records for itself cannot undo another facility's deny. (It can still open
    a patient's sensitive records to itself when no other Consent says no: the exchange takes the
    recording facility's word that the patient agreed. Part 16 says so.)"""
    if not consents:
        return decide(resource, None, org, has_patient)
    return all(decide(resource, c, org, has_patient, names) for c in consents)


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
    r = ex.call("Shared health record: record the emergency access", "POST", f"{SHR}/AuditEvent", json=event)
    if r.status_code not in (200, 201):
        # No record of the access, no access: breaking the glass is allowed only because it is seen.
        raise Problem(503, "The exchange could not record this emergency access, so it shows nothing. Try again.",
                      code="transient")


def enforce(ex: Exchange, body: dict) -> dict:
    org = facility(ex)        # a client with no facility code gets 403, never the body unfiltered
    resources = [e["resource"] for e in body.get("entry", []) if "resource" in e] if body.get("resourceType") == "Bundle" else [body]
    people: dict = {}         # each EUID found -> all of that person's EUIDs, the surviving one first
    for euid in {p for p in map(patient_of, resources) if p}:
        people[euid] = person_of(ex, euid)
    if ex.purpose == "ETREAT":
        role = ex.user["extensions"]["ihe_iua"]["subject_role"]["code"] if ex.user else None
        if role not in BREAK_GLASS_ROLES:
            raise Problem(403, f"A {role or 'request without a user'} may not break the glass.", code="forbidden")
        euids = {people[p][0] for p in people}                  # people, not EUIDs: a merged person is one
        others = [r for r in resources if r.get("resourceType") not in DIRECTORY | {"OperationOutcome"}
                  and patient_of(r) not in people]
        if not ex.patient_scoped or len(euids) != 1 or others or (ex.scoped_euid and euids != {ex.scoped_euid}):
            raise Problem(403, "Breaking the glass is for one patient's records at a time.", code="forbidden")
        audit_break_glass(ex, euids, ex.purpose_reason or "emergency")
        ex.properties["consent"] = "break the glass: everything shown, AuditEvent written"
        return body
    cache: dict = {}
    names: dict = {}
    allowed = []
    withheld = 0
    document = body.get("resourceType") == "Bundle" and body.get("type") == "document"
    for i, resource in enumerate(resources):
        euid = patient_of(resource)
        if document and i == 0 and resource.get("resourceType") == "Composition":
            ok = True         # a document's header stays; tidy_document fixes its sections
        else:
            consents = consents_for(ex, people[euid], cache) if euid else None
            ok = allowed_by_all(resource, consents, org, bool(euid), names_of(ex, consents, names))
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

"""What a facility may ask of the exchange: an allow-list, checked before anything reaches a server.

OpenHIM decides which client is calling and which channel it may use. This module lists the only
requests the mediator forwards, which are the requests the HIE guide's labs and exercises make, and
refuses everything else with 400 (403 where a rule is broken). FHIR has so many ways to ask the
same question that a list of forbidden ones keeps leaking. The HIE guide,
Part 16, "What the exchange forwards", has the same list as a table.

The shared health record (channel "Shared health record": facilities and the laboratory)
  GET    <type>                                 a search, with only READ_PARAMS, each once, in its form
  GET    <type>/<id>                            one resource
  GET    Patient/<EUID>/$summary                the patient summary
  POST   /fhir                                  a transaction or batch Bundle, entries as below
  POST   <type>                                 create: a type in WRITABLE, a Consent or a Subscription
  PUT    <type>?identifier=<system>|<value>     conditional update: that one parameter, once, nothing else
  PUT    <type>/<id>                            update by id
  DELETE <type>/<id>                            check_delete
  Bundle entries: POST <type> (ifNoneExist only as identifier=<system>|<value>),
  PUT <type>?identifier=<system>|<value> and PUT <type>/<id>. A reference with a ? in it (a
  conditional reference) only as Patient?identifier=<system>|<value>, which the mediator resolves.

What a write may change
  - A resource may be changed (PUT) or deleted only by the facility that wrote it; a Task also by
    the facility that owns it. A conditional write looks its identifier up first, with the same
    search HAPI will run, and refuses if the lookup fails or returns more than one page. A
    conditional create (ifNoneExist) may match only the sender's own records.
  - Registry types belong to the data steward, AuditEvent and Provenance to the exchange: no
    facility writes them, alone or inside a Bundle.
  - A Consent must have the scope patient-privacy (the only kind consent.py evaluates), name the
    facility recording it in Consent.organization (by its facility code, in ORG_SYSTEM), and be
    about a patient that facility has registered. Consents and AuditEvents are never deleted.
  - A Subscription's criteria name one patient's records of one clinical type (check_criteria),
    and records.subscription replaces its channel: notifications carry no data.
  - A Task updated by its owner, alone or inside a Bundle, keeps its writer as its source.

The facility registry (channel "Facility registry: read": facilities, the laboratory, the steward)
  GET <registry type>, <registry type>/<id>, <registry type>/_history, <registry type>/<id>/_history[/<v>]
  with only REGISTRY_PARAMS, each once. It shares a server with the shared record, so nothing that
  could follow a reference out of the registry (_revinclude, _has, other _include or chains) passes,
  and an answer holding anything but registry resources is refused (records.registry_read).

Everything that comes back from the shared record passes consent.enforce. This is a teaching
example, not a complete policy engine: see Part 16, "What enforcement at the exchange cannot do".
"""
from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlsplit

import consent
from common import ORG_SYSTEM, SHR
from exchange import Exchange, Problem

WRITABLE = {"Encounter", "Condition", "Observation", "DiagnosticReport", "ServiceRequest", "Task",
            "DocumentReference", "List", "Binary", "MedicationRequest", "MedicationStatement",
            "AllergyIntolerance", "Immunization", "Procedure", "CarePlan"}
READABLE = WRITABLE | {"Consent", "Subscription", "AuditEvent"}
PATIENT_KEYS = {"patient", "subject", "patient.identifier", "subject.identifier"}
REGISTRY = {"Organization", "Location", "HealthcareService", "Endpoint", "Practitioner", "PractitionerRole",
            "OrganizationAffiliation"}
NEVER_DELETE = {"Consent", "AuditEvent", "Provenance"} | REGISTRY

ID = r"[A-Za-z0-9\-.]{1,64}"
FHIR_ID = re.compile(ID)
# <system>|<value>. No comma (it would mean "or"), and no %, +, & or =, so that a value reads the
# same however many times it is decoded: what the mediator looks up is what HAPI gets.
VALUE = r"[^|,\s%+&=?]+"
TOKEN = rf"{VALUE}\|{VALUE}"
INSTANT = r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2}))?"
CONDITIONAL = re.compile(rf"identifier=({TOKEN})")

# Search parameters on the shared record: name -> (the form of its value, the types it is for or None).
READ_PARAMS = {
    "patient": (rf"(?:Patient/)?{ID}", None),
    "subject": (rf"(?:Patient/)?{ID}", None),
    "patient.identifier": (TOKEN, None),
    "subject.identifier": (TOKEN, None),
    "identifier": (rf"{TOKEN}|{VALUE}", None),
    "status": (r"[a-z\-]{1,32}", {"DiagnosticReport", "DocumentReference", "Observation", "Task"}),
    "code": (TOKEN, None),
    "_lastUpdated": (rf"(?:gt|ge|lt|le){INSTANT}", None),
    "_sort": (r"-?(?:date|authored-on|_lastUpdated)", None),         # and SORT_TYPES, below
    "_count": (r"[1-9][0-9]?|100", None),
    "owner": (rf"Organization/{ID}", {"Task"}),
    "_include": (r"Task:focus", {"Task"}),
    "entity": (rf"Patient/{ID}", {"AuditEvent"}),
    "url": (r"https?://[^\s|,]+", {"Subscription"}),
}
# The types the labs sort by each value on (each has that search parameter in FHIR R4; others do too,
# but the exchange passes only what the guide uses). _lastUpdated exists on every type.
SORT_TYPES = {"date": {"AuditEvent", "DiagnosticReport", "Observation"}, "authored-on": {"Task"}}
# Search parameters on the facility registry, and the _include values that stay inside it.
REGISTRY_PARAMS = {
    "identifier": rf"{TOKEN}|{VALUE}",
    "name": r"[^|,]{1,100}",
    "type": TOKEN,
    "service-type": TOKEN,
    "partof": rf"Location/{ID}",
    "location.partof": rf"Location/{ID}",
    "organization": rf"Organization/{ID}",
    "near": r"-?[0-9.]{1,12}\|-?[0-9.]{1,12}\|[0-9.]{1,6}\|km",
    "_include": r"HealthcareService:organization|HealthcareService:location|PractitionerRole:practitioner|Organization:endpoint",
    "_summary": r"count",
    "_count": r"[1-9][0-9]{0,2}",
    "_since": r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",   # a full instant: HAPI refuses a date alone
}


def refuse(text: str, status: int = 403) -> None:
    raise Problem(status, text, code="forbidden" if status == 403 else "not-supported")


def org_of(ex: Exchange) -> str:
    return consent.ORG_OF_CLIENT.get(ex.client_id, ex.client_id)


def is_id(part: str) -> bool:
    return bool(FHIR_ID.fullmatch(part)) and set(part) != {"."}


def check_shared_read(path: str, params: dict) -> None:
    """A read of the shared record: one of the shapes above, with only READ_PARAMS."""
    parts = path.split("/")[1:]
    if not ((len(parts) in (1, 2) and parts[0] in READABLE and (len(parts) == 1 or is_id(parts[1])))
            or (len(parts) == 3 and parts[0] == "Patient" and is_id(parts[1]) and parts[2] == "$summary")):
        refuse("The exchange answers searches and reads of one resource, and Patient/<EUID>/$summary: "
               "not histories, operations or other paths.", 400)
    if len(parts) != 1 and params:
        refuse("A read of one resource takes no parameters.", 400)
    for key, value in params.items():
        allowed = READ_PARAMS.get(key)
        if allowed is None:
            refuse(f"The exchange does not pass the search parameter {key}. It passes: {', '.join(sorted(READ_PARAMS))}.", 400)
        form, types = allowed
        if types is not None and parts[0] not in types:
            refuse(f"The exchange passes {key} only on {', '.join(sorted(types))}.", 400)
        if not isinstance(value, str) or not re.fullmatch(form, value):
            refuse(f"The exchange passes {key} once, in the form the guide uses.", 400)
        if key == "_sort" and parts[0] not in SORT_TYPES.get(value.lstrip("-"), {parts[0]}):
            refuse(f"The exchange passes _sort={value.lstrip('-')} only on "
                   f"{', '.join(sorted(SORT_TYPES[value.lstrip('-')]))}.", 400)


def check_registry_read(path: str, params: dict) -> None:
    """A read of the facility registry: only searches and reads that stay inside the registry."""
    parts = path.split("/")[1:]       # "/Location/12/_history" -> ["Location", "12", "_history"]
    # Type, Type/_history, Type/<id>, Type/<id>/_history and Type/<id>/_history/<version>: nothing else.
    if not (parts[0] in REGISTRY and (
            len(parts) == 1
            or (len(parts) == 2 and (parts[1] == "_history" or is_id(parts[1])))
            or (len(parts) in (3, 4) and is_id(parts[1]) and parts[2] == "_history" and (len(parts) == 3 or is_id(parts[3]))))):
        refuse("The facility registry answers reads, searches and _history of its own resources only.", 400)
    for key, value in params.items():
        name = key.split(":")[0]
        if name in ("_revinclude", "_has") or "_has" in key:
            refuse(f"The exchange does not pass {name} on the facility registry: it would reach records "
                   "that point at the registry, such as orders and results.")
        if name == "_include" and not (isinstance(value, str) and re.fullmatch(REGISTRY_PARAMS["_include"], value)) \
                or "." in key and key not in REGISTRY_PARAMS:
            refuse(f"The exchange passes _include and chained parameters on the facility registry only between "
                   f"registry resources, as the guide uses them, not {key}={value}.")
        form = REGISTRY_PARAMS.get(key)
        if form is None:
            refuse(f"The exchange does not pass {key} on the facility registry. It passes: {', '.join(sorted(REGISTRY_PARAMS))}.", 400)
        if not isinstance(value, str) or not re.fullmatch(form, value):
            refuse(f"The exchange passes {key} once, in the form the guide uses.", 400)


def conditional(query: str) -> str:
    """The identifier of a conditional URL or ifNoneExist: exactly identifier=<system>|<value>."""
    pairs = parse_qsl(query, keep_blank_values=True)
    if len(pairs) != 1 or pairs[0][0] != "identifier" or not re.fullmatch(TOKEN, pairs[0][1]):
        refuse("A conditional write names exactly one identifier: identifier=<system>|<value>, and nothing else.", 400)
    return pairs[0][1]


def lookup(ex: Exchange, url: str) -> list[dict]:
    """The resources a write would change: Type/<id>, or the matches of Type?identifier=<system>|<value>.
    The same search HAPI will run. Fails closed: if the shared record cannot answer, or the answer
    has more than one page, the write is refused."""
    path, _, query = url.partition("?")
    parts = [p for p in path.split("/") if p]
    if query:
        r = ex.call("Shared health record: what would this write change?", "GET", f"{SHR}/{parts[0]}",
                    params={"identifier": conditional(query), "_count": 50})
        body = r.json() if r.ok else {}
        if not r.ok or any(link.get("relation") == "next" for link in body.get("link", [])):
            raise Problem(502, "The exchange could not tell what this write would change, so it refuses it.")
        return [e["resource"] for e in body.get("entry", []) if "resource" in e]
    r = ex.call("Shared health record: what would this write change?", "GET", f"{SHR}/{parts[0]}/{parts[1]}")
    if r.status_code in (404, 410):
        return []
    if not r.ok:
        raise Problem(502, "The exchange could not tell what this write would change, so it refuses it.")
    return [r.json()]


def may_change(ex: Exchange, current: dict) -> bool:
    org = org_of(ex)
    if consent.source_of(current) == org:
        return True
    if current.get("resourceType") == "Task":
        return org_code(ex, current.get("owner", {})) == org
    return False


def org_code(ex: Exchange, ref: dict) -> str | None:
    """The facility code of an Organization reference: by identifier, or by looking it up."""
    if ref.get("identifier", {}).get("system") == ORG_SYSTEM:
        return ref["identifier"].get("value")
    if ref.get("reference", "").startswith("Organization/"):
        r = ex.call("Facility registry: who owns this task?", "GET", f"{SHR}/{ref['reference']}")
        if r.ok:
            return next((i.get("value") for i in r.json().get("identifier", []) if i.get("system") == ORG_SYSTEM), None)
    return None


def references(node):
    """Every reference string in a resource."""
    if isinstance(node, dict):
        if isinstance(node.get("reference"), str):
            yield node["reference"]
        for value in node.values():
            yield from references(value)
    elif isinstance(node, list):
        for item in node:
            yield from references(item)


def check_criteria(criteria) -> None:
    """A Subscription's criteria: one clinical type, one patient (one of PATIENT_KEYS) and, if the type
    has it, a status: nothing else. A notification carries no data (records.subscription drops the
    payload), but it still says that something matching happened, so the criteria may not ask about
    everyone, nor about the records themselves (a code would tell of a diagnosis the facility may not see)."""
    rtype, _, query = criteria.partition("?") if isinstance(criteria, str) else ("", "", "")
    if rtype not in WRITABLE - {"Binary"}:      # Binary has no patient search parameter for criteria to use
        refuse(f"A facility may subscribe only to clinical records that name a patient, not to {rtype or 'nothing'}.")
    pairs = parse_qsl(query, keep_blank_values=True)
    keys = [k for k, _ in pairs]
    if len(set(keys)) != len(keys):
        refuse("A subscription's criteria name each search parameter once.", 400)
    if len(set(keys) & PATIENT_KEYS) != 1:
        refuse("A subscription's criteria must name one patient (patient, subject, patient.identifier or "
               "subject.identifier): a facility may not be told about everyone's records.")
    if set(keys) - PATIENT_KEYS - {"status"}:
        refuse(f"A subscription's criteria name a patient and a status, nothing else: not "
               f"{', '.join(sorted(set(keys) - PATIENT_KEYS - {'status'}))}, which would ask about the records themselves.")
    check_shared_read(f"/{rtype}", dict(pairs))


def registered_by(ex: Exchange, patient: dict, org: str) -> bool:
    """Has this facility registered the patient? True if one of the person's records in the client
    registry is managed by it (feed.tidy sets managingOrganization from OpenHIM's client ID)."""
    from identity import golden_by_euid, members, resolve
    golden = golden_by_euid(ex, resolve(ex, patient))
    return golden is not None and any(
        (r.get("managingOrganization") or {}).get("identifier") == {"system": ORG_SYSTEM, "value": org}
        for r in members(ex, golden["id"]))


def check_resource(ex: Exchange, resource: dict, method: str, url: str) -> None:
    rtype = resource.get("resourceType")
    if rtype != url.lstrip("/").split("/")[0].split("?")[0]:
        refuse(f"The resource is a {rtype}, but the request is for {url}.", 400)
    for ref in references(resource):
        if "?" in ref and not re.fullmatch(rf"Patient\?identifier={TOKEN}", ref):
            refuse("A conditional reference is accepted only for a patient (Patient?identifier=<system>|<value>): "
                   "any other would answer questions about records the facility may not see.", 400)
    if rtype == "Consent":
        if not consent.only_coding(resource.get("scope"), consent.PRIVACY):
            refuse("The exchange records only Consents with the scope patient-privacy: they are the only kind its "
                   "consent rules can evaluate.", 422)
        if org_of(ex) not in consent.recorders(resource):
            refuse(f"A facility can record a Consent only in its own name: Consent.organization with the identifier "
                   f"{ORG_SYSTEM}|{org_of(ex)}.")
        if not isinstance(resource.get("patient"), dict) or not registered_by(ex, resource["patient"], org_of(ex)):
            refuse("A facility can record a Consent only for a patient it has registered.")
    elif rtype == "Subscription" and method == "POST":
        check_criteria(resource.get("criteria"))
    elif rtype not in WRITABLE:
        refuse(f"Facilities cannot write {rtype} through the exchange.")
    if method == "PUT":
        for current in lookup(ex, url):
            if not may_change(ex, current):
                refuse(f"{current['resourceType']}/{current.get('id')} was written by another facility.")


def original_source(ex: Exchange, url: str) -> str | None:
    """For an update by someone other than the writer (a Task's owner), the writer stays the source."""
    found = lookup(ex, url)
    return consent.source_of(found[0]) if found else None


def write_url(method: str, url: str, params: dict | None = None) -> str:
    """The URL of a write, if it has one of the allowed shapes: Type, Type?identifier=..., Type/<id>."""
    path, _, query = url.partition("?")
    if params:
        if query or len(params) != 1 or not isinstance(params.get("identifier"), str):
            refuse("A conditional write names exactly one identifier: identifier=<system>|<value>, and nothing else.", 400)
        query = f"identifier={params['identifier']}"
    parts = path.strip("/").split("/")
    ok = (method == "POST" and len(parts) == 1 and not query
          or method == "PUT" and len(parts) == 1 and query
          or method == "PUT" and len(parts) == 2 and is_id(parts[1]) and not query)
    if not ok or not re.fullmatch(r"[A-Z][A-Za-z]{1,63}", parts[0]):
        refuse("The exchange writes only a Bundle to its base, POST Type, PUT Type?identifier=<system>|<value> and "
               "PUT Type/<id>: not searches, histories or anything else.", 400)
    if query:
        conditional(query)
    return f"{parts[0]}" + (f"/{parts[1]}" if len(parts) == 2 else "") + (f"?{query}" if query else "")


def check_write(ex: Exchange, method: str, path: str, body: dict, params: dict | None = None) -> None:
    if "$" in path:
        refuse("Operations are not allowed on writes through the exchange.")
    if body.get("resourceType") == "Bundle":
        if path.strip("/") or params or method != "POST":
            refuse("Send Bundles to the exchange's base URL, with POST.", 400)
        if body.get("type") not in ("transaction", "batch"):
            refuse("Only transaction and batch Bundles can be written.", 400)
        for entry in body.get("entry", []):
            request = entry.get("request", {})
            if request.get("method") not in ("POST", "PUT") or "resource" not in entry:
                refuse("Every entry in a Bundle must POST or PUT a resource.")
            if set(request) - {"method", "url", "ifNoneExist"} or (request.get("ifNoneExist") and request["method"] != "POST"):
                refuse("A Bundle entry's request has a method, a URL and, for a POST, ifNoneExist: nothing else.", 400)
            if entry["resource"].get("resourceType") == "Subscription":
                refuse("Create subscriptions one at a time, not in a Bundle.")
            url = write_url(request["method"], str(request.get("url", "")))
            check_resource(ex, entry["resource"], request["method"], url)
            if request.get("ifNoneExist"):
                rtype = entry["resource"]["resourceType"]
                if any(consent.source_of(found) != org_of(ex) for found in lookup(ex, f"{rtype}?{request['ifNoneExist']}")):
                    refuse("A conditional create (ifNoneExist) may match only your own records.")
        return
    url = write_url(method, path, params)
    if body.get("resourceType") == "Subscription" and method != "POST":
        refuse("Subscriptions are created with POST, and removed with DELETE.", 400)
    check_resource(ex, body, method, url)


def check_delete(ex: Exchange, path: str) -> None:
    url = urlsplit(path)
    parts = [p for p in url.path.split("/") if p]
    if url.query or len(parts) != 2 or not is_id(parts[1]):
        refuse("Delete one resource at a time, by its id.", 400)
    if parts[0] in NEVER_DELETE:
        refuse(f"{parts[0]} cannot be deleted through the exchange.")
    for current in lookup(ex, path):
        if consent.source_of(current) != org_of(ex):
            refuse(f"{parts[0]}/{parts[1]} was written by another facility.")


def label_binaries(bundle: dict) -> None:
    """A Binary has no patient of its own. In a document Bundle, give each Binary the patient and
    the security labels of the DocumentReference that points at it, so consent can judge it."""
    by_url = {e.get("fullUrl"): e["resource"] for e in bundle.get("entry", []) if "resource" in e}
    for doc in by_url.values():
        if doc.get("resourceType") != "DocumentReference":
            continue
        for content in doc.get("content", []):
            binary = by_url.get(content.get("attachment", {}).get("url"))
            if binary and binary.get("resourceType") == "Binary":
                if doc.get("subject"):
                    binary["securityContext"] = dict(doc["subject"])
                if doc.get("meta", {}).get("security"):
                    binary.setdefault("meta", {})["security"] = list(doc["meta"]["security"])

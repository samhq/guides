"""What a facility may do through the exchange: checked before anything reaches the shared record.

OpenHIM decides which facility is calling (its client ID) and which channel it may use. This
module decides what that facility may do once it is through, and it fails closed: anything not
listed here is refused.

Writes
  - Only the clinical resource types in WRITABLE, plus Consent and Subscription with their own rules.
    Registry types (Organization, Location...) belong to the data steward, and AuditEvent and
    Provenance to the exchange: no facility writes them, alone or inside a Bundle.
  - Bundles: transaction or batch, and every entry a POST or PUT of a writable type. No GET,
    DELETE or PATCH inside a Bundle, so a Bundle cannot read or delete around the other checks.
  - Changing an existing resource (PUT, including a conditional PUT, and DELETE) is allowed only
    for the facility that wrote it. A Task may also be updated by the facility that owns it.
  - A Consent must name the facility recording it in Consent.organization, and a facility cannot
    change a Consent another facility recorded. DELETE of a Consent or an AuditEvent is refused.
  - No operations ($meta-delete, $meta-add and the rest) on writes.

Reads
  - Parameters that change what comes back in ways enforcement cannot see are refused: _format
    (anything but JSON), _elements, _summary and _contained. _elements and _summary can drop
    meta.security, and with it the labels that consent depends on.
  - Everything that comes back passes consent.enforce; see consent.py for who sees what.

This is a teaching example, not a complete policy engine: see the HIE guide, Part 16, "What
enforcement at the exchange cannot do".
"""
from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit

import consent
from common import ORG_SYSTEM, SHR
from exchange import Exchange, Problem

WRITABLE = {"Encounter", "Condition", "Observation", "DiagnosticReport", "ServiceRequest", "Task",
            "DocumentReference", "List", "Binary", "MedicationRequest", "MedicationStatement",
            "AllergyIntolerance", "Immunization", "Procedure", "CarePlan"}
REGISTRY = {"Organization", "Location", "HealthcareService", "Endpoint", "Practitioner", "PractitionerRole"}
NEVER_DELETE = {"Consent", "AuditEvent", "Provenance"} | REGISTRY
REFUSED_READ_PARAMS = {"_elements", "_summary", "_contained", "_containedType"}


def refuse(text: str, status: int = 403) -> None:
    raise Problem(status, text, code="forbidden" if status == 403 else "not-supported")


def org_of(ex: Exchange) -> str:
    return consent.ORG_OF_CLIENT.get(ex.client_id, ex.client_id)


def check_read(params: dict) -> None:
    for key, value in params.items():
        base = key.split(":")[0]
        if base in REFUSED_READ_PARAMS:
            refuse(f"The exchange does not pass {base}: it can hide the labels consent depends on.", 400)
        if base == "_format" and "json" not in str(value):
            refuse("The exchange answers in FHIR JSON only.", 400)


def existing(ex: Exchange, url: str) -> list[dict]:
    """The resources a write would change: Type/id, or the matches of a conditional URL."""
    path, _, query = url.partition("?")
    parts = [p for p in path.split("/") if p]
    if query:
        r = ex.call("Shared health record: what would this write change?", "GET", f"{SHR}/{parts[0]}",
                    params=dict(parse_qsl(query)))
        return [e["resource"] for e in r.json().get("entry", [])] if r.ok else []
    if len(parts) == 2:
        r = ex.call("Shared health record: what would this write change?", "GET", f"{SHR}/{parts[0]}/{parts[1]}")
        return [r.json()] if r.ok else []
    return []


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


def check_resource(ex: Exchange, resource: dict, method: str, url: str) -> None:
    rtype = resource.get("resourceType")
    if rtype != url.lstrip("/").split("/")[0].split("?")[0]:
        refuse(f"The resource is a {rtype}, but the request is for {url}.", 400)
    if rtype == "Consent":
        named = {o.get("identifier", {}).get("value") for o in resource.get("organization", [])}
        if org_of(ex) not in named:
            refuse("A facility can record a Consent only in its own name (Consent.organization).")
    elif rtype not in WRITABLE:
        refuse(f"Facilities cannot write {rtype} through the exchange.")
    if method == "PUT":
        for current in existing(ex, url):
            if not may_change(ex, current):
                refuse(f"{current['resourceType']}/{current.get('id')} was written by another facility.")


def original_source(ex: Exchange, url: str) -> str | None:
    """For an update by someone other than the writer (a Task's owner), the writer stays the source."""
    found = existing(ex, url)
    return consent.source_of(found[0]) if found else None


def check_write(ex: Exchange, method: str, path: str, body: dict, params: dict | None = None) -> None:
    if params:
        path = f"{path}?{urlencode(params)}"
    if "$" in path:
        refuse("Operations are not allowed on writes through the exchange.")
    if body.get("resourceType") == "Bundle":
        if path.strip("/"):
            refuse("Send Bundles to the exchange's base URL.", 400)
        if body.get("type") not in ("transaction", "batch"):
            refuse("Only transaction and batch Bundles can be written.", 400)
        for entry in body.get("entry", []):
            request = entry.get("request", {})
            if request.get("method") not in ("POST", "PUT") or "resource" not in entry:
                refuse("Every entry in a Bundle must POST or PUT a resource.")
            if entry["resource"].get("resourceType") == "Subscription":
                refuse("Create subscriptions one at a time, not in a Bundle.")
            check_resource(ex, entry["resource"], request["method"], request.get("url", ""))
        return
    if body.get("resourceType") == "Subscription":
        if method == "PUT":
            for current in existing(ex, path):
                if not may_change(ex, current):
                    refuse("That subscription belongs to another facility.")
        return
    check_resource(ex, body, method, path)


def check_delete(ex: Exchange, path: str) -> None:
    url = urlsplit(path)
    parts = [p for p in url.path.split("/") if p]
    if url.query or len(parts) != 2:
        refuse("Delete one resource at a time, by its id.", 400)
    if parts[0] in NEVER_DELETE:
        refuse(f"{parts[0]} cannot be deleted through the exchange.")
    for current in existing(ex, path):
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

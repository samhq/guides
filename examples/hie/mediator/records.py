"""The shared health record (SHR), behind the exchange: every clinical write and read passes here.

Facilities name patients in their own way: their own patient number, or the person's EUID. The
SHR keeps everything under the person: Patient/<EUID>. So before a write, the mediator turns
every patient reference into Patient/<EUID>, and makes sure the SHR has that Patient (a copy of
the person from the client registry). Before a search, it does the same to the search's patient
parameter. That is how records from three facilities end up together.
"""
from __future__ import annotations

import copy
import json
from urllib.parse import urlencode

import consent
import policy
from common import HIM, SHR
from exchange import Exchange, Problem
from identity import golden_by_euid, person, resolve

PATIENT_PARAMS = ("patient", "subject", "beneficiary", "for")   # "for": a Task's patient


def patient_references(node, key: str = ""):
    """Yield every Reference in a resource that points at a Patient."""
    if isinstance(node, dict):
        ref = node.get("reference", "")
        ident = node.get("identifier")
        if isinstance(ref, str) and (ref.startswith("Patient/") or ref.startswith("Patient?") or "/Patient/" in ref):
            yield node
        elif ident is not None and "reference" not in node and (node.get("type") == "Patient" or key in PATIENT_PARAMS):
            yield node
        else:
            for k, v in node.items():
                yield from patient_references(v, k)
    elif isinstance(node, list):
        for item in node:
            yield from patient_references(item, key)


def stamp(ex: Exchange, resource: dict) -> None:
    """Tag the resource with the facility that sent it, from OpenHIM's client ID: never trust the
    sender to say who it is."""
    stamp_as(resource, consent.ORG_OF_CLIENT.get(ex.client_id, ex.client_id))


def stamp_as(resource: dict, org: str) -> None:
    meta = resource.setdefault("meta", {})
    meta["tag"] = [t for t in meta.get("tag", []) if t.get("system") != consent.SOURCE_TAG]
    meta["tag"].append({"system": consent.SOURCE_TAG, "code": org})


def rewrite(ex: Exchange, resource: dict) -> set[str]:
    """Point every patient reference at Patient/<EUID>, and stamp the sender. Returns the EUIDs used."""
    stamp(ex, resource)
    used = set()
    for ref in patient_references(resource):
        euid = resolve(ex, ref)
        display = ref.get("display")
        ref.clear()
        ref["reference"] = f"Patient/{euid}"
        if display:
            ref["display"] = display
        used.add(euid)
    return used


def patient_entry(ex: Exchange, euid: str) -> dict:
    """A transaction entry that creates or refreshes the SHR's copy of the person."""
    shown = person(ex, golden_by_euid(ex, euid))
    return {"fullUrl": f"{SHR}/Patient/{euid}", "resource": shown, "request": {"method": "PUT", "url": f"Patient/{euid}"}}


def ensure_patients(ex: Exchange, euids: set[str]) -> None:
    if not euids:
        return
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": [patient_entry(ex, e) for e in sorted(euids)]}
    r = ex.call("Shared health record: copy the person from the client registry", "POST", SHR, json=bundle)
    if r.status_code >= 400:
        raise Problem(502, f"The shared health record refused the patient: {r.text[:500]}")


def write(ex: Exchange, method: str, path: str, body: dict, prefer: str | None, params: dict | None = None) -> tuple[int, str, dict]:
    headers = {"Prefer": prefer} if prefer else {}
    policy.check_write(ex, method, path, body, params)   # refuses with 403 before anything is written
    if body.get("resourceType") == "Bundle":
        euids = set()
        for entry in body.get("entry", []):
            euids |= rewrite(ex, entry["resource"])
        policy.label_binaries(body)        # after rewrite: the DocumentReference names Patient/<EUID> now
        body["entry"] = [patient_entry(ex, e) for e in sorted(euids)] + body.get("entry", [])
    else:
        if body.get("resourceType") == "Subscription":
            subscription(ex, body)
        keep = policy.original_source(ex, path + (f"?{urlencode(params)}" if params else "")) if method == "PUT" else None
        ensure_patients(ex, rewrite(ex, body))
        if keep and keep != consent.ORG_OF_CLIENT.get(ex.client_id):
            stamp_as(body, keep)   # a Task's owner updated it: the facility that wrote it stays its source
    r = ex.call("Shared health record: write", method, f"{SHR}{path}", json=body, headers=headers,
                params=search_params(ex, params or {}))
    out = {k: v for k, v in r.headers.items() if k.lower() in ("location", "etag", "last-modified")}
    if body.get("resourceType") == "Subscription" and r.ok and r.text:
        shown = r.json()
        hide_secret(shown)
        return r.status_code, json.dumps(shown), out
    return r.status_code, r.text, out


def search_params(ex: Exchange, params: dict) -> dict:
    """Rewrite patient=..., subject.identifier=... and the like to Patient/<EUID>."""
    rewritten = {}
    for key, value in params.items():
        base, _, chain = key.partition(".")
        base_name = base.split(":")[0]
        if base_name in PATIENT_PARAMS and (chain == "identifier" or base.endswith(":identifier")):
            system, _, ident = value.partition("|")
            rewritten[base_name] = f"Patient/{resolve(ex, {'identifier': {'system': system, 'value': ident}})}"
        elif key in PATIENT_PARAMS:
            rewritten[key] = f"Patient/{resolve(ex, value if '/' in value else f'Patient/{value}')}"
        else:
            rewritten[key] = value
    return rewritten


def read(ex: Exchange, path: str, params: dict) -> tuple[int, str, dict]:
    policy.check_read(params)
    params = {k: v for k, v in params.items() if k != "_format"}   # always ask for JSON (Accept header)
    if path.endswith("/$summary") and path.startswith("/Patient/"):
        euid = resolve(ex, f"Patient/{path.split('/')[2]}")
        ensure_patients(ex, {euid})
    parts = [p for p in path.split("/") if p]
    rewritten = search_params(ex, params)
    # One patient's records: a search with a patient parameter, Patient/<id>/..., or one resource by
    # its id. Breaking the glass is allowed only for these (consent.py), never for a search of everyone.
    ex.patient_scoped = any(k.split(":")[0].split(".")[0] in PATIENT_PARAMS for k in rewritten) or \
        (parts[:1] == ["Patient"] and len(parts) >= 2) or len(parts) == 2
    r = ex.call("Shared health record: read", "GET", f"{SHR}{path}", params=rewritten)
    if r.status_code >= 400:
        return r.status_code, r.text, {}
    if "json" not in r.headers.get("Content-Type", ""):
        # Never pass on what consent cannot read.
        raise Problem(502, "The shared health record answered in a format the exchange cannot check.")
    body = r.json()
    if body.get("resourceType") == "Subscription":
        hide_secret(body)
    if body.get("resourceType") == "Bundle":
        for entry in body.get("entry", []):
            if entry.get("resource", {}).get("resourceType") == "Subscription":
                hide_secret(entry["resource"])
    shown = consent.enforce(ex, body)
    status = 403 if shown.get("resourceType") == "OperationOutcome" and body.get("resourceType") != "OperationOutcome" else r.status_code
    return status, json.dumps(shown), {}


def subscription(ex: Exchange, sub: dict) -> None:
    """Notifications go to the subscriber through the exchange, never to an address in the request."""
    channel = sub.setdefault("channel", {})
    if channel.get("type", "rest-hook") != "rest-hook":
        raise Problem(422, "Only rest-hook subscriptions are supported.", code="not-supported")
    channel["type"] = "rest-hook"
    # The criteria are a search: name the patient the SHR's way, as for any other search.
    resource_type, _, query = sub.get("criteria", "").partition("?")
    if query:
        from urllib.parse import parse_qsl, urlencode
        params = search_params(ex, dict(parse_qsl(query)))
        sub["criteria"] = f"{resource_type}?{urlencode(params, safe='/|:')}"
    channel["endpoint"] = f"{HIM}/notify/{ex.client_id}"
    from common import load_secrets
    import base64
    token = base64.b64encode(f"shr-notifier:{load_secrets()['clients']['shr-notifier']}".encode()).decode()
    channel["header"] = [f"Authorization: Basic {token}"]
    ex.properties["notifications to"] = channel["endpoint"]


def hide_secret(sub: dict) -> None:
    if "channel" in sub:
        sub["channel"] = copy.deepcopy(sub["channel"])
        sub["channel"].pop("header", None)

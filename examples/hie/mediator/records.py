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
import time
from urllib.parse import urlencode

import consent
import policy
from common import HIM, SHR
from exchange import Exchange, Problem
from identity import euids_of, golden_by_euid, person, resolve

PATIENT_PARAMS = ("patient", "subject", "beneficiary", "for")   # "for": a Task's patient
SUMMARY_TIMEOUT = 600                                            # seconds the mediator waits for $summary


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
    # A Bundle's answer is never asked to carry resources (Prefer: return=representation): a
    # conditional create that matches would hand back whatever record it matched.
    headers = {"Prefer": prefer} if prefer and body.get("resourceType") != "Bundle" else {}
    policy.check_write(ex, method, path, body, params)   # refuses with 403 before anything is written
    if body.get("resourceType") == "Bundle":
        euids = set()
        for entry in body.get("entry", []):
            request = entry["request"]
            keep = policy.original_source(ex, request["url"]) if request["method"] == "PUT" else None
            euids |= rewrite(ex, entry["resource"])
            if keep and keep != consent.ORG_OF_CLIENT.get(ex.client_id):
                stamp_as(entry["resource"], keep)   # as for a single update: the writer stays the source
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
    answer = r.json() if r.text and "json" in r.headers.get("Content-Type", "") else {}
    if answer.get("resourceType") == "Bundle" and answer.get("type") not in ("transaction-response", "batch-response"):
        raise Problem(502, "The shared health record answered a write with a search result; the exchange shows nothing.")
    if body.get("resourceType") == "Subscription" and r.ok and r.text:
        shown = r.json()
        hide_secret(shown)
        return r.status_code, json.dumps(shown), out
    return r.status_code, r.text, out


def search_params(ex: Exchange, params: dict) -> dict:
    """Rewrite patient=..., subject.identifier=... and the like to the person: Patient/<EUID>, and
    any EUIDs merged into it (Patient/<EUID>,Patient/<old EUID>), whose records stay where they were."""
    rewritten = {}
    for key, value in params.items():
        base, _, chain = key.partition(".")
        base_name = base.split(":")[0]
        if base_name in PATIENT_PARAMS and (chain == "identifier" or base.endswith(":identifier")):
            system, _, ident = value.partition("|")
            rewritten[base_name] = everyone(ex, resolve(ex, {'identifier': {'system': system, 'value': ident}}))
        elif key in PATIENT_PARAMS or key == "entity":    # entity: an AuditEvent's patient (policy.READ_PARAMS)
            rewritten[key] = everyone(ex, resolve(ex, value if '/' in value else f'Patient/{value}'))
        else:
            rewritten[key] = value
    return rewritten


def everyone(ex: Exchange, euid: str) -> str:
    """A search value naming the person under every EUID they have had, the surviving one first."""
    return ",".join(f"Patient/{e}" for e in euids_of(ex, euid))


def read(ex: Exchange, path: str, params: dict) -> tuple[int, str, dict]:
    policy.check_shared_read(path, params)    # the allow-list: anything else is refused with 400
    if path.endswith("/$summary") and path.startswith("/Patient/"):
        euid = resolve(ex, f"Patient/{path.split('/')[2]}")
        ensure_patients(ex, {euid})
    parts = [p for p in path.split("/") if p]
    rewritten = search_params(ex, params)
    # One patient's records: a search whose patient parameter names one person, Patient/<EUID>/$summary,
    # or one resource by its id. Breaking the glass is allowed only for these, and consent.enforce
    # also checks that everything that came back is about that one person.
    named = {v.split(",")[0].split("/")[-1] for k, v in rewritten.items() if k in ("patient", "subject")}
    if parts[:1] == ["Patient"] and len(parts) == 3:
        ex.scoped_euid = resolve(ex, f"Patient/{parts[1]}")
    elif len(parts) == 1 and len(named) == 1:
        ex.scoped_euid = named.pop()
    ex.patient_scoped = ex.scoped_euid is not None or len(parts) == 2
    # HAPI builds the first patient summary after it starts slowly (more than four minutes on a busy
    # two-CPU machine), so $summary may take up to SUMMARY_TIMEOUT; setup.py gives the channel longer still.
    r = ex.call("Shared health record: read", "GET", f"{SHR}{path}", params=rewritten,
                timeout=SUMMARY_TIMEOUT if path.endswith("/$summary") else 60)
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


def registry_read(ex: Exchange, path: str, params: dict) -> tuple[int, str, dict]:
    """A read of the facility registry. It shares a server with the shared record, so the mediator
    passes only searches that stay inside the registry (policy.check_registry_read), and refuses an
    answer that holds anything else. The registry is public: no consent applies to it."""
    policy.check_registry_read(path, params)
    r = ex.call("Facility registry: read", "GET", f"{SHR}{path}", params=params)
    if r.status_code >= 400:
        return r.status_code, r.text, {}
    if "json" not in r.headers.get("Content-Type", ""):
        raise Problem(502, "The facility registry answered in a format the exchange cannot check.")
    body = r.json()
    found = [e["resource"] for e in body.get("entry", []) if "resource" in e] if body.get("resourceType") == "Bundle" else [body]
    others = {x.get("resourceType") for x in found} - policy.REGISTRY - {"OperationOutcome"}
    if others:
        raise Problem(502, f"The facility registry's answer held {', '.join(sorted(map(str, others)))}, "
                           "which is not part of the registry, so the exchange shows nothing.")
    return r.status_code, r.text, {}


def subscription(ex: Exchange, sub: dict) -> None:
    """Notifications go to the subscriber through the exchange, never to an address in the request,
    and carry no data: the shared record sends them straight to the facility, past consent, so the
    payload is dropped and the facility reads what changed through the exchange. policy.check_criteria
    has already limited the criteria to one patient's clinical records."""
    channel = sub.get("channel") or {}
    if not isinstance(channel, dict) or channel.get("type", "rest-hook") != "rest-hook":
        raise Problem(422, "Only rest-hook subscriptions are supported.", code="not-supported")
    # The criteria are a search: name the patient the SHR's way, as for any other search.
    resource_type, _, query = sub.get("criteria", "").partition("?")
    from urllib.parse import parse_qsl, urlencode
    params = search_params(ex, dict(parse_qsl(query)))
    sub["criteria"] = f"{resource_type}?{urlencode(params, safe='/|:,')}"
    from common import load_secrets
    import base64
    token = base64.b64encode(f"shr-notifier:{load_secrets()['clients']['shr-notifier']}".encode()).decode()
    # A new Subscription, not the one sent: the facility's status, reason, end and the checked criteria,
    # and a new channel with no payload and no header or endpoint of its choosing. Nothing else HAPI
    # might act on (extensions, a backport profile with _criteria, contained resources) reaches it.
    kept = {k: sub[k] for k in ("reason", "end") if k in sub}
    kept["status"] = "requested"          # what a new Subscription is; HAPI makes it active
    criteria = sub["criteria"]
    sub.clear()
    sub.update({"resourceType": "Subscription", **kept, "criteria": criteria,
                "channel": {"type": "rest-hook", "endpoint": f"{HIM}/notify/{ex.client_id}",
                            "header": [f"Authorization: Basic {token}"]}})
    ex.properties["notifications to"] = sub["channel"]["endpoint"]


def wait_until_activated(ex: Exchange, path: str, seconds: int = 30) -> None:
    """Before a Subscription is deleted, wait until HAPI has finished activating it. HAPI activates a
    new Subscription in the background, by reading it and saving it again as active; a delete that
    lands in between is undone by that save, and the Subscription comes back, still notifying.
    Refuses (409) if HAPI has not activated it in time, rather than delete it and hope."""
    for _ in range(seconds * 2):
        r = ex.call("Shared health record: is the subscription active yet?", "GET", f"{SHR}{path}")
        if r.status_code in (404, 410) or (r.ok and r.json().get("status") != "requested"):
            return
        if not r.ok:
            raise Problem(502, "The exchange could not read the subscription, so it does not delete it.")
        ex.orchestrations.pop()                # keep the log short: only the check that ended the wait
        time.sleep(0.5)
    raise Problem(409, "The shared record is still activating this subscription; delete it again in a moment.",
                  code="conflict")


def hide_secret(sub: dict) -> None:
    if "channel" in sub:
        sub["channel"] = copy.deepcopy(sub["channel"])
        sub["channel"].pop("header", None)

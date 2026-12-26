"""What the mediator knows about one request, and every call it makes on the request's behalf.

OpenHIM records each transaction. A mediator adds its own story to that record: the calls it made
to other systems (orchestrations), and any facts worth keeping (properties). This module keeps
that story, and turns the result into the response format OpenHIM expects from a mediator.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import requests

URN = "urn:mediator:northbrook-hie"
FHIR_JSON = "application/fhir+json"
SESSION = requests.Session()
# Credentials never go into OpenHIM's log: the notifier's password inside a Subscription, and user
# tokens. Headers with these names are dropped, and credentials inside a body are replaced.
SECRET_HEADERS = {"authorization", "x-user-token"}
# Two spellings: "Authorization: Basic ..." (a Subscription's channel.header, the only one the mediator
# sends today) and a JSON key, "Authorization": "Basic ...".
SECRET_IN_TEXT = re.compile(r"((?:Authorization|X-User-Token)\s*:\s*)(?:(?:Basic|Bearer)\s+)?[A-Za-z0-9+/=._\-]+"
                            r'|("(?:Authorization|X-User-Token)"\s*:\s*")[^"]*', re.I)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def redact(text: str) -> str:
    return SECRET_IN_TEXT.sub(lambda m: f"{m.group(1) or m.group(2)}[redacted]", text)


def short(body, limit: int = 4000) -> str:
    text = redact(body if isinstance(body, str) else json.dumps(body))
    return text if len(text) <= limit else text[:limit] + " [cut]"


class Problem(Exception):
    """A request the mediator refuses, with the HTTP status and a FHIR OperationOutcome."""

    def __init__(self, status: int, text: str, code: str = "processing", severity: str = "error"):
        super().__init__(text)
        self.status = status
        self.outcome = {"resourceType": "OperationOutcome",
                        "issue": [{"severity": severity, "code": code, "diagnostics": text}]}


class Exchange:
    def __init__(self, client_id: str, transaction_id: str, config: dict):
        self.client_id = client_id                 # which OpenHIM client sent the request
        self.transaction_id = transaction_id
        self.config = config                       # the mediator's settings, from OpenHIM
        self.user = None                           # the signed user token's claims, if one came (userauth.py)
        self.purpose = ""                          # the token's purpose of use, e.g. ETREAT to break the glass
        self.purpose_reason = None
        self.patient_scoped = False                # set by records.read: is this one patient's records?
        self.scoped_euid = None                    # and if it names the patient, which one
        self.orchestrations: list[dict] = []
        self.properties: dict[str, str] = {}

    def call(self, name: str, method: str, url: str, **kwargs) -> requests.Response:
        """Call another system, and record the call as an orchestration."""
        started = now()
        # no-cache: HAPI reuses a search's results for a minute by default. A mediator deciding about
        # identity or consent needs the answer as it is now, not as it was a minute ago.
        headers = {"Accept": FHIR_JSON, "Cache-Control": "no-cache", **kwargs.pop("headers", {})}
        if "json" in kwargs:
            headers.setdefault("Content-Type", FHIR_JSON)
        timeout = kwargs.pop("timeout", 60)       # one minute, unless the caller knows a call is slower
        r = SESSION.request(method, url, headers=headers, timeout=timeout, **kwargs)
        path, _, query = url.partition("?")
        params = kwargs.get("params") or {}
        if params:
            query = "&".join(f"{k}={v}" for k, v in params.items()) + (f"&{query}" if query else "")
        self.orchestrations.append({
            "name": name,
            "request": {"method": method, "path": path, "querystring": query,
                        "headers": {k: v for k, v in headers.items() if k.lower() not in SECRET_HEADERS},
                        "body": short(kwargs["json"]) if "json" in kwargs else "", "timestamp": started},
            "response": {"status": r.status_code, "headers": {"content-type": r.headers.get("Content-Type", "")},
                         "body": short(r.text), "timestamp": now()},
        })
        return r

    def reply(self, status: int, body, headers: dict | None = None) -> dict:
        """The mediator's answer, wrapped the way OpenHIM wants it (application/json+openhim)."""
        return {
            "x-mediator-urn": URN,
            "status": "Successful" if status < 400 else "Completed" if status < 500 else "Failed",
            "response": {"status": status, "headers": {"Content-Type": FHIR_JSON, **(headers or {})},
                         "body": body if isinstance(body, str) else json.dumps(body), "timestamp": now()},
            "orchestrations": self.orchestrations,
            "properties": self.properties,
        }

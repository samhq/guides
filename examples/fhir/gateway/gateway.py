"""A small token-checking gateway in front of a FHIR server (FHIR guide, "Securing a server").

    python3 gateway/gateway.py        # listens on 127.0.0.1:8070, forwards to localhost:8080/fhir

The FHIR server behind it has no security of its own, like the lab's HAPI. The gateway is
the only door to it, and decides every request before passing it on:

1. The request must carry a bearer token, and the authorization server must say, by
   token introspection (RFC 7662), that the token is active.
2. This gateway accepts only patient-level SMART scopes (patient/...), and only for the
   resource types in ALLOWED. The scopes must cover the interaction: r read, s search,
   c create, u update, d delete (SMART v2; v1's .read and .write are understood too).
3. Every resource read, written or found must belong to the token's patient (the patient
   compartment). Searches are rewritten to that patient; features that can reach other
   patients' data (_include, _revinclude, _has, chains, batches, operations, history)
   are refused.
4. Every decision is written to the audit log (standard output).

It fails closed: anything it does not recognise is refused. It is a teaching sample, not a
product: see the guide for what a real deployment adds.

Settings, from the environment:
  GATEWAY_PORT   default 8070
  FHIR_BASE      the FHIR server behind it, default http://localhost:8080/fhir
  INTROSPECT     the authorization server's introspection endpoint,
                 default http://localhost:9000/v/r4/auth/introspect (the lab's SMART launcher)
"""
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlencode, urlsplit

import requests

PORT = int(os.environ.get("GATEWAY_PORT", "8070"))
FHIR_BASE = os.environ.get("FHIR_BASE", "http://localhost:8080/fhir").rstrip("/")
INTROSPECT = os.environ.get("INTROSPECT", "http://localhost:9000/v/r4/auth/introspect")
PUBLIC = f"http://localhost:{PORT}/fhir"
ALLOWED = {"Patient", "Observation", "Condition", "MedicationRequest", "Encounter"}
REFUSED_PARAMS = {"_include", "_revinclude", "_has", "_contained", "_containedType"}
LETTERS = {"GET-read": "r", "GET-search": "s", "POST": "c", "PUT": "u", "DELETE": "d"}
PAGES = {}   # paging ids this gateway handed out -> the patient they belong to


class Refused(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status, self.reason = status, reason


def introspect(token):
    """Asks the authorization server about a token. The lab's launcher wants a bearer token
    on the introspection call itself, and accepts the token being checked; a real
    authorization server gives the gateway credentials of its own for this."""
    r = requests.post(INTROSPECT, data={"token": token}, headers={"Authorization": f"Bearer {token}"}, timeout=30)
    info = r.json() if r.status_code == 200 else {}
    if not info.get("active") or info.get("exp", 0) < time.time():
        raise Refused(401, "the token is not active")
    return info


def scope_allows(scopes, resource_type, letter):
    """SMART v2 (patient/Observation.rs) and v1 (patient/Observation.read) patient scopes."""
    for scope in scopes:
        m = re.fullmatch(r"patient/(\*|[A-Za-z]+)\.(\*|read|write|[cruds]+)", scope)
        if not m or m.group(1) not in ("*", resource_type):
            continue
        granted = {"*": "cruds", "read": "rs", "write": "cud"}.get(m.group(2), m.group(2))
        if letter in granted:
            return True
    return False


def belongs(resource, patient):
    if resource.get("resourceType") == "Patient":
        return resource.get("id") == patient
    refs = [resource.get(k, {}).get("reference") for k in ("subject", "patient")]
    return f"Patient/{patient}" in refs


def to_public(text):
    return text.replace(FHIR_BASE, PUBLIC)


class Gateway(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def audit(self, info, status, reason):
        who = f"{info.get('client_id', '-')} for Patient/{info.get('patient', '-')}" if info else "no valid token"
        print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {self.command} {self.path} by {who}: {status} {reason}", flush=True)

    def reply(self, status, body, headers=None):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/fhir+json")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def outcome(self, status, reason, headers=None):
        code = {401: "login", 403: "forbidden", 404: "not-found"}.get(status, "processing")
        self.reply(status, {"resourceType": "OperationOutcome",
                            "issue": [{"severity": "error", "code": code, "diagnostics": reason}]}, headers)

    def body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length)) if length else None

    def handle_any(self):
        info = {}
        try:
            url = urlsplit(self.path)
            parts = [p for p in url.path.split("/") if p]
            if parts[:1] != ["fhir"]:
                raise Refused(404, "not a FHIR path")
            parts = parts[1:]
            if self.command == "GET" and parts == ["metadata"]:
                r = requests.get(f"{FHIR_BASE}/metadata", timeout=60)
                self.audit(info, r.status_code, "capability statement, open to all")
                return self.reply(r.status_code, to_public(r.text).encode())
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                raise Refused(401, "a bearer token is required")
            info = introspect(auth[len("Bearer "):])
            patient = info.get("patient")
            scopes = info.get("scope", "").split()
            if not patient or not any(s.startswith("patient/") for s in scopes):
                raise Refused(403, "this gateway accepts only patient-level tokens with a patient in context")
            params = parse_qsl(url.query, keep_blank_values=True)
            status, payload, reason = self.decide(parts, params, patient, scopes)
            self.audit(info, status, reason)
            return self.reply(status, payload)
        except Refused as e:
            self.audit(info, e.status, e.reason)
            headers = {"WWW-Authenticate": 'Bearer error="invalid_token"'} if e.status == 401 else None
            return self.outcome(e.status, e.reason, headers)

    def decide(self, parts, params, patient, scopes):
        # Paging: only pages this gateway handed out, to the same patient.
        if not parts and self.command == "GET" and [k for k, _ in params] and params[0][0] == "_getpages":
            if PAGES.get(params[0][1]) != patient:
                raise Refused(403, "not a page of one of your searches")
            r = requests.get(FHIR_BASE, params=params, timeout=60)
            return r.status_code, self.remember_pages(r, patient), "a page of an earlier search"
        if not parts or parts[0].startswith("$") or parts[0] not in ALLOWED or len(parts) > 2 or \
                (len(parts) == 2 and (parts[1].startswith("$") or parts[1].startswith("_"))):
            raise Refused(403, "this request is not allowed through the gateway (batch, operation, history or type)")
        rtype = parts[0]
        rid = parts[1] if len(parts) == 2 else None
        kind = self.command if self.command != "GET" else ("GET-read" if rid else "GET-search")
        if kind not in LETTERS or (kind in ("PUT", "DELETE") and not rid) or (kind == "POST" and rid):
            raise Refused(403, "unsupported interaction")
        if not scope_allows(scopes, rtype, LETTERS[kind]):
            raise Refused(403, f"the token's scopes do not allow {LETTERS[kind]} on {rtype}")

        if kind == "GET-search":
            for name, _ in params:
                base = name.split(":")[0]
                if base in REFUSED_PARAMS or "." in name or ":" in name:
                    raise Refused(403, f"search parameter {name} is not allowed through the gateway")
            own = "_id" if rtype == "Patient" else "patient"
            for name, value in params:
                names_patient = name in ("subject", "patient") or (rtype == "Patient" and name == "_id")
                if names_patient and value.split("/")[-1] != patient:
                    raise Refused(403, f"{name}={value} is not your patient")
            params = [(k, v) for k, v in params if k not in ("subject", "patient") and not (k == "_id" and rtype == "Patient")]
            params.append((own, patient))
            r = requests.get(f"{FHIR_BASE}/{rtype}", params=params, headers={"Cache-Control": "no-cache"}, timeout=60)
            return r.status_code, self.remember_pages(r, patient), f"search, limited to Patient/{patient}"

        if kind in ("GET-read", "PUT", "DELETE"):
            current = requests.get(f"{FHIR_BASE}/{rtype}/{rid}", timeout=60)
            if current.status_code != 200 or not belongs(current.json(), patient):
                raise Refused(404, f"{rtype}/{rid} is not known")     # never say that it exists
            if kind == "GET-read":
                return 200, to_public(current.text).encode(), "read"
            if kind == "DELETE":
                r = requests.delete(f"{FHIR_BASE}/{rtype}/{rid}", timeout=60)
                return r.status_code, to_public(r.text).encode(), "delete"

        resource = self.body() or {}
        if resource.get("resourceType") != rtype or (rid and resource.get("id") != rid):
            raise Refused(400, "the body is not this resource")
        if rtype == "Patient" and kind == "POST":
            raise Refused(403, "a patient-level token cannot create patients")
        if not belongs(resource, patient):
            raise Refused(403, f"the resource must belong to Patient/{patient}")
        url = f"{FHIR_BASE}/{rtype}" + (f"/{rid}" if rid else "")
        r = requests.request(self.command, url, json=resource, timeout=60,
                             headers={"Content-Type": "application/fhir+json", "Prefer": "return=representation"})
        return r.status_code, to_public(r.text).encode(), "create" if kind == "POST" else "update"

    def remember_pages(self, response, patient):
        bundle = response.json() if response.content else {}
        for link in bundle.get("link", []):
            page = dict(parse_qsl(urlsplit(link["url"]).query)).get("_getpages")
            if page:
                PAGES[page] = patient
        return to_public(json.dumps(bundle)).encode()

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = handle_any


def serve(port=PORT):
    server = ThreadingHTTPServer(("127.0.0.1", port), Gateway)
    return server


if __name__ == "__main__":
    server = serve()
    print(f"Gateway on {PUBLIC}, in front of {FHIR_BASE}. Ctrl-C to stop.", file=sys.stderr)
    server.serve_forever()

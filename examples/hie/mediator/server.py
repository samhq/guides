"""The Northbrook HIE mediator: an OpenHIM mediator, in Python, with nothing but requests.

    python3 mediator/server.py

On start it registers with OpenHIM (POST /mediators), then sends a heartbeat every 10 seconds;
OpenHIM's answer to a heartbeat carries a mediator's settings (configDefs) when someone changes
them in the console. This mediator declares none. OpenHIM sends it the requests of the channels that route to it (setup.py makes them),
and it answers each one in OpenHIM's mediator format, with the calls it made on the way.

Routes, all under /fhir:
  PUT        Patient?identifier=...   register a patient: ITI-104 (feed.py); POST Patient is treated the same
  GET        Patient/$ihe-pix         PIXm: identifiers in other systems (identity.py)
  GET        Patient?...              PDQm: find people (identity.py)
  POST       Patient/$match           PDQm: who might this be, scored (identity.py)
  GET        Patient/<EUID>           the person (identity.py)
  GET        Organization, Location,  the facility registry: only searches that stay inside it
             HealthcareService...     (records.registry_read, policy.check_registry_read)
  anything else                       the shared health record, with patients resolved (records.py),
                                      after the checks in policy.py, for clients with a facility code
"""
from __future__ import annotations

import json
import re
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

sys.path.append(str(Path(__file__).resolve().parent.parent))   # common.py, one folder up

import requests  # noqa: E402

import consent  # noqa: E402
import feed  # noqa: E402
import identity  # noqa: E402
import policy  # noqa: E402
import records  # noqa: E402
import userauth  # noqa: E402
from common import API_VERIFY, BIND, CALLBACK_HOST, HIM_API, MEDIATOR_PORT, ROOT_USER, load_secrets  # noqa: E402
from exchange import URN, Exchange, Problem  # noqa: E402

CONFIG = {
    "urn": URN,
    "version": "1.0.0",
    "name": "Northbrook HIE mediator",
    "description": "Resolves patients through the client registry and keeps the shared health record by person.",
    "endpoints": [{"name": "Northbrook HIE mediator", "host": CALLBACK_HOST, "port": str(MEDIATOR_PORT),
                   "path": "/", "type": "http"}],
}
SETTINGS: dict = {}     # settings an administrator changes in OpenHIM's console; this mediator declares none
STARTED = time.time()


def openhim() -> requests.Session:
    s = requests.Session()
    s.trust_env, s.verify = False, API_VERIFY
    s.auth = (ROOT_USER, load_secrets()["root"])
    return s


def register() -> None:
    r = openhim().post(f"{HIM_API}/mediators", json=CONFIG, timeout=30)
    if r.status_code not in (200, 201):
        raise SystemExit(f"OpenHIM refused the mediator: {r.status_code} {r.text}")
    print(f"registered with OpenHIM as {URN}", flush=True)


def heartbeat() -> None:
    session = openhim()
    first = True
    failed = 0                        # failures in a row: one or two happen while OpenHIM restarts
    while True:
        try:
            r = session.post(f"{HIM_API}/mediators/{URN}/heartbeat",
                             json={"uptime": time.time() - STARTED, "config": first}, timeout=10)
            if not r.ok:
                failed += 1
                print(f"heartbeat failed ({failed} in a row): HTTP {r.status_code} {r.text[:200]}", flush=True)
            else:
                if failed:
                    print(f"heartbeat answered again after {failed} failures", flush=True)
                failed = 0
                first = False
                # Settings come back as JSON. With none to send, OpenHIM 8.5.0 answers "OK" (to "config":
                # true) or nothing at all: not JSON, and not an error.
                changed = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {}
                if isinstance(changed, dict) and changed and changed != SETTINGS:
                    SETTINGS.update(changed)
                    print(f"settings from OpenHIM: {SETTINGS}", flush=True)
        except (requests.RequestException, ValueError) as e:
            failed += 1
            print(f"heartbeat failed ({failed} in a row): {e}", flush=True)
        time.sleep(10)


def route(ex: Exchange, method: str, path: str, params: dict, body: dict | None, prefer: str | None):
    """Returns (status, body, extra headers)."""
    # The path is checked as it arrives, and the same path is what reaches the shared record. A
    # percent-encoded letter or a . or .. segment could be read one way here and another way there
    # (requests decodes and resolves them before sending), so they are refused, not decoded.
    if not re.fullmatch(r"[A-Za-z0-9\-._$/]*", path) or any(p in (".", "..") for p in path.split("/")):
        raise Problem(400, "A path with percent-encoded characters, or with . or .. segments, is refused: "
                           "it could point somewhere its channel does not.", code="not-supported")
    if not path.startswith("/fhir"):
        raise Problem(404, f"No route for {path}", code="not-found")
    fhir_path = path[len("/fhir"):]
    parts = [p for p in fhir_path.split("/") if p]
    if parts[:1] == ["Patient"] and (len(parts) == 1 or parts[1] != "$summary") and (len(parts) < 3):
        if parts[1:] == ["$match"] and method == "POST":
            return identity.match(ex, body or {})
        if method in ("POST", "PUT"):
            if len(parts) != 1:
                raise Problem(405, "Register a patient with PUT /fhir/Patient?identifier=<system>|<value> (ITI-104).",
                              code="not-supported")
            put_identifier = None
            if method == "PUT":
                put_identifier = params.get("identifier")
                if not isinstance(put_identifier, str) or "|" not in put_identifier:
                    raise Problem(400, "A PUT registration names the patient: PUT /fhir/Patient?identifier=<system>|<value>.",
                                  code="required")
            return feed.register(ex, body or {}, wait="return=minimal" not in (prefer or ""), put_identifier=put_identifier)
        if method != "GET":
            raise Problem(405, "Patients are changed by registering them again (PUT) or by the data steward.",
                          code="not-supported")
        if parts[1:] == ["$ihe-pix"]:
            return identity.pix(ex, params)
        if len(parts) == 2:
            return identity.read(ex, identity.resolve(ex, f"Patient/{parts[1]}"))
        return identity.pdq(ex, params)        # a parameter given twice arrives as a list, and is refused
    if method == "GET" and parts[:1] and parts[0] in policy.REGISTRY:
        return records.registry_read(ex, fhir_path, params)
    consent.facility(ex)    # the shared record: refused with 403 to a client that has no facility code
    if method == "GET":
        flat = {k: v[0] if isinstance(v, list) and len(v) == 1 else v for k, v in params.items()}
        return records.read(ex, fhir_path, flat)
    if method in ("POST", "PUT"):
        flat = {k: v[0] if isinstance(v, list) and len(v) == 1 else v for k, v in params.items()}
        return records.write(ex, method, fhir_path, body or {}, prefer, flat)
    if method == "DELETE":
        policy.check_delete(ex, fhir_path + (f"?{urlencode(params, doseq=True)}" if params else ""))
        if parts[0] == "Subscription":
            records.wait_until_activated(ex, fhir_path)
        r = ex.call("Shared health record: delete", "DELETE", f"{records.SHR}{fhir_path}")
        return r.status_code, r.text, {}
    raise Problem(405, f"{method} is not supported.", code="not-supported")


def identify_user(ex: Exchange, token: str | None, asked_purpose: str | None) -> None:
    """Who at the facility is asking, from a signed user token (Part 16). Without one the request is
    still the facility's, as before, but nothing in it can claim a person, a role or a purpose."""
    ex.user, ex.purpose = None, ""
    if token:
        try:
            ex.user = userauth.verify(token, ex.client_id)
        except userauth.TokenError as e:
            raise Problem(401, str(e), code="security")
        ex.purpose = ex.user["extensions"]["ihe_iua"].get("purpose_of_use", {}).get("code", "")
        ex.properties["user"] = f"{ex.user['sub']} ({ex.user['extensions']['ihe_iua']['subject_role']['code']})"
    if asked_purpose and asked_purpose.upper() != ex.purpose:
        raise Problem(403, "A purpose of use counts only inside a signed user token (X-User-Token), "
                           "not as a header of its own.", code="security")


class Handler(BaseHTTPRequestHandler):
    def handle_any(self):
        url = urlsplit(self.path)
        params = {k: v if len(v) > 1 else v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/fhir/Patient/$ihe-pix":
            params = {k: v for k, v in parse_qs(url.query).items()}
            params["sourceIdentifier"] = params.get("sourceIdentifier", [""])[0]
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        ex = Exchange(self.headers.get("X-OpenHIM-ClientID", ""), self.headers.get("X-OpenHIM-TransactionID", ""),
                      SETTINGS)
        ex.purpose_reason = self.headers.get("X-Purpose-Reason")
        try:
            identify_user(ex, self.headers.get("X-User-Token"), self.headers.get("X-Purpose-Of-Use"))
            # The mediator forwards no request header but Prefer. A conditional header it dropped would
            # change what the request means (If-None-Exist: create a duplicate), so it is refused instead.
            for header in ("If-None-Exist", "If-Match", "If-None-Match", "If-Modified-Since"):
                if self.headers.get(header) is not None:
                    raise Problem(400, f"The exchange does not pass the {header} header. For a conditional create, "
                                       "send a transaction Bundle with ifNoneExist, or PUT <type>?identifier=<system>|<value>.",
                                  code="not-supported")
            try:
                body = json.loads(raw) if raw else None
            except ValueError:
                raise Problem(400, "The exchange accepts FHIR JSON bodies only.", code="not-supported")
            status, answer, headers = route(ex, self.command, url.path, params, body, self.headers.get("Prefer"))
            reply = ex.reply(status, answer, headers)
        except Problem as p:
            reply = ex.reply(p.status, p.outcome)
        except Exception as e:  # a bug: say so in the transaction log, not just here
            traceback.print_exc()
            reply = ex.reply(500, Problem(500, f"Mediator error: {e}").outcome)
        data = json.dumps(reply).encode()
        self.send_response(200 if reply["response"]["status"] < 500 else 500)
        self.send_header("Content-Type", "application/json+openhim")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PUT = do_DELETE = handle_any

    def log_message(self, fmt, *args):
        print(f"{self.headers.get('X-OpenHIM-ClientID', '-')} {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}",
              flush=True)


def main() -> None:
    register()
    threading.Thread(target=heartbeat, daemon=True).start()
    print(f"listening on port {MEDIATOR_PORT}", flush=True)
    # The mediator trusts X-OpenHIM-ClientID, so only OpenHIM may reach it. In the workbench OpenHIM
    # shares localhost with it; without the workbench, OpenHIM runs in Docker and needs another address.
    ThreadingHTTPServer((BIND, MEDIATOR_PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()

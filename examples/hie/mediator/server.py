"""The Northbrook HIE mediator: an OpenHIM mediator, in Python, with nothing but requests.

    python3 mediator/server.py

On start it registers with OpenHIM (POST /mediators), then sends a heartbeat every 10 seconds;
OpenHIM's answer to a heartbeat carries the mediator's settings when someone changes them in the
console. OpenHIM sends it the requests of the channels that route to it (setup.py makes them),
and it answers each one in OpenHIM's mediator format, with the calls it made on the way.

Routes, all under /fhir:
  POST, PUT  Patient                  register a patient (feed.py)
  GET        Patient/$ihe-pix         PIXm: identifiers in other systems (identity.py)
  GET        Patient?...              PDQm: find people (identity.py)
  GET        Patient/<EUID>           the person (identity.py)
  anything else                       the shared health record, with patients resolved (records.py),
                                      after the checks in policy.py
"""
from __future__ import annotations

import json
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

sys.path.append(str(Path(__file__).resolve().parent.parent))   # common.py, one folder up

import requests  # noqa: E402

import feed  # noqa: E402
import identity  # noqa: E402
import policy  # noqa: E402
import records  # noqa: E402
from common import API_VERIFY, CALLBACK_HOST, HIM_API, MEDIATOR_PORT, ROOT_USER, load_secrets  # noqa: E402
from exchange import URN, Exchange, Problem  # noqa: E402

CONFIG = {
    "urn": URN,
    "version": "1.0.0",
    "name": "Northbrook HIE mediator",
    "description": "Resolves patients through the client registry and keeps the shared health record by person.",
    "endpoints": [{"name": "Northbrook HIE mediator", "host": CALLBACK_HOST, "port": str(MEDIATOR_PORT),
                   "path": "/", "type": "http"}],
    "configDefs": [{"param": "enforceConsent", "displayName": "Enforce patients' consent", "type": "bool",
                    "description": "Withhold records a patient's consent does not share with the requesting facility."}],
    "config": {"enforceConsent": True},
}
SETTINGS = dict(CONFIG["config"])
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
    while True:
        try:
            r = session.post(f"{HIM_API}/mediators/{URN}/heartbeat",
                             json={"uptime": time.time() - STARTED, "config": first}, timeout=10)
            if r.ok and r.text and r.text != "{}":
                changed = r.json()
                if changed != SETTINGS:
                    SETTINGS.update(changed)
                    print(f"settings from OpenHIM: {SETTINGS}", flush=True)
            first = False
        except requests.RequestException as e:
            print(f"heartbeat failed: {e}", flush=True)
        time.sleep(10)


def route(ex: Exchange, method: str, path: str, params: dict, body: dict | None, prefer: str | None):
    """Returns (status, body, extra headers)."""
    if not path.startswith("/fhir"):
        raise Problem(404, f"No route for {path}", code="not-found")
    fhir_path = path[len("/fhir"):]
    parts = [p for p in fhir_path.split("/") if p]
    if parts[:1] == ["Patient"] and (len(parts) == 1 or parts[1] != "$summary") and (len(parts) < 3):
        if method in ("POST", "PUT"):
            return feed.register(ex, body or {}, wait="return=minimal" not in (prefer or ""))
        if method != "GET":
            raise Problem(405, "Patients are changed by registering them again (PUT) or by the data steward.",
                          code="not-supported")
        if parts[1:] == ["$ihe-pix"]:
            return identity.pix(ex, params)
        if len(parts) == 2:
            return identity.read(ex, identity.resolve(ex, f"Patient/{parts[1]}"))
        return identity.pdq(ex, {k: v if isinstance(v, str) else v[0] for k, v in params.items()})
    if method == "GET":
        flat = {k: v[0] if isinstance(v, list) and len(v) == 1 else v for k, v in params.items()}
        return records.read(ex, fhir_path, flat)
    if method in ("POST", "PUT"):
        flat = {k: v[0] if isinstance(v, list) and len(v) == 1 else v for k, v in params.items()}
        return records.write(ex, method, fhir_path, body or {}, prefer, flat)
    if method == "DELETE":
        policy.check_delete(ex, fhir_path + (f"?{urlencode(params, doseq=True)}" if params else ""))
        r = ex.call("Shared health record: delete", "DELETE", f"{records.SHR}{fhir_path}")
        return r.status_code, r.text, {}
    raise Problem(405, f"{method} is not supported.", code="not-supported")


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
        ex.purpose = (self.headers.get("X-Purpose-Of-Use") or "").upper()
        ex.purpose_reason = self.headers.get("X-Purpose-Reason")
        try:
            body = json.loads(raw) if raw else None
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
    ThreadingHTTPServer(("0.0.0.0", MEDIATOR_PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()

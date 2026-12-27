"""Hypertension review: a small SMART on FHIR app for the FHIR guide ("Launching an app with SMART").

    python3 app.py            # then launch it from the SMART launcher

It opens from an EHR with a patient in context (EHR launch, at /launch), or on
its own for a patient (standalone launch, at /standalone?iss=...). Either way it
gets an access token with SMART App Launch, shows the patient's blood pressure
readings, and lets a clinician record a new one.

Settings, from the environment:
  APP_PORT      default 8000
  TRUSTED_ISS   FHIR servers the app will launch against, comma-separated base
                URLs; an iss must have the same scheme, host and port as one of
                them, and a path at or below its path. Default http://localhost:9000/

Requires: pip install requests cryptography
"""
import html
import os
import secrets
import time
from datetime import datetime
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse, urlsplit

import smart

PORT = int(os.environ.get("APP_PORT", "8000"))
TRUSTED_ISS = [p.strip() for p in os.environ.get("TRUSTED_ISS", "http://localhost:9000/").split(",") if p.strip()]
CLIENT_ID = "htn-review"
REDIRECT_URI = f"http://localhost:{PORT}/callback"

# What the app asks for. patient/ scopes limit it to the patient in context.
EHR_SCOPE = ("launch openid fhirUser offline_access "
             "patient/Patient.r patient/Observation.rs patient/Observation.c")
STANDALONE_SCOPE = ("launch/patient openid fhirUser offline_access "
                    "patient/Patient.r patient/Observation.rs")
NEEDED = {"patient/Patient.r", "patient/Observation.rs"}

BP_PANEL, SYSTOLIC, DIASTOLIC = "85354-9", "8480-6", "8462-4"
LOINC = "http://loinc.org"

PENDING = {}    # state -> what the app must remember between the redirect and the callback
SESSIONS = {}   # session id (a cookie) -> the token and context after a launch


def _origin(url):
    default = {"https": 443, "http": 80}.get(url.scheme)
    return url.scheme, url.hostname, url.port or default


def trusted(iss):
    """Whether iss names a FHIR server on the allow-list. Compares the parsed scheme, host and
    port exactly, then the path segment by segment: a string-prefix test would let
    https://ehr.example.org.attacker.net/ through an entry written as https://ehr.example.org."""
    try:
        u = urlsplit(iss)
        u.port                                           # raises ValueError on a bad port
    except ValueError:
        return False
    if u.scheme not in ("https", "http") or not u.hostname or u.username or u.password or u.query or u.fragment:
        return False
    for entry in TRUSTED_ISS:
        t = urlsplit(entry)
        if _origin(u) == _origin(t) and (u.path.rstrip("/") + "/").startswith(t.path.rstrip("/") + "/"):
            return True
    return False


class SmartApp(BaseHTTPRequestHandler):

    # --- Launch: discovery, then send the browser to the authorize endpoint ---

    def launch(self, query, scope):
        iss = query.get("iss", [""])[0]
        if not trusted(iss):
            # Never follow an iss you do not know: the app would send its code,
            # and any secret it has, to whatever server the link names.
            return self.page(400, "Unknown FHIR server", f"<p>Not launching against {html.escape(iss)}.</p>")
        try:
            config = smart.discover(iss)
        except smart.SmartError as error:
            return self.page(502, "No SMART configuration", f"<p>{html.escape(str(error))}</p>")
        verifier, challenge = smart.pkce_pair()
        state, nonce = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
        PENDING[state] = {"iss": iss, "config": config, "verifier": verifier, "nonce": nonce,
                          "created": time.time()}
        self.redirect(smart.authorize_url(
            config, client_id=CLIENT_ID, redirect_uri=REDIRECT_URI, scope=scope, aud=iss,
            state=state, code_challenge=challenge, nonce=nonce, launch=query.get("launch", [None])[0]))

    # --- Callback: check the state, exchange the code, check the ID token ---

    def callback(self, query):
        if "error" in query:
            return self.page(400, "Launch refused", f"<p>{html.escape(query['error'][0])}: "
                             f"{html.escape(query.get('error_description', [''])[0])}</p>")
        pending = PENDING.pop(query.get("state", [""])[0], None)
        if pending is None or time.time() - pending["created"] > 600:
            # A callback the app did not start: possibly a forged link (CSRF).
            return self.page(400, "Unknown launch", "<p>This sign-in was not started here. Launch the app again.</p>")
        try:
            token = smart.exchange_code(pending["config"], code=query.get("code", [""])[0],
                                        code_verifier=pending["verifier"], client_id=CLIENT_ID,
                                        redirect_uri=REDIRECT_URI)
            smart.check_scopes(token, NEEDED)
            user = None
            if token.get("id_token"):
                user = smart.verify_id_token(token["id_token"], pending["config"], client_id=CLIENT_ID,
                                             nonce=pending["nonce"], iss=pending["iss"])["fhirUser"]
        except smart.SmartError as error:
            return self.page(400, "Sign-in failed", f"<p>{html.escape(str(error))}</p>")
        if "patient" not in token:
            return self.page(400, "No patient", "<p>The server did not say which patient to show.</p>")
        session_id = secrets.token_urlsafe(16)
        SESSIONS[session_id] = {"iss": pending["iss"], "config": pending["config"], "token": token, "user": user}
        self.redirect("/", cookie=f"sid={session_id}; HttpOnly; SameSite=Lax; Path=/")

    # --- The app itself ---

    def fhir(self, session):
        """A FHIR client for the session, refreshing the access token when it is about to expire."""
        token = session["token"]
        if token["expires_at"] - time.time() < 60 and token.get("refresh_token"):
            new = smart.refresh(session["config"], refresh_token=token["refresh_token"], client_id=CLIENT_ID)
            new.setdefault("refresh_token", token["refresh_token"])
            for key in ("patient", "encounter", "need_patient_banner"):
                new.setdefault(key, token.get(key))
            session["token"] = token = new
        return smart.Fhir(session["iss"], token["access_token"])

    def home(self, session):
        token, fhir = session["token"], self.fhir(session)
        patient = fhir.get(f"Patient/{token['patient']}").json()
        # Only readings that stand: one entered in error never reaches the chart.
        bundle = fhir.get("Observation", patient=token["patient"], code=f"{LOINC}|{BP_PANEL}",
                          status="final,amended,corrected", _sort="-date", _count="20").json()
        rows = []
        for entry in bundle.get("entry", []):
            obs = entry["resource"]
            values = {c["code"]["coding"][0]["code"]: c["valueQuantity"]["value"] for c in obs.get("component", [])}
            rows.append(f"<tr><td>{html.escape(obs.get('effectiveDateTime', '')[:16].replace('T', ' '))}</td>"
                        f"<td>{values.get(SYSTOLIC, '')}/{values.get(DIASTOLIC, '')} mmHg</td></tr>")
        name = patient.get("name", [{}])[0]
        full_name = " ".join(name.get("given", []) + [name.get("family", "")]).strip()
        banner = ""
        if token.get("need_patient_banner", True):
            # In an EHR that already shows the patient, need_patient_banner is false.
            banner = (f"<p class=banner><b>{html.escape(full_name)}</b> · {html.escape(patient.get('gender', ''))}"
                      f" · born {html.escape(patient.get('birthDate', ''))}</p>")
        can_write = "patient/Observation.c" in token.get("scope", "").split()
        form = ("<form method=post action=/readings><h2>Record a reading</h2>"
                "<label>Systolic <input name=systolic type=number required></label> "
                "<label>Diastolic <input name=diastolic type=number required></label> "
                "<button>Save</button></form>") if can_write else ""
        body = (f"{banner}<h2>Blood pressure</h2><table><tr><th>When</th><th>Reading</th></tr>{''.join(rows)}</table>"
                f"{form}<p class=who>Signed in as {html.escape(session['user'] or 'unknown')}</p>")
        self.page(200, f"Hypertension review: {full_name}", body)

    def record(self, session, form):
        token = session["token"]
        if "patient/Observation.c" not in token.get("scope", "").split():
            return self.page(403, "Not allowed", "<p>This launch may not record readings.</p>")
        def component(code, display, value):
            return {"code": {"coding": [{"system": LOINC, "code": code, "display": display}]},
                    "valueQuantity": {"value": int(value), "unit": "mmHg",
                                      "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}}
        observation = {
            "resourceType": "Observation",
            "status": "final",
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                      "code": "vital-signs"}]}],
            "code": {"coding": [{"system": LOINC, "code": BP_PANEL, "display": "Blood pressure panel with all children optional"}]},
            "subject": {"reference": f"Patient/{token['patient']}"},
            "effectiveDateTime": datetime.now().astimezone().isoformat(timespec="seconds"),
            "component": [component(SYSTOLIC, "Systolic blood pressure", form["systolic"][0]),
                          component(DIASTOLIC, "Diastolic blood pressure", form["diastolic"][0])],
        }
        if session["user"]:
            observation["performer"] = [{"reference": session["user"]}]
        if token.get("encounter"):
            observation["encounter"] = {"reference": f"Encounter/{token['encounter']}"}
        response = self.fhir(session).create(observation)
        if response.status_code not in (200, 201):
            return self.page(502, "Not saved", f"<pre>{html.escape(response.text[:500])}</pre>")
        self.redirect("/")

    # --- HTTP plumbing ---

    def session(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        return SESSIONS.get(cookie["sid"].value) if "sid" in cookie else None

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/launch":
            return self.launch(query, EHR_SCOPE)
        if url.path == "/standalone":
            return self.launch(query, STANDALONE_SCOPE)
        if url.path == "/callback":
            return self.callback(query)
        if url.path == "/":
            session = self.session()
            if session is None:
                return self.page(401, "Not launched", "<p>Open this app from your EHR.</p>")
            return self.home(session)
        self.page(404, "Not found", "")

    def do_POST(self):
        session = self.session()
        if urlparse(self.path).path != "/readings" or session is None:
            return self.page(404, "Not found", "")
        length = int(self.headers.get("Content-Length", "0"))
        self.record(session, parse_qs(self.rfile.read(length).decode()))

    def redirect(self, location, cookie=None):
        self.send_response(302)
        self.send_header("Location", location)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def page(self, status, title, body):
        text = (f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title>"
                "<style>body{font:16px system-ui;margin:2rem;max-width:40rem}"
                ".banner{background:#eef;padding:.5rem}td,th{padding:.2rem 1rem .2rem 0;text-align:left}"
                ".who{color:#666}</style>"
                f"<h1>{html.escape(title)}</h1>{body}").encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    def log_message(self, *args):
        pass


def make_server(port=PORT):
    return ThreadingHTTPServer(("localhost", port), SmartApp)


if __name__ == "__main__":
    print(f"Hypertension review on http://localhost:{PORT}  (launch URL: http://localhost:{PORT}/launch)")
    make_server().serve_forever()

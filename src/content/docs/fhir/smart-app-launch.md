---
title: "Launching an app with SMART"
description: "Build a small app that gets its access token with SMART App Launch, step by step and without a library: discovery, the EHR and standalone launches, PKCE, state, the ID token, refresh and Backend Services, against a local test authorization server."
sidebar:
  order: 22
  label: "22. Launching an app with SMART"
---

[Part 14](../security/#smart-app-launch) described SMART App Launch: how an app gets an access token for a FHIR server. The capstone in [Part 21](../capstone/) used a server that needed no token at all. This part closes that gap. You build a small app that launches with SMART, run it against an authorization server on your own computer, and test every step, including the ones that should fail.

The app is written **without a SMART library**, so each step is a short function you can read. In production, use a maintained library ([Part 14](../security/) names some); having written the steps once, you will know what it does for you and what to check when a launch fails.

The scenario: Dr Kwame Osei is seeing Grace Okafor, who has hypertension. From inside the EHR he opens **Hypertension review**, a small app that shows her blood pressure readings and lets him record a new one. Later, another patient, Tomás Rivera, opens the same app himself, from home. And every night a service with no user counts the readings for a report.

The code is in `examples/fhir/smart-launch/`. Every push runs it against a fresh server.

## The set-up

You need Docker and Python 3.11 or later.

```bash
cd examples/fhir/smart-launch
pip install -r requirements.txt      # requests and cryptography
docker compose up -d
```

:::note[In the workbench]
The `fhir` profile already runs the FHIR server and the launcher, at the same addresses (`localhost:8090` reaches the same FHIR server as `localhost:8080`); skip this command. See [running the examples](../../run-the-examples/).
:::

`docker-compose.yml` starts two things:

| | Address | What it is |
|---|---|---|
| A FHIR server | `http://localhost:8090/fhir` | HAPI FHIR 9.0.0, the server from [Part 19](../your-own-server/), with no security |
| The SMART launcher | `http://localhost:9000` | an authorization server, and a proxy that puts the FHIR server behind it at `http://localhost:9000/v/r4/fhir` |

The **SMART launcher** is SMART Health IT's open-source test tool; it is the software behind the public sandbox at launch.smarthealthit.org. It plays every part an app meets in a real launch: the EHR that opens the app, the login and approval pages, the authorization server that issues tokens, and the FHIR endpoint that accepts them. It is made for testing apps, so it is deliberately loose: it needs no client registration and accepts any password. [What this launcher does not check](#what-this-launcher-does-not-check) lists the gaps, each one tested. Never put real data behind it.

The launcher has only a `latest` image tag, so the compose file pins the image by its digest. Load the test patients straight into the FHIR server, which in real life would already hold them:

```bash
curl -X POST -H "Content-Type: application/fhir+json" --data @seed.json http://localhost:8090/fhir
```

`seed.json` holds two patients, `smart-grace` and `smart-tomas`, the practitioner `smart-osei`, Grace's current visit `smart-grace-visit`, and five blood pressure readings.

## The pieces

| File | What it does |
|---|---|
| `smart.py` | the SMART steps, one function each |
| `app.py` | the web app: `/launch` for the EHR launch, `/standalone` for the standalone launch, `/callback` for the redirect back |
| `backend_service.py` | Backend Services, for the nightly count |
| `run.py` | plays the EHR and the browser, follows each redirect by hand, and checks every step |

This is the EHR launch, with the names in this example:

```mermaid
sequenceDiagram
  participant EHR as EHR (the launcher's page)
  participant B as Browser
  participant App as Hypertension review
  participant Auth as Authorization server
  participant F as FHIR server
  EHR->>B: open /launch?iss=...&launch=...
  B->>App: GET /launch
  App->>F: GET [iss]/.well-known/smart-configuration
  App->>B: redirect to authorize (client_id, scope, state, aud, launch, PKCE)
  B->>Auth: authorize
  Auth->>B: redirect to /callback?code=...&state=...
  B->>App: GET /callback
  App->>Auth: POST token (code, PKCE verifier)
  Auth-->>App: access token, patient, encounter, ID token, refresh token
  App->>F: GET Patient, Observation (Bearer token)
```

## 1. Discovery

Every launch starts with the FHIR server's address, the **iss**. The app reads the server's SMART configuration from a fixed path below it:

```python
def discover(iss: str) -> dict:
    url = iss.rstrip("/") + "/.well-known/smart-configuration"
    response = requests.get(url, headers={"Accept": "application/json"}, timeout=TIMEOUT)
    ...
    if "S256" not in config.get("code_challenge_methods_supported", []):
        raise SmartError("server does not support PKCE with S256")
    return config
```

```bash
curl -s http://localhost:9000/v/r4/fhir/.well-known/smart-configuration
```

```json
{
    "issuer": "http://localhost:9000/v/r4/fhir",
    "jwks_uri": "http://localhost:9000/keys",
    "authorization_endpoint": "http://localhost:9000/v/r4/auth/authorize",
    "token_endpoint": "http://localhost:9000/v/r4/auth/token",
    "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post", "private_key_jwt"],
    "code_challenge_methods_supported": ["S256"],
    "capabilities": ["launch-ehr", "launch-standalone", "client-public", "client-confidential-symmetric",
                     "client-confidential-asymmetric", "sso-openid-connect", "context-ehr-patient",
                     "context-ehr-encounter", "context-standalone-patient", "permission-offline",
                     "permission-patient", "permission-user", "permission-v1", "permission-v2", ...]
}
```

(Trimmed.) The app needs two addresses from it, the **authorization endpoint** and the **token endpoint**. The `capabilities` list says what else the server supports; a careful app checks it for what it relies on, here `launch-ehr`, `client-public` and `permission-v2`.

## 2. The EHR opens the app

In an EHR launch, the EHR opens the app's launch URL with two parameters: `iss`, the FHIR server, and `launch`, an opaque value that stands for the EHR's current context. The app must not try to read `launch`; it only passes it back.

Before anything else, the app checks the `iss`:

```python
def trusted(iss):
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
...
iss = query.get("iss", [""])[0]
if not trusted(iss):
    # Never follow an iss you do not know: the app would send its code,
    # and any secret it has, to whatever server the link names.
    return self.page(400, "Unknown FHIR server", ...)
```

The launch URL is a public address. Anyone can send a user a link to it with an `iss` of their own choosing, and an app that followed any `iss` would send the user's login to that server's authorize page, and its code and any client secret to that server's token endpoint. List the servers you have agreements with.

Compare the parts of the URL, not the text. `_origin()` gives the scheme, host and port (with the default port filled in), and the path must sit at or below the listed path, segment by segment. A plain `iss.startswith("https://ehr.example.org")` would accept `https://ehr.example.org.attacker.net/fhir`, and a URL with a user name in it (`https://ehr.example.org@attacker.net/`) names the host after the `@`. The lab's launcher puts launch details in the path (`/v/r4/sim/…/fhir`), which is why the check allows paths below the listed one; against a real EHR, list its exact FHIR base URL.

## 3. The authorize request

The app then sends the browser to the authorization endpoint. Three values protect the flow, and the app makes all three fresh for each launch:

```python
verifier, challenge = smart.pkce_pair()
state, nonce = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
PENDING[state] = {"iss": iss, "config": config, "verifier": verifier, "nonce": nonce, "created": time.time()}
```

- **`state`** comes back unchanged with the code. The app accepts a callback only if it carries a `state` it issued, which stops an attacker from feeding the app a code of their own (cross-site request forgery).
- **PKCE** (Proof Key for Code Exchange). The app keeps a random **verifier** and sends only its SHA-256 hash, the **challenge**. To exchange the code, it must show the verifier. A code stolen on the way back, from a log or another app, is useless without it.
- **`nonce`** comes back inside the ID token, tying that token to this login.

```python
def pkce_pair() -> tuple[str, str]:
    verifier = b64url(secrets.token_bytes(32))
    challenge = b64url(hashlib.sha256(verifier.encode()).digest())
    return verifier, challenge
```

The authorize URL, with its query decoded, one parameter a line:

```text
http://localhost:9000/v/r4/auth/authorize
  response_type=code
  client_id=htn-review
  redirect_uri=http://localhost:8000/callback
  scope=launch openid fhirUser offline_access patient/Patient.r patient/Observation.rs patient/Observation.c
  state=I5cant5Lprmr_0ridksdiQ
  aud=http://localhost:9000/v/r4/fhir
  code_challenge=6rcWRBUWQrWCV7ey1oabtyr8G9M60GT4m7dAOt4BEpk
  code_challenge_method=S256
  nonce=Ae1Y2iCEmOHvNKWL0VqRNA
  launch=WzAsInNtYXJ0LWdyYWNlIiwic21hcnQtb3NlaSIsInNtYXJ0LWdyYWNlLXZpc2l0IiwwLDAsMSwiIiwi...
```

`state`, `code_challenge` and `nonce` are new random values on every launch. The `launch` value is the one the EHR passed in, handed back unchanged. (This block is from one launch, decoded by hand; CI does not compare it, though `run.py` prints the start of the same URL and checks its parts.)

`aud` is the `iss`: the server the token is for. The **scopes** ask for exactly what the app needs ([Part 14](../security/#smart-scopes)):

| Scope | Why the app asks for it |
|---|---|
| `launch` | to receive the EHR's context: the patient and the encounter |
| `openid fhirUser` | an ID token saying who the user is |
| `offline_access` | a refresh token, to keep working after the access token expires |
| `patient/Patient.r` | read the patient in context |
| `patient/Observation.rs` | read and search that patient's Observations |
| `patient/Observation.c` | create Observations for that patient |

`patient/` scopes limit the app to the patient in context. A clinician's app could ask for `user/Observation.rs`, everything the user may see, but this one never needs another patient's data, so it does not ask for it.

The user logs in and approves the app (in an EHR launch the user is usually already logged in), and the server sends the browser back:

```text
http://localhost:8000/callback?code=eyJhbGciOiJIUzI1NiIs...&state=I5cant5Lprmr_0ridksdiQ
```

## 4. The callback and the code exchange

```python
pending = PENDING.pop(query.get("state", [""])[0], None)
if pending is None or time.time() - pending["created"] > 600:
    # A callback the app did not start: possibly a forged link (CSRF).
    return self.page(400, "Unknown launch", ...)
token = smart.exchange_code(pending["config"], code=query.get("code", [""])[0],
                            code_verifier=pending["verifier"], client_id=CLIENT_ID,
                            redirect_uri=REDIRECT_URI)
```

`exchange_code` posts a form to the token endpoint:

```python
def exchange_code(config, *, code, code_verifier, client_id, redirect_uri):
    return _token_request(config, {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "client_id": client_id,
        "code_verifier": code_verifier,
    })
```

The app is a **public client**: it has no secret, and the PKCE verifier proves it is the app that started the flow ([Part 14](../security/#public-and-confidential-clients)). A confidential client, one that runs on a server, would also authenticate here, with a secret or a signed JWT. The token response, with the long tokens shortened:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "launch openid fhirUser offline_access patient/Patient.r patient/Observation.rs patient/Observation.c",
  "id_token": "eyJhbGciOiJSUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "need_patient_banner": false,
  "smart_style_url": "http://localhost:9000/smart-style.json",
  "patient": "smart-grace",
  "encounter": "smart-grace-visit"
}
```

Beside the tokens, it carries the **launch context**: the patient and the encounter the EHR had open. `need_patient_banner: false` says the EHR already shows the patient's name around the app, so the app should not repeat it.

Two things to check before using it:

- **The granted scopes.** The server may grant fewer scopes than the app asked for, because of policy or because the user unticked some. The app checks for what it cannot work without, and adapts to the rest: it shows the *Record a reading* form only if `patient/Observation.c` was granted.

  ```python
  def check_scopes(token: dict, needed: set[str]) -> None:
      granted = set(token.get("scope", "").split())
      missing = needed - granted
      if missing:
          raise SmartError(f"scopes not granted: {' '.join(sorted(missing))}")
  ```

- **The ID token**, next.

## 5. The ID token

The ID token is an OpenID Connect JWT saying who logged in. The app must not trust its contents until it has checked them:

```python
def verify_id_token(id_token, config, *, client_id, nonce, iss):
    header_b64, payload_b64, signature_b64 = id_token.split(".")
    ...
    keys = requests.get(jwks_uri, timeout=TIMEOUT).json()["keys"]
    ...  # verify the RS256 signature with the matching public key
    if claims.get("iss") != iss: raise SmartError(...)
    if client_id not in audience: raise SmartError(...)
    if claims.get("exp", 0) < time.time(): raise SmartError(...)
    if claims.get("nonce") != nonce: raise SmartError(...)
    return claims
```

The signature is checked against the public keys the server publishes at `jwks_uri`; then the issuer, the audience (this app), the expiry and the nonce. Its `fhirUser` claim is a FHIR reference to the user: here `Practitioner/smart-osei`. The app uses it as the reading's performer.

## 6. Use the token

Every FHIR request now carries the access token:

```python
class Fhir:
    def __init__(self, base: str, access_token: str):
        self.session.headers.update({"Authorization": f"Bearer {access_token}",
                                     "Accept": "application/fhir+json"})
```

The app reads `Patient/smart-grace` and her blood pressure panels that stand (`status=final,amended,corrected`: a reading entered in error never reaches the chart, which `run.py` checks), and records a new reading with the patient, the encounter and the practitioner from the launch:

```python
observation = {
    "resourceType": "Observation",
    "status": "final",
    ...
    "subject": {"reference": f"Patient/{token['patient']}"},
}
if session["user"]:
    observation["performer"] = [{"reference": session["user"]}]
if token.get("encounter"):
    observation["encounter"] = {"reference": f"Encounter/{token['encounter']}"}
```

The app never asks the user which patient: the launch said. That is the point of an EHR launch: the clinician picked the patient once, in the EHR.

### Refresh

The access token lasts an hour here (`expires_in: 3600`). Because the app asked for `offline_access`, it also has a refresh token, and swaps it for a new access token without sending the user through the login again:

```python
def refresh(config, *, refresh_token, client_id):
    return _token_request(config, {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": client_id,
    })
```

`app.py` refreshes when the access token has less than a minute left. A refresh token is long-lived and powerful; keep it on the server side of your app, never in a browser's local storage.

## Launch it yourself

```bash
python3 app.py
```

Open `http://localhost:9000` and fill in the launcher's form:

| Field | Value |
|---|---|
| Launch Type | Provider EHR Launch |
| Patient(s) | `smart-grace` |
| Provider(s) | `smart-osei` |
| Encounter | Manually select an encounter if available |
| App's Launch URL | `http://localhost:8000/launch` |

Press **Launch**. The launcher asks you to pick Grace's visit, then the app opens on her readings. Record one, and check it arrived on the server with its encounter:

```bash
curl -s "http://localhost:8090/fhir/Observation?patient=smart-grace&_sort=-_lastUpdated&_count=1"
```

Choose **Manually select** for the encounter: with this launcher version, the other choice, *Select the most recent encounter*, fails with *Failed to auto-select the first encounter* against any FHIR server whose address has a path, as HAPI's `/fhir` does. The launcher builds the search address with a leading slash, which drops the `/fhir`.

## The standalone launch

Tomás opens the app himself, from home. Nothing opens it for him, so there is no `launch` parameter. The app starts at `/standalone` with the server's address and asks for `launch/patient` instead of `launch`, meaning "let the user choose the patient":

```python
STANDALONE_SCOPE = ("launch/patient openid fhirUser offline_access "
                    "patient/Patient.r patient/Observation.rs")
```

It does not ask for `patient/Observation.c`: patients do not record readings in this app, so the form does not appear. The rest of the flow is the same code. The token says `"patient": "smart-tomas"`, and the ID token's `fhirUser` is `Patient/smart-tomas`: the patient is the user.

To try it, set the launcher's **Launch Type** to *Patient Standalone Launch* and **Patient(s)** to `smart-tomas`. It shows a **Server's FHIR Base URL**, such as `http://localhost:9000/v/r4/sim/WzMs.../fhir`: the launcher puts your choices in the address. Open the app with it:

```text
http://localhost:8000/standalone?iss=<the Server's FHIR Base URL>
```

The launcher shows a demonstration patient login, which accepts any password, then asks you to approve the app's access, the step a real patient portal shows its users.

## Backend Services

The nightly report has no user to log in. It uses SMART **Backend Services** ([Part 14](../security/#backend-services)): the OAuth *client credentials* grant, with the service proving who it is by signing a JWT with its private key.

Once, ahead of time, the service makes a key pair and registers the public half with the server, as a JWK Set:

```python
key = backend_service.new_key()
jwks = backend_service.public_jwks(key, kid="htn-nightly-1")
```

```json
{"keys": [{"kty": "RSA", "alg": "RS384", "use": "sig", "key_ops": ["verify"],
           "kid": "htn-nightly-1", "n": "wJ3k...", "e": "AQAB"}]}
```

The private key never leaves the service. For each token, it signs a short-lived **client assertion**:

```python
def client_assertion(private_key, *, kid, client_id, token_url):
    header = {"alg": "RS384", "typ": "JWT", "kid": kid}
    claims = {
        "iss": client_id,                     # the service itself
        "sub": client_id,
        "aud": token_url,                     # only this token endpoint may accept it
        "exp": int(time.time()) + 300,        # at most five minutes
        "jti": secrets.token_urlsafe(16),     # unique, so it cannot be replayed
    }
    ...
```

and posts it to the token endpoint:

```python
requests.post(config["token_endpoint"], data={
    "grant_type": "client_credentials",
    "scope": scope,                            # system/Observation.rs
    "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
    "client_assertion": client_assertion(...),
})
```

The token carries `system/` scopes, access not tied to a user or a patient, and no refresh token: the service simply asks again. With it, the service counts every blood pressure reading on the server. In the launcher, the registration (the client id and the public JWK Set) goes into the address, as for the standalone launch; `run.py` builds it.

## What can go wrong, and who catches it

`run.py` tries each of these, and checks that the right party refuses:

| Attempt | Caught by | Result |
|---|---|---|
| a callback with a `state` the app did not issue | the app | 400, before any token request |
| a launch link naming an unknown `iss` | the app | 400, before any request to that server |
| a code exchanged with the wrong PKCE verifier | the token endpoint | 401 `invalid_grant` |
| a code exchanged with a different `redirect_uri` | the token endpoint | 401 `invalid_request` |
| a tampered access token | the FHIR endpoint | 401 |
| a client assertion signed with a key that was not registered | the token endpoint | 401 `invalid_client` |
| a backend service asking for a `patient/` scope | the token endpoint | 401 `invalid_scope` |

The first two are the app's job, and no server can do them for it.

## What this launcher does not check

The launcher is a tool for testing apps, not a model of a secure server. `run.py` records each of these as a check, so a change in the launcher shows up in CI:

- **A request with no token at all is answered.** The launcher checks a token only if there is one. A real server answers 401.
- **A token is not limited to its scopes.** Tomás's token, for `patient/Observation.rs` with Tomás in context, can read Grace's readings. A real server must refuse, or return only Tomás's data. Enforcing scopes is the resource server's job, and it is where real servers differ most: ask your vendor exactly how they do it. [Part 23](../securing-a-server/) explains what a resource server must check, and the tools that do it.
- **A denied launch ends at the launcher.** When the user presses *Deny*, the launcher shows an error itself. OAuth says the server should redirect back to the app with `error=access_denied`, so the app can say what happened; `app.py` handles that, but this launcher never sends it.
- **Any client and any password.** There is no client registration: any `client_id` and any redirect URI are accepted. A real server accepts only registered clients, and sends codes only to their registered redirect URIs.

So passing against the launcher shows that the app does its part. To test a real server's part, use a conformance test suite such as **Inferno**, which has tests for SMART App Launch ([Part 19](../your-own-server/)).

## Run every check

```bash
python3 run.py
```

It loads the test data, starts the app, then plays the EHR and the browser for each launch above:

<!-- check-output dir=examples/fhir/smart-launch run="python3 run.py http://localhost:9000 http://localhost:8090/fhir" mask="reading that stands on the server: \d+" -->
```text
...
== Discovery
     authorize: http://localhost:9000/v/r4/auth/authorize
     token:     http://localhost:9000/v/r4/auth/token
ok   SMART configuration has the endpoints and S256 PKCE
ok   it supports EHR and standalone launch, public clients and v2 scopes

== EHR launch: Dr Osei opens the app for Grace Okafor, during her visit
     1. EHR opens     http://localhost:8000/launch?iss=http%3A%2F%2Flocalhost%3A9000%2Fv%2Fr4%2Ffhir&launch=WzAs...
     2. app redirects http://localhost:9000/v/r4/auth/authorize?response_type=code&client_id=htn-review&redirect...
     3. server sends  http://localhost:8000/callback?code=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjb250ZXh0Ijp7I...
ok   authorize request: response_type=code, aud is the iss, launch passed back
ok   authorize request: PKCE challenge with S256, and a state
...
ok   token has the patient and encounter in context
ok   ID token signature, issuer, audience and nonce verified; fhirUser is the practitioner: Practitioner/smart-osei
ok   need_patient_banner is false: the EHR already shows the patient
ok   app shows Grace's three readings, with no banner of its own
ok   a new reading is saved with the patient, the encounter and the practitioner
ok   marked entered-in-error, the reading leaves the app's chart: 3 readings shown

== What the app checks
ok   a callback with a state the app did not issue is refused
ok   a launch naming an unknown iss is refused before any request
ok   look-alike servers are refused even if the list entry has no trailing slash: https://ehr.example.org.attacker.net/fhir, https://ehr.example.org@attacker.net/fhir

== What the token endpoint checks
ok   a code exchange with the wrong PKCE verifier is refused: token endpoint refused: HTTP 401 {"error":"invalid_grant","error_description":"Invalid gra
ok   a code exchange with a different redirect_uri is refused: token endpoint refused: HTTP 401 {"error":"invalid_request","error_description":"Invalid r
ok   a FHIR request with a tampered token gets 401

== Refresh
ok   offline_access gave a refresh token, and the new access token works

== Standalone launch: Tomás Rivera opens the app himself
ok   no launch parameter; the app asks for launch/patient instead
ok   the server picked the patient; fhirUser is the patient
ok   app shows his two readings and its own banner, and no form: no write scope

== Backend services: a nightly report with no user
...
ok   a signed client assertion gets a token with system/Observation.rs
ok   the service counts every blood pressure reading that stands on the server: 5
ok   a token request with a key that was not registered is refused: token endpoint refused: HTTP 401 {"error":"invalid_client","error_description":"Invalid to
ok   a token request with a patient/ scope is refused: token endpoint refused: HTTP 401 {"error":"invalid_scope","error_description":"Invalid sco

== What this test launcher does not check (a real server must)
ok   a request with no token at all is still answered: HTTP 200
ok   Tomás's patient-scoped token can read Grace's readings: HTTP 200
ok   a denied launch ends at the launcher, not back at the app with error=access_denied: HTTP 401

All checks passed
```

(Trimmed where the `...` lines are.) The count of blood pressure readings is 5 on a server with only this part's data, and higher after the capstone or other labs. In the EHR launch, `run.py` asks the launcher to act as an EHR that shows the patient itself, so `need_patient_banner` is false and the app shows no banner. For the standalone launch, it tells the launcher to skip the login and approval pages, which a test cannot click.

## From here to production

- **Use a library.** A maintained SMART client library handles discovery, PKCE, state and refresh, and is tested against many servers. You now know what to look for in its settings. Check what it does with the ID token: some only decode it, without checking its signature, issuer, audience, expiry or nonce, as [Lab D](../labs-javascript/#write-it) shows for fhirclient. Then the app must verify the token itself before it trusts who the user is.
- **Register the app** with each server: its client id, its redirect URIs, the scopes it may request, and, for a confidential client or a backend service, its credentials or public keys.
- **Keep tokens on the server side.** This app keeps tokens in server memory and gives the browser only a session cookie. A browser-only app has to keep tokens in the browser; keep them in memory there, not in local storage.
- **Expect less than you asked for.** Scopes can be cut down, launch context can be missing, tokens expire early. Handle each, as `app.py` does.
- **Log the user.** Record `fhirUser` with every write, as the reading's performer here, and let the server's audit trail do the rest ([Part 14](../security/#audit-provenance-and-consent-in-fhir)).
- **Let decision support open it.** A CDS Hooks card can carry a `smart` link to this app's launch URL, so an EHR opens it from a card. The [CDS Hooks guide](../../cds-hooks/suggestions-actions-and-links/#links) shows one.

## Things to try

These three need a browser and the launcher's pages, so CI does not run them. Undo changes to `app.py` afterwards with `git checkout app.py`.

1. Remove `patient/Observation.c` from `EHR_SCOPE` in `app.py` and launch again. What changes on the app's page?

   <details><summary>What you should see</summary>

   The *Record a reading* form disappears. The app shows it only when the token's scope includes `patient/Observation.c`, and the launcher grants only what the app asked for.

   </details>

2. Start the app with `TRUSTED_ISS=http://localhost:9999/ python3 app.py` and launch from the launcher. What happens?

   <details><summary>What you should see</summary>

   The app refuses with *Unknown FHIR server* (HTTP 400), before it sends any request: the launcher's address is no longer on its list of trusted servers.

   </details>

3. Tick **Simulate launch within the EHR UI** in the launcher and launch again. What happens to the app's patient banner, and why?

   <details><summary>What you should see</summary>

   The app opens inside a mock EHR, and its own patient banner disappears: the token now says `need_patient_banner: false`, because the EHR around the app is meant to show the patient. (With this set-up, the mock EHR's own header shows the patient as *Unknown*; the app is not affected.)

   </details>

## Sources

- HL7, [SMART App Launch 2.2.0](https://hl7.org/fhir/smart-app-launch/): [launch and authorization](https://hl7.org/fhir/smart-app-launch/app-launch.html), [scopes and launch context](https://hl7.org/fhir/smart-app-launch/scopes-and-launch-context.html), [Backend Services](https://hl7.org/fhir/smart-app-launch/backend-services.html), [conformance and capabilities](https://hl7.org/fhir/smart-app-launch/conformance.html).
- IETF: [RFC 6749, OAuth 2.0](https://www.rfc-editor.org/rfc/rfc6749), [RFC 7636, PKCE](https://www.rfc-editor.org/rfc/rfc7636), [RFC 7523, JWT client authentication](https://www.rfc-editor.org/rfc/rfc7523); OpenID Foundation, [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html).
- SMART Health IT, [the SMART launcher](https://github.com/smart-on-fhir/smart-launcher-v2), version 2.0.1, and its image `smartonfhir/smart-launcher-2` on Docker Hub. Its source was read for how it encodes launch options and what it checks.
- The code in `examples/fhir/smart-launch/`, run against HAPI FHIR 9.0.0 and the launcher, and in a browser, 22 December 2026.

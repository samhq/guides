# SMART App Launch, hands-on

Code for [Part 21 of the FHIR guide](https://healthdataguides.com/fhir/smart-app-launch/):
a small app that gets its access token with SMART App Launch, written without a
SMART library so every step is visible.

| File | What it is |
|---|---|
| `docker-compose.yml` | a HAPI FHIR server, and the SMART launcher in front of it as a test authorization server |
| `seed.json` | two patients, a practitioner, an encounter and blood pressure readings |
| `smart.py` | the SMART steps, one function each: discovery, PKCE, the authorize URL, code exchange, refresh, ID token check, FHIR calls |
| `app.py` | *Hypertension review*, a small web app that uses them: EHR launch at `/launch`, standalone launch at `/standalone?iss=...` |
| `backend_service.py` | SMART Backend Services: a key pair, the signed client assertion, a token with `system/` scopes |
| `run.py` | every launch in Part 21, played without a browser, with checks |

Requires Docker and Python 3.11+.

```bash
pip install -r requirements.txt
docker compose up -d          # FHIR server on 8090, launcher on 9000; wait about a minute
python3 run.py                # loads the test data, then every check; exits 1 if any fail
```

To launch the app yourself, load the data, start the app and use the launcher's page:

```bash
curl -X POST -H "Content-Type: application/fhir+json" --data @seed.json http://localhost:8090/fhir
python3 app.py
# open http://localhost:9000, set Patient(s) to smart-amina, Provider(s) to smart-osei,
# Encounter to "Manually select an encounter", App's Launch URL to http://localhost:8000/launch, Launch
```

The launcher is a test tool. It accepts any client, any password and requests
with no token, and it does not limit a token to its scopes. Never put real data
behind it. Part 21 lists what it does not check.

`docker compose down` stops both servers.

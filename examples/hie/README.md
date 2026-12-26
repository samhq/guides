# Health information exchange (HIE) examples

The code for the [HIE guide](https://healthdataguides.com/hie/). The Northbrook district, its
facilities and its 2,000 people are imaginary; every record is made by `data/generate.py`.

| File | Part | What it does |
|---|---|---|
| `setup.py` | 3 | configures OpenHIM: a random root password, a client per system, the channels; makes the stand-in identity provider's key |
| `iol.py` | 4 | requests through the front door, the ones OpenHIM refuses, and its transaction log |
| `mediator/` | 5 | the Northbrook HIE mediator: `server.py` (OpenHIM registration, heartbeat, routes, user tokens), `feed.py` (ITI-104 feed), `identity.py` (PIXm, PDQm, `$match`), `records.py`, `policy.py`, `consent.py` |
| `register.py` | 5 | patient registrations (ITI-104) through the mediator, and its orchestrations in the log |
| `data/generate.py` | 6 | 2,000 people, 3,177 registrations at three facilities, duplicates planted on purpose |
| `linkage/by_hand.py` | 7 | Fellegi-Sunter record linkage with no library: blocking, m and u, weights, vetoes, clusters |
| `linkage/with_splink.py` | 8 | the same with Splink 5 on DuckDB |
| `registry/` | 9 | the client registry: `mdm-rules.json`, `load.py`, `measure.py`, `steward.py`, `merged.py`, `pix_pdq.py` (PIXm, PDQm and `$match`) |
| `facilities.py` | 10 | the facility registry in IHE mCSD form, and the questions facilities ask it |
| `shared_record.py` | 11 | two facilities write about one patient; one record and one patient summary result |
| `documents.py` | 12 | a discharge letter shared with IHE MHD, found and retrieved |
| `notifications.py`, `receiver.py` | 13 | FHIR subscriptions: an empty notification, delivered through the exchange to a facility's inbox, then a read of what is new |
| `orders.py` | 14 | a laboratory order and a referral, each tracked by a FHIR Task |
| `security.py` | 15 | the exchange's own TLS certificate, and a client that signs in with a certificate |
| `userauth.py` | 16 | signed user tokens (JWT, ES256) with IUA's claims: the labs' stand-in identity provider |
| `privacy.py` | 16 | consent enforced at the exchange, and breaking the glass with a doctor's token |
| `enforcement.py` | 16 | a facility tries to get around consent, the subscription and write rules (`mediator/policy.py`), and a Consent must survive a merge; every attempt must fail |
| `consent_tests.py` | 16 | the consent evaluator's negative tests, with no servers: Consents it cannot fully evaluate are denied |
| `run.py` | 17 | runs every lab and checks the results (63 checks); each lab's output goes to `out/labs/` |
| `exercises.py` | all | runs the answer to one "Things to try" exactly as its page shows it; `scripts/check-outputs.py` uses it to compare answers with the pages |

## Run them

With the [workbench](https://healthdataguides.com/run-the-examples/), everything is installed:

```bash
cd workbench && docker compose --profile hie up -d && docker compose exec tools bash
cd examples/hie && python3 setup.py && python3 data/generate.py
mkdir -p out && python3 mediator/server.py > out/mediator.log 2>&1 &
```

Without it, you need Python 3.11 or later and Docker:

```bash
pip install -r examples/hie/requirements.txt
docker compose -f examples/hie/docker-compose.yml up -d
export HIE_CALLBACK_HOST=host.docker.internal
cd examples/hie && python3 setup.py && python3 data/generate.py
mkdir -p out && python3 mediator/server.py > out/mediator.log 2>&1 &
```

The exchange is at <http://localhost:5001/fhir>, OpenHIM's console at <http://localhost:9010>,
the shared health record at <http://localhost:8080/fhir> and the client registry at
<http://localhost:8084/fhir>. `setup.py` writes this copy's passwords to `.secrets.json`, which
is never committed, and the identity provider's key to `out/idp/`, also never committed. Log in
to the console as `root@openhim.org` with the `root` password there.

To check everything: `python3 run.py`. It can be run again on the same servers.

## Licences

Code: MIT. OpenHIM is MPL-2.0; HAPI FHIR is Apache-2.0; Splink is MIT; MongoDB Community Server
is SSPL. IHE profiles (PIXm, PDQm, mCSD, MHD, IUA, BALP) are published free of charge by IHE International.
Codes from LOINC, SNOMED CT and HL7 terminology appear in the examples; see the guide's sources
page for their terms.

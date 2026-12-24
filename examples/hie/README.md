# Health information exchange (HIE) examples

The code for the [HIE guide](https://healthdataguides.com/hie/). The Northbrook district, its
facilities and its 2,000 people are imaginary; every record is made by `data/generate.py`.

| File | Part | What it does |
|---|---|---|
| `setup.py` | 3 | configures OpenHIM: a random root password, a client per system, the channels |
| `iol.py` | 4 | requests through the front door, the ones OpenHIM refuses, and its transaction log |
| `mediator/` | 5 | the Northbrook HIE mediator: `server.py` (OpenHIM registration, heartbeat, routes), `feed.py`, `identity.py`, `records.py`, `consent.py` |
| `register.py` | 5 | patient registrations through the mediator, and its orchestrations in the log |
| `data/generate.py` | 6 | 2,000 people, 3,160 registrations at three facilities, duplicates planted on purpose |
| `linkage/by_hand.py` | 7 | Fellegi-Sunter record linkage with no library: blocking, m and u, weights, clusters |
| `linkage/with_splink.py` | 8 | the same with Splink 5 on DuckDB |
| `registry/` | 9 | the client registry: `mdm-rules.json`, `load.py`, `measure.py`, `steward.py`, `pix_pdq.py` |
| `facilities.py` | 10 | the facility registry in IHE mCSD form, and the questions facilities ask it |
| `shared_record.py` | 11 | two facilities write about one patient; one record and one patient summary result |
| `documents.py` | 12 | a discharge letter shared with IHE MHD, found and retrieved |
| `notifications.py`, `receiver.py` | 13 | FHIR subscriptions, delivered through the exchange to a facility's inbox |
| `orders.py` | 14 | a laboratory order and a referral, each tracked by a FHIR Task |
| `security.py` | 15 | the exchange's own TLS certificate, and a client that signs in with a certificate |
| `privacy.py` | 16 | consent enforced at the exchange, breaking the glass, and the mediator's settings |
| `enforcement.py` | 16 | a facility tries to get around consent and the write rules (`mediator/policy.py`); every attempt must fail |
| `run.py` | 17 | runs every lab and checks the results |

## Run them

With the [workbench](https://healthdataguides.com/run-the-examples/), everything is installed:

```bash
cd workbench && docker compose --profile hie up -d && docker compose exec tools bash
cd examples/hie && python3 setup.py
python3 mediator/server.py &
```

Without it, you need Python 3.11 or later and Docker:

```bash
pip install -r examples/hie/requirements.txt
docker compose -f examples/hie/docker-compose.yml up -d
export HIE_CALLBACK_HOST=host.docker.internal
cd examples/hie && python3 setup.py && python3 mediator/server.py &
```

The exchange is at <http://localhost:5001/fhir>, OpenHIM's console at <http://localhost:9010>,
the shared health record at <http://localhost:8080/fhir> and the client registry at
<http://localhost:8084/fhir>. `setup.py` writes this copy's passwords to `.secrets.json`, which
is never committed. Log in to the console as `root@openhim.org` with the `root` password there.

To check everything: `python3 run.py`. It can be run again on the same servers.

## Licences

Code: MIT. OpenHIM is MPL-2.0; HAPI FHIR is Apache-2.0; Splink is MIT; MongoDB Community Server
is SSPL. IHE profiles (PIXm, PDQm, mCSD, MHD) are published free of charge by IHE International.
Codes from LOINC, SNOMED CT and HL7 terminology appear in the examples; see the guide's sources
page for their terms.

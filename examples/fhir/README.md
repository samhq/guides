# FHIR examples

Runnable pieces of the [FHIR guide](https://healthdataguides.com/fhir/):

- `ig/` – the example implementation guide from Part 12, *Writing an IG from scratch*, in FHIR Shorthand.
  `python3 check_ig.py ig` compiles it with SUSHI 3.21.1 (`npm install -g fsh-sushi@3.21.1`), downloads a pinned
  FHIR validator, validates every example, and checks that each broken resource in `ig-tests/` fails with the
  errors listed in `ig-tests/expected.json`. Needs Java 17 or later. The full IG Publisher build runs in the
  `ig-publisher.yml` workflow; `qa_summary.py` prints its QA counts.
- `ig-design/` – the same IG grown into version 0.2.0 in Part 13, *Designing an IG for a real setting*: requirements,
  a logical model, IPS as a base, a SNOMED CT value set, a requirements CapabilityStatement and a search parameter.
  `python3 check_ig.py ig-design` checks it as above, using IPS 2.0.1 and the terminology server tx.fhir.org;
  `python3 check_api.py` runs its use cases on a local HAPI server
  (`docker run -d --name fhir -p 127.0.0.1:8080:8080 hapiproject/hapi:v9.0.0-1`).
- `labs/` – the labs from Parts 16 and 17 as scripts with checks: `lab_a.sh` (curl and jq) and `lab_b1.py`,
  `lab_b2.py`, `lab_b3.py` (Python). Each takes the server's base URL, default `http://localhost:8080/fhir`.
- `capstone/` – Part 21, the clinic app for the Part 13 IG; see `capstone/README.md`.
- `smart-launch/` – Part 22, an app that launches with SMART App Launch, against a local test authorization server; see `smart-launch/README.md`.
- `forms/` – Part 27, a hypertension follow-up Questionnaire and a small SDC form engine (`forms.py`: populate,
  recalculate, check, extract); `python3 forms/run.py` runs a visit through it on the server, and `render/index.html`
  draws the form with LHC-Forms (serve the folder with `python3 -m http.server`). Needs `fhirpathpy`.
- `v2/` – Part 28, two HL7 v2 messages, a parser (`hl7v2.py`), a v2-to-FHIR mapper (`to_fhir.py`) and an MLLP
  listener (`mllp.py`); `python3 v2/run.py` sends the messages through the listener and checks the server.
- `ips/` – Part 29, International Patient Summaries: `python3 ips/run.py` generates, validates, fixes, reads and stores
  one. The server needs IPS generation switched on (`hapi.fhir.ips_enabled=true`).
- `consent/` – Part 30, deciding access from Consent (`consent.py`) and recording Provenance; `python3 consent/run.py`.
- `offline/` – Part 31, an offline-first device (`device.py`: a SQLite store, an outbox, upload and download) and a
  three-way merge (`merge.py`); `python3 offline/run.py` plays a health worker's day out of coverage against the server,
  and `python3 offline/check.py` also checks the page's outputs and exercise answers.
- `fetch_packages.py` – download FHIR packages as files, with retries and a second registry, so a server can install them without the registry (used for the capstone's server in CI).
- `transaction-bundle.json` – the transaction from Part 9 (create a patient and an observation together).
  Change the identifier system to your own, then: `curl -X POST "$BASE" -H 'Content-Type: application/fhir+json' --data @transaction-bundle.json`

Run the labs and the capstone on your own server, `docker run -d --name fhir -p 127.0.0.1:8080:8080 hapiproject/hapi:v9.0.0-1`.
The public HAPI test server (`https://hapi.fhir.org/baseR4`) is public and wiped from
time to time: never put real patient data there. To run your own server, see Part 19 of the guide, *Your own server*.

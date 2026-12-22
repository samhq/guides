# FHIR examples

Runnable pieces of the [FHIR guide](https://healthdataguides.com/fhir/):

- `python/requests_basics.py` – Lab B1: create, search and page through results with plain `requests`.
- `ig/` – the example implementation guide from Part 12, *Writing an IG from scratch*, in FHIR Shorthand.
  `python3 check_ig.py` compiles it with SUSHI 3.21.1 (`npm install -g fsh-sushi@3.21.1`), downloads a pinned
  FHIR validator, validates every example, and checks that each broken resource in `ig-tests/` fails with the
  errors listed in `ig-tests/expected.json`. Needs Java 17 or later. The full IG Publisher build runs in the
  `ig-publisher.yml` workflow; `qa_summary.py` prints its QA counts.
- `transaction-bundle.json` – the transaction from Part 9 (create a patient and an observation together).
  Change the identifier system to your own, then: `curl -X POST "$BASE" -H 'Content-Type: application/fhir+json' --data @transaction-bundle.json`

The public HAPI test server (`https://hapi.fhir.org/baseR4`) is public and wiped from
time to time: never put real patient data there. To run your own server, see Part 18 of the guide, *Your own server*.

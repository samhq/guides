# FHIR examples

Runnable pieces of the [FHIR guide](https://samhq.github.io/guides/fhir/):

- `python/requests_basics.py` – Lab B1: create, search and page through results with plain `requests`.
- `transaction-bundle.json` – the transaction from Part 9 (create a patient and an observation together).
  Change the identifier system to your own, then: `curl -X POST "$BASE" -H 'Content-Type: application/fhir+json' --data @transaction-bundle.json`

The public HAPI test server (`https://hapi.fhir.org/baseR4`) is public and wiped from
time to time: never put real patient data there. To run your own server, see Part 15 of the guide.

# Clinical terminology examples

Code from the [clinical terminologies guide](https://healthdataguides.com/terminology/).

- `tx.py` – a small FHIR terminology client using only the Python standard library: `lookup`, `validate_code`, `expand` (guide, Part 10)
- `teaching-codes.tsv`, `teaching_codes.py` – the guide's invented teaching codes (`T-1000` and so on, **not SNOMED CT**) and the script that builds a FHIR CodeSystem from them and loads it into the local HAPI FHIR server (guide, "How to use this guide"; used in Parts 2, 3, 10 and 12)
- `rollup.py` – group coded diagnoses by hierarchy for analytics, on the teaching codes (guide, Part 12)
- `sctid.py` – check SNOMED CT identifiers locally: check digit and partition (guide, Part 3)
- `measles-disease.json` – a small FHIR value set with an ECL rule and two `is-a` rules (guide, Part 8)
- `check_pages.py` – runs the requests the guide's pages print and checks the results; `--hapi` adds Part 11's, on a local HAPI FHIR server (run in CI)
- `capstone/` – value sets, validation, mapping and decision support for measles and pre-eclampsia (guide, Part 13)

Requires Python 3.11+. The server is `https://tx.fhir.org/r4` unless the `TX` environment variable names another FHIR terminology server. tx.fhir.org is a shared community service: use it for learning and testing, not in production.

```bash
python3 -c "import tx; print(tx.lookup('http://loinc.org', '8480-6')['display'][0])"
python3 teaching_codes.py   # needs the local HAPI FHIR server, with its search index on
python3 rollup.py
python3 sctid.py 398254007
```

## Capstone

| File | What it is |
|---|---|
| `valuesets/` | four FHIR value sets: measles vaccines, measles confirmation tests, pre-eclampsia conditions, pre-eclampsia observations |
| `records.json` | eighteen coded records to check, some deliberately wrong |
| `local/` | a clinic's local codes (CSV and FHIR CodeSystem) and the ConceptMap to standard codes |
| `expand.py` | expands each value set on the server and saves the result in `out/`; `--update-expected` saves the codes to `expected/codes.json` |
| `validate.py` | checks the records with `$validate-code`; `--offline` uses `expected/codes.json` and answers "not checked" for SNOMED CT codes |
| `map.py` | translates the local codes with the ConceptMap and checks each target; `--offline` needs no network and does not check SNOMED CT targets |
| `decision.mjs` | runs `cql/PreeclampsiaCheck.cql` with the value set, using the CQL tools in `../cql`; offline it does not decide for patients coded in SNOMED CT; `--expansion` uses the server's expansion from `out/` |
| `verify.py` | all offline checks; `--online` also expands the value sets again, and with `LIVE_CHECKS=1` compares them with `expected/codes.json`; both run in CI |
| `practice.py`, `practice/` | checks the reader's own value set and map for the practice tasks in Step 1 and Step 3 |
| `expected/` | the codes in each value set (for ICD-11 each with its entity id, title and URI; for SNOMED CT only the size of each list) and the expected offline validation results |

```bash
cd capstone
python3 expand.py
python3 validate.py
python3 validate.py --offline
python3 map.py
python3 verify.py
(cd ../../cql && npm ci)      # once, for the CQL translator and engine
node decision.mjs
```

`out/` is not committed: its SNOMED CT lists are worked out from SNOMED CT's hierarchy, which is outside the free Global Patient Set. `expected/codes.json` holds no SNOMED CT codes, only the size of each SNOMED CT list, so the offline checks answer "not checked" for SNOMED CT codes; `LIVE_CHECKS=1 python3 verify.py --online` compares every list and count with a fresh expansion (without `LIVE_CHECKS=1`, only the shape of the answer, so that a new release on the server does not fail a routine run). `map.py` and `../check_pages.py` follow the same rule for displays and counts from the server.

## Licence

Code: MIT. The value sets and maps here are examples for learning, not clinical content to use as is.

The codes and terms in the value sets, the map and the records come from code systems that keep their own licences, which this repository's licences do not cover. Each value set and the ConceptMap carry the owners' notices in their `copyright` element, and [`NOTICE`](../../NOTICE) has them in full: SNOMED CT (identifiers and terms © SNOMED International, from the Global Patient Set under CC BY-ND 4.0; running the value sets' hierarchy rules against a real SNOMED CT release needs an Affiliate Licence), LOINC (© Regenstrief Institute, Inc., free under https://loinc.org/license), ICD-10 and ICD-11 (© World Health Organization; ICD-11 under CC BY-ND 3.0 IGO; ICD-10 is not openly licensed), ATC (© WHO Collaborating Centre for Drug Statistics Methodology) and CVX (published by the US CDC).

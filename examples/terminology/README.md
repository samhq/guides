# Clinical terminology examples

Code from the [clinical terminologies guide](https://healthdataguides.com/terminology/).

- `tx.py` – a small FHIR terminology client using only the Python standard library: `lookup`, `validate_code`, `expand` (guide, Part 10)
- `rollup.py` – group coded diagnoses by SNOMED CT hierarchy for analytics (guide, Part 12)
- `check_pages.py` – runs the requests the guide's pages print and checks the results; `--hapi` adds Part 11's, on a local HAPI FHIR server (run in CI)
- `capstone/` – value sets, validation, mapping and decision support for measles and pre-eclampsia (guide, Part 13)

Requires Python 3.11+. The server is `https://tx.fhir.org/r4` unless the `TX` environment variable names another FHIR terminology server. tx.fhir.org is a shared community service: use it for learning and testing, not in production.

```bash
python3 -c "import tx; print(tx.lookup('http://loinc.org', '8480-6')['display'][0])"
python3 rollup.py
```

## Capstone

| File | What it is |
|---|---|
| `valuesets/` | four FHIR value sets: measles vaccines, measles confirmation tests, pre-eclampsia conditions, pre-eclampsia observations |
| `records.json` | eighteen coded records to check, some deliberately wrong |
| `local/` | a clinic's local codes (CSV and FHIR CodeSystem) and the ConceptMap to standard codes |
| `expand.py` | expands each value set on the server and saves the result in `out/`; `--update-expected` saves the codes to `expected/codes.json` |
| `validate.py` | checks the records with `$validate-code`; `--offline` uses `expected/codes.json` |
| `map.py` | translates the local codes with the ConceptMap and checks each target; `--offline` needs no network |
| `decision.mjs` | runs `cql/PreeclampsiaCheck.cql` with the value set, using the CQL tools in `../cql`; `--expansion` uses the server's expansion from `out/` |
| `verify.py` | all offline checks; `--online` also compares today's expansions with `expected/codes.json`; both run in CI |
| `practice.py`, `practice/` | checks the reader's own value set and map for the practice tasks in Step 1 and Step 3 |
| `expected/` | the codes in each value set (codes only; for SNOMED CT, the codes the records and map use and the size of each list) and the expected validation results |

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

`out/` is not committed: its SNOMED CT lists are worked out from SNOMED CT's hierarchy, which is outside the free Global Patient Set. `expected/codes.json` holds codes only, and for SNOMED CT only the codes the records and the clinic map use, with the size of each SNOMED CT list; `verify.py --online` checks both against a fresh expansion.

## Licence

Code: MIT. The value sets and maps here are examples for learning, not clinical content to use as is.

The codes and terms in the value sets, the map and the records come from code systems that keep their own licences, which this repository's licences do not cover. Each value set and the ConceptMap carry the owners' notices in their `copyright` element, and [`NOTICE`](../../NOTICE) has them in full: SNOMED CT (identifiers and terms © SNOMED International, from the Global Patient Set under CC BY-ND 4.0; running the value sets' hierarchy rules against a real SNOMED CT release needs an Affiliate Licence), LOINC (© Regenstrief Institute, Inc., free under https://loinc.org/license), ICD-10 and ICD-11 (© World Health Organization; ICD-11 under CC BY-ND 3.0 IGO; ICD-10 is not openly licensed), ATC (© WHO Collaborating Centre for Drug Statistics Methodology) and CVX (published by the US CDC).

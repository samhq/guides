# WHO SMART Guidelines examples

Code from the [WHO SMART Guidelines guide](https://healthdataguides.com/smart/).

- `read_dak.py` – print data elements, decision tables and indicators from the immunizations DAK spreadsheets (guide, Part 5)
- `capstone/` – run WHO's measles MCV1 decision table and the IMMZ.IND.12 indicator against WHO's test patients, and check the results against WHO's own expectations (guide, Part 13)
- `capstone/app.mjs` – what an app does with a decision: ask, show, record a dose, ask again (guide, Part 12)
- `adaptation/` – a national adaptation with MCV2 at 18 months: an IG that depends on WHO's, a national logic library and PlanDefinition, and tests that run WHO's patients through both (guide, Part 14)

## read_dak.py

Requires Python 3.11+ and `openpyxl`. Run it from a clone of the immunizations IG:

```bash
git clone --depth 1 --branch v1.0.0 https://github.com/WorldHealthOrganization/smart-immunizations.git
cd smart-immunizations
python3 /path/to/read_dak.py dictionary "Date of birth"
python3 /path/to/read_dak.py table "IMMZ.D2.DT.Measles.Ongoing transmission"
python3 /path/to/read_dak.py indicator IMMZ.IND.12
```

## Capstone

| File | What it is |
|---|---|
| `fetch.mjs` | downloads the immunizations IG 1.0.0 package, the measles test bundles and WHO's Karate test into `who/` |
| `who.mjs` | reads CQL, value set expansions, resources and test bundles from `who/` |
| `apply.mjs` | a minimal, readable R4 `PlanDefinition/$apply` |
| `indicator.mjs` | a minimal `Measure/$evaluate-measure` for patient-based proportion measures |
| `verify.mjs` | checks `apply.mjs` against WHO's Karate expectations and `indicator.mjs` against `expected/` |
| `hapi.mjs` | optional: loads the same content into a HAPI FHIR server and calls `$apply`, `$r5.apply` and `$evaluate-measure` |
| `expected/` | the expected IMMZ.IND.12 MeasureReport for 2025 |

Requires Node.js 22+ and network access to packages.fhir.org and raw.githubusercontent.com.

```bash
(cd ../../cql && npm ci)      # once, for the CQL translator and engine
cd capstone
node fetch.mjs
node apply.mjs                # IMMZD2DTMeaslesOngoingTransmission on 2025-11-12, all test patients
node verify.mjs               # compare with WHO's expected results
node indicator.mjs IMMZIND12 2025-01-01 2025-12-31

# optional
docker run -d --name hapi -p 127.0.0.1:8080:8080 -e HAPI_FHIR_CR_ENABLED=true \
  -e SPRING_APPLICATION_JSON='{"hapi":{"fhir":{"cr":{"cql":{"compiler":{"enable_date_range_optimization":false}}}}}}' \
  hapiproject/hapi:v9.0.0-1
node hapi.mjs
```

## Licence

The code here is MIT licensed, like the rest of this repository, **except `adaptation/ig/`**. The capstone does not include WHO's content: `fetch.mjs` downloads it into `who/`, which git ignores. WHO's SMART Guidelines content is licensed CC BY-NC-SA 3.0 IGO.

`adaptation/ig/` (the national IG's FSH, CQL and page) is an adaptation of WHO's content, so it is licensed **CC BY-NC-SA 3.0 IGO**, as WHO's licence requires of adaptations, with attribution to WHO. This is an adaptation of WHO's SMART Guidelines immunizations IG 1.0.0. It was not created by the World Health Organization (WHO); WHO is not responsible for its content or accuracy and does not endorse it. `adaptation/run.mjs` and `adaptation/tests/` are MIT.

## Adaptation

Requires the capstone set-up above, and SUSHI 3.21.1 (`npm install -g fsh-sushi@3.21.1`).

```bash
cd adaptation/ig && sushi . && cd ..
node run.mjs                  # WHO's decision and the national one, on WHO's patients and two national ones
```

# Health data analytics and privacy examples

Code from the [health data analytics and privacy guide](https://healthdataguides.com/analytics/): a pipeline that turns synthetic FHIR records into indicator tables, checks their quality, and writes a pseudonymised extract (for a named researcher) and, in `data/out/publish/`, a generalised extract and suppressed aggregate tables.

Requires Python 3.11+ and Java 17+ (for Synthea), and about 2 GB of disk space.

```bash
pip install -r requirements.txt
python3 run.py            # 10 to 15 minutes from scratch on 2 cores; --skip-generate reuses the data (2 to 3)
python3 verify.py         # compare the outputs with expected/
python3 tests/test_models.py
python3 tests/test_viewrun.py      # the official SQL-on-FHIR tests (clones the test suite once)
python3 tests/compare_runners.py   # viewrun.py and pysof give identical tables
python3 ml/check.py                # Part 16: the prediction model, checked against the guide's page
```

## Files

| File | What it is | Guide |
|---|---|---|
| `generate.py` | downloads Synthea v4.0.0 and generates 3,000 children and 1,500 adults with fixed seeds into `data/synthea/` | Part 2 |
| `views/*.json` | four SQL-on-FHIR ViewDefinitions: patient, immunization, condition, blood pressure | Part 3 |
| `viewrun.py` | a small ViewDefinition runner on top of fhirpathpy | Part 3 |
| `load.py` | runs the views and writes sorted Parquet to `data/views/`; `--runner pysof` uses pysof instead | Part 3 |
| `geography.csv` | Massachusetts cities and their counties (the guide's districts), from Synthea | Part 4 |
| `models/*.sql`, `build.py` | staging, periods, cohorts and indicators in DuckDB; writes `data/out/indicator_*.csv` | Parts 4, 6 |
| `measures/mcv1.json` | the MCV1 indicator as a FHIR `Measure` | Part 6 |
| `quality.py` | nine data quality checks on the views, run before the models; exits with an error if a stopping check fails | Part 7 |
| `make_faulty.py` | a copy of the records with known faults, to test the checks | Part 7 |
| `deidentify.py` | a pseudonymised extract (keyed hashes, date shifting) with its re-identification risk, and a generalised extract checked for k-anonymity and l-diversity over every released column | Part 9 |
| `release.py` | indicator tables with primary, consistent and secondary suppression, and a deliberately naive rounded table kept outside `publish/` | Part 10 |
| `run.py` | all the steps in order | Part 11 |
| `verify.py`, `expected/` | the eight outputs compared exactly; `--update` accepts new ones | Part 11 |
| `tests/` | model tests on invented patients, the official view tests, and the runner comparison | Parts 3, 4 |
| `ml/` | a prediction model on the views: `features.py` builds prediction tables as of an index date, `train.py` trains and evaluates it (leakage, splits, baselines, calibration, drift, membership inference) and writes a model card, a FHIR `RiskAssessment` and a CDS Hooks card; `subgroups.py`, `exercises.py`, `check.py` | Part 16 |
| `snippets/` | short demonstrations: incremental loading with MERGE, MeasureReport, DHIS2 payload, reversing a plain hash, three table leaks, an extract undoing table suppression, differential privacy; and the answers to the capstone's first three exercises | Parts 2, 6, 9, 10, 11 |

`data/` is not committed: it holds the Synthea jar, the generated records (about 1.5 GB with the faulty copy), the views, the DuckDB database and the outputs. Only `data/out/publish/` is meant to leave a controlled setting; the rest of `data/out/` holds exact counts and personal data.

## Keys and real data

`deidentify.py` reads its key from `ANALYTICS_PSEUDONYM_KEY` and stops if it is not set. `run.py` passes `--demo-key`, which uses a key published in the script: acceptable only because the data is synthetic. With real data, generate a key (`python3 -c "import secrets; print(secrets.token_hex(32))"`), keep it in a secrets manager or with a custodian away from the data and the analysts, and read the guide's Parts 8 to 10 first. The thresholds (`K = 5` in `deidentify.py`, `THRESHOLD = 5` in `release.py`) are examples: take yours from your disclosure policy. `verify.py` checks that the outputs are the expected ones, not that they are safe: whenever the outputs change, have someone try to recover hidden values from `publish/`.

`snippets/dp_demo.py` is for teaching only: its noise is not safe for real releases. Use a vetted library such as OpenDP.

## Licence

Code: MIT. The indicator definitions are examples for learning, not programme guidance.

`geography.csv` comes from Synthea (Apache 2.0); the data Synthea generates is in the public domain. The views and models use a few codes from SNOMED CT, LOINC and CVX, which keep their own licences; see [`NOTICE`](../../NOTICE).

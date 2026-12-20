---
title: "Capstone: from records to a published table"
description: "The whole pipeline end to end on synthetic data: generate patients with Synthea, flatten them with SQL-on-FHIR views, model cohorts and two indicators by district and month, check data quality on clean and faulty data, write a pseudonymised and a generalised extract, publish suppressed tables, and check every output in CI."
sidebar:
  order: 11
  label: "11. Capstone"
---

This chapter runs everything in the guide as one pipeline, from simulated health records to tables meant for publication. You have met each step in its own chapter; here they run together, in order, and a final check confirms the outputs are exactly what they should be.

The pipeline answers two questions, by district and month for January to November 2026:

- **MCV1 coverage**: what share of children aged 12 to 23 months have had a first dose of measles-containing vaccine?
- **Hypertension control**: what share of adults with hypertension had their most recent blood pressure below 140/90?

And it produces what different people need: indicator tables for the programme, quality reports for the data team, a pseudonymised extract for a researcher, a generalised extract for wider sharing, and suppressed tables for publication.

The code is in [examples/analytics](https://github.com/samhq/guides/tree/main/examples/analytics) (MIT licence). It needs Python 3.10 or later with three packages, and Java 17 or later for Synthea; [How to use this guide](../#setting-up) has the details. Everything shown here was run in December 2026 with Synthea v4.0.0, DuckDB 2.0.1, fhirpathpy 3.0.3 and pysof 0.2.13.

```mermaid
flowchart TB
  GEN["generate.py<br/>Synthea v4.0.0, fixed seeds"] --> NDJSON["data/synthea<br/>FHIR NDJSON"]
  NDJSON --> LOAD["load.py<br/>4 SQL-on-FHIR views"] --> VIEWS["data/views<br/>Parquet"]
  VIEWS --> QC["quality.py<br/>9 checks, stops on faults"]
  QC --> BUILD["build.py<br/>models/*.sql"] --> IND["indicator tables<br/>154 district-months each"]
  NDJSON --> FAULTY["make_faulty.py"] --> QC2["quality.py on faulty copy<br/>(must stop)"]
  BUILD --> DEID["deidentify.py"] --> EXT["pseudonymised extract<br/>publish/: generalised extract"]
  IND --> REL["release.py"] --> PUB["publish/: suppressed tables"]
  IND --> VER["verify.py<br/>(CI)"]
  QC --> VER
  QC2 --> VER
  EXT --> VER
  PUB --> VER
```

```bash
git clone https://github.com/samhq/guides.git
cd guides/examples/analytics
pip install -r requirements.txt
python3 run.py
```

`run.py` runs the steps below in order and stops if one fails. From scratch it takes about five and a half minutes on a two-core machine, most of it Synthea; `python3 run.py --skip-generate` reuses the generated data and takes about two.

| Path | What it is | Chapter |
|---|---|---|
| `generate.py` | Downloads Synthea and generates the two populations | [Part 2](../02-from-records-to-tables/) |
| `views/*.json`, `viewrun.py`, `load.py` | SQL-on-FHIR views, a small runner, and the loader to Parquet | [Part 3](../03-sql-on-fhir/) |
| `models/*.sql`, `build.py` | Staging, periods, cohorts and indicators in DuckDB | [Part 4](../04-modelling/) |
| `measures/mcv1.json`, `snippets/` | The FHIR `Measure`, and the MeasureReport and DHIS2 examples | [Part 6](../06-indicators/) |
| `quality.py`, `make_faulty.py` | Quality checks, and a copy of the data with known faults | [Part 7](../07-data-quality/) |
| `deidentify.py` | The two extracts | [Part 9](../09-de-identification/) |
| `release.py` | The suppressed tables | [Part 10](../10-releasing-aggregates/) |
| `verify.py`, `expected/`, `tests/` | Output checks and tests, run in CI | this chapter |

## Step 1: Generate the records

`generate.py` downloads the Synthea v4.0.0 release (about 200 MB, once) and runs it twice: 3,000 children aged 0 to 5 with seed 2026, asking for `Patient` and `Immunization` resources, and 1,500 adults aged 18 to 85 with seed 1800, asking for `Patient`, `Condition` and `Observation` with three years of history. Synthea always writes `Encounter` resources as well (146 MB of them here), which the pipeline ignores; in all, about 690 MB of NDJSON. Synthea counts living people, so it replaces anyone who dies during the simulation and keeps the dead in the output too: the run gives 3,010 children and 1,761 adults.

Two settings make the data reproducible. Fixed seeds, together with a fixed reference date (`-r 20261201 -e 20261201`), give the same people with the same histories on every run. And `TZ=UTC` stops dates from shifting with the machine's time zone, a trap [Part 1](../01-why-health-data-is-hard/#everything-happens-in-time) describes. The order of lines in the output files still varies between runs, so every later step sorts what it writes.

## Step 2: Flatten them with views

`load.py` runs the four ViewDefinitions over the NDJSON files and writes one sorted Parquet file per view:

```text
$ python3 load.py
patient            4771 rows      14.9 MB of NDJSON ->  0.21 MB of Parquet
immunization      66462 rows      47.6 MB of NDJSON ->  1.85 MB of Parquet
condition         39680 rows      39.6 MB of NDJSON ->  1.38 MB of Parquet
blood_pressure    10087 rows     438.7 MB of NDJSON ->  0.41 MB of Parquet
```

About 540 MB of records become under 4 MB of tables, because the views take only the columns the indicators need ([Part 8](../08-privacy-principles/#minimisation)). The blood pressure view reads every `Observation` and keeps only blood pressure panels, one row each with systolic and diastolic side by side.

The runner, `viewrun.py`, is about 200 lines on top of fhirpathpy, written to show how views work. Two checks keep it honest: it passes 136 of the 144 tests in the official SQL-on-FHIR test suite (the 8 failures need two FHIRPath functions fhirpathpy lacks, `lowBoundary` and `highBoundary`, which no view here uses), and an independent runner, pysof, produces identical tables:

```text
$ python3 tests/compare_runners.py
ok   patient         viewrun   4771 rows, pysof   4771 rows
ok   immunization    viewrun  66462 rows, pysof  66462 rows
ok   condition       viewrun  39680 rows, pysof  39680 rows
ok   blood_pressure  viewrun  10087 rows, pysof  10087 rows

pysof 0.2.13: all views agree
```

`python3 load.py --runner pysof` uses pysof for the whole load.

## Step 3: Check the quality

`quality.py` runs nine checks on the views, before any model is built, so that bad data stops the pipeline before it becomes an indicator. On the clean data nothing stops it:

```text
$ python3 quality.py
...
consistency   blood pressure readings out of range                           11   10087   0.11  warn
outliers      district-months with an outlying number of immunizations        4     121   3.31  warn

0 stopping, 2 warnings, 7 ok.
```

The 11 out-of-range readings are the ones staging will exclude; the 4 outliers are ordinary month-to-month variation, which is why outliers warn and do not stop ([Part 7](../07-data-quality/#outliers)).

Then `make_faulty.py` copies the records and adds known faults: a batch re-sent with new ids, a district-month that never arrived, missing birth dates, misspelled cities, doses dated before birth, late recording and implausible readings. The checks must find them:

```text
$ python3 quality.py --views data/views_faulty
completeness  patients with a birth date                                     15    4771   0.31  warn
completeness  patients whose city maps to a district                         20    4771   0.42  warn
completeness  district-months with immunizations received                     1     121   0.83  STOP
timeliness    immunizations recorded within 30 days                        6579   66464   9.90  warn
consistency   doses given before birth                                        5   66464   0.01  STOP
consistency   doses given after death                                         0   66464   0.00  ok
consistency   duplicate doses (same child, vaccine and day)                 142   66464   0.21  STOP
consistency   blood pressure readings out of range                           21   10087   0.21  warn
outliers      district-months with an outlying number of immunizations        4     121   3.31  warn

3 stopping, 5 warnings, 1 ok.
```

`quality.py` exits with an error, and `run.py` treats that as success: a pipeline whose checks pass on broken data is the failure. Testing the checks against faults you planted is the only way to know they work. (Compare the outlier lists, as [Part 7](../07-data-quality/#outliers) does: two genuine flags from the clean run are masked by the faults.)

## Step 4: Model cohorts and indicators

`build.py` runs the SQL files in `models/` in order, in one DuckDB database:

```text
$ python3 build.py
stg_patient                 4771 rows
stg_measles_dose            2370 rows
stg_hypertension             559 rows
stg_blood_pressure         10076 rows
cohort_mcv1                 6602 rows
cohort_hypertension         4823 rows
indicator_mcv1               154 rows
indicator_hypertension       154 rows
```

The three layers of [Part 4](../04-modelling/#three-layers) are visible in the names. Staging keeps completed measles doses only, final, amended or corrected blood pressure readings within plausible limits (11 readings fall out), and attaches each patient's district through `geography.csv`. The cohorts have one row per person per month: a child appears in each month they are 12 to 23 months old, an adult in each month their hypertension is active. The indicator tables count them, for every one of 14 districts in every one of 11 months, with zeros where nobody qualified.

The tests in `tests/test_models.py` build the models on a handful of invented patients, each designed to sit on one edge of a rule:

```text
$ python3 tests/test_models.py
ok   test_hypertension_control
ok   test_mcv1_age_window
ok   test_mcv1_deaths
ok   test_mcv1_dose_rules

4 tests passed.
```

## Step 5: Read the indicators

For November 2026, 476 of 570 children aged 12 to 23 months had MCV1 (83.5%), and 311 of 433 adults with hypertension and a reading in the past year were controlled (71.8%). District figures are in `data/out/indicator_mcv1.csv` and `indicator_hypertension.csv`; [Part 6](../06-indicators/#aggregating-by-place-and-period) shows why the state figure is the sum of counts and not the average of district percentages.

Two snippets turn the November MCV1 results into standard formats:

- `snippets/measure_report.py` writes a FHIR `MeasureReport` with a stratum per district, for systems that exchange indicator results as FHIR ([Part 6](../06-indicators/#indicators-as-fhir-measures)).
- `snippets/dhis2_payload.py` writes a DHIS2 `dataValueSet` with the numerator and denominator as two data elements for each district, ready to send to an HMIS ([Part 6](../06-indicators/#reporting-to-an-hmis)).

Both carry exact counts. That is right for an HMIS, a controlled system that the health programme runs, where small numbers are needed to manage services. It is not right for publication: that is Step 7.

## Step 6: Write the extracts

`deidentify.py` writes two record-level extracts of November's MCV1 cohort, and measures the risk of each:

```text
$ python3 deidentify.py --demo-key
Pseudonymised extract: 570 rows, data/out/extract_pseudonymised.csv
  unique on true (sex, birth date, district):              505 (89%)
  singled out, knowing true sex, birth date and district:  74 (13%)  (median 3 candidate rows)
  singled out, knowing the vaccination date too:           90 (16%)
...
Without place (outcome column: age at MCV1 in bands, or not yet vaccinated)
  quasi-identifiers               k (QIs)  k (all columns)    l
  sex, birth year                      18               18    1  fails
  sex                                 271               42    2  passes

Released with sex and the outcome column, 570 rows: data/out/publish/extract_generalised.csv
```

The pseudonymised extract keeps keyed-hash pseudonyms and shifted dates. Someone who knows a child's details can still narrow it to a few rows, and to one row for 13% of children: it is personal data, for a named researcher under an agreement. The generalised extract has no dates, pseudonyms or place; it passes k-anonymity and l-diversity only once it is reduced to sex and an outcome band, which says something about how little record-level data can be shared widely for a population this small. [Part 9](../09-de-identification/) explains each choice, including why place is left out entirely.

`run.py` passes `--demo-key`, a published key that is fine only because the data is synthetic. Without it, `deidentify.py` reads the key from `ANALYTICS_PSEUDONYM_KEY` and stops if the variable is not set.

## Step 7: Publish the suppressed tables

`release.py` turns the indicator tables into tables meant for publication, with a state total for each month, in `data/out/publish/`:

```text
$ python3 release.py
mcv1: 8 of 14 districts hidden all year (Barnstable, Berkshire, Dukes, Franklin, Hampden, Hampshire, Nantucket, Suffolk)
  88 of 154 district-months hidden: 56 failed the threshold, 32 hidden for consistency -> data/out/publish/release_mcv1.csv
hypertension: 5 of 14 districts hidden all year (Berkshire, Dukes, Franklin, Hampden, Nantucket)
  55 of 154 district-months hidden: 48 failed the threshold, 7 hidden for consistency -> data/out/publish/release_hypertension.csv
```

A district-month fails if fewer than five people are in the numerator or fewer than five are not. A district that fails in any month is hidden in every month, so its values cannot be read off a neighbouring month; and the hidden districts of each month, worked out together from the total, must pass the same test. Adults with no reading are left out of the published hypertension table, because even their state total is too small in most months. In November, MCV1 is published for 6 of 14 districts and hypertension control for 9. The script also writes `bad_example_rounded_mcv1.csv`, outside `publish/`: a deliberately naive rounded table that [Part 10](../10-releasing-aggregates/#rounding-and-how-it-fails) takes apart.

Only `data/out/publish/` is meant to leave the controlled setting. The rest of `data/out/` holds exact counts and personal data: the indicator tables, the quality reports, the pseudonymised extract.

## Step 8: Check everything

The pipeline is deterministic, so its outputs can be checked exactly. `verify.py` compares the eight files that matter with copies in `expected/`:

```text
$ python3 verify.py
ok   indicator_mcv1.csv (154 rows)
ok   indicator_hypertension.csv (154 rows)
ok   quality_views.csv (9 rows)
ok   quality_views_faulty.csv (9 rows)
ok   publish/extract_generalised.csv (570 rows)
ok   publish/release_mcv1.csv (165 rows)
ok   publish/release_hypertension.csv (165 rows)
ok   bad_example_rounded_mcv1.csv (154 rows)

All 8 outputs match.
```

The pseudonymised extract is not compared, because it depends on the key. A passing `verify.py` says the outputs are the expected ones; it does not say they are safe. Two rounds of review tried to recover hidden values and found the leaks [Part 10](../10-releasing-aggregates/#a-release-checklist) describes, now fixed. That kind of check is never finished: repeat it whenever the outputs change.

The site's CI runs the whole thing on every change: it generates the data from scratch, runs the pipeline, and then `verify.py`, the model tests, the official view tests and the runner comparison. If a new version of a library changed a single count, the build would fail before the guide went out with a wrong number in it. When you change a model on purpose, check the differences by hand, then run `python3 verify.py --update` to accept them.

## From synthetic to real data

The structure carries over; the inputs and the stakes change.

- **Records.** Replace `generate.py` with an export from your system: a FHIR server's bulk export (`$export`) produces the same NDJSON layout. If your source is not FHIR, write staging models directly on its tables, and keep the layers above unchanged.
- **Places.** Replace `geography.csv` with your own mapping from addresses or facilities to districts, and the district list with your own.
- **Rules.** Check the indicator definitions against your national guidelines: the vaccine codes, the age window, the blood pressure threshold.
- **Keys and thresholds.** Generate a real pseudonymisation key, kept by a custodian. Take the suppression threshold and the k from your disclosure policy.
- **Governance.** Before any real record flows: the purpose, approvals, agreements and controls of [Part 8](../08-privacy-principles/#a-checklist-for-any-new-pipeline). The synthetic data let you make mistakes freely; real data does not.

## Things to try

- **Add MCV2.** Write a cohort and indicator for the second dose, for children aged 24 to 35 months, with doses at least 28 days apart. Add a test patient whose doses are 27 days apart.
- **Stratify by sex.** Add sex to the MCV1 indicator and the release. How many more cells are hidden? Then publish both the table by sex and the table for all children, and look for districts where subtracting one from the other reveals a small number ([Part 10](../10-releasing-aggregates/#differencing)).
- **Change the threshold.** Set `THRESHOLD = 11` in `release.py`, as the CMS rule would require. How much of the table survives?
- **Pool, or report by quarter.** Publish the small districts as one “other districts” row, or the whole table by quarter instead of month, and see how many districts can then be shown. Check that the pooled row and the total cannot be subtracted to reveal anything.
- **Attack your own release.** Take `data/out/publish/` alone, and try to recover any hidden value, using the totals, the months around it and the generalised extract. Then change `release.py` back to hiding districts only in the months they fail, and try again ([Part 10](../10-releasing-aggregates/#consistent-suppression-the-same-districts-every-month)).
- **Add a quality check.** Count adults with blood pressure readings in the hypertension range but no hypertension diagnosis. Is that a data quality problem, or an indicator of undiagnosed hypertension? Decide what its action should be.
- **Swap the engine.** Load the Parquet views into PostgreSQL and run the model SQL there. Which statements need changing?

## Sources

- The capstone code, run in December 2026 with Synthea v4.0.0, DuckDB 2.0.1, fhirpathpy 3.0.3 and pysof 0.2.13, and the SQL-on-FHIR test suite at commit 7fba790 of github.com/FHIR/sql-on-fhir.js.
- Synthea, *Synthetic Patient Population Simulator*, v4.0.0 ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)); Walonoski J, et al. Synthea: an approach, method, and software mechanism for generating synthetic patients and the synthetic electronic health care record. *JAMIA* 2018;25(3):230–238. doi:10.1093/jamia/ocx079.
- *SQL on FHIR* 2.0.0, published at sql-on-fhir.org ([sql-on-fhir.org/ig/2.0.0](https://sql-on-fhir.org/ig/2.0.0/)).
- HL7, FHIR Bulk Data Access ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/)).
- Sources for each step are listed in its chapter.

---
title: "Capstone: from records to a published table"
description: "The whole pipeline end to end on synthetic data: generate patients with Synthea, flatten them with SQL-on-FHIR views, model cohorts and two indicators by district and month, check data quality on clean and faulty data, write a pseudonymised and a generalised extract, publish suppressed tables, and check every output in CI."
sidebar:
  order: 11
  label: "11. Capstone"
---

This part runs everything in the guide as one pipeline, from simulated health records to tables meant for publication. You have met each step in its own part; here they run together, in order, and a final check confirms the outputs are exactly what they should be.

The pipeline answers two questions, by district and month for January to November 2026:

- **MCV1 coverage**: what share of children aged 12 to 23 months have had a first dose of measles-containing vaccine?
- **Hypertension control**: what share of adults with hypertension had their most recent blood pressure below 140/90?

And it produces what different people need: indicator tables for the programme, quality reports for the data team, a pseudonymised extract for a researcher, a generalised extract for wider sharing, and suppressed tables for publication.

The code is in [examples/analytics](https://github.com/samhq/guides/tree/main/examples/analytics) (MIT licence). It needs Python 3.11 or later with the packages in `requirements.txt`, and Java 17 or later for Synthea; [How to use this guide](../#setting-up) has the details. Everything shown here was run in December 2026 with Synthea v4.0.0, DuckDB 2.0.1, fhirpathpy 3.0.3 and pysof 0.2.13.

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

`run.py` runs the steps below in order and stops if one fails. From scratch it took between 10 and 15 minutes on a two-core machine, most of it Synthea; `python3 run.py --skip-generate` reuses the generated data and took two to three minutes.

| Path | What it is | Part |
|---|---|---|
| `generate.py` | Downloads Synthea and generates the two populations | [Part 2](../from-records-to-tables/) |
| `views/*.json`, `viewrun.py`, `load.py` | SQL-on-FHIR views, a small runner, and the loader to Parquet | [Part 3](../sql-on-fhir/) |
| `models/*.sql`, `build.py` | Staging, periods, cohorts and indicators in DuckDB | [Part 4](../modelling/) |
| `measures/mcv1.json`, `snippets/` | The FHIR `Measure`, and the MeasureReport and DHIS2 examples | [Part 6](../indicators/) |
| `quality.py`, `make_faulty.py` | Quality checks, and a copy of the data with known faults | [Part 7](../data-quality/) |
| `deidentify.py` | The two extracts | [Part 9](../de-identification/) |
| `release.py` | The suppressed tables | [Part 10](../releasing-aggregates/) |
| `verify.py`, `expected/`, `tests/` | Output checks and tests, run in CI | this part |

## Step 1: Generate the records

`generate.py` downloads the Synthea v4.0.0 release (about 200 MB, once) and runs it twice: 3,000 children aged 0 to 5 with seed 2026, asking for `Patient` and `Immunization` resources, and 1,500 adults aged 18 to 85 with seed 1800, asking for `Patient`, `Condition` and `Observation` with three years of history. Synthea always writes `Encounter` resources as well (146 MB of them here), which the pipeline ignores; in all, about 690 MB of NDJSON. Synthea counts living people, so it replaces anyone who dies during the simulation and keeps the dead in the output too: the run gives 3,010 children and 1,761 adults.

Two settings make the data reproducible. Fixed seeds, together with a fixed reference date (`-r 20261201 -e 20261201`), give the same people with the same histories on every run. And `TZ=UTC` stops dates from shifting with the machine's time zone, a trap [Part 1](../why-health-data-is-hard/#everything-happens-in-time) describes. The order of lines in the output files still varies between runs, so every later step sorts what it writes.

## Step 2: Flatten them with views

`load.py` runs the four ViewDefinitions over the NDJSON files and writes one sorted Parquet file per view:

```text
$ python3 load.py
patient            4771 rows      14.9 MB of NDJSON ->  0.21 MB of Parquet
immunization      66462 rows      47.6 MB of NDJSON ->  1.85 MB of Parquet
condition         39680 rows      39.6 MB of NDJSON ->  1.38 MB of Parquet
blood_pressure    10087 rows     438.7 MB of NDJSON ->  0.41 MB of Parquet
```

About 540 MB of records become under 4 MB of tables, because the views take only the columns the indicators need ([Part 8](../privacy-principles/#minimisation)). The blood pressure view reads every `Observation` and keeps only blood pressure panels, one row each with systolic and diastolic side by side.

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

```bash
python3 quality.py
```

<!-- check-output dir=examples/analytics run="python3 quality.py" -->
```text
...
consistency   blood pressure readings out of range                           11   10087   0.11  warn
outliers      district-months with an outlying number of immunizations        4     121   3.31  warn

0 stopping, 2 warnings, 6 ok, 1 with nothing to check.
```

The 11 out-of-range readings are the ones staging will exclude; the 4 outliers are ordinary month-to-month variation, which is why outliers warn and do not stop ([Part 7](../data-quality/#outliers)). The check with nothing to check is timeliness: Synthea records no entry dates, so `quality.py` reports `n/a` rather than claiming a pass ([Part 7](../data-quality/#run-on-clean-data)).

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

`quality.py` exits with an error, and `run.py` treats that as success: a pipeline whose checks pass on broken data is the failure. Testing the checks against faults you planted is the only way to know they work. (Compare the outlier lists, as [Part 7](../data-quality/#outliers) does: two genuine flags from the clean run are masked by the faults.)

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

The three layers of [Part 4](../modelling/#three-layers) are visible in the names. Staging keeps completed measles doses only, final, amended or corrected blood pressure readings within plausible limits (11 readings fall out), and attaches each patient's district through `geography.csv`. The cohorts have one row per person per month: a child appears in each month they are 12 to 23 months old, an adult in each month their hypertension is active. The indicator tables count them, for every one of 14 districts in every one of 11 months, with zeros where nobody qualified.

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

For November 2026, 476 of 570 children aged 12 to 23 months had MCV1 (83.5%), and 311 of 433 adults with hypertension and a reading in the past year were controlled (71.8%). District figures are in `data/out/indicator_mcv1.csv` and `indicator_hypertension.csv`; [Part 6](../indicators/#aggregating-by-place-and-period) shows why the state figure is the sum of counts and not the average of district percentages.

### Querying the database yourself

`build.py` leaves every table in one DuckDB file, `data/analytics.duckdb`. The workbench has DuckDB's Python package but not its command-line program, so query it from Python, opening the file read-only so that a query can never change it and can run while nothing else is writing: [How to use this guide](../#setting-up) has the three lines. Run them with `python3` from `examples/analytics`, or type them into `python3` itself; `con.sql("SHOW TABLES")` lists the tables. `con.sql(...)` prints as a table; add `.fetchall()` for Python values, or `.df()` for a pandas data frame if pandas is installed. The tables are those of [Part 4](../modelling/): `stg_*` (staging), `cohort_mcv1` and `cohort_hypertension` (one row per person and month), `indicator_*` (counts by district and month). The views from Step 2 are not in the file: they are Parquet files in `data/views/`, which DuckDB reads directly, as in `SELECT count(*) FROM read_parquet('data/views/immunization.parquet')`. (The `v_immunization` and `v_patient` names in [Part 7](../data-quality/#the-checks) exist only inside `quality.py`, which creates them over those files.)

### Results in standard formats

Two snippets turn the November MCV1 results into standard formats:

```bash
python3 snippets/measure_report.py
python3 snippets/dhis2_payload.py
```

```text
wrote data/out/measurereport_mcv1_2026-11.json: 14 strata
wrote data/out/datavalueset_mcv1_2026-11.json: 28 data values
```

`measure_report.py` also prints a summary of its counts, and `dhis2_payload.py` the start of the JSON it wrote.

- `measure_report.py` writes a FHIR `MeasureReport` with a stratum per district, for systems that exchange indicator results as FHIR. Its measure score is 0.8351, the state's 83.5% ([Part 6](../indicators/#indicators-as-fhir-measures)).
- `dhis2_payload.py` writes a DHIS2 `dataValueSet` with the numerator and denominator as two data elements for each of the 14 districts, ready to send to an HMIS ([Part 6](../indicators/#reporting-to-an-hmis)).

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

The pseudonymised extract keeps keyed-hash pseudonyms and shifted dates. Someone who knows a child's details can still narrow it to a few rows, and to one row for 13% of children: it is personal data, for a named researcher under an agreement. The generalised extract has no dates, pseudonyms or place; it passes k-anonymity and l-diversity only once it is reduced to sex and an outcome band, which says something about how little record-level data can be shared widely for a population this small. [Part 9](../de-identification/) explains each choice, including why place is left out entirely.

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

A district-month fails if fewer than five people are in the numerator or fewer than five are not. A district that fails in any month is hidden in every month, so its values cannot be read off a neighbouring month; and the hidden districts of each month, worked out together from the total, must pass the same test. Adults with no reading are left out of the published hypertension table, because even their state total is too small in most months. In November, MCV1 is published for 6 of 14 districts and hypertension control for 9. The script also writes `bad_example_rounded_mcv1.csv`, outside `publish/`: a deliberately naive rounded table that [Part 10](../releasing-aggregates/#rounding-and-how-it-fails) takes apart.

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

The pseudonymised extract is not compared, because it depends on the key. A passing `verify.py` says the outputs are the expected ones; it does not say they are safe. Two rounds of review tried to recover hidden values and found the leaks [Part 10](../releasing-aggregates/#a-release-checklist) describes, now fixed. That kind of check is never finished: repeat it whenever the outputs change.

The site's CI runs the whole thing on every change: it generates the data from scratch, runs the pipeline, and then `verify.py`, the model tests, the official view tests and the runner comparison. If a new version of a library changed a single count, the build would fail before the guide went out with a wrong number in it. When you change a model on purpose, check the differences by hand, then run `python3 verify.py --update` to accept them.

## From synthetic to real data

The structure carries over; the inputs and the stakes change.

- **Records.** Replace `generate.py` with an export from your system: a FHIR server's bulk export (`$export`) produces the same NDJSON layout. If your source is not FHIR, write staging models directly on its tables, and keep the layers above unchanged.
- **Places.** Replace `geography.csv` with your own mapping from addresses or facilities to districts, and the district list with your own.
- **Rules.** Check the indicator definitions against your national guidelines: the vaccine codes, the age window, the blood pressure threshold.
- **Keys and thresholds.** Generate a real pseudonymisation key, kept by a custodian. Take the suppression threshold and the k from your disclosure policy.
- **Governance.** Before any real record flows: the purpose, approvals, agreements and controls of [Part 8](../privacy-principles/#a-checklist-for-any-new-pipeline). The synthetic data let you make mistakes freely; real data does not.

## Cleaning up

Everything the guide writes is in `examples/analytics/data/`, which git ignores: the Synthea download, the generated records and their faulty copy, the views, the database and the outputs, plus the SQL on FHIR test suite, the OMOP samples and results of Parts [12](../omop-tables/) to [15](../omop-cohorts/) and the model files of [Part 16](../machine-learning/). After all of them it held about 1.6 GB. The whole folder is safe to delete whenever you have finished; `python3 run.py` makes it again. The guide starts no servers, so there is nothing else to stop: `docker compose down`, in the repository's `workbench` folder, stops the workbench's tools container when you no longer need it.

## Things to try

1. **Add MCV2.** Write a query for the second dose on 30 November 2026: of the children alive on that day, how many have two measles-containing doses, given at or after 9 months of age and at least 28 days apart? Use `stg_patient` and `stg_measles_dose` in `data/analytics.duckdb` ([How to use this guide](../#setting-up) shows how to open it). Try the age group 24 to 35 months first, then 48 to 59 months.

   <details><summary>What you should see</summary>

   For 24 to 35 months: 0 of 646. Not a bug: Synthea follows the US schedule, which gives the second MMR dose at 4 to 6 years, so no child that young has one. For 48 to 59 months: 52 of 615 (8.5%), the children who have just had it. An indicator copied from one country's schedule gives nonsense on another's: the age group has to follow the schedule. The SMART Guidelines guide meets the same point when a country adapts WHO's MCV2 indicator ([country adaptation](../../smart/country-adaptation/)).

   `python3 snippets/capstone_exercises.py` prints the answers to this exercise and the next two, and holds the queries.

   </details>

2. **Stratify by sex.** From `cohort_mcv1`, count the district-month-sex cells and how many fail the release rule (fewer than 5 vaccinated, or fewer than 5 not vaccinated). Compare with the same count for districts alone, from `indicator_mcv1`.

   <details><summary>What you should see</summary>

   291 cells by district, month and sex, of which 173 fail; by district and month alone, 56 of 154 fail. Every new stratifier divides the counts and multiplies the cells to hide. And publishing both tables would let a reader subtract one sex from the total ([Part 10](../releasing-aggregates/#differencing)), so the by-sex table needs its own consistent and secondary suppression.

   </details>

3. **Look for undiagnosed hypertension.** Count adults aged 18 to 85, alive on 30 November 2026, whose most recent blood pressure reading in the 12 months to that day was 140 systolic or 90 diastolic or higher; then how many of them have no essential hypertension in `stg_hypertension`.

   <details><summary>What you should see</summary>

   220 adults with a high latest reading, 98 of them with no diagnosis. One high reading is not a diagnosis, so this is not a data quality fault: it is a list for a clinic to follow up, or a care-gap indicator of its own. As a quality check it would at most warn.

   </details>

4. **Raise the threshold.** [Part 10](../releasing-aggregates/#things-to-try) has the exercise: set `THRESHOLD = 11` in `release.py` and see how little of the table survives. Undo it with `git checkout release.py`.

   <details><summary>What you should see</summary>

   13 of 14 districts hidden all year for MCV1, 12 of 14 for hypertension. The next step for a real release would be pooling small districts into regions, or reporting by quarter, and checking that a pooled row cannot be subtracted from the total.

   </details>

5. **Run everything again from nothing.** Delete `data/` and run `python3 run.py && python3 verify.py`.

   <details><summary>What you should see</summary>

   About 10 to 15 minutes later, `All 8 outputs match.`: Synthea with fixed seeds produces the same people every time, so every count in this guide is reproducible on any machine. That is what CI checks on every change.

   </details>

## Sources

- The capstone code, run in December 2026 with Synthea v4.0.0, DuckDB 2.0.1, fhirpathpy 3.0.3 and pysof 0.2.13, and the SQL-on-FHIR test suite at commit 7fba790 of github.com/FHIR/sql-on-fhir.js.
- Synthea, *Synthetic Patient Population Simulator*, v4.0.0 ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)); Walonoski J, et al. Synthea: an approach, method, and software mechanism for generating synthetic patients and the synthetic electronic health care record. *JAMIA* 2018;25(3):230–238. doi:10.1093/jamia/ocx079.
- *SQL on FHIR* 2.0.0, published at sql-on-fhir.org ([sql-on-fhir.org/ig/2.0.0](https://sql-on-fhir.org/ig/2.0.0/)).
- HL7, FHIR Bulk Data Access ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/)).
- Sources for each step are listed in its part.

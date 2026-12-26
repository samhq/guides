---
title: "How to use this guide"
description: "This guide takes you from “I can write SQL” to “I can turn health records into trustworthy tables and indicators, check their quality, and share results without exposing patients.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “I can write SQL” to “I can design a pipeline that turns health records into trustworthy tables and indicators, check their quality, and share the results without exposing patients.” It assumes you can write basic SQL: `SELECT`, `JOIN`, `GROUP BY`; [Part 16](./machine-learning/), on prediction models, also asks you to read and write a little Python. It assumes nothing about health analytics, and you do not need to know FHIR, CQL or DHIS2. Where a part touches them, it explains just enough in place and links to the other guides on this site.

By the end you will be able to:

- Explain what makes health records hard to analyse: nesting, codes, time, missing data, duplicates, and records spread across systems.
- Design the path from records to tables: extract, load and transform, incremental updates, files or databases, Parquet, and which engine to use.
- Flatten FHIR data with **SQL-on-FHIR ViewDefinitions**, and know what views can and cannot do.
- Model data in layers, from views to patient-level cohorts to aggregate indicators, with time windows, reporting periods and tests.
- Explain what the **OMOP Common Data Model** and the OHDSI tools are for, and how they differ from FHIR; query OMOP tables and vocabularies, convert FHIR data to OMOP with a mapping report, and define cohorts the way OHDSI does.
- Define an indicator precisely (numerator, denominator, stratifiers), express it as a FHIR `Measure`, aggregate it by place and period, and report it to a health management information system such as DHIS2.
- Check data quality with the dimensions WHO uses, and build the checks into a pipeline so bad data stops it.
- Apply privacy principles (identifiers and quasi-identifiers, purpose, minimisation, governance) and find your way around the main legal frameworks.
- Pseudonymise and de-identify data, measure re-identification risk with k-anonymity, and explain what differential privacy offers.
- Publish aggregate tables safely, with small-cell suppression, secondary suppression and rounding.
- Train a prediction model on the pipeline's tables and test it before it reaches a clinician: for leaks, against a simple rule, for calibration, in subgroups, for drift and for what it remembers; and deliver its result as a FHIR `RiskAssessment` and a CDS Hooks card.

## How the guide is organised

[Part 1](./why-health-data-is-hard/) shows why health data is hard to analyse. [Part 2](./from-records-to-tables/) gets records into tables, and [Part 3](./sql-on-fhir/) does it the standard way for FHIR, with SQL-on-FHIR views. [Part 4](./modelling/) builds cohorts and indicators on top, and [Part 5](./research-data-models/) looks at OMOP, the model research networks use. [Part 6](./indicators/) is about indicators themselves, and [Part 7](./data-quality/) about checking the data behind them. Parts [8](./privacy-principles/), [9](./de-identification/) and [10](./releasing-aggregates/) cover privacy: the principles, de-identifying records, and publishing aggregates. [Part 11](./capstone/), the **capstone**, puts it all together: one pipeline, from simulated records to tables you could publish, whose code the earlier parts build piece by piece. Parts [12](./omop-tables/) to [15](./omop-cohorts/), **OMOP in depth**, are optional and come after it: they query real OMOP sample databases, convert the capstone's records to OMOP, and define cohorts and run quality checks the way OHDSI does. [Part 16](./machine-learning/), also after the capstone, trains a prediction model on the capstone's tables and tests it the way a model must be tested before it reaches a clinician: for leaks, against a simple rule, for calibration, in subgroups, for drift and for what it remembers about its training patients.

If you only have an afternoon, read Parts 1, 4, 7 and 10, then run the capstone.

## The running examples

Everything uses **synthetic data**: records of people who never existed, made by [Synthea](https://synthetichealth.github.io/synthea/), an open-source patient simulator. Synthea's data is in the public domain and contains no real person, so you can explore it freely, share it and make mistakes with it. Real health data needs the care described in Parts 8 to 10 from the first day.

Two indicators run through the guide:

**Measles vaccination coverage.** The share of children aged 12 to 23 months who have had their first dose of measles-containing vaccine (MCV1), by district and month. Measles is also the running example of the [DHIS2](../dhis2/), [WHO SMART Guidelines](../smart/) and [clinical terminologies](../terminology/) guides, so you can see the same vaccine measured in three different ways: as doses given against a population estimate (DHIS2), as WHO's indicator IMMZ.IND.12 (SMART Guidelines), and here as coverage in a cohort of children. [Part 6](./indicators/#one-vaccine-three-definitions) compares the three definitions.

**Hypertension control.** The share of adults with high blood pressure whose most recent reading was below 140/90 mmHg. It brings in diagnoses, measurements, and a look-back window.

The synthetic people live in Massachusetts, because Synthea's population data is American. Its 14 counties play the part of **districts**. Nothing in the guide depends on the country: replace the counties with your own districts and the methods are the same.

### FHIR in a few lines

The records arrive as **FHIR** resources, the standard most new health systems use to exchange data. You do not need to know FHIR to follow the guide, but these words come up from [Part 1](./why-health-data-is-hard/) on (the site's [FHIR primer](../fhir-primer/) has more):

- A **resource** is one record of one kind: a `Patient`, an `Immunization`, an `Observation` (a measurement such as a blood pressure), a `Condition` (a diagnosis). Each has an `id`, and records point to each other by reference, such as `"patient": {"reference": "Patient/123"}`.
- A **CodeableConcept** is how FHIR stores a coded value: a list of `coding`s, each with a `system` (the code list's web address) and a `code`, plus optional text. One vaccine can carry several codings from different code lists.
- **Choice elements** end in their type: an immunization's date is `occurrenceDateTime` in the JSON, which FHIRPath, the path language of [Part 3](./sql-on-fhir/), reads as `occurrence.ofType(dateTime)`.

### Code lists used in this guide

- **CVX**: the US list of vaccine codes. `03` is MMR (measles, mumps and rubella vaccine).
- **SNOMED CT**: a clinical terminology for diagnoses, findings and procedures. `59621000` is essential hypertension.
- **LOINC**: codes for laboratory tests and measurements. `85354-9` is a blood pressure panel, with systolic (`8480-6`) and diastolic (`8462-4`) parts.

The [clinical terminologies guide](../terminology/) explains each code system, and their licences, in depth.

### Clinical words

- **MCV1**: the first dose of measles-containing vaccine, usually given at 9 or 12 months of age depending on the country's schedule.
- **Systolic and diastolic**: the two numbers of a blood pressure reading, at the heartbeat and between beats, in millimetres of mercury (mmHg). "Below 140/90" means systolic below 140 *and* diastolic below 90.
- **Essential hypertension**: high blood pressure with no single identified cause, the common kind.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose up -d` in the repository's `workbench` folder), or in your browser with GitHub Codespaces.
:::

You need:

- **Python 3.11 or later**, with the packages pinned in `examples/analytics/requirements.txt`: DuckDB, fhirpathpy and pysof for the pipeline, and scikit-learn, SciPy, NumPy and `fhir.resources` for [Part 16](./machine-learning/). The commands below install them.
- **Java 17 or later**, to run Synthea. Synthea's README asks for JDK 17 or newer.
- About 2 GB of disk space for the generated data.

Clone the repository and generate the data:

```bash
git clone https://github.com/samhq/guides.git
cd guides/examples/analytics
pip install -r requirements.txt
python3 generate.py
```

`generate.py` downloads Synthea v4.0.0 (about 200 MB, once) and generates two populations, asking for 3,000 children aged 0 to 5 and 1,500 adults aged 18 to 85, with fixed random seeds. Synthea counts living people: anyone who dies during the simulation is replaced by a new person, and the dead stay in the output, so the files hold 3,010 children and 1,761 adults (4,771 people). It takes a few minutes. The records are written as **NDJSON**: one FHIR resource, as JSON, per line. You will also find an `Encounter.ndjson` beside the files asked for: Synthea always writes visits, and the pipeline ignores them. The CQL comparison in [Part 6](./indicators/#the-same-indicator-in-sql-and-in-cql) also needs Node.js 22 or later and the CQL packages (`npm ci` in `examples/cql`); the workbench has both.

Then run the rest of the pipeline once, so that every table the parts query exists (the flattened views in `data/views/`, the models in `data/analytics.duckdb`, the outputs in `data/out/`):

```bash
python3 run.py --skip-generate
```

It takes two to three minutes on a two-core machine. [Part 11](./capstone/) explains each step.

Then try a first query. DuckDB reads the NDJSON files directly:

```python
import duckdb
duckdb.sql("""
    SELECT j->>'$.vaccineCode.coding[0].display' AS vaccine, count(*) AS doses
    FROM read_ndjson_objects('data/synthea/children/fhir/Immunization.ndjson') AS t(j)
    GROUP BY vaccine ORDER BY doses DESC LIMIT 5
""").show()
```

```text
┌────────────────────────────────┬───────┐
│            vaccine             │ doses │
│            varchar             │ int64 │
├────────────────────────────────┼───────┤
│ Pneumococcal conjugate PCV 13  │ 10546 │
│ DTaP                           │ 10456 │
│ Hep B, adolescent or pediatric │  8570 │
│ IPV                            │  8280 │
│ Hib (PRP-OMP)                  │  7937 │
└────────────────────────────────┴───────┘
```

Each row of the file is a whole FHIR `Immunization` resource, and `->>` pulls one value out of it by its JSON path. [Part 2](./from-records-to-tables/) explains why you usually flatten the records into tables first, instead of querying JSON like this.

That query reads a file, so it needs no database: `duckdb.sql(...)` runs it. From [Part 4](./modelling/) on, many SQL blocks query the tables the pipeline built (`stg_patient`, `cohort_mcv1`, `indicator_mcv1` and so on), which live in one DuckDB file. To run such a block, open that file read-only, so that nothing you type can change it, and pass the SQL to `con.sql(...)`:

```python
import duckdb
con = duckdb.connect("data/analytics.duckdb", read_only=True)
print(con.sql("SELECT * FROM indicator_mcv1 WHERE period = '2026-11' ORDER BY district"))
```

Run it with `python3` from `examples/analytics`. The capstone's [Querying the database yourself](./capstone/#querying-the-database-yourself) says which tables the file holds.

## Conventions

- **Versions.** Everything here was run in December 2026 with DuckDB 2.0.1, Synthea v4.0.0, fhirpathpy 3.0.3 and pysof 0.2.13, and [Part 16](./machine-learning/) with scikit-learn 1.10.0, SciPy 1.18.1, NumPy 2.5.5 and `fhir.resources` 8.4.0. SQL-on-FHIR examples follow version 2.0.0 of the specification, and [Part 3](./sql-on-fhir/) notes what changes in the 3.0.0 ballot. Your numbers will match the guide's exactly if you use the same versions and set DuckDB's time zone to UTC (`SET TimeZone = 'UTC';`) before any query on dates: the capstone checks its outputs on every change, in continuous integration (CI).
- **Unsuppressed numbers, on purpose.** The parts quote exact counts for small districts, including some that [Part 10](./releasing-aggregates/) then hides. That is safe only because the data is synthetic. With real data, those numbers would stay inside the controlled setting.
- **SQL** is DuckDB's dialect, which is close to PostgreSQL's. Where another engine differs in a way that matters, the text says so.
- **Not legal advice.** [Part 8](./privacy-principles/) describes the main privacy laws so you can find your way around them. What applies to your data is a question for your organisation's data protection officer or lawyer.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all.

## Where this guide fits

This guide is part of the “New to all of it”, “Public health programmes” and “Data analysis and research” [learning paths](../#learning-paths) on the home page. In “New to all of it” it comes last, after the [WHO SMART Guidelines guide](../smart/).

## Sources

- Synthea, *Synthetic Patient Population Simulator*, README: Java requirement and licence ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)); release v4.0.0 ([github.com](https://github.com/synthetichealth/synthea/releases/tag/v4.0.0)); data licence on the Synthea wiki ([github.com](https://github.com/synthetichealth/synthea/wiki/DPG)).
- DuckDB, *Announcing DuckDB 2.0.1 LTS*, 20 November 2026 ([duckdb.org](https://duckdb.org/2026/11/20/announcing-duckdb-201)); JSON functions ([duckdb.org/docs](https://duckdb.org/docs/stable/data/json/overview)).
- *SQL on FHIR* 2.0.0, published at sql-on-fhir.org ([sql-on-fhir.org](https://sql-on-fhir.org/ig/2.0.0/)).

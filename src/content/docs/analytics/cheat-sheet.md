---
title: "Cheat sheet"
description: "Cheat sheet for the health data analytics and privacy guide: pipeline layers, ViewDefinition keys, DuckDB patterns, indicator definitions, data quality checks, privacy terms, de-identification techniques and release rules."
sidebar:
  order: 21
  label: "Cheat sheet"
---

Checked in December 2026 with DuckDB 2.0.1, SQL on FHIR 2.0.0, Synthea v4.0.0, fhirpathpy 3.0.3 and pysof 0.2.13.

## The pipeline

| Layer | Grain | Holds | Part |
|---|---|---|---|
| Raw | As received | NDJSON or source tables, never edited | [2](../from-records-to-tables/) |
| Views | One row per resource (or per repeated element) | Flat columns chosen by ViewDefinitions | [3](../sql-on-fhir/) |
| Staging | One clean row per thing | Types, codes, filters, places attached | [4](../modelling/#staging-one-clean-row-per-thing) |
| Cohorts | One row per person per period | Who is in the denominator and numerator | [4](../modelling/#cohorts-one-row-per-person-per-period) |
| Indicators | One row per place per period | Numerator, denominator; percentage last | [4](../modelling/#indicators-counts-by-place-and-period), [6](../indicators/) |
| Releases | As published | Suppressed or generalised outputs | [9](../de-identification/), [10](../releasing-aggregates/) |

Quality checks run on the views, before the models; a `stop` check fails the pipeline ([Part 7](../data-quality/#building-checks-into-a-pipeline)).

## ViewDefinition keys (SQL on FHIR 2.0.0)

| Key | Does |
|---|---|
| `resource` | The FHIR resource type the view reads |
| `select[].column[]` | Columns: `name`, `path` (FHIRPath), optional `type`, `collection` |
| `where[].path` | Keep only resources where the FHIRPath is true |
| `forEach` | One row per item of a repeated element; resources with none are dropped |
| `forEachOrNull` | Like `forEach`, but keeps a row of nulls when there are none |
| `unionAll` | Stack rows from several selects with the same columns |
| `constant` | Named values used in paths as `%name` |
| `getResourceKey()` | A key for this resource, for joins |
| `getReferenceKey(Type)` | The key of the resource a reference points to |

Views cannot join, sort, aggregate or limit: that happens in SQL afterwards ([Part 3](../sql-on-fhir/#what-views-cannot-do)).

## DuckDB patterns

```sql
-- read NDJSON or Parquet directly
SELECT count(*) FROM read_json('data/synthea/children/fhir/Immunization.ndjson');
SELECT * FROM 'data/views/immunization.parquet' LIMIT 5;

-- set the time zone before any date arithmetic on timestamps
SET TimeZone = 'UTC';

-- conditional counts
count(*) FILTER (WHERE has_mcv1)

-- latest reading per person, ties broken deterministically
row_number() OVER (PARTITION BY period, patient_id ORDER BY measured_at DESC, observation_id)

-- every place in every period, even with no data
FROM period CROSS JOIN district LEFT JOIN cohort USING (...)

-- upsert a new batch; never let an older copy overwrite a newer one
MERGE INTO raw_resource AS t USING batch AS s
  ON t.resource_type = s.resource_type AND t.id = s.id
WHEN MATCHED AND s.last_updated > t.last_updated THEN UPDATE
  SET last_updated = s.last_updated, resource = s.resource
WHEN NOT MATCHED THEN INSERT VALUES (s.resource_type, s.id, s.last_updated, s.resource);

-- write a sorted Parquet file
COPY (SELECT * FROM v ORDER BY ALL) TO 'out.parquet' (FORMAT parquet);
```

## Defining an indicator

| Part of the definition | MCV1 coverage | Hypertension control |
|---|---|---|
| Denominator | Children aged 12–23 months at the end of the month, alive | Adults 18–85 with active hypertension and a reading in the past 12 months |
| Numerator | With a measles-containing dose at ≥ 9 months, on or before month end | Most recent reading < 140 systolic and < 90 diastolic |
| Exclusions | Doses not completed (`entered-in-error`, `not-done`) | Readings not final, or implausible |
| Stratifiers | District (by month) | District (by month) |
| Reported alongside | | Adults with no reading in the window |
| Attribution | Residence | Residence |

Aggregate counts, then divide. Never average percentages ([Part 6](../indicators/#aggregating-by-place-and-period)).

## Data quality checks

| Dimension | Example check | Typical action |
|---|---|---|
| Completeness | Every district-month has data | stop |
| Completeness | Required fields filled (birth date, place) | warn |
| Timeliness | Recorded within 30 days of the event | warn |
| Consistency | No events before birth or after death | stop |
| Consistency | No duplicates (same person, event and day, ignoring ids) | stop |
| Consistency | Measurements within plausible ranges | warn, and exclude |
| Outliers | Modified z-score above 3.5 | warn, and investigate |
| External | Denominators against census projections | report |

Test the checks on data with faults you planted ([Part 7](../data-quality/#run-on-data-with-known-faults)).

## Privacy terms

| Kind of field | Examples | Treatment |
|---|---|---|
| Direct identifier | Name, ID number, phone, address, record number | Never extract; replace ids with keyed pseudonyms |
| Quasi-identifier | Birth date, sex, place, event dates, rare conditions | Generalise, shift, measure k |
| Sensitive attribute | Diagnoses, results, treatments | Check attribute disclosure: at least two outcomes in each group (l-diversity) |
| Free text | Notes, comments | Leave out |

| Framework | Key points | Part |
|---|---|---|
| GDPR (EU) | Health is special category data; pseudonymised data usually still personal; anonymous data out of scope | [8](../privacy-principles/#gdpr-european-union) |
| HIPAA (US) | Safe Harbor (18 identifiers) or Expert Determination; limited data set under agreement | [8](../privacy-principles/#hipaa-united-states) |
| No comprehensive law | Health laws, ethics review (CIOMS), national policy, agreements | [8](../privacy-principles/#other-countries) |

Not legal advice: ask your data protection officer, ethics committee or lawyer.

## De-identification techniques

| Technique | Protects against | Watch for | Part |
|---|---|---|---|
| Keyed hash (HMAC) | Rebuilding pseudonyms from known ids | Key management; key scope decides linkability | [9](../de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt) |
| Plain hash | Nothing, for guessable ids | Never use for identifiers | [9](../de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt) |
| Date shifting | Exact date matching | Breaks calendar analysis; a window and the exact intervals are still clues | [9](../de-identification/#date-shifting) |
| Generalisation | Linking on detailed quasi-identifiers | Loss of detail, especially in small populations | [9](../de-identification/#generalisation-and-suppression) |
| Local suppression | Rare combinations | Bias if the removed rows differ; totals elsewhere can reveal what was removed | [9](../de-identification/#generalisation-and-suppression) |
| k-anonymity | Identity disclosure | Measure over every released column; attribute disclosure; other releases | [9](../de-identification/#what-k-anonymity-does-not-protect) |
| Differential privacy | Any attacker, given a budget | Noise swamps small counts; use a vetted library | [9](../de-identification/#differential-privacy-in-outline) |

## Release rules for tables

1. Hide a cell if the count **or its complement** is below the threshold; hide its percentage too. Apply the test to every count column.
2. Hide a place in **every period** if it fails in any, or pool it into a published group.
3. Check the **sum of hidden cells** that each total reveals, and hide more until it passes.
4. If rounding, derive **everything** from rounded counts; never print exact percentages beside them.
5. Publish **every** place and period, so absent rows reveal nothing.
6. Check **all published outputs together**, tables and extracts, for differencing: filters, periods, geographies.
7. Suppress **in the pipeline**, never in the dashboard's display layer; publish from one release folder only.
8. Have someone else **try to recover** a hidden value before anything leaves.

CMS rule, for reference: no cell from 1 to 10, and none derivable; 0 is allowed ([Part 10](../releasing-aggregates/#primary-suppression)).

## OMOP patterns

| Task | SQL pattern |
|---|---|
| Name of a concept | `join concept c on c.concept_id = t.condition_concept_id` |
| Source code to standard concept | `concept` (source) → `concept_relationship` where `relationship_id = 'Maps to'` → `concept` (target, `standard_concept = 'S'`) |
| A concept and its descendants | `where condition_concept_id in (select descendant_concept_id from concept_ancestor where ancestor_concept_id = 192671)` |
| Drug products to an ingredient | `join concept_ancestor ca on ca.descendant_concept_id = drug_concept_id` and the ingredient as `ancestor_concept_id`; or use `drug_era` |
| Records inside observation | `exists (select 1 from observation_period op where op.person_id = t.person_id and t.event_date between op.observation_period_start_date and op.observation_period_end_date)` |
| New users | first era of the drug, with at least 365 days of observation before it |
| Incidence rate | people with a new outcome ÷ person-years at risk (ending at the first outcome) × 1,000 |

Code columns: `_concept_id` is the standard concept, for analysis; `_source_concept_id` the source code's own concept; `_source_value` the code as written. `0` means no matching concept. Records go to the table of their standard concept's **domain** ([Part 12](../omop-tables/), [Part 13](../omop-vocabularies/)).

An ETL report shows rows per table, mapping rates **by records**, the top unmapped codes and every source row left out ([Part 14](../omop-etl/#the-report)).

## The capstone in a few commands

```bash
cd examples/analytics
pip install -r requirements.txt
python3 run.py                      # generate, load, build, check, de-identify, release
python3 verify.py                   # compare outputs with expected/
python3 tests/test_models.py        # model edge cases
python3 omop/run.py                 # OMOP in depth: samples, queries, ETL and checks
python3 omop/verify.py              # compare OMOP outputs with omop/expected/
python3 ml/train.py                 # Part 16: train, evaluate and package a prediction model
python3 ml/subgroups.py             # Part 16: events and performance by sex and age band
```

## Evaluating a prediction model

| Question | Check | In Part 16 |
|---|---|---|
| Did it see the future? | Every feature from a query that takes the index date and cannot see past it | `ml/features.py` |
| Is the test honest? | Train on one period, test on a later one; split by person, never by row | step 3 |
| Is it worth it? | Beat the simplest rule a clinician would use | step 4 |
| Does it rank well? | AUROC (0.5 chance, 1 perfect) | step 4 |
| Are its numbers true? | Predicted against observed, by fifth of risk; Brier score | step 5 |
| Does it work for everyone? | AUROC and calibration in each group that matters, with the number of events | step 6, `ml/subgroups.py` |
| Will it keep working? | Monthly: mean predicted against observed, PSI of each feature | step 7 |
| What does it give away? | Membership attack on held-back patients; prefer simple, regularised models | step 8 |
| How does it reach care? | `RiskAssessment` in FHIR, an `info` card in CDS Hooks, a model card | step 9 |

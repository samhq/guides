---
title: "Cohorts, characterisation and data quality"
description: "OHDSI-style cohort definitions in SQL: new users of two drugs, an outcome found through the concept hierarchy, incidence rates and a characterisation table, then data quality checks in the style of the Data Quality Dashboard on two OMOP databases."
sidebar:
  order: 15
  label: "15. Cohorts and data quality"
---

Everything OHDSI does starts with a **cohort**. This part defines cohorts on the GiBleed sample, counts an outcome in them, describes who is in them, and then checks the quality of both OMOP databases from these parts. The queries are the `cohort_*.sql` files in `examples/analytics/omop/sql/` and `omop/checks.sql`.

## What a cohort is

The Book of OHDSI defines a cohort as a set of persons who satisfy one or more inclusion criteria for a duration of time. The last words matter: a cohort is not just a list of people, it is a list of people *with dates*. Each person enters on a date and leaves on a date, and can be in the cohort more than once.

OHDSI cohorts are stored in a table with four columns:

| Column | Holds |
|---|---|
| `cohort_definition_id` | Which cohort |
| `subject_id` | The `person_id` |
| `cohort_start_date` | When this person entered |
| `cohort_end_date` | When they left |

A cohort definition has the same parts whatever tool builds it:

- **Entry event**: what puts a person in the cohort, and on what date. For example, their first prescription of a drug.
- **Inclusion criteria**: what else must be true. For example, at least a year of observation before the entry date, so "first prescription" really means first.
- **Exit**: when they leave. For example, a fixed time after entry, the end of the drug, or the end of their observation period.
- **Concept sets**: the lists of concepts that each criterion uses, and whether each includes its descendants ([Part 13](../omop-vocabularies/#the-hierarchy)).

OHDSI's web application, **ATLAS**, builds definitions from these parts without code, and generates the SQL for any OMOP database. Here they are written by hand, so you can see what that SQL does.

## New users of two drugs

In [Part 12](../omop-tables/#one-persons-records), person 597 started celecoxib and had a gastrointestinal bleed three months later. Celecoxib and diclofenac are both anti-inflammatory pain relievers. A classic question for this kind of data compares people who start one with people who start the other. The first step is two cohorts of **new users**:

```sql
create or replace temp table cohort as
with first_era as (
  select person_id, drug_concept_id, min(drug_era_start_date) as start_date
  from drug_era
  where drug_concept_id in (1118084, 1124300)   -- celecoxib, diclofenac (ingredients)
  group by person_id, drug_concept_id
)
select case f.drug_concept_id when 1118084 then 1 else 2 end as cohort_definition_id,
       f.person_id as subject_id,
       f.start_date as cohort_start_date,
       least(f.start_date + interval 365 day, op.observation_period_end_date)::date as cohort_end_date
from first_era f
join observation_period op
  on op.person_id = f.person_id
 and f.start_date between op.observation_period_start_date and op.observation_period_end_date
where datediff('day', op.observation_period_start_date, f.start_date) >= 365
  and f.person_id in (select person_id from person);
```

```text
cohort_definition_id  cohort                persons  median_days_in_cohort
                   1  celecoxib new users      1800                  365.0
                   2  diclofenac new users      830                  365.0
```

Each part of the definition is in the SQL:

- **Entry event**: the first `drug_era` of the ingredient. `drug_era` is already rolled up to ingredients, so any celecoxib product counts.
- **Inclusion**: at least 365 days of observation before entry. Without it, someone whose records begin the day they got celecoxib would count as a new user, when they may have taken it for years before the database could see them.
- **Exit**: 365 days after entry, or the end of observation if that comes first. In this sample, every prescription is a single day, so "while on the drug" would give everyone one day in the cohort. A fixed year of follow-up is a choice made for this data; a real study would define exposure from the actual days supplied.

The last line keeps only people who exist in `person`. That should never be needed. It is, in this sample, for the reason below.

## Counting an outcome

The outcome is a gastrointestinal bleed. The concept set is *Gastrointestinal hemorrhage* (`192671`) **and its descendants**, found through `concept_ancestor`, so a record of a more specific kind of bleed also counts.

Two rules make the count an incidence rate rather than a plain proportion. A person is at risk of a *first* bleed only until it happens, so each person's **time at risk** ends at the earlier of their first bleed and the end of their cohort period. And the outcome is a *new* bleed, so anyone who had one before entering the cohort is left out:

```sql
with bleed as (
  select person_id, condition_start_date
  from condition_occurrence
  where condition_concept_id in (
    select descendant_concept_id from concept_ancestor where ancestor_concept_id = 192671)
),
prior as (
  select distinct c.subject_id, c.cohort_definition_id
  from cohort c
  join bleed b on b.person_id = c.subject_id and b.condition_start_date < c.cohort_start_date
),
first_bleed as (
  select c.subject_id, c.cohort_definition_id, min(b.condition_start_date) as bleed_date
  from cohort c
  join bleed b
    on b.person_id = c.subject_id
   and b.condition_start_date between c.cohort_start_date and c.cohort_end_date
  group by c.subject_id, c.cohort_definition_id
),
at_risk as (
  select c.cohort_definition_id, c.subject_id, f.bleed_date,
         datediff('day', c.cohort_start_date, coalesce(f.bleed_date, c.cohort_end_date)) + 1 as days_at_risk
  from cohort c
  left join first_bleed f on f.subject_id = c.subject_id and f.cohort_definition_id = c.cohort_definition_id
  where not exists (select 1 from prior p
                    where p.subject_id = c.subject_id and p.cohort_definition_id = c.cohort_definition_id)
)
select case cohort_definition_id when 1 then 'celecoxib new users' else 'diclofenac new users' end as cohort,
       (select count(*) from cohort c2 where c2.cohort_definition_id = a.cohort_definition_id) - count(*)
         as excluded_prior_bleed,
       count(*) as persons,
       round(sum(days_at_risk) / 365.25, 1) as person_years_at_risk,
       count(bleed_date) as persons_with_bleed,
       round(1000 * count(bleed_date) / (sum(days_at_risk) / 365.25), 1) as bleeds_per_1000_person_years
from at_risk a
group by cohort_definition_id
order by cohort_definition_id;
```

```text
cohort                excluded_prior_bleed  persons  person_years_at_risk  persons_with_bleed  bleeds_per_1000_person_years
celecoxib new users                      0     1800                1480.6                 355                        239.8
diclofenac new users                     0      830                 714.6                 124                        173.5
```

An **incidence rate** divides the number of people with a new outcome by the **person-time** at risk: here, 355 first bleeds in 1,480.6 person-years. Person-time is the right denominator because people are followed for different lengths of time; a person whose observation ends after a month contributes a month, not a year, and so does a person who bleeds after a month. Counting the whole cohort period instead, bleeds included, gives 1,774.7 person-years and a rate of 200.0 for celecoxib: too low, because it counts time after the bleed, when that person could no longer have a first one.

Nobody in this sample had a bleed before entering a cohort, so the exclusion removes no one here. In real data the exclusion matters, and a study states how far back it looks (all prior observation here; often a fixed window such as a year).

Does this mean celecoxib causes more bleeds than diclofenac? No, and this is the point to stop. The two groups may differ in age, in other conditions, in other drugs; the people prescribed one may be sicker than the people prescribed the other. Comparing them fairly takes study design and methods that adjust for those differences, such as **propensity scores** (each person's estimated chance of getting one drug rather than the other, given their characteristics, used to compare like with like), which OHDSI's HADES packages provide. Besides, this is synthetic data built for testing, in which the bleed was planted on purpose. What the query shows is how such numbers are counted, never what they mean.

## Who is in each cohort

**Characterisation** describes a cohort: age, sex, conditions, drugs. A table like this is usually the first thing a study shares, so it is written with sharing in mind:

```sql
with members as (
  select c.cohort_definition_id, g.concept_name as sex,
         ((extract(year from c.cohort_start_date) - p.year_of_birth) // 10) * 10 as decade
  from cohort c
  join person p on p.person_id = c.subject_id
  join concept g on g.concept_id = p.gender_concept_id
)
select case cohort_definition_id when 1 then 'celecoxib new users' else 'diclofenac new users' end as cohort,
       sex, cast(decade as varchar) || ' to ' || cast(decade + 9 as varchar) as age_at_entry,
       case when count(*) < 5 then '<5' else cast(count(*) as varchar) end as persons
from members
group by cohort_definition_id, sex, decade
order by cohort_definition_id, sex, decade;
```

```text
cohort                sex     age_at_entry  persons
celecoxib new users   FEMALE  30 to 39      531
celecoxib new users   FEMALE  40 to 49      375
celecoxib new users   MALE    30 to 39      537
celecoxib new users   MALE    40 to 49      357
diclofenac new users  FEMALE  30 to 39      256
diclofenac new users  FEMALE  40 to 49      179
diclofenac new users  MALE    30 to 39      252
diclofenac new users  MALE    40 to 49      143
```

Counts below 5 would be shown as `<5`. None are needed here, but the rule is in the query, so it applies whenever the data changes. This is the **minimum cell count** convention OHDSI's tools use (their `minCellCount` setting), and it is weaker than [Part 10](../releasing-aggregates/)'s rules: `<5` tells the reader the count is between 1 and 4, there is no complement rule, groups with nobody in them have no row, and nothing stops a hidden cell being worked out from a total. It is acceptable for results shared between sites under a network agreement; a table for publication needs the full treatment. In OHDSI network studies this is how results leave each site: every site runs the same definitions on its own OMOP database and shares only aggregate tables like this one, never records.

Every new user here was in their thirties or forties when they started. That is not a finding about pain relief: it is how the sample was generated. Unexpected uniformity in a characterisation table is often the first sign that something about the data, not the people, is shaping the result.

## Checking data quality

### Check the source first

OHDSI's **Data Quality Dashboard** (DQD) checks an OMOP database against the CDM's rules and against common sense. Version 2.9.1 defines 24 **check types**, general checks with the table, field or concept left as a parameter, which expand to about 4,000 individual checks on a CDM version. They work at three levels: tables, fields and concepts. Each check counts failing rows, compares the percentage with a threshold you can configure, and reports pass or fail. The checks are grouped by the **Kahn framework**, which [Part 7](../data-quality/) introduced:

- **Conformance**: do the values follow the model's rules (types, keys, allowed concepts)?
- **Completeness**: is data present where it should be?
- **Plausibility**: are the values believable (no events before birth, no impossible measurements)?

DQD itself is an R package: it runs the checks as SQL against the database, writes the results to a JSON file, and shows them in a small web application. `omop/checks.sql` is a small set of checks in the same style, nine of them, which runs on any OMOP database. Here it is on the GiBleed sample:

| Check | Table | Failing rows | Status |
|---|---|---|---|
| person_id is unique *(conformance)* | `person` | 0 of 2,694 (0.0%) | pass |
| person_id exists in person *(conformance)* | `observation_period` | 2,649 of 5,343 (49.58%) | **fail** |
| person_id exists in person *(conformance)* | `condition_occurrence` | 0 of 65,332 (0.0%) | pass |
| every person has an observation period *(completeness)* | `person` | 0 of 2,694 (0.0%) | pass |
| condition concept is standard (or 0) *(conformance)* | `condition_occurrence` | 0 of 65,332 (0.0%) | pass |
| condition records mapped to a concept *(completeness)* | `condition_occurrence` | 0 of 65,332 (0.0%) | pass |
| condition starts inside an observation period *(plausibility)* | `condition_occurrence` | 85 of 65,332 (0.13%) | **fail** |
| condition starts on or after birth *(plausibility)* | `condition_occurrence` | 0 of 65,332 (0.0%) | pass |
| blood pressure between 20 and 300 mmHg *(plausibility)* | `measurement` | none to check | not applicable |

Two failures in a sample built for testing. Half of the observation periods, 2,649 of 5,343, belong to people who are not in `person`: a query that counted observation periods, or took people from `observation_period` instead of `person`, would nearly double the population. And the 85 conditions outside observation are the ones from [Part 12](../omop-tables/#observation-periods). Neither failure would stop a query from running. Both would change its answer. That is why the cohort above filters on `person`, and why you run checks before you run a study, not after.

The blood pressure check reports *not applicable*: this sample has no blood pressure measurements. A check that finds nothing to check should say so, rather than report a pass.

### The ETL's output

On the database built from the capstone in [Part 14](../omop-etl/):

| Check | Table | Failing rows | Status |
|---|---|---|---|
| person_id is unique *(conformance)* | `person` | 0 of 4,771 (0.0%) | pass |
| person_id exists in person *(conformance)* | `observation_period` | 0 of 4,771 (0.0%) | pass |
| person_id exists in person *(conformance)* | `condition_occurrence` | 0 of 28,496 (0.0%) | pass |
| every person has an observation period *(completeness)* | `person` | 0 of 4,771 (0.0%) | pass |
| condition concept is standard (or 0) *(conformance)* | `condition_occurrence` | 0 of 28,496 (0.0%) | pass |
| condition records mapped to a concept *(completeness)* | `condition_occurrence` | 12,954 of 28,496 (45.46%) | **fail** |
| condition starts inside an observation period *(plausibility)* | `condition_occurrence` | 0 of 28,496 (0.0%) | pass |
| condition starts on or after birth *(plausibility)* | `condition_occurrence` | 0 of 28,496 (0.0%) | pass |
| blood pressure between 20 and 300 mmHg *(plausibility)* | `measurement` | 0 of 20,174 (0.0%) | pass |

The conversion passes the structural checks, and fails the one that matters most: nearly half of the condition records have no standard concept. The threshold for that check is 5%, not 0%, because real conversions rarely map every code; 45% is far beyond any reasonable threshold. The ETL report in [Part 14](../omop-etl/#the-report) already showed why, and this check is the automated version of reading that report. "Condition starts inside an observation period" passes by construction, since the ETL built the periods from the events: a check can only find problems the ETL did not cause itself.

### Achilles and the rest

Before running DQD, OHDSI sites usually run **Achilles**, which characterises a whole database: how many people, records per table and per year, the commonest concepts, age and sex distributions. Its output is what ATLAS shows in its data sources view. Between them, Achilles shows what the data looks like and DQD shows where it breaks the rules. Neither tells you whether the data fits your question: that needs the people who know where the data came from.

## What to take from this part

- A cohort is people with dates: an entry event, inclusion criteria, an exit, and the concept sets they use.
- Require prior observation for "new users", and use person-time as the denominator of rates.
- Counting is not comparing: a fair comparison needs study design and adjustment.
- Characterisation tables are written to be shared, so suppress small cells in the query.
- Run the checks before the study. Failures that do not stop a query still change its answer.

## Things to try

1. Change the cohort exit from 365 to 180 days. In Python, run `omop/sql/cohort_01_new_users.sql` with `interval 365 day` replaced by `interval 180 day` on a connection to `data/omop/gibleed.duckdb` (its `create` statement makes a temporary table), then run `omop/sql/cohort_02_outcome.sql` on the same connection.

   <details><summary>What you should see</summary>

   Celecoxib: still 355 people with a bleed, now in 760.4 person-years at risk, 466.9 per 1,000; diclofenac: 124 in 363.8, 340.8 per 1,000. Every bleed falls in the first 180 days, so halving the follow-up halves the person-time and doubles the rate. The time window is part of the definition of the rate, and a rate means nothing without it.

   </details>

2. Compute the rate the wrong way, as the query did before this part was corrected: count each person's whole cohort period, bleed or no bleed.

   <details><summary>What you should see</summary>

   1,774.7 person-years and 200.0 per 1,000 for celecoxib, against 1,480.6 and 239.8 when time at risk ends at the first bleed. Counting time after the outcome dilutes the rate by about a sixth here.

   </details>

## Sources

- OHDSI, *The Book of OHDSI*, CC0: chapter 10, Defining Cohorts; chapter 11, Characterization; chapter 12, Population-Level Estimation; chapter 15, Data Quality ([ohdsi.github.io/TheBookOfOhdsi](https://ohdsi.github.io/TheBookOfOhdsi/Cohorts.html)).
- Blacketer C, et al. Increasing trust in real-world evidence through evaluation of observational data quality. *Journal of the American Medical Informatics Association* 2021 ([PMC8449628](https://pmc.ncbi.nlm.nih.gov/articles/PMC8449628/)).
- OHDSI, *DataQualityDashboard*, README: 24 check types, about 4,000 checks, CDM 5.2 to 5.5 ([github.com/OHDSI/DataQualityDashboard](https://github.com/OHDSI/DataQualityDashboard)), and documentation for version 2.9.1 ([ohdsi.github.io/DataQualityDashboard](https://ohdsi.github.io/DataQualityDashboard/)), read 26 December 2026; *Achilles* ([github.com/OHDSI/Achilles](https://github.com/OHDSI/Achilles)); *ATLAS* ([github.com/OHDSI/Atlas](https://github.com/OHDSI/Atlas)); *HADES* ([ohdsi.github.io/Hades](https://ohdsi.github.io/Hades/)).
- Kahn MG, et al. A harmonized data quality assessment terminology and framework for the secondary use of electronic health record data. *eGEMs* 2016 ([PMC5051581](https://pmc.ncbi.nlm.nih.gov/articles/PMC5051581/)).
- OHDSI, *OMOP Common Data Model*, the `cohort` table ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/cdm54.html)).
- OHDSI, *EunomiaDatasets*, GiBleed (CDM 5.5), commit 3d349dc, Apache 2.0 ([github.com/OHDSI/EunomiaDatasets](https://github.com/OHDSI/EunomiaDatasets)).
- Queries run with DuckDB 2.0.1, December 2026; the code is in `examples/analytics/omop/`.

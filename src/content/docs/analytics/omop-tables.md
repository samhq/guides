---
title: "The OMOP tables in practice"
description: "Hands-on with an OMOP sample database: people and observation periods, where each kind of record goes, the three columns that hold a code, type concepts, eras, and what changed in CDM 5.5."
sidebar:
  order: 12
  label: "12. OMOP tables in practice"
---

[Part 5](../research-data-models/) introduced the OMOP Common Data Model in outline. This part and the next three go further, with real queries on real OMOP databases: the tables here, the vocabularies in [Part 13](../omop-vocabularies/), converting the capstone's records into OMOP in [Part 14](../omop-etl/), and cohorts and quality checks in [Part 15](../omop-cohorts/). They build on the capstone, so run it first.

## The sample databases

OHDSI publishes small synthetic OMOP databases for learning and testing, as its **Eunomia** datasets. These parts use two of them:

- **GiBleed**: 2,694 synthetic people, generated with Synthea and converted to OMOP. It is the one you will query most. Its latest version is in **CDM 5.5**, and it includes the vocabulary's hierarchy table, which later parts need.
- **Synthea27Nj**: a smaller sample (28 people) whose vocabulary covers more of Synthea's codes. [Part 14](../omop-etl/) uses its vocabulary to convert the capstone's records.

The code is in `examples/analytics/omop/`. From `examples/analytics`, after the capstone:

```bash
python3 omop/run.py       # downloads both samples, runs every query, the ETL and the checks
python3 omop/verify.py    # checks the 23 outputs: 22 against omop/expected/, one (Part 13) inside verify.py
```

`omop/fetch.py` downloads the samples from a fixed commit of OHDSI's EunomiaDatasets repository and checks their SHA-256 hashes, and `omop/load.py` loads GiBleed into a DuckDB database, `data/omop/gibleed.duckdb`. Each query in this part is a file in `omop/sql/`, and its output is in `data/omop/out/`. To explore on your own, open the database in Python (the workbench has DuckDB's Python package, not its command-line program; on your own computer the command line works too):

```python
import duckdb
con = duckdb.connect("data/omop/gibleed.duckdb", read_only=True)
con.sql("select count(*) from person").show()
```

Synthea27Nj is not loaded into a database of its own: it comes as Parquet files, one per table, and `omop/load.py` reads its vocabulary tables straight from them with DuckDB's `read_parquet`, to build the combined vocabulary database `data/omop/vocab.duckdb` used in [Part 13](../omop-vocabularies/) and [Part 14](../omop-etl/). To look at one of its tables yourself, after `omop/fetch.py` has unpacked it (the path below is where it lands):

```python
con = duckdb.connect()
con.sql("select count(*) from read_parquet('data/omop/Synthea27NjParquet/person.parquet')").show()
```

The samples are synthetic and were built for testing software. Treat every number in these parts as an example of how to query, never as evidence about a disease or a drug.

## People

Every OMOP database starts with `person`, one row per person:

```sql
select c.concept_name     as gender,
       count(*)           as persons,
       min(year_of_birth) as born_from,
       max(year_of_birth) as born_to
from person p
join concept c on c.concept_id = p.gender_concept_id
group by c.concept_name
order by c.concept_name;
```

```text
gender  persons  born_from  born_to
FEMALE     1373       1908     1986
MALE       1321       1909     1986
```

Two things to notice. Sex is stored as a concept, not as text: `gender_concept_id` holds `8532` or `8507`, and the name comes from the `concept` table. And birth is stored as separate year, month and day columns. Many sources only give a year of birth, and OMOP can hold that without inventing a date.

## Observation periods

The table that matters most, and has no equivalent in FHIR, is `observation_period`: the spans of time in which the database can see a person's records. The CDM conventions are strict about it: no record should fall outside a valid observation period.

```sql
with periods as (
  select person_id,
         count(*) as periods,
         sum(datediff('day', observation_period_start_date, observation_period_end_date)) as days
  from observation_period
  where person_id in (select person_id from person)
  group by person_id
)
select count(*)                          as persons,
       max(periods)                      as most_periods_per_person,
       round(min(days) / 365.25, 1)      as shortest_years,
       round(median(days) / 365.25, 1)   as median_years,
       round(max(days) / 365.25, 1)      as longest_years
from periods;
```

```text
persons  most_periods_per_person  shortest_years  median_years  longest_years
   2694                        1            31.2          57.1          110.5
```

Each person has one period, and the median is 57 years: Synthea simulates whole lives. Real data looks very different. An insurance database's periods follow enrolment, and break when someone changes insurer. A hospital's EHR sees a person only between their first and last visit, and probably misses care they had elsewhere. A study that asks "who had no heart attack in the year after starting a drug" must only count people observed for that whole year, or it will count people who simply left.

The query filters on `person_id in (select person_id from person)` for a reason you will meet in [Part 15](../omop-cohorts/#check-the-source-first): this sample has observation periods for people who are not in `person`.

Does every record fall inside an observation period, as the conventions require?

```sql
with checks as (
  select 'condition_occurrence' as "table", condition_start_date as d, person_id from condition_occurrence
  union all select 'drug_exposure', drug_exposure_start_date, person_id from drug_exposure
  union all select 'measurement', measurement_date, person_id from measurement
  union all select 'procedure_occurrence', procedure_date, person_id from procedure_occurrence
)
select "table",
       count(*) as records,
       count(*) filter (where not exists (
         select 1 from observation_period op
         where op.person_id = checks.person_id
           and checks.d between op.observation_period_start_date and op.observation_period_end_date)) as outside_observation
from checks
group by "table"
order by "table";
```

```text
table                 records  outside_observation
condition_occurrence    65332                   85
drug_exposure           67707                   80
measurement             44053                    4
procedure_occurrence    37409                   15
```

Not quite: 184 records fall outside. Most analysis tools quietly ignore records outside observation, so these would vanish from a study without a warning. Even a sample made for testing has problems of the kind [Part 7](../data-quality/) checks for.

## One person's records

Here is one person's story over about a year, from 1986 to 1987, gathered from four tables:

```sql
with events as (
  select 'condition_occurrence' as tbl, condition_start_date as event_date, condition_concept_id as concept_id,
         condition_type_concept_id as type_concept_id, condition_source_value as source_value
  from condition_occurrence where person_id = 597
  union all
  select 'drug_exposure', drug_exposure_start_date, drug_concept_id, drug_type_concept_id, drug_source_value
  from drug_exposure where person_id = 597
  -- ... the same for procedure_occurrence and measurement
)
select e.event_date, e.tbl as "table", e.concept_id, c.concept_name, e.type_concept_id, e.source_value
from events e
left join concept c on c.concept_id = e.concept_id
where e.event_date between date '1986-01-01' and date '1988-12-31'
order by e.event_date, e.tbl, e.concept_id;
```

```text
event_date  table                 concept_id  concept_name                 type_concept_id  source_value
1986-03-23  condition_occurrence       30753  Esophagitis                            32020  16761005
1987-01-17  condition_occurrence       80180  Osteoarthritis                         32020  396275006
1987-01-17  drug_exposure            1118084  celecoxib                           38000177  00025152531
1987-04-14  condition_occurrence      192671  Gastrointestinal hemorrhage            32020  K92.2
```

An earlier diagnosis of oesophagitis; then osteoarthritis, a pain reliever (celecoxib) prescribed the same day, and a gastrointestinal bleed three months later. That pattern is what this sample was built to show, and [Part 15](../omop-cohorts/) studies it across everyone.

Each row carries three kinds of information.

**Where it lives.** Each kind of event has its table, and the table is decided by the **domain** of the record's standard concept, not by where the record came from. The conventions say to write a record into the table of its standard concept's domain. A code that a source system called a "diagnosis" goes to `observation` if its concept's domain is Observation; [Part 14](../omop-etl/#domains-decide-the-table) shows this happening.

**What it means.** `concept_id` is the standard concept, the same integer in every OMOP database in the world: `192671` is *Gastrointestinal hemorrhage* everywhere. Analysis code uses only these.

**Where it came from.** `type_concept_id` is a **type concept**, which records where in the source the data comes from. `32020` is OMOP's type for an EHR encounter diagnosis. `38000177` is *Prescription written*, one of OMOP's older drug types; OHDSI has since consolidated the type concepts, and its conventions now map *Prescription written* to *EHR prescription*, which newer conversions use. Type concepts let a study keep or drop records by origin: billing codes only, or dispensed drugs but not prescriptions written.

## Three columns for one code

The last row above has `K92.2` as its source value: an ICD-10-CM code. Yet its `concept_id` is a SNOMED CT concept. Every clinical table keeps a code in three columns:

| Column | Holds | Use it for |
|---|---|---|
| `condition_concept_id` | The **standard concept** the source code maps to, or `0` if it maps to nothing | All standard analysis |
| `condition_source_concept_id` | The concept for the **source code itself**, in its own vocabulary, or `0` if that vocabulary is not in OMOP | Tracing and checking the mapping |
| `condition_source_value` | The **source code as written**, verbatim | Checking the ETL; never for standard analysis |

The conventions are explicit that the source value is not for standard analytics, and that `0` stands for "no matching concept". Records whose source code differs from their standard concept show the mapping at work:

```sql
select co.condition_source_value     as source_value,
       co.condition_source_concept_id as source_concept_id,
       s.vocabulary_id               as source_vocabulary,
       co.condition_concept_id       as concept_id,
       c.concept_name,
       c.vocabulary_id               as vocabulary,
       count(*)                      as records
from condition_occurrence co
join concept c on c.concept_id = co.condition_concept_id
left join concept s on s.concept_id = co.condition_source_concept_id
where co.condition_source_concept_id <> co.condition_concept_id
group by all
order by records desc;
```

```text
source_value  source_concept_id  source_vocabulary  concept_id  concept_name                 vocabulary  records
K92.2                  35208414  ICD10CM                192671  Gastrointestinal hemorrhage  SNOMED          479
275272006               4166590                        4132546  Traumatic brain injury       SNOMED           27
```

Two kinds of mapping. ICD-10-CM `K92.2` is a source code from a classification; OMOP's standard for conditions is SNOMED CT, so it maps to a SNOMED concept. The second row is SNOMED to SNOMED: concept `4166590` (*Brain damage - traumatic*) is no longer standard, and maps to its replacement. Its vocabulary shows as blank only because this small sample's `concept` table does not include concept `4166590`. Every other condition record in the sample came from a SNOMED CT code that is itself standard, so its source and standard concepts are the same.

## Eras

Events arrive as separate records: a diagnosis at every visit, a prescription every month. OMOP's **era** tables combine them into spans: `condition_era` for conditions, `drug_era` for drugs (by ingredient). The standard rule joins records of the same concept that start within 30 days of the previous one ending, the CDM's 30-day "persistence window", into one era.

```sql
with occ as (
  select condition_concept_id, count(*) as occurrences from condition_occurrence group by 1
), era as (
  select condition_concept_id, count(*) as eras, sum(condition_occurrence_count) as occurrences_in_eras
  from condition_era group by 1
)
select c.concept_name, occ.occurrences, era.eras, era.occurrences_in_eras
from occ
join era using (condition_concept_id)
join concept c on c.concept_id = occ.condition_concept_id
order by occ.occurrences desc
limit 6;
```

```text
concept_name               occurrences   eras  occurrences_in_eras
Viral sinusitis                  17268  17268                17268
Acute viral pharyngitis          10217  10217                10217
Acute bronchitis                  8184   8184                 8184
Otitis media                      3605   3561                 3605
Osteoarthritis                    2694   2694                 2694
Streptococcal sore throat         2656   2656                 2656
```

For most conditions here each record is its own era: one bout of sinusitis, recorded once. Otitis media is different: 3,605 records make 3,561 eras, because some children had a second record within 30 days of the first, and the era treats them as one episode. Eras are what you count when the question is "how many episodes", and the raw records when it is "how many diagnoses were made". [Part 14](../omop-etl/#observation-periods-and-eras) builds eras with the same rule.

## What changed in CDM 5.5

OHDSI released **CDM 5.5** in August 2026. It is a small, additive update. The announcement calls it incremental and non-breaking, with all new fields optional, and says analysis code written for 5.4 keeps working on a 5.5 database. The main changes:

- `specimen` can link to the visit where the sample was taken.
- `observation` can hold a date as its value (`value_as_date`).
- `observation` and `measurement` can record the concept of the source value, and `observation` the source unit.
- A new `pack_content` table describes drug packs.
- New metadata tables record where vocabulary concepts and relationships came from.
- `cdm_source` gets a release identifier.

Most tools and published studies were written against 5.4, and work unchanged on 5.5. The reverse is not true: a network study that uses one of the new fields needs every site that takes part to be on 5.5. The GiBleed sample used here is 5.5; Synthea27Nj is 5.4.

## What to take from this part

- `person` and `observation_period` come first. A missing record means something only inside an observation period.
- The **domain** of a record's standard concept decides its table.
- Every code is kept three ways: standard concept, source concept, source value. Analysis uses the standard concept; the other two let you check the mapping.
- **Type concepts** say where a record came from, and **eras** combine records into episodes.
- Even small curated samples break the conventions: check before you trust.

## Things to try

1. How many `condition_occurrence` records in GiBleed are *Viral sinusitis*, the commonest condition? Join to `concept` on `condition_concept_id`.

   <details><summary>What you should see</summary>

   17,268. The commonest conditions in this sample are acute and minor (viral sinusitis, then acute viral pharyngitis with 10,217): Synthea simulates everyday care, not just the conditions a study is about.

   </details>

2. How many people have an observation period but no row in `person`?

   <details><summary>What you should see</summary>

   2,649 of the 5,343 people in `observation_period`. A table that should only refer to existing people does not, in a sample built for testing. [Part 15](../omop-cohorts/#check-the-source-first) finds the same with the Data Quality Dashboard's checks; this is why the queries here filter on `person`.

   </details>

## Sources

- OHDSI, *OMOP Common Data Model*: data model conventions (observation periods, domains, standard and source concepts, concept 0, type concepts) ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/dataModelConventions.html)); era scripts with the 30-day persistence window ([sqlScripts](https://ohdsi.github.io/CommonDataModel/sqlScripts.html)).
- OHDSI Forums, on drug type concepts including 38000177 *Prescription written* ([forums.ohdsi.org](https://forums.ohdsi.org/t/prescribed-and-dispensed-drugs-in-the-drug-exposure-table/10997)).
- OHDSI Forums, *OMOP CDM v5.5 release*, 28 August 2026 ([forums.ohdsi.org](https://forums.ohdsi.org/t/omop-cdm-v5-5-release/25881)); *Where does gap_days come from when building CDM v5 drug_era?* ([forums.ohdsi.org](https://forums.ohdsi.org/t/where-does-gap-days-come-from-when-building-cdm-v5-drug-era/661)).
- OHDSI, *The Book of OHDSI*, chapter 4, The Common Data Model, CC0 ([ohdsi.github.io/TheBookOfOhdsi](https://ohdsi.github.io/TheBookOfOhdsi/CommonDataModel.html)).
- OHDSI, *EunomiaDatasets*, GiBleed (CDM 5.5) and Synthea27NjParquet (CDM 5.4), commit 3d349dc, Apache 2.0 ([github.com/OHDSI/EunomiaDatasets](https://github.com/OHDSI/EunomiaDatasets)).
- Queries run with DuckDB 2.0.1, December 2026; the code is in `examples/analytics/omop/`.

---
title: "ETL: from records to OMOP"
description: "Converting the capstone's FHIR views into OMOP tables, step by step: mapping codes, creating persons, routing records by domain, deriving observation periods and eras, and checking what was mapped, what was not, and what was left out."
sidebar:
  order: 14
  label: "14. ETL: from records to OMOP"
---

[Part 5](../research-data-models/#mapping-fhir-to-omop) sketched how FHIR data becomes OMOP. This part does it: it converts the capstone's flattened views into an OMOP database, then reports on the result. Almost every lesson is in the report rather than the code.

In OMOP's world the conversion is called the **ETL** (extract, transform, load), even when, as here, it is SQL run inside the database the data is already in.

## How an OMOP conversion is run

The Book of OHDSI divides an ETL into four steps, each done by different people:

1. **Design.** Data experts and OMOP experts decide which source tables and fields go where. OHDSI's **WhiteRabbit** scans the source and reports its tables, fields and the frequency of their values; **Rabbit-in-a-Hat** reads that scan and lets you draw and document the mapping, table by table and field by field. It mainly produces a specification document, though it can also produce a skeleton of the ETL's SQL and a test framework.
2. **Code mapping.** People who know the source codes map them to standard concepts, with **Usagi** for local codes ([Part 13](../omop-vocabularies/#mapping-your-own-codes)).
3. **Implementation.** Engineers write the conversion, in whatever technology suits the team: SQL, Python, an integration engine.
4. **Quality control.** Everyone checks the result: against the source, against the conventions, and with tools such as the Data Quality Dashboard ([Part 15](../omop-cohorts/#checking-data-quality)).

The steps loop. Quality control finds problems that send you back to the design or the mapping, and the ETL is run again. Write the conversion so it can be rerun from scratch at any time.

## The source and the plan

The source is the capstone's four views from [Part 3](../sql-on-fhir/), in `data/views/`:

| View | Becomes | Notes |
|---|---|---|
| `patient` | `person`, `death` | Sex to concept; FHIR id kept as the source value |
| `condition` | `condition_occurrence` or `observation` | Decided by each code's domain |
| `immunization` | `drug_exposure` | CVX vaccine codes; completed doses only |
| `blood_pressure` | `measurement` | One FHIR resource becomes two rows |
| (all of them) | `observation_period` | From each person's first and last event |
| `condition_occurrence` | `condition_era` | 30-day persistence window |

The views hold no encounters, so there is no `visit_occurrence`, and no race or ethnicity, so those concepts are `0`. A real conversion would start from more of the FHIR data.

For the vocabulary, the ETL uses `data/omop/vocab.duckdb`, which `omop/load.py` builds by combining the concepts and "Maps to" relationships of both Eunomia samples. That gives 2,437 concepts, which is enough to show how mapping works, and far too few for a complete conversion, as the report will show. A real ETL loads the full vocabularies from Athena.

The ETL is four SQL files in `examples/analytics/omop/etl/`, run in order by `omop/run.py` into `data/omop/capstone_cdm.duckdb`.

## Step 1: map every code once

Rather than looking up concepts record by record, the first step builds one table, `code_map`, with every distinct source code, its source concept, and the standard concept and domain it maps to:

```sql
create or replace table code_map as
with source_codes as (
  select distinct 'SNOMED' as vocabulary_id, snomed_code as code from src_condition
  union select distinct 'CVX', cvx_code from src_immunization
  union select 'LOINC', code from (values ('8480-6'), ('8462-4')) t(code)
), source_concepts as (
  select sc.vocabulary_id, sc.code, c.concept_id as source_concept_id, c.standard_concept
  from source_codes sc
  left join vocab.concept c on c.vocabulary_id = sc.vocabulary_id and c.concept_code = sc.code
)
select s.vocabulary_id, s.code,
       coalesce(s.source_concept_id, 0) as source_concept_id,
       coalesce(case when s.standard_concept = 'S' then s.source_concept_id end, t.concept_id, 0) as concept_id,
       coalesce(case when s.standard_concept = 'S' then c0.domain_id end, t.domain_id, c0.domain_id) as domain_id
from source_concepts s
left join vocab.concept c0 on c0.concept_id = s.source_concept_id
left join vocab.concept_relationship r
  on r.concept_id_1 = s.source_concept_id and r.relationship_id = 'Maps to' and s.standard_concept is distinct from 'S'
left join vocab.concept t on t.concept_id = r.concept_id_2 and t.standard_concept = 'S';
```

Read the `select` as three rules. A code that is itself a standard concept is kept. A non-standard code follows "Maps to" to its standard concept. A code the vocabulary does not know gets `0`, and its record keeps the code in its source value. Every left join is deliberate: an inner join would silently drop the records whose codes do not map, and the report could not count them.

This version assumes each code maps to at most one standard concept, which is true of this vocabulary. With the full vocabularies, check for codes with several "Maps to" targets, and decide whether each becomes several records.

## Step 2: persons

```sql
create or replace table person as
select row_number() over (order by patient_id)        as person_id,
       case gender when 'male' then 8507 when 'female' then 8532 else 0 end as gender_concept_id,
       year(birth_date)                               as year_of_birth,
       month(birth_date)                              as month_of_birth,
       day(birth_date)                                as day_of_birth,
       cast(birth_date as timestamp)                  as birth_datetime,
       0                                              as race_concept_id,
       0                                              as ethnicity_concept_id,
       patient_id                                     as person_source_value,
       gender                                         as gender_source_value
from src_patient;
```

OMOP wants an integer `person_id`. A row number works here because this ETL always rebuilds everything from scratch; a conversion that loads data in increments needs ids that stay the same from one load to the next, kept in a table of their own. `person_source_value` holds the FHIR id so every OMOP record can be traced back to its source. On real data, that id identifies a patient in the source system: put a pseudonym there instead, made with a keyed hash ([Part 9](../de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt)), and keep the link in the source environment. `death` is filled from the patient's date of death, with type concept `32817` (*EHR*).

## Step 3: events, routed by domain

### Domains decide the table

Conditions are staged first, with their mapping, then split by the domain of their standard concept:

```sql
create or replace table condition_occurrence as
select row_number() over (order by person_id, start_date, source_value) as condition_occurrence_id,
       person_id, concept_id as condition_concept_id, start_date as condition_start_date,
       end_date as condition_end_date, 32817 as condition_type_concept_id,
       source_value as condition_source_value, source_concept_id as condition_source_concept_id
from staged_condition
where domain_id = 'Condition' or concept_id = 0;

create or replace table observation as
select row_number() over (order by person_id, start_date, source_value) as observation_id,
       person_id, concept_id as observation_concept_id, start_date as observation_date,
       32817 as observation_type_concept_id,
       source_value as observation_source_value, source_concept_id as observation_source_concept_id
from staged_condition
where domain_id = 'Observation' and concept_id <> 0;
```

Where did the FHIR `Condition` records go?

```text
standard_domain  target_table                     codes  records
Condition        condition_occurrence               170    15542
Condition        condition_occurrence (unmapped)     97    12954
Observation      observation                         24     9751
```

A quarter of all the records, and nearly two in five of the mapped ones, went to `observation`, not `condition_occurrence`. These are the most common:

```text
snomed_code  concept_name                            records
160903007    Full-time employment                       2822
160904001    Part-time employment                       1498
162864005    Body mass index 30+ - obesity              1069
224299000    Received higher education                  1016
741062008    Not in labor force                          837
424393004    Reports of violence in the environment      477
```

Synthea records social circumstances as FHIR `Condition` resources, and SNOMED CT codes them as findings about a person's situation. OMOP's vocabulary puts these concepts in the Observation domain, so they go in the `observation` table. A study looking for obesity in `condition_occurrence` would miss these records; the domain rule is why OHDSI tools search for a concept across the tables where its domain says it lives.

Unmapped records (the second row) stay in `condition_occurrence` with concept `0`, because there is no standard concept to route them by; the table their FHIR resource suggests is the best guess.

### Vaccines and blood pressure

Completed immunizations become `drug_exposure` records, with type concept `32818` (*EHR administration record*): in OMOP, vaccines are drugs. CVX, the US vaccine code system, is itself a standard vocabulary for vaccines, so a CVX code maps to itself.

A FHIR blood pressure `Observation` holds two values, systolic and diastolic, as components. OMOP holds one value per row, so each reading becomes two `measurement` rows:

```sql
create or replace table measurement as
select row_number() over (order by k.person_id, b.measured_at, v.code) as measurement_id,
       k.person_id, m.concept_id as measurement_concept_id,
       cast(b.measured_at as date) as measurement_date, b.measured_at as measurement_datetime,
       32817 as measurement_type_concept_id,
       v.value as value_as_number, 8876 as unit_concept_id, 'mm[Hg]' as unit_source_value,
       v.code as measurement_source_value, m.source_concept_id as measurement_source_concept_id
from src_blood_pressure b
join person_key k using (patient_id)
cross join lateral (values ('8480-6', b.systolic_mmhg), ('8462-4', b.diastolic_mmhg)) v(code, value)
join code_map m on m.vocabulary_id = 'LOINC' and m.code = v.code
where b.status in ('final', 'amended', 'corrected') and v.value is not null;
```

The status filter is the same as the capstone's staging ([Part 4](../modelling/#staging-one-clean-row-per-thing)): a reading counts if it is final, amended or corrected. Implausible values are loaded as they are and left to the quality checks below, because OMOP keeps what the source recorded.

The units become a concept too: `8876` is *millimeter mercury column* in UCUM, the unit vocabulary OMOP uses. The two rows of one reading are linked only by person and time. That is enough to rebuild a reading, and it is one of the places where a conversion loses structure: FHIR knew the two values were one observation.

## Observation periods and eras

The views have no enrolment or registration data, so each person's single observation period runs from their first to their last recorded event, or their death:

```sql
create or replace table observation_period as
with events as (
  select person_id, condition_start_date as d from condition_occurrence
  union all select person_id, observation_date from observation
  union all select person_id, drug_exposure_start_date from drug_exposure
  union all select person_id, measurement_date from measurement
  union all select person_id, death_date from death
)
select row_number() over (order by person_id) as observation_period_id,
       person_id, min(d) as observation_period_start_date, max(d) as observation_period_end_date,
       32817 as period_type_concept_id
from events group by person_id;
```

This is a common choice for EHR data, and a weak one. It treats every day between someone's first and last record as observed, so a year with no records looks like a healthy year, when it may be a year the person was treated somewhere else. If your source knows when people were registered with a facility or enrolled in a programme, use that.

Condition eras use the CDM's 30-day persistence window from [Part 12](../omop-tables/#eras), written with window functions: a record starts a new era unless it begins within 30 days of the end of an earlier record of the same concept. Of the 15,542 mapped condition records, every one lands in an era, and they form 15,141 eras.

## The report

`etl/report.sql` describes what the ETL produced. Rows per table first:

```text
table                 rows
person                4771
observation_period    4771
condition_occurrence  28496
observation           9751
drug_exposure         66462
measurement           20174
condition_era         15141
death                 271
```

4,771 people, the same as the capstone. Each has an observation period. 20,174 measurements are 10,087 blood pressure readings, two rows each.

### How much was mapped

```text
source_vocabulary  codes  codes_mapped  records  records_mapped  percent_records_mapped
CVX                   13            11    66462           55522                    83.5
LOINC                  2             2    20174           20174                   100.0
SNOMED               291           194    38247           25293                    66.1
```

Report mapping by records as well as by codes. Two vaccine codes out of thirteen are unmapped, which sounds minor, but those two hold 16.5% of the vaccine records. The largest unmapped codes:

```text
source_vocabulary  code       records
CVX                08            8570
SNOMED             314529007     5246
CVX                03            2370
SNOMED             66383009      1428
SNOMED             714628002      887
SNOMED             80967001       562
SNOMED             473461003      517
SNOMED             274531002      442
```

None of these codes is wrong. They are missing because this vocabulary is a sample: it holds only the concepts its 28 + 2,694 synthetic people needed. CVX `08` is hepatitis B vaccine for children, and CVX `03` is MMR, the measles, mumps and rubella vaccine. Look at what that means: the capstone's measles indicator counts MMR doses, and in this OMOP database **every one of them has concept `0`**. A coverage indicator built on this database would report zero. With the full vocabularies from Athena these codes map; with an incomplete vocabulary, the conversion runs without an error and the result is quietly wrong.

That is the most important habit this part teaches: never accept an ETL without a mapping report, and read the unmapped list by records, from the top.

### What was left out

Every source row should be either loaded or left out for a stated reason:

```text
source          reason                   records
Condition       no SNOMED CT code           1433
Condition       no onset date                  0
Immunization    status is not completed        0
Blood pressure  status is not final, amended or corrected  0
```

1,433 FHIR `Condition` resources have no SNOMED CT code: Synthea codes some conditions, most of them dental (*Dental caries, unspecified* is the commonest), only in ICD-10, and the capstone's view extracts SNOMED CT codes only. OMOP's vocabularies include ICD-10 with "Maps to" relationships to SNOMED CT, so a fuller ETL would extract these codes too and map them like any other source code. In a real conversion each line here needs a decision: fix the view, map the other code system, or accept the loss and record it. The zero rows matter too: they show the filters were checked, not assumed.

## Standards for FHIR to OMOP

HL7's **FHIR to OMOP** implementation guide, introduced in [Part 5](../research-data-models/#mapping-fhir-to-omop), describes how to convert each core FHIR resource, with StructureMaps for the structure and ConceptMaps for codes. The SQL here follows the same principles (domain routing, source values kept, one row per measured value) without the FHIR mapping language. For a conversion you will maintain, read the guide's patterns before writing your own: they record decisions many teams have already argued about.

## What to take from this part

- Map every distinct code once, into a table, with left joins, so unmapped codes are counted rather than dropped.
- Route each record by its standard concept's domain. Expect FHIR `Condition` records to land in `observation`.
- Observation periods are a design decision; derive them from enrolment if you can.
- Keep the source value and source concept on every row, and pseudonymise `person_source_value` on real data.
- Report row counts, mapping by records, the unmapped codes and everything left out. An ETL with an incomplete vocabulary runs without errors and gives wrong answers.

## Things to try

1. Look at the row counts the ETL writes (`data/omop/out/etl_01_row_counts.csv`). Why are there exactly twice as many `measurement` rows as blood pressure readings?

   <details><summary>What you should see</summary>

   20,174 rows for 10,087 readings: each reading becomes one row for systolic and one for diastolic. The two rows are linked only by person and time ([Vaccines and blood pressure](#vaccines-and-blood-pressure)).

   </details>

2. The quality checks found 11 blood pressure readings out of range. How many of them did the ETL leave out?

   <details><summary>What you should see</summary>

   None: the ETL loads values as the source recorded them, and the status filter only drops readings that are not final, amended or corrected (0 here). OMOP keeps what the source said; implausible values are for the quality checks to flag and the analyst to handle.

   </details>

## Sources

- OHDSI, *The Book of OHDSI*, chapter 6, Extract Transform Load, CC0 ([ohdsi.github.io/TheBookOfOhdsi](https://ohdsi.github.io/TheBookOfOhdsi/ExtractTransformLoad.html)).
- OHDSI, *OMOP Common Data Model*: data model conventions and table definitions ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/dataModelConventions.html)); era scripts ([sqlScripts](https://ohdsi.github.io/CommonDataModel/sqlScripts.html)).
- OHDSI, *WhiteRabbit and Rabbit-in-a-Hat* ([github.com/OHDSI/WhiteRabbit](https://github.com/OHDSI/WhiteRabbit)); *Usagi* ([github.com/OHDSI/Usagi](https://github.com/OHDSI/Usagi)).
- HL7, *FHIR to OMOP* implementation guide, version 1.0.0, informative ([hl7.org/fhir/uv/omop](https://hl7.org/fhir/uv/omop/INFORMATIVE1/en/)).
- CDC, *CVX: vaccines administered* code set ([cdc.gov](https://www.cdc.gov/vaccines/programs/iis/code-sets/vaccines-administered.html)).
- OHDSI, *EunomiaDatasets*, commit 3d349dc, Apache 2.0 ([github.com/OHDSI/EunomiaDatasets](https://github.com/OHDSI/EunomiaDatasets)).
- ETL run with DuckDB 2.0.1 on the capstone's Synthea data, December 2026; the code is in `examples/analytics/omop/etl/`.

---
title: "Research data models"
description: "The OMOP Common Data Model and the OHDSI tools, in outline: what they are for, the main tables and the standardised vocabularies, how OMOP differs from FHIR, and how FHIR data is mapped into it."
sidebar:
  order: 5
  label: "5. Research data models"
---

The capstone builds its own small models for its own two indicators. That is the right choice for a district's routine reporting. Researchers who want to run the *same* study on data from dozens of hospitals in several countries need something else: a shared structure, so one piece of analysis code runs everywhere unchanged. That is what a **common data model** is for, and the most widely used one in observational health research is the **OMOP Common Data Model**. This part is an outline: enough to know what OMOP is, when you might meet it, and how it relates to FHIR.

## OMOP and OHDSI

OMOP stands for the Observational Medical Outcomes Partnership, the project that created the model. It is now maintained by **OHDSI** (Observational Health Data Sciences and Informatics, pronounced “Odyssey”), an open international collaboration that also builds the tools around it. The current version of the model is **CDM 5.5**, released in August 2026: a small, non-breaking update to 5.4, which most tools and published studies were written for, and whose analysis code works unchanged on 5.5 ([Part 12](../omop-tables/#what-changed-in-cdm-55) lists the changes). Version 6.0 exists, but OHDSI's release notes say it is not supported by OHDSI tools or methods; new implementations should use the 5.x line.

The idea is simple. Each organisation converts its own data into OMOP's tables, once, with an ETL process. Researchers then write an analysis (a cohort definition, a study) once, and send it to every organisation in the network. Each runs it locally, on its own data, and returns only the aggregate results. Patient-level data never leaves the organisation that holds it. This is called a **federated network**.

## The tables

OMOP is **person-centred**: almost every table has a `person_id`, and the tables are organised by kind of clinical event, called a **domain**. The main ones:

| Table | Holds |
|---|---|
| `person` | One row per person: sex, year, month and day of birth, race, ethnicity, location |
| `observation_period` | The spans of time during which the data source can see a person's events |
| `visit_occurrence` | Visits: outpatient, inpatient, emergency |
| `condition_occurrence` | Diagnoses and problems |
| `drug_exposure` | Medicines, and vaccines |
| `measurement` | Laboratory results and vital signs, with a value and a unit |
| `procedure_occurrence` | Procedures |
| `observation` | Other facts that fit no other domain |
| `death` | Death date and cause |

Plus the **vocabulary tables**: `concept`, `concept_relationship`, `concept_ancestor` and others, which hold every code and how codes relate.

`observation_period` has no FHIR equivalent and matters a great deal. Absence of a record means something only inside a period when the source would have seen the event. A person with no diagnosis of hypertension in 2019 had no diagnosis *as far as this source knows*, and only if 2019 falls inside one of their observation periods. OMOP makes the “missing record” problem of [Part 1](../why-health-data-is-hard/#data-is-missing-and-the-absence-means-different-things) explicit.

## The standardised vocabularies

OMOP's distinctive feature is its vocabularies. Every clinical fact is stored with a **standard concept**, an integer `concept_id` that is the same in every database in the network, whatever code the source used. The source code is kept too, in a `_source_value` column, and the source code's own concept in `_source_concept_id`.

The OHDSI project publishes a small OMOP 5.4 sample database made from Synthea data, part of its **Eunomia** test datasets: `Synthea27Nj`, which [Part 12](../omop-tables/) downloads with `python3 omop/run.py`. Until you have run that, read the two queries below. Afterwards you can run them from `examples/analytics` the way the index's [Setting up](../#setting-up) runs a query on a file, with each table name replaced by its Parquet file: `read_parquet('data/omop/Synthea27NjParquet/condition_occurrence.parquet')` for `condition_occurrence`, and so on. In the sample, hypertension diagnoses look like this:

```sql
SELECT condition_concept_id, condition_source_value, condition_source_concept_id, condition_start_date
FROM condition_occurrence
WHERE condition_concept_id = 320128
ORDER BY person_id LIMIT 3;
```

```text
condition_concept_id  condition_source_value  condition_source_concept_id  condition_start_date
              320128              59621000.0                       320128  1985-03-12
              320128              59621000.0                       320128  2014-05-12
              320128              59621000.0                       320128  2004-10-03
```

Concept `320128` is *Essential hypertension*, a standard concept from the SNOMED vocabulary; the source code was SNOMED CT `59621000`, the code the capstone uses. And notice `59621000.0`: somewhere in the conversion, a code was read as a number and written back as a decimal. Even a curated sample dataset has the problems [Part 7](../data-quality/) checks for.

Blood pressure is in `measurement`, with LOINC's standard concepts: `3004249` for systolic and `3012888` for diastolic. The most recent systolic reading of each person with essential hypertension is an ordinary query:

```sql
SELECT co.person_id, m.measurement_date, m.value_as_number AS systolic, m.unit_source_value
FROM condition_occurrence AS co
JOIN measurement AS m ON m.person_id = co.person_id AND m.measurement_concept_id = 3004249
WHERE co.condition_concept_id = 320128
QUALIFY row_number() OVER (PARTITION BY co.person_id ORDER BY m.measurement_date DESC) = 1
ORDER BY co.person_id;
```

```text
person_id  measurement_date  systolic  unit_source_value
        8  2021-10-12         173.000  mm[Hg]
       12  2022-06-27         116.000  mm[Hg]
       13  2022-01-10         113.000  mm[Hg]
       16  2022-05-29         113.000  mm[Hg]
       22  2022-06-22         106.000  mm[Hg]
```

The same query runs unchanged on any OMOP database, which is the whole point. Because every database uses the same standard concepts, and `concept_ancestor` holds the hierarchy between them, a study can ask for “hypertension and all its descendants” the way the [clinical terminologies guide](../../terminology/snomed-ct-in-practice/#the-expression-constraint-language) does with SNOMED CT.

The vocabularies are downloaded from OHDSI's **Athena** site. They are free, under the Apache 2.0 licence for OHDSI's own content, but some source vocabularies inside them need their own licence: CPT-4, for example, is distributed without descriptions, and you add them with your own account for the **UMLS** (the Unified Medical Language System of the US National Library of Medicine, which distributes many vocabularies). SNOMED CT's licence ([terminologies guide](../../terminology/snomed-ct-in-practice/#licensing)) also applies to its content inside OMOP. OHDSI also says the vocabularies are for building OMOP databases for research and analytics, not for the care of individual patients, and CPT-4 descriptions obtained this way are for use within OHDSI programmes unless you hold a licence from the American Medical Association. Leave restricted vocabularies unticked in Athena unless you hold their licences.

## The OHDSI tools

OHDSI builds open-source tools for every stage:

- **For the ETL**: **WhiteRabbit** scans a source database and reports its tables, fields and value frequencies; **Rabbit-in-a-Hat** uses that scan to design and document the mapping to OMOP tables (mainly a specification document, though it can also produce a skeleton of the ETL's SQL and a test framework); **Usagi** helps map local codes to standard concepts.
- **For checking**: **Achilles** characterises a whole OMOP database (counts, distributions, trends); the **Data Quality Dashboard** runs about 4,000 parameterised checks (version 2.9.1), organised by the Kahn framework of conformance, completeness and plausibility.
- **For analysis**: **ATLAS** is a web application for defining concept sets and cohorts and running analyses without code; **HADES** is a collection of R packages for complete observational studies.
- **For learning**: **Eunomia** provides small synthetic OMOP datasets, like the one above. OHDSI's ETL-Synthea project converts Synthea's CSV output into OMOP.

The free online *Book of OHDSI* covers all of these in depth.

## How OMOP differs from FHIR

FHIR and OMOP are often presented as rivals. They do different jobs.

| | FHIR | OMOP CDM |
|---|---|---|
| Built for | Exchanging data between systems, one record or one patient at a time | Analysing data across many people and many databases |
| Shape | Nested resources, linked by references | Flat relational tables, linked by `person_id` |
| Codes | Whatever code systems the sender uses, several per element allowed | One standard concept per fact, source code kept alongside |
| Same fact, different systems | Can be represented several ways | Converted to one representation |
| Time coverage | Not modelled | `observation_period` says when the source could see events |
| Workflow detail | Rich: status, who recorded it, when, why | Mostly dropped |
| Where it lives | APIs, live systems, exports | Analytical databases, research networks |

A common architecture uses both: FHIR to collect and exchange data, OMOP to analyse it across sites. The conversion loses information (provenance, status history, the original structure), which is why the raw FHIR should be kept ([Part 2](../from-records-to-tables/#extract-load-transform)).

## Mapping FHIR to OMOP

HL7 published **FHIR to OMOP** as an informative implementation guide (version 1.0.0) in April 2026. It describes principles and patterns for converting core FHIR resources into OMOP 5.4 tables, using FHIR **StructureMaps** (rules for converting one structure into another) and **ConceptMaps** (tables from the codes of one system to those of another); a version 2.0.0 for trial use is in development.

In outline, a conversion:

1. **Creates persons.** Each `Patient` becomes a `person`, with sex and birth date converted to concepts and integers; the FHIR id goes in `person_source_value`.
2. **Derives observation periods**, usually from the span of each person's recorded events. This is a choice, and it matters: it defines when absence means something.
3. **Routes each record by the domain of its concept, not its FHIR resource type.** A FHIR `Condition` coded with a concept whose domain is *Observation* goes to the `observation` table. One blood pressure `Observation` becomes two `measurement` rows, one per component.
4. **Maps codes to standard concepts**, through the `concept_relationship` table (“Maps to”), keeping the source code.
5. **Checks the result** with the Data Quality Dashboard and Achilles.

For the capstone's views, step 1 and part of step 3 would look like this; the `concept` lookup needs the vocabularies from Athena:

```sql
-- person: one row per patient
SELECT row_number() OVER (ORDER BY patient_id) AS person_id,
       CASE gender WHEN 'male' THEN 8507 WHEN 'female' THEN 8532 ELSE 0 END AS gender_concept_id,
       year(birth_date) AS year_of_birth, month(birth_date) AS month_of_birth, day(birth_date) AS day_of_birth,
       patient_id AS person_source_value, gender AS gender_source_value
FROM read_parquet('data/views/patient.parquet');

-- drug_exposure: vaccines, mapped from CVX to their standard concepts
SELECT i.patient_id, CAST(i.occurred_at AS DATE) AS drug_exposure_start_date,
       i.cvx_code AS drug_source_value,
       src.concept_id AS drug_source_concept_id,
       std.concept_id AS drug_concept_id
FROM read_parquet('data/views/immunization.parquet') AS i
JOIN concept AS src ON src.vocabulary_id = 'CVX' AND src.concept_code = i.cvx_code
JOIN concept_relationship AS r ON r.concept_id_1 = src.concept_id AND r.relationship_id = 'Maps to'
JOIN concept AS std ON std.concept_id = r.concept_id_2
WHERE i.status = 'completed';
```

(`8507` and `8532` are OMOP's standard concepts for male and female. A real conversion also needs a `person_id` that stays the same when the data is reloaded, rather than a row number.)

## Going further

Parts [12](../omop-tables/) to [15](../omop-cohorts/), **OMOP in depth**, come after the capstone and work with real OMOP databases: querying the tables and vocabularies of an OHDSI sample, converting the capstone's records to OMOP with a mapping report, and defining cohorts and running quality checks.

## When to use OMOP

Consider OMOP when you want to join a research network, run published OHDSI studies, or use the OHDSI tools on your own data. For routine programme indicators reported to an HMIS, OMOP is usually more than you need: the conversion is a project in itself, and the indicators of [Part 6](../indicators/) are simpler to build directly from FHIR views. The two are not exclusive: the same raw FHIR can feed both.

## Things to try

1. In which OMOP table does a FHIR `Immunization` end up, and why not a table of its own?

   <details><summary>What you should see</summary>

   `drug_exposure`. OMOP routes records by the domain of their concept, and vaccines are in the Drug domain. The capstone's ETL in [Part 14](../omop-etl/) loads all 66,462 immunizations there.

   </details>

2. The capstone has 10,087 blood pressure readings. How many `measurement` rows should a conversion produce?

   <details><summary>What you should see</summary>

   20,174: each reading is one FHIR `Observation` with two components, systolic and diastolic, and becomes two rows, one per component. [Part 14](../omop-etl/#vaccines-and-blood-pressure)'s row counts confirm it.

   </details>

3. A FHIR `Condition` records *Full-time employment* (SNOMED CT `160903007`). Where does it go in OMOP?

   <details><summary>What you should see</summary>

   The `observation` table: the concept's domain is Observation, not Condition, so it is routed there whatever the FHIR resource type was. In the capstone's conversion 2,822 such records go there ([Part 14](../omop-etl/)).

   </details>

## Sources

- OHDSI Forums, *OMOP CDM v5.5 release*, 28 August 2026 ([forums.ohdsi.org](https://forums.ohdsi.org/t/omop-cdm-v5-5-release/25881)).
- OHDSI, *DataQualityDashboard*, README ([github.com/OHDSI/DataQualityDashboard](https://github.com/OHDSI/DataQualityDashboard)), and documentation for version 2.9.1: 24 check types, about 4,000 checks ([ohdsi.github.io](https://ohdsi.github.io/DataQualityDashboard/)), read 26 December 2026.
- OHDSI, *OMOP Common Data Model*, release v5.4 and its notes, including the v6.0 support statement ([github.com/OHDSI/CommonDataModel](https://github.com/OHDSI/CommonDataModel/releases)); CDM documentation ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/)).
- OHDSI, *The Book of OHDSI*: standardised vocabularies, ETL, data quality, glossary ([book.ohdsi.org](https://book.ohdsi.org/)); *Software tools* ([ohdsi.org](https://www.ohdsi.org/software-tools/)).
- OHDSI, Athena vocabulary download and the CPT-4 end user agreement ([athena.ohdsi.org](https://athena.ohdsi.org/)); HL7 Terminology, *OHDSI Standardized Vocabularies*, licence notes ([terminology.hl7.org](https://terminology.hl7.org/CodeSystem-OMOP.html)).
- Blacketer C, et al. Increasing trust in real-world evidence through evaluation of observational data quality. *Journal of the American Medical Informatics Association* 2021, describing the Data Quality Dashboard ([PMC8449628](https://pmc.ncbi.nlm.nih.gov/articles/PMC8449628/)).
- Kahn MG, et al. A harmonized data quality assessment terminology and framework for the secondary use of electronic health record data. *eGEMs* 2016;4(1):1244.
- OHDSI, *EunomiaDatasets*, Synthea27NjParquet (OMOP CDM 5.4), Apache 2.0 ([github.com/OHDSI/EunomiaDatasets](https://github.com/OHDSI/EunomiaDatasets)).
- HL7, *FHIR to OMOP* implementation guide, version 1.0.0, informative, published April 2026 ([hl7.org/fhir/uv/omop](https://hl7.org/fhir/uv/omop/INFORMATIVE1/en/)), and the continuous build for version 2.0.0 ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-omop-ig/)).
- Queries run with DuckDB 2.0.1 on the Eunomia sample, December 2026.

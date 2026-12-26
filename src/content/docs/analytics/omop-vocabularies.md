---
title: "OMOP vocabularies in practice"
description: "The concept table, standard and non-standard concepts, following “Maps to” from a source code, finding descendants in the hierarchy, rolling drugs up to ingredients, mapping local codes, and getting the vocabularies from Athena."
sidebar:
  order: 13
  label: "13. OMOP vocabularies in practice"
---

OMOP's tables are simple. Its vocabularies are where the work is: every code in every table points into them, and every study depends on them. This part queries them directly, on the GiBleed sample from [Part 12](../omop-tables/). The queries are the `vocab_*.sql` files in `examples/analytics/omop/sql/`.

## The concept table

Everything is a **concept**: a row in `concept` with an integer `concept_id`. Diagnoses, drugs, lab tests, units, sexes, visit types and type concepts all live in the same table. Here are the two concepts from the end of [Part 12](../omop-tables/), the ICD-10-CM code and the SNOMED CT concept it maps to:

```sql
select concept_id, concept_name, domain_id, vocabulary_id, concept_class_id,
       coalesce(standard_concept, '') as standard_concept, concept_code
from concept
where concept_id in (192671, 35208414)
order by concept_id;
```

```text
concept_id  concept_name                              domain_id  vocabulary_id  concept_class_id     standard_concept  concept_code
    192671  Gastrointestinal hemorrhage               Condition  SNOMED         Clinical Finding     S                 74474003
  35208414  Gastrointestinal hemorrhage, unspecified  Condition  ICD10CM        4-char billing code                    K92.2
```

The columns:

- **`concept_code`** is the code in its own vocabulary: SNOMED CT `74474003`, ICD-10-CM `K92.2`. `concept_id` is OMOP's own number for it. Never confuse the two: `192671` is not a SNOMED code.
- **`vocabulary_id`** says which code system the concept comes from.
- **`domain_id`** says which table its records go in.
- **`concept_class_id`** is the kind of concept within its vocabulary: a clinical finding, an ingredient, a branded drug.
- **`standard_concept`** is the key column. `S` means **standard**: the concept analysis uses, and the only kind allowed in a table's main `_concept_id` column. `C` means a **classification** concept, used to group others in the hierarchy but not stored in records. Empty means **non-standard**: a source code, which maps to a standard concept.

The rule behind OMOP's design is one standard concept for each meaning. For conditions the standard is usually SNOMED CT, for drugs RxNorm, for measurements LOINC. ICD-10-CM, national drug codes and other source vocabularies are kept as non-standard concepts, so a study written with standard concepts runs on data that came from any of them.

## Following "Maps to"

`concept_relationship` holds pairs of concepts and how they relate. The relationship that conversions use is **Maps to**: from a non-standard concept to the standard one that replaces it. The vocabulary used for the ETL in [Part 14](../omop-etl/) combines both samples' concepts, and has a few examples. This query runs on that vocabulary database, `data/omop/vocab.duckdb`, not on GiBleed's (open it the same way, with `duckdb.connect("data/omop/vocab.duckdb", read_only=True)`):

```sql
select s.vocabulary_id  as source_vocabulary,
       s.concept_code   as source_code,
       s.concept_name   as source_name,
       t.concept_id     as standard_concept_id,
       t.concept_name   as standard_name,
       t.domain_id      as domain
from concept s
join concept_relationship r on r.concept_id_1 = s.concept_id and r.relationship_id = 'Maps to'
join concept t on t.concept_id = r.concept_id_2
where s.vocabulary_id in ('ICD10CM', 'SNOMED', 'NDC')
  and s.concept_id <> t.concept_id
order by s.vocabulary_id, s.concept_code;
```

```text
source_vocabulary  source_code  source_name                                          standard_concept_id  standard_name                                        domain
ICD10CM            K92.2        Gastrointestinal hemorrhage, unspecified                          192671  Gastrointestinal hemorrhage                          Condition
NDC                00025152531  celecoxib 200 MG Oral Capsule [Celebrex]                         1118088  celecoxib 200 MG Oral Capsule [Celebrex]             Drug
NDC                00781178901  Diclofenac Sodium 75 MG Delayed Release Oral Tablet             40162359  Diclofenac Sodium 75 MG Delayed Release Oral Tablet  Drug
SNOMED             275272006    Brain damage - traumatic                                         4132546  Traumatic brain injury                               Condition
```

Three kinds of mapping, all through the same table:

- **A classification to a clinical terminology**: ICD-10-CM to SNOMED CT.
- **A product code to a drug concept**: a US National Drug Code (NDC), which identifies a package, to the RxNorm concept for the drug in it. The names look the same; the meaning changes from "this package" to "this drug".
- **An old concept to its replacement**: a SNOMED CT concept that is no longer standard, to the concept that superseded it.

A standard concept also has a "Maps to" relationship to itself, so a conversion can follow "Maps to" for every code without checking first whether it is already standard. One source code can map to more than one standard concept (a code that means "diabetes with kidney disease", say, can map to both conditions), and then one source record becomes two OMOP records.

## The hierarchy

`concept_ancestor` holds every ancestor of every standard concept, already worked out: one row per pair, with the number of levels between them. That makes "this concept and everything below it" a join, not a recursive search. How many condition records are there for *Sinusitis* itself, and for *Sinusitis* and everything below it?

```sql
select count(*) filter (where co.condition_concept_id = a.concept_id) as records_for_concept,
       count(*) as records_with_descendants
from concept a
join concept_ancestor ca on ca.ancestor_concept_id = a.concept_id
join condition_occurrence co on co.condition_concept_id = ca.descendant_concept_id
where a.concept_name = 'Sinusitis' and a.vocabulary_id = 'SNOMED';
```

`omop/run.py` writes the result to `data/omop/out/vocab_03_descendants.csv`:

<!-- check-output dir=examples/analytics run="cat data/omop/out/vocab_03_descendants.csv" -->
```text
records_for_concept,records_with_descendants
1001,20033
```

A concept is its own ancestor, at zero levels, so the join includes *Sinusitis* itself. A study of sinusitis that searched for *Sinusitis*'s own concept, `4283893` (the query prints counts only; `select concept_id from concept where concept_name = 'Sinusitis' and vocabulary_id = 'SNOMED'` shows the id), alone would find 1,001 records; with its descendants it finds 20,033. Every OHDSI cohort definition asks the same question for every concept it uses: this concept, or this concept and its descendants? The sample contains only the part of the hierarchy that its own records need; the full vocabularies hold millions of these rows. The query prints counts, not the descendant concepts themselves, because for conditions the hierarchy is SNOMED CT's, as the next paragraph explains, and this site does not print lists of codes worked out from it.

`concept_ancestor` is built from the source terminologies' own hierarchies, so for conditions it is SNOMED CT's hierarchy. SNOMED International's free Global Patient Set covers concept identifiers and terms, not relationships or the hierarchy, so using `concept_ancestor` for conditions in a real system needs a SNOMED CT licence ([terminologies guide, Part 4](../../terminology/snomed-ct-in-practice/#licensing)).

## Drugs: from products to ingredients

Drug records usually name a product: *Ibuprofen 200 MG Oral Tablet*. Most questions are about the ingredient. RxNorm's hierarchy, inside `concept_ancestor`, links each product to its ingredients, so one join rolls records up:

```sql
select a.concept_name                     as ingredient,
       count(distinct de.drug_concept_id) as products,
       count(distinct de.person_id)       as persons,
       count(*)                           as exposures
from drug_exposure de
join concept_ancestor ca on ca.descendant_concept_id = de.drug_concept_id
join concept a on a.concept_id = ca.ancestor_concept_id
where a.concept_class_id = 'Ingredient'
  and a.concept_id in (1112807, 1118084, 1124300, 1115008, 1177480)
group by a.concept_name
order by persons desc;
```

```text
ingredient  products  persons  exposures
Aspirin            1     1927       4380
celecoxib          1     1844       1844
Ibuprofen          2     1451       2148
Naproxen           2      959       1177
Diclofenac         1      850        850
```

Ibuprofen has two products in this sample (100 mg and 200 mg tablets), both counted under the ingredient. Celecoxib and diclofenac records were coded with the ingredient concept itself; since every concept is its own ancestor, the same join counts them. The `drug_era` table is built the same way: drug eras are per ingredient, not per product, so two prescriptions for different ibuprofen tablets a week apart join into one era.

## Mapping your own codes

Real sources use codes no vocabulary knows: a laboratory's own test codes, a clinic's own list of diagnoses. OMOP has a table for these, **`source_to_concept_map`**: one row per local code, with the standard concept it maps to. The local codes below are invented; the targets are concepts in the sample:

```sql
with source_to_concept_map(source_code, source_vocabulary_id, source_code_description, target_concept_id) as (
  values ('TEMP-O', 'CLINIC_LAB', 'Temperature, oral', 3006322),
  ('HB', 'CLINIC_LAB', 'Haemoglobin', 3000963),
  ('FLU-VAX', 'CLINIC_LAB', 'Seasonal flu jab', 40213154),
  ('XRAY-CH', 'CLINIC_LAB', 'Chest X-ray', 0)
)
select m.source_code, m.source_code_description, m.target_concept_id,
       coalesce(c.concept_name, '(no match)') as target_name,
       coalesce(c.domain_id, '') as domain,
       coalesce(c.standard_concept, '') as standard_concept
from source_to_concept_map m
left join concept c on c.concept_id = m.target_concept_id and m.target_concept_id <> 0
order by m.source_code;
```

```text
source_code  source_code_description  target_concept_id  target_name                                         domain       standard_concept
FLU-VAX      Seasonal flu jab                  40213154  Influenza, seasonal, injectable, preservative free  Drug         S
HB           Haemoglobin                        3000963  Hemoglobin                                          Measurement  S
TEMP-O       Temperature, oral                  3006322  Oral temperature                                    Measurement  S
XRAY-CH      Chest X-ray                              0  (no match)
```

The mapping decides more than the meaning. `FLU-VAX` maps to a concept in the Drug domain, so its records will go to `drug_exposure`, wherever the clinic kept them. `XRAY-CH` maps to `0`: in a real vocabulary a chest X-ray concept exists, but in this small sample it does not, so its records would keep their source value with no standard concept, invisible to any standard analysis.

Choosing targets is clinical work, not just technical. OHDSI's **Usagi** helps: you load a list of local codes with descriptions, it suggests standard concepts by how similar their terms are, and a person who knows the codes accepts, rejects or corrects each suggestion. The result is exported to `source_to_concept_map`. The [mapping part of the terminologies guide](../../terminology/mapping/) covers the same work with FHIR `ConceptMap`.

## Getting the vocabularies

The full vocabularies come from OHDSI's **Athena** site, where you choose the vocabularies you need and download them as files to load into your database. Athena needs a free account. Vocabularies that need a separate licence have no "select" button; you ask for them, and OHDSI's vocabulary team asks you to show your licence. What each needs is summarised on this guide's [Sources page](../sources/#licences-and-terms-of-use).

The vocabularies are released several times a year, and concepts change between releases: new concepts appear, old ones stop being standard and get a "Maps to" their replacement. Record which release each database uses. OMOP has a place for it, `cdm_source.vocabulary_version`. The two samples here use different releases (`v5.0 18-JAN-19` for GiBleed, `v5.0 09-APR-22*` for Synthea27Nj, asterisk included), which is fine for learning and not for real work: every database in a study should be converted with the same vocabulary release, or the same code can mean different concepts in different places.

## What to take from this part

- Every code is a row in `concept`. `standard_concept = 'S'` marks the concepts analysis uses; non-standard concepts map to them.
- "Maps to" in `concept_relationship` turns source codes into standard concepts, whatever vocabulary they came from.
- `concept_ancestor` makes "this concept and everything below it" a single join, for conditions and for drugs.
- Local codes go in `source_to_concept_map`, chosen by people who know them, with Usagi to help.
- Download the vocabularies from Athena, respect their licences, and record the release you used.

## Things to try

1. Find the standard concept that ICD-10-CM `K92.2` maps to, in `data/omop/vocab.duckdb`, by joining `concept` to `concept_relationship` with `relationship_id = 'Maps to'`.

   <details><summary>What you should see</summary>

   `192671`, *Gastrointestinal hemorrhage*, SNOMED: the same concept the cohorts in [Part 15](../omop-cohorts/) use. A study written with the SNOMED concept finds the bleeds whether the source recorded them in ICD-10-CM or SNOMED CT.

   </details>

2. In GiBleed, how many concepts are below *Gastrointestinal hemorrhage* (`192671`) in `concept_ancestor`, counting itself?

   <details><summary>What you should see</summary>

   One, itself: GiBleed's vocabulary is cut down to the concepts the sample uses, and its bleeds are all recorded with that one concept. Against the full vocabularies from Athena the same query returns many more. Test concept sets against the vocabulary you will run them on.

   </details>

## Sources

- OHDSI, *OMOP Common Data Model*: the vocabulary tables, `concept`, `concept_relationship`, `concept_ancestor` and `source_to_concept_map` ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/cdm54.html)).
- OHDSI, *The Book of OHDSI*, chapter 5, Standardized Vocabularies, CC0 ([ohdsi.github.io/TheBookOfOhdsi](https://ohdsi.github.io/TheBookOfOhdsi/StandardizedVocabularies.html)).
- OHDSI, *Software tools*: Athena and its licence-required vocabularies ([ohdsi.org](https://www.ohdsi.org/?p=11411)); *Usagi*, features and installation ([github.com/OHDSI/Usagi](https://github.com/OHDSI/Usagi), [ohdsi.github.io/Usagi](https://ohdsi.github.io/Usagi/installation.html)).
- OHDSI, *EunomiaDatasets*, GiBleed (CDM 5.5) and Synthea27NjParquet (CDM 5.4), commit 3d349dc, Apache 2.0 ([github.com/OHDSI/EunomiaDatasets](https://github.com/OHDSI/EunomiaDatasets)).
- SNOMED International, *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)).
- Queries run with DuckDB 2.0.1, December 2026; the code is in `examples/analytics/omop/`.

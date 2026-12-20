---
title: "Glossary"
description: "Glossary for the health data analytics and privacy guide: the terms used for pipelines, SQL-on-FHIR, cohorts and indicators, OMOP, data quality, privacy, de-identification and disclosure control."
sidebar:
  order: 20
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| Aggregate | A count or summary over a group of people, such as children vaccinated in a district in a month, as opposed to one row per person |
| Anonymised data | Data treated until the risk of identifying anyone is very small, judged for a specific release and recipient; under GDPR, outside the regulation's scope ([Part 8](../08-privacy-principles/#gdpr-european-union)) |
| Attribute disclosure | Learning something about a person without knowing which record is theirs, for example because everyone in their group shares it ([Part 9](../09-de-identification/#what-k-anonymity-does-not-protect)) |
| Bulk export | The FHIR `$export` operation, which writes a server's resources as NDJSON files, optionally only those changed since a date ([Part 2](../02-from-records-to-tables/#how-data-arrives)) |
| Cohort | The set of people who meet a definition at a point in time; in the capstone, one row per person per month ([Part 4](../04-modelling/#cohorts-one-row-per-person-per-period)) |
| Complement rule | Hiding a cell when too few people are *not* in the numerator, because 0% and 100% (and near them) reveal everyone in the group ([Part 10](../10-releasing-aggregates/#primary-suppression)) |
| Completeness | The data quality dimension asking whether expected data is there: fields filled, reports received ([Part 7](../07-data-quality/#completeness)) |
| Consistent suppression | Hiding a place in every period of a series if it fails the threshold in any period, so hidden values cannot be estimated from neighbouring periods ([Part 10](../10-releasing-aggregates/#consistent-suppression-the-same-districts-every-month)) |
| Concept ID | In OMOP, the integer that identifies a concept in the standardised vocabularies ([Part 5](../05-research-data-models/#the-standardised-vocabularies)) |
| Controller | Under GDPR, the organisation that decides why and how personal data is processed; a processor acts on its behalf |
| Data minimisation | Using only the data a purpose needs: the fewest people, fields and detail, for the shortest time ([Part 8](../08-privacy-principles/#minimisation)) |
| Data quality review (DQR) | WHO's framework and toolkit for assessing routine health facility data, now part of the Data Quality Assurance toolkit ([Part 7](../07-data-quality/#what-quality-means)) |
| Data sharing agreement | A written agreement between the holder and the receiver of data: purpose, fields, security, onward sharing, publication, retention ([Part 8](../08-privacy-principles/#governance)) |
| Date shifting | Moving all of one patient's dates by the same random number of days, keeping intervals exact ([Part 9](../09-de-identification/#date-shifting)) |
| Denominator | The people an indicator is about: who could be counted ([Part 6](../06-indicators/#the-definition)) |
| Differencing | Working out a hidden or small number by subtracting published figures that each look safe ([Part 10](../10-releasing-aggregates/#differencing)) |
| Differential privacy | A mathematical guarantee that a published result changes little whether or not any one person's data is included, achieved by adding calibrated noise ([Part 9](../09-de-identification/#differential-privacy-in-outline)) |
| DPIA | Data protection impact assessment: a structured look at what could go wrong with a new use of personal data, and how to reduce the risks |
| DuckDB | An open-source analytical database that runs inside a program, with no server, and reads Parquet, CSV and JSON files directly ([Part 2](../02-from-records-to-tables/#engines)) |
| ELT | Extract, load, transform: copy data as it is, then reshape it with SQL in the analytical engine ([Part 2](../02-from-records-to-tables/#extract-load-transform)) |
| Epsilon (ε) | In differential privacy, the privacy budget: smaller means more noise and stronger protection |
| ETL | Extract, transform, load: reshape data before loading it; compare ELT |
| Equivalence class | In k-anonymity, a group of rows with identical quasi-identifiers |
| Expert Determination | One of HIPAA's two de-identification methods: a qualified expert documents that the risk of identification is very small ([Part 8](../08-privacy-principles/#hipaa-united-states)) |
| Five Safes | A framework for governed data access: safe projects, people, settings, data and outputs ([Part 8](../08-privacy-principles/#the-five-safes)) |
| FHIRPath | The path language used to select values from FHIR resources, as in `name.first().family` ([FHIR guide](../../fhir/)) |
| Generalisation | Replacing a value with a broader one, such as a birth date with a year or a village with a district ([Part 9](../09-de-identification/#generalisation-and-suppression)) |
| Governance | The roles, agreements, approvals and controls that decide who may do what with data, and who checks ([Part 8](../08-privacy-principles/#governance)) |
| HMAC | A keyed hash: a hash that mixes in a secret key, so only the key holder can compute it (RFC 2104) ([Part 9](../09-de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt)) |
| HMIS | Health management information system, where routine aggregate health data is reported and analysed; DHIS2 is a common one ([Part 6](../06-indicators/#reporting-to-an-hmis)) |
| Incremental load | Processing only records that are new or changed since the last run ([Part 2](../02-from-records-to-tables/#incremental-updates)) |
| Indicator | A defined measure, usually a numerator over a denominator, reported by place and period ([Part 6](../06-indicators/)) |
| Internal consistency | The data quality dimension asking whether data agrees with itself: plausible values, no impossible sequences, stable trends ([Part 7](../07-data-quality/#consistency)) |
| k-anonymity | A table is k-anonymous if every combination of quasi-identifiers appears at least *k* times ([Part 9](../09-de-identification/#k-anonymity)) |
| l-diversity | A refinement of k-anonymity requiring at least *l* different values of the sensitive attribute in each group ([Part 9](../09-de-identification/#without-place-k-and-l)) |
| Laplace mechanism | The basic differential privacy method for counts: add random noise from a Laplace distribution with scale sensitivity/ε |
| Limited data set | Under HIPAA, data with direct identifiers removed but some dates and geography kept, shared under a data use agreement |
| `MeasureReport` | The FHIR resource that holds the results of evaluating a `Measure` for a period, with counts per population and stratum ([Part 6](../06-indicators/#indicators-as-fhir-measures)) |
| `Measure` | The FHIR resource that defines an indicator: populations, scoring, stratifiers and logic ([Part 6](../06-indicators/#indicators-as-fhir-measures)) |
| Modified z-score | An outlier score based on the median and median absolute deviation, robust to the outliers it looks for ([Part 7](../07-data-quality/#outliers)) |
| MAD | Median absolute deviation: the median distance of values from their median, used by the modified z-score ([Part 7](../07-data-quality/#outliers)) |
| NDJSON | Newline-delimited JSON: one JSON object per line; the format of FHIR bulk export |
| Numerator | The people in the denominator who meet the indicator's condition ([Part 6](../06-indicators/#the-definition)) |
| OHDSI | Observational Health Data Sciences and Informatics: the open community that maintains OMOP and its tools ([Part 5](../05-research-data-models/)) |
| OMOP CDM | The Observational Medical Outcomes Partnership Common Data Model: a standard relational schema for observational research, current version 5.4 ([Part 5](../05-research-data-models/)) |
| Outlier | A value far from what is expected given its neighbours, worth investigating rather than deleting ([Part 7](../07-data-quality/#outliers)) |
| Parquet | A columnar, compressed file format for tables, read by most analytical engines ([Part 2](../02-from-records-to-tables/#file-formats-ndjson-csv-and-parquet)) |
| Patient-level | Data with one row per person (or per person per period), as opposed to aggregate |
| PHI | Protected health information: health information covered by the HIPAA Privacy Rule ([Part 8](../08-privacy-principles/#hipaa-united-states)) |
| Primary suppression | Hiding a table cell because its count, or its complement, is below a threshold ([Part 10](../10-releasing-aggregates/#primary-suppression)) |
| Pseudonymisation | Replacing direct identifiers with codes, so that records can be linked back only with extra information kept separately; the result is still personal data ([Part 9](../09-de-identification/)) |
| Purpose limitation | The principle that data collected for one purpose is not used for an incompatible one without a proper basis ([Part 8](../08-privacy-principles/#purpose-and-consent)) |
| Quasi-identifier | A field that does not identify anyone alone but can in combination: birth date, sex, place, dates of events ([Part 8](../08-privacy-principles/#identifiers-quasi-identifiers-and-sensitive-attributes)) |
| Re-identification | Linking a de-identified record back to the person it describes |
| Reporting period | The time span an indicator value covers, such as a calendar month ([Part 4](../04-modelling/#time-windows-and-periods)) |
| Safe Harbor | One of HIPAA's two de-identification methods: remove 18 kinds of identifier and have no actual knowledge that the rest identifies anyone ([Part 8](../08-privacy-principles/#hipaa-united-states)) |
| Secondary suppression | Hiding extra cells so that suppressed cells cannot be worked out from totals ([Part 10](../10-releasing-aggregates/#secondary-suppression)) |
| Secondary use | Using health data for a purpose other than the care it was collected for, such as monitoring or research |
| Sensitivity | In differential privacy, the most one person can change a result; 1 for a count |
| Special category data | Under GDPR Article 9, data whose processing is prohibited unless a listed condition applies; includes health data |
| SQL-on-FHIR | The specification for flattening FHIR resources into tables with ViewDefinitions (version 2.0.0 published by the SQL on FHIR project; HL7 from version 3) ([Part 3](../03-sql-on-fhir/)) |
| Staging | The model layer that cleans and types the flattened data: one clean row per thing ([Part 4](../04-modelling/#staging-one-clean-row-per-thing)) |
| Statistical disclosure control | The methods that stop published statistics revealing individuals ([Part 10](../10-releasing-aggregates/)) |
| Stratifier | A category an indicator is broken down by, such as district, sex or age group ([Part 6](../06-indicators/#the-definition)) |
| Synthea | An open-source simulator that generates realistic synthetic patient records in FHIR and other formats |
| Synthetic data | Records of people who never existed; generated by a simulator, as here, or by a model trained on real data |
| Timeliness | The data quality dimension asking whether data arrives in time to be used ([Part 7](../07-data-quality/#timeliness)) |
| Trusted research environment | A secure computing environment where approved people analyse sensitive data, and only checked outputs leave |
| Value set | A list of codes, from one or more code systems, that together mean one thing, such as “measles-containing vaccines” ([terminologies guide](../../terminology/08-value-set-design/)) |
| View runner | A program that executes ViewDefinitions over FHIR resources and produces rows, such as the capstone's `viewrun.py` or pysof ([Part 3](../03-sql-on-fhir/#running-views)) |
| ViewDefinition | The SQL-on-FHIR resource that defines a table: the resource type, columns as FHIRPath expressions, filters and unnesting ([Part 3](../03-sql-on-fhir/#a-first-view)) |

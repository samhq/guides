---
title: "Glossary"
description: "Glossary for the health data analytics guide: the terms used for pipelines, SQL-on-FHIR, cohorts and indicators, OMOP, data quality, privacy, de-identification and disclosure control."
sidebar:
  order: 20
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| Aggregate | A count or summary over a group of people, such as children vaccinated in a district in a month, as opposed to one row per person |
| Anonymised data | Data treated until the risk of identifying anyone is very small, judged for a specific release and recipient; under GDPR, outside the regulation's scope ([Part 8](../privacy-principles/#gdpr-european-union)) |
| Attack advantage | In a membership inference test, the best true-positive rate minus false-positive rate an attacker can reach: 0 means the model gives nothing away, 1 means it always does ([Part 16](../machine-learning/#8-what-a-model-remembers)) |
| Attribute disclosure | Learning something about a person without knowing which record is theirs, for example because everyone in their group shares it ([Part 9](../de-identification/#what-k-anonymity-does-not-protect)) |
| AUROC | Area under the receiver operating characteristic curve: the chance a model scores a randomly chosen person who had the outcome higher than one who did not. 0.5 is chance, 1 is perfect; it says nothing about calibration ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Brier score | The mean squared difference between predicted probabilities and what happened (0 or 1); lower is better ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Bulk export | The FHIR `$export` operation, which writes a server's resources as NDJSON files, optionally only those changed since a date ([Part 2](../from-records-to-tables/#how-data-arrives)) |
| Calibration (of a model) | Whether a model's probabilities come true at the stated rate: of people given 20%, about 20% have the outcome ([Part 16](../machine-learning/#5-calibration)) |
| Canonical URL | The permanent address that identifies a FHIR definition, such as a profile or a logical model, wherever copies of it are stored ([Part 3](../sql-on-fhir/#whats-changing-in-version-3)) |
| CapabilityStatement | The FHIR resource in which a server says what it supports: resources, searches and operations ([Part 3](../sql-on-fhir/#runners-inside-servers-and-engines)) |
| Civil registration and vital statistics (CRVS) | The registers of births, deaths and causes of death, and the statistics made from them; the usual source of population denominators ([Part 6](../indicators/#two-kinds-of-denominator)) |
| CodeableConcept | FHIR's data type for a coded value: one or more codings (code system and code) plus optional text ([How to use this guide](../#fhir-in-a-few-lines)) |
| Cohort | The set of people who meet a definition at a point in time; in the capstone, one row per person per month ([Part 4](../modelling/#cohorts-one-row-per-person-per-period)) |
| Complement rule | Hiding a cell when too few people are *not* in the numerator, because 0% and 100% (and near them) reveal everyone in the group ([Part 10](../releasing-aggregates/#primary-suppression)) |
| Completeness | The data quality dimension asking whether expected data is there: fields filled, reports received ([Part 7](../data-quality/#completeness)) |
| Concept ancestor | The OMOP table that lists every ancestor of every standard concept, with the number of levels between them, so "this concept and its descendants" is one join ([Part 13](../omop-vocabularies/#the-hierarchy)) |
| Concept ID | In OMOP, the integer that identifies a concept in the standardised vocabularies ([Part 5](../research-data-models/#the-standardised-vocabularies)) |
| ConceptMap | A FHIR resource that maps codes in one code system to codes in another ([Part 5](../research-data-models/#mapping-fhir-to-omop)) |
| Confidence interval | A range that, with a stated probability such as 95%, contains the true value an estimate is measuring; wide when the count is small ([Part 10](../releasing-aggregates/#how-sure-is-a-percentage)) |
| Consistent suppression | Hiding a place in every period of a series if it fails the threshold in any period, so hidden values cannot be estimated from neighbouring periods ([Part 10](../releasing-aggregates/#consistent-suppression-the-same-districts-every-month)) |
| Controller | Under GDPR, the organisation that decides why and how personal data is processed; a processor acts on its behalf |
| Cross-validation | Judging a model by splitting one table into parts (five here), training on all but one and testing on the one left out, in turn ([Part 16](../machine-learning/#3-how-you-split)) |
| CVX | The US list of vaccine codes, used by Synthea; `03` is MMR ([How to use this guide](../#code-lists-used-in-this-guide)) |
| Data minimisation | Using only the data a purpose needs: the fewest people, fields and detail, for the shortest time ([Part 8](../privacy-principles/#minimisation)) |
| Data Quality Dashboard | OHDSI's tool that runs parameterised conformance, completeness and plausibility checks on an OMOP database ([Part 15](../omop-cohorts/#checking-data-quality)) |
| Data quality review (DQR) | WHO's framework and toolkit for assessing routine health facility data, now part of the Data Quality Assurance toolkit ([Part 7](../data-quality/#what-quality-means)) |
| Data sharing agreement | A written agreement between the holder and the receiver of data: purpose, fields, security, onward sharing, publication, retention ([Part 8](../privacy-principles/#governance)) |
| Data verification | Recounting reported figures from the source registers at a sample of facilities, to measure how accurate the reports are ([Part 7](../data-quality/#checking-the-data-against-the-source)) |
| Date shifting | Moving all of one patient's dates by the same random number of days, keeping intervals exact ([Part 9](../de-identification/#date-shifting)) |
| Decision curve analysis | A way of weighing a model's true positives against its false positives at each threshold, in terms of the decision it supports ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Decision tree | A model that asks a series of yes-or-no questions about the features and ends in leaves of training patients ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Denominator | The people an indicator is about: who could be counted ([Part 6](../indicators/#the-definition)) |
| Diastolic | The lower number of a blood pressure reading, the pressure between heartbeats, in mmHg ([How to use this guide](../#clinical-words)) |
| Differencing | Working out a hidden or small number by subtracting published figures that each look safe ([Part 10](../releasing-aggregates/#differencing)) |
| Differential privacy | A mathematical guarantee that a published result changes little whether or not any one person's data is included, achieved by adding calibrated noise ([Part 9](../de-identification/#differential-privacy-in-outline)) |
| Differentially private training | Training a model with calibrated noise added, so that it carries a formal differential privacy guarantee, at a cost in accuracy ([Part 16](../machine-learning/#8-what-a-model-remembers)) |
| Domain (OMOP) | The kind of thing a concept describes, such as Condition, Drug or Observation; a record goes to the table of its standard concept's domain ([Part 12](../omop-tables/#one-persons-records)) |
| DPIA | Data protection impact assessment: a structured look at what could go wrong with a new use of personal data, and how to reduce the risks |
| Drift | A change in a model's inputs or in the meaning of its outcome after training, which makes its predictions wrong without any error ([Part 16](../machine-learning/#7-drift)) |
| DuckDB | An open-source analytical database that runs inside a program, with no server, and reads Parquet, CSV and JSON files directly ([Part 2](../from-records-to-tables/#engines)) |
| eCQM | Electronic clinical quality measure: a quality measure written to be computed from electronic health records, such as the US CMS165 ([Part 6](../indicators/#how-standard-measures-treat-people-without-a-reading)) |
| EHR (electronic health record) | The system in which clinicians record and look up a patient's care. EMR (electronic medical record) means the same thing on this site |
| Eligible population | Everyone a measure applies to before any condition on data being present; the standard hypertension measures use it as the denominator ([Part 6](../indicators/#how-standard-measures-treat-people-without-a-reading)) |
| ELT | Extract, load, transform: copy data as it is, then reshape it with SQL in the analytical engine ([Part 2](../from-records-to-tables/#extract-load-transform)) |
| Epsilon (ε) | In differential privacy, the privacy budget: smaller means more noise and stronger protection |
| Equivalence class | In k-anonymity, a group of rows with identical quasi-identifiers |
| Era | In OMOP, a span that joins records of the same condition or drug ingredient that start within 30 days of the previous one into one episode ([Part 12](../omop-tables/#eras)) |
| Essential hypertension | High blood pressure with no single identified cause, the common kind; SNOMED CT `59621000` in this guide ([How to use this guide](../#clinical-words)) |
| ETL | Extract, transform, load: reshape data before loading it; compare ELT. In OMOP, the usual name for any conversion of source data into OMOP tables ([Part 14](../omop-etl/)) |
| European Health Data Space (EHDS) | The EU regulation on the primary and secondary use of electronic health data, Regulation (EU) 2025/327 ([Part 8](../privacy-principles/#the-european-health-data-space)) |
| Event (in model evaluation) | A person in whom the predicted outcome happened; how sure an evaluation can be depends on the number of events, not of people ([Part 16](../machine-learning/#6-subgroups)) |
| Expert Determination | One of HIPAA's two de-identification methods: a qualified expert documents that the risk of identification is very small ([Part 8](../privacy-principles/#hipaa-united-states)) |
| External validation | Testing a model on data from another place or setting than the one it was built in ([Part 16](../machine-learning/#3-how-you-split)) |
| Feature | An input to a prediction model, such as age or the last blood pressure reading, known at the index date ([Part 16](../machine-learning/#where-machine-learning-fits)) |
| Federated learning | Training a model by sending it to each site's data instead of gathering the data in one place; the model updates can still leak ([Part 16](../machine-learning/#8-what-a-model-remembers)) |
| Federated network | Organisations that each keep their own data, run the same analysis locally and share only aggregate results, as in OHDSI's network studies ([Part 5](../research-data-models/#omop-and-ohdsi)) |
| FHIR | Fast Healthcare Interoperability Resources, the HL7 standard for exchanging health records as resources; the guide's records arrive as FHIR ([How to use this guide](../#fhir-in-a-few-lines)) |
| FHIRPath | The path language used to select values from FHIR resources, as in `name.first().family` ([FHIR guide](../../fhir/)) |
| Five Safes | A framework for governed data access: safe projects, people, settings, data and outputs ([Part 8](../privacy-principles/#the-five-safes)) |
| Generalisation | Replacing a value with a broader one, such as a birth date with a year or a village with a district ([Part 9](../de-identification/#generalisation-and-suppression)) |
| Governance | The roles, agreements, approvals and controls that decide who may do what with data, and who checks ([Part 8](../privacy-principles/#governance)) |
| Gradient boosting | A model built from many small decision trees, each trained to correct the errors of those before it ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Health data access body | Under the EHDS, the national body that issues permits for the secondary use of health data ([Part 8](../privacy-principles/#the-european-health-data-space)) |
| HL7 version 2 (HL7 v2) | The older, pipe-delimited messaging standard still used inside most hospitals for admissions, orders and results |
| HMAC | A keyed hash: a hash that mixes in a secret key, so only the key holder can compute it (RFC 2104) ([Part 9](../de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt)) |
| HMIS | Health management information system, where routine aggregate health data is reported and analysed; DHIS2 is a common one ([Part 6](../indicators/#reporting-to-an-hmis)) |
| Incidence rate | The number of people with a new outcome divided by the person-time at risk, often per 1,000 person-years ([Part 15](../omop-cohorts/#counting-an-outcome)) |
| Incremental load | Processing only records that are new or changed since the last run ([Part 2](../from-records-to-tables/#incremental-updates)) |
| Index date | The moment a prediction is made: features come only from before it, the label from after it ([Part 16](../machine-learning/#1-a-prediction-table)) |
| Indicator | A defined measure, usually a numerator over a denominator, reported by place and period ([Part 6](../indicators/)) |
| Internal consistency | The data quality dimension asking whether data agrees with itself: plausible values, no impossible sequences, stable trends ([Part 7](../data-quality/#consistency)) |
| k-anonymity | A table is k-anonymous if every combination of quasi-identifiers appears at least *k* times ([Part 9](../de-identification/#k-anonymity)) |
| l-diversity | A refinement of k-anonymity requiring at least *l* different values of the sensitive attribute in each group ([Part 9](../de-identification/#without-place-k-and-l)) |
| Label | In a prediction table, the outcome a model learns to predict, taken from after the index date ([Part 16](../machine-learning/#where-machine-learning-fits)) |
| Laplace mechanism | The basic differential privacy method for counts: add random noise from a Laplace distribution with scale sensitivity/ε |
| Leaf | The end of a decision tree's questions: a group of training patients whose outcomes give the prediction for anyone who lands there ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Leakage | Information in a model's features that would not exist when the prediction is made, which makes the model look better than it is ([Part 16](../machine-learning/#2-leakage)) |
| Limited data set | Under HIPAA, data with direct identifiers removed but some dates and geography kept, shared under a data use agreement |
| Lineage | The record of which inputs and code produced each output of a pipeline ([Part 7](../data-quality/#building-checks-into-a-pipeline)) |
| Logical model | A data structure defined in FHIR's format that is not itself a FHIR resource; ViewDefinition is one in SQL on FHIR 2.0.0 ([Part 3](../sql-on-fhir/#whats-changing-in-version-3)) |
| Logistic regression | A model that gives each feature a weight, adds up the weighted features and turns the sum into a probability ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| LOINC | A code system for laboratory tests and clinical measurements, such as blood pressure ([How to use this guide](../#code-lists-used-in-this-guide)) |
| MAD | Median absolute deviation: the median distance of values from their median, used by the modified z-score ([Part 7](../data-quality/#outliers)) |
| Maps to | The OMOP relationship from a non-standard concept, such as an ICD-10-CM code, to the standard concept that replaces it ([Part 13](../omop-vocabularies/#following-maps-to)) |
| MCV1 | The first dose of measles-containing vaccine ([How to use this guide](../#clinical-words)) |
| `Measure` | The FHIR resource that defines an indicator: populations, scoring, stratifiers and logic ([Part 6](../indicators/#indicators-as-fhir-measures)) |
| `MeasureReport` | The FHIR resource that holds the results of evaluating a `Measure` for a period, with counts per population and stratum ([Part 6](../indicators/#indicators-as-fhir-measures)) |
| Membership inference | Guessing from a model's outputs whether a person was in its training data ([Part 16](../machine-learning/#8-what-a-model-remembers)) |
| Model card | A short document describing a model's intended use, data, performance, limits and monitoring ([Part 16](../machine-learning/#9-getting-a-prediction-to-a-clinician)) |
| Modified z-score | An outlier score based on the median and median absolute deviation, robust to the outliers it looks for ([Part 7](../data-quality/#outliers)) |
| NDJSON | Newline-delimited JSON: one JSON object per line; the format of FHIR bulk export |
| New user | A person starting a drug for the first time, usually required to have a period of observation before with no use of it ([Part 15](../omop-cohorts/#new-users-of-two-drugs)) |
| Numerator | The people in the denominator who meet the indicator's condition ([Part 6](../indicators/#the-definition)) |
| Observation period | In OMOP, a span of time in which the database can see a person's records; outside it, a missing record means nothing ([Part 12](../omop-tables/#observation-periods)) |
| OHDSI | Observational Health Data Sciences and Informatics: the open community that maintains OMOP and its tools ([Part 5](../research-data-models/)) |
| OMOP CDM | The Observational Medical Outcomes Partnership Common Data Model: a standard relational schema for observational research, current version 5.5 ([Part 5](../research-data-models/), [Part 12](../omop-tables/)) |
| Outlier | A value far from what is expected given its neighbours, worth investigating rather than deleting ([Part 7](../data-quality/#outliers)) |
| Parquet | A columnar, compressed file format for tables, read by most analytical engines ([Part 2](../from-records-to-tables/#file-formats-ndjson-csv-and-parquet)) |
| Patient-level | Data with one row per person (or per person per period), as opposed to aggregate |
| Person-time | The total time people are at risk, such as person-years, ending for each person at their first outcome; the denominator of an incidence rate ([Part 15](../omop-cohorts/#counting-an-outcome)) |
| PHI | Protected health information: health information covered by the HIPAA Privacy Rule ([Part 8](../privacy-principles/#hipaa-united-states)) |
| Population stability index (PSI) | A measure of how far a feature's distribution has moved since training; below 0.1 is commonly read as stable, above 0.25 as a large shift ([Part 16](../machine-learning/#7-drift)) |
| Population-based indicator | An indicator whose denominator is an estimate of the whole population, usually from a census, rather than people in the records ([Part 6](../indicators/#two-kinds-of-denominator)) |
| Positive predictive value (PPV) | Of the people a model or test flags, the share who really have the outcome ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Prediction model | A function, learned from past data, that estimates the probability of an outcome for one person ([Part 16](../machine-learning/)) |
| Primary suppression | Hiding a table cell because its count, or its complement, is below a threshold ([Part 10](../releasing-aggregates/#primary-suppression)) |
| Privacy-preserving record linkage | Linking two organisations' records by comparing encoded names and dates instead of the identifiers themselves ([Part 9](../de-identification/#tools-for-real-releases)) |
| Profile | A set of extra rules that a resource, or a view, must meet on top of its base definition ([Part 3](../sql-on-fhir/#what-views-cannot-do)) |
| Propensity score | A person's estimated chance of receiving one treatment rather than another, given their characteristics, used to compare like with like ([Part 15](../omop-cohorts/#counting-an-outcome)) |
| Pseudonymisation | Replacing direct identifiers with codes, so that records can be linked back only with extra information kept separately; the result is still personal data ([Part 9](../de-identification/)) |
| Purpose limitation | The principle that data collected for one purpose is not used for an incompatible one without a proper basis ([Part 8](../privacy-principles/#purpose-and-consent)) |
| Quasi-identifier | A field that does not identify anyone alone but can in combination: birth date, sex, place, dates of events ([Part 8](../privacy-principles/#identifiers-quasi-identifiers-and-sensitive-attributes)) |
| Random forest | A model that averages many decision trees, each grown on a random sample of the training patients ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Re-identification | Linking a de-identified record back to the person it describes |
| Recalibration | Adjusting a model's probabilities to come true on recent local data, without retraining it ([Part 16](../machine-learning/#5-calibration)) |
| Register-based indicator | An indicator whose numerator and denominator both come from the same register or records system; also called patient-based ([Part 6](../indicators/#two-kinds-of-denominator)) |
| Regularisation | Penalising a model for complexity (large weights, deep trees), so that it learns patterns rather than individual patients ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Reporting period | The time span an indicator value covers, such as a calendar month ([Part 4](../modelling/#time-windows-and-periods)) |
| Resource | In FHIR, one record of one kind, such as a `Patient` or an `Observation`, with an id ([How to use this guide](../#fhir-in-a-few-lines)) |
| RiskAssessment | The FHIR resource for a prediction about a patient: the outcome, its probability, the period and the method ([Part 16](../machine-learning/#9-getting-a-prediction-to-a-clinician)) |
| Safe Harbor | One of HIPAA's two de-identification methods: remove 18 kinds of identifier and have no actual knowledge that the rest identifies anyone ([Part 8](../privacy-principles/#hipaa-united-states)) |
| Secondary suppression | Hiding extra cells so that suppressed cells cannot be worked out from totals ([Part 10](../releasing-aggregates/#secondary-suppression)) |
| Secondary use | Using health data for a purpose other than the care it was collected for, such as monitoring or research |
| Sensitivity | In differential privacy, the most one person can change a result; 1 for a count ([Part 10](../releasing-aggregates/)). For a model or test, it means something else: of the people who have the outcome, the share it flags ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| SNOMED CT | A clinical terminology for diagnoses, findings and procedures ([terminologies guide](../../terminology/snomed-ct-the-model/)) |
| Source value | In OMOP, a code or value as it appeared in the source, kept beside the standard concept for tracing, not for analysis ([Part 12](../omop-tables/#three-columns-for-one-code)) |
| Special category data | Under GDPR Article 9, data whose processing is prohibited unless a listed condition applies; includes health data |
| SQL-on-FHIR | The specification for flattening FHIR resources into tables with ViewDefinitions (version 2.0.0 published by the SQL on FHIR project; HL7 from version 3) ([Part 3](../sql-on-fhir/)) |
| Staging | The model layer that cleans and types the flattened data: one clean row per thing ([Part 4](../modelling/#staging-one-clean-row-per-thing)) |
| Standard concept | In OMOP, the one concept chosen to represent a meaning, marked `S`; the only kind allowed in a table's main concept column ([Part 13](../omop-vocabularies/#the-concept-table)) |
| Statistical disclosure control | The methods that stop published statistics revealing individuals ([Part 10](../releasing-aggregates/)) |
| Stratifier | A category an indicator is broken down by, such as district, sex or age group ([Part 6](../indicators/#the-definition)) |
| StructureMap | A FHIR resource holding rules for converting data from one structure into another ([Part 5](../research-data-models/#mapping-fhir-to-omop)) |
| Synthea | An open-source simulator that generates realistic synthetic patient records in FHIR and other formats |
| Synthetic data | Records of people who never existed; generated by a simulator, as here, or by a model trained on real data |
| Systolic | The upper number of a blood pressure reading, the pressure as the heart beats, in mmHg ([How to use this guide](../#clinical-words)) |
| Temporal validation | Training a model on one period and testing it on a later one, as it will be used ([Part 16](../machine-learning/#3-how-you-split)) |
| Threshold | The predicted risk above which a model's output leads to action, such as a call or an alert ([Part 16](../machine-learning/#4-is-it-better-than-a-rule)) |
| Time at risk | For an incidence rate, the time during which a person could have a first outcome: from entry until the first outcome or the end of follow-up ([Part 15](../omop-cohorts/#counting-an-outcome)) |
| Timeliness | The data quality dimension asking whether data arrives in time to be used ([Part 7](../data-quality/#timeliness)) |
| Training | Choosing a model's parameters from past examples whose outcome is known ([Part 16](../machine-learning/#where-machine-learning-fits)) |
| Trusted research environment | A secure computing environment where approved people analyse sensitive data, and only checked outputs leave |
| Type concept | In OMOP, a concept recording where a record came from, such as an EHR diagnosis or a written prescription ([Part 12](../omop-tables/#one-persons-records)) |
| UMLS | The Unified Medical Language System of the US National Library of Medicine, which distributes many vocabularies, some needing an account ([Part 5](../research-data-models/#the-standardised-vocabularies)) |
| Value set | A list of codes, from one or more code systems, that together mean one thing, such as “measles-containing vaccines” ([terminologies guide](../../terminology/value-set-design/)) |
| Verification factor | The recounted value divided by the reported value; below 1 means over-reporting, above 1 under-reporting ([Part 7](../data-quality/#checking-the-data-against-the-source)) |
| View runner | A program that executes ViewDefinitions over FHIR resources and produces rows, such as the capstone's `viewrun.py` or pysof ([Part 3](../sql-on-fhir/#running-views)) |
| ViewDefinition | The SQL-on-FHIR resource that defines a table: the resource type, columns as FHIRPath expressions, filters and unnesting ([Part 3](../sql-on-fhir/#a-first-view)) |
| Wilson interval | A confidence interval for a proportion that stays between 0% and 100% and behaves well for small counts ([Part 10](../releasing-aggregates/#how-sure-is-a-percentage)) |

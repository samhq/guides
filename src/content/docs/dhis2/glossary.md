---
title: "Glossary"
description: "Glossary for the DHIS2 guide: DHIS2 terms, and the few FHIR and CQL terms the guide uses."
sidebar:
  order: 20
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| ADX | Aggregate Data Exchange, an IHE XML format for aggregate data; DHIS2 accepts it on `/api/dataValueSets` |
| Aggregate data | Numbers for a place and period, such as doses given at a facility in a month, with no individuals |
| Aggregation type | How a data element's values combine across places and periods: SUM, AVERAGE, AVERAGE_SUM_ORG_UNIT and others |
| Analytics tables | Pre-computed tables that analytics, indicators and dashboards read from; rebuilt by a scheduled job |
| Annualisation | Scaling a yearly denominator to the length of the period, so monthly coverage is comparable with yearly |
| Approval | A workflow in which data for a period and org unit is reviewed and approved level by level; approved data is locked |
| Atomic import | An import where one invalid value rejects the whole set (`atomic=true`) |
| Attribute option combo (AOC) | The second category dimension of a value, describing the whole report (a project, a funder); `default` when unused |
| Authority | A permission granted through a user role, such as `F_DATAVALUE_ADD` to send data values |
| Capture scope | The org units a user may enter data for: their data capture org units and everything below them |
| Category | One way of splitting a number, such as age group or location; made of category options |
| Category combo | A set of categories applied together to a data element or data set |
| Category option | One value of a category, such as “<1y” or “Outreach” |
| Category option combo (COC) | One combination of options from a category combo, such as “Fixed, <1y”; one cell of a data element |
| Client registry | A service that matches registrations of people across systems and gives each person one lasting identifier; also called a master patient index |
| Code | A human-readable identifier on most DHIS2 objects, such as `OU_559`; optional, and when set unique among objects of the same type (two objects of different types may share one) |
| Completeness | The share of expected reports that were marked complete |
| CQL | Clinical Quality Language, HL7's language for clinical logic such as which doses count; the capstone's second version is written in it |
| CVX | The US CDC's code system for vaccines, used in many FHIR examples; 05 is measles virus vaccine |
| DAK | Digital Adaptation Kit: the part of a WHO SMART guideline that lists data elements, decision logic and indicators, in spreadsheets |
| Data element | What is counted, such as “Measles doses given” |
| Data set | A form: a group of data elements reported together, for a period type, by assigned org units |
| Data value | One number: data element, COC, AOC, org unit and period |
| Data value set | A batch of data values, the JSON (or XML, CSV, ADX) sent to `/api/dataValueSets` |
| Default | The built-in category combo, category, option and COC used when a value is not split (`HllvX50cXC0`) |
| Disaggregation | Splitting a number into parts, such as by age or fixed and outreach; in DHIS2, the category model |
| Dropout rate | The share of children who started a vaccination schedule but did not get a later vaccine, such as (Penta 1 − measles) ÷ Penta 1 × 100 |
| Dry run | An import that validates without storing (`dryRun=true`) |
| Enrollment | A tracked entity's registration in a tracker program |
| EPI | Expanded Programme on Immunization: a country's national immunisation programme |
| Event | One occurrence of a program stage: a visit, a test, a dose |
| Event data | Single, anonymous events not linked to a person over time, such as one malaria test result; recorded in event programs |
| Expiry days | How many days after a period ends data can still be entered |
| FHIR | HL7's standard for exchanging health data as resources (Patient, Immunization, Location…) over a REST API |
| HISP | Health Information Systems Programme: the network, led by the University of Oslo, that develops DHIS2 and supports it in many countries |
| HMIS | Health management information system: the national system for routine health data, often a DHIS2 instance |
| Id scheme | Which identifier an import or export uses for objects: UID (the default), code, name or an attribute |
| IDSR | Integrated Disease Surveillance and Response, the disease surveillance strategy WHO's Regional Office for Africa adopted in 1998; the demo has weekly IDSR data sets |
| IHE | Integrating the Healthcare Enterprise, which publishes profiles of how to use standards for particular jobs; ADX and mADX are IHE profiles |
| Indicator | A calculated figure from data elements: numerator over denominator times a factor |
| Instance | One DHIS2 installation with its own database, such as a country's national HMIS |
| Level | A depth in the org unit hierarchy: 1 is national, then district, chiefdom, facility on the demo |
| LLITN | A long-lasting insecticide-treated bed net, which protects against malaria; WHO calls them LLINs |
| mADX | Mobile ADX: the IHE profile of FHIR Measure and MeasureReport for aggregate reporting |
| Mapping table | The agreed list that turns each source concept into a DHIS2 data set, data element, COC and org unit |
| mCSD | Mobile Care Services Discovery: the IHE profile for facility and health worker registries in FHIR |
| MCV1 | The first dose of a measles-containing vaccine |
| Measure / MeasureReport | FHIR resources for an indicator definition and its computed result |
| Metadata | Everything that describes data: org units, data elements, combos, data sets, indicators |
| Metadata import | Creating or updating metadata from a file with `POST /api/metadata`; `importMode=VALIDATE` checks without storing, `atomicMode=ALL` makes it all or nothing |
| Metadata package | A ready-made set of DHIS2 metadata from WHO and UiO, such as the EPI aggregate package |
| Min-max values | Lower and upper bounds for a data element, org unit and option combo, set by hand or generated from history, used to flag values |
| MR, MMR, MMRV | Measles and rubella vaccine; measles, mumps and rubella vaccine; and MMR with varicella |
| Option set | A fixed list of coded answers for a data element or attribute, such as a score from 1 to 5 |
| Org unit | Organisation unit: a place in the hierarchy (country, district, facility) |
| Org unit group / group set | A cross-cutting label on org units, such as “CHC” or “Public facilities”, and a dimension built from groups |
| Outlier | A value far from the usual values for the same cell and place, found by z-score, modified z-score or min-max |
| PAT | Personal access token: a `d2p_` token used instead of a password |
| Penta 1 | The first dose of the pentavalent vaccine (diphtheria, tetanus, pertussis, hepatitis B and *Haemophilus influenzae* type b) |
| Period / period type | A time slot such as `202611`, and its kind (Monthly, Quarterly, …) |
| Predictor | A rule that computes a value from past data and stores it as a data element, such as an outbreak threshold |
| Program | A tracker or event program: the set-up for collecting individual-level data |
| Program indicator | An indicator calculated from tracker or event data, such as counting events |
| Program stage | A step in a program, such as “Birth” or “Baby Postnatal” |
| Questionnaire | The FHIR resource for a form; a filled-in copy is a QuestionnaireResponse |
| Relative period | A period named relative to today, such as `LAST_12_MONTHS` or `THIS_YEAR`, used in analytics |
| Reporting rate | Completeness as an analytics item: `<dataSet>.REPORTING_RATE` |
| Sharing | The access an object grants to the public, users and user groups: metadata read and write, and data read and write |
| Soft delete | Deletion that keeps the row marked `deleted: true`; how DHIS2 deletes data values |
| Stratifier | In a FHIR Measure or MeasureReport, a way of splitting a result, such as by age group; each part is a stratum |
| Superuser | A user with the authority `ALL`, which skips most access checks; never use one for an integration |
| Timeliness | The share of expected reports that arrived within the data set's timely days |
| Tracked entity | An individual followed over time, such as a person; type, attributes and enrollments |
| Tracker | DHIS2's individual-level data model and its API at `/api/tracker` |
| UID | DHIS2's 11-character identifier, such as `DiszpKrYNg8`; the stable way to refer to an object |
| Upsert | Insert a value if it is new, update it if it exists, in one step; how DHIS2 2.43 stores imported values |
| User role | A named set of authorities assigned to users |
| Validation rule | A check comparing two expressions, such as “PCV 2 ≤ PCV 1”; reports violations, never blocks imports |
| WHO SMART Guidelines | WHO recommendations published as machine-readable artefacts: DAKs, FHIR IGs, CQL and Measures |
| Zero is significant | A data element setting saying whether zeros should be stored |

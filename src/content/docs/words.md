---
title: Words that change meaning between guides
description: Twelve words that mean one thing in one health data standard and something else in another, side by side, with where each guide explains them.
template: splash
---

Each guide defines its terms in its own glossary, and the glossaries agree with each other. But a few everyday words are used by two standards for two different things. If you read more than one guide, these are the ones that trip people up.

| Word | One meaning | Another meaning |
|---|---|---|
| **transaction** | FHIR: a Bundle of type `transaction`, which the server processes all or nothing ([FHIR Part 9](../fhir/bundles-and-transactions/)) | OpenHIM: its log record of one request through the exchange ([HIE Part 4](../hie/the-interoperability-layer/#the-transaction-log)). IHE also calls each defined interaction between two systems a transaction, such as ITI-65, Provide Document Bundle ([HIE Part 12](../hie/documents/)) |
| **instance** | DHIS2: one installation with its own database, such as a country's national HMIS ([DHIS2 glossary](../dhis2/glossary/)) | DICOM: one object, such as one CT slice, identified by its SOP Instance UID ([DICOM Part 4](../dicom/patients-studies-series-instances/)) |
| **UID** | DHIS2: an 11-character identifier for any object, such as `DiszpKrYNg8` ([DHIS2 Part 2](../dhis2/talking-to-dhis2/)) | DICOM: a globally unique identifier written as numbers separated by dots, such as `1.2.840.10008.5.1.4.1.1.2` ([DICOM Part 4](../dicom/patients-studies-series-instances/)) |
| **SOP** | WHO SMART Guidelines: standard operating procedures, the written steps for authoring a DAK or an IG ([SMART Part 11](../smart/the-tooling/)) | DICOM: service-object pair, a kind of object together with what can be done with it, as in "SOP class" ([DICOM Part 6](../dicom/iods-modules-and-sop-classes/)) |
| **population** | FHIR forms: filling in a form's answers from the record before anyone types ([FHIR Part 27](../fhir/forms/)) | Quality measures: a group of patients a Measure counts, such as the denominator ([CQL Part 15](../cql/worked-example/), [SMART Part 8](../smart/indicators/)) |
| **indicator** | Public health: a figure calculated from counts, such as coverage ([DHIS2 Part 7](../dhis2/indicators/), [analytics Part 6](../analytics/indicators/)) | CDS Hooks: a card's urgency, `info`, `warning` or `critical` ([CDS Hooks Part 7](../cds-hooks/cards/)) |
| **context** | CQL: whose data the expressions see, set by `context Patient` ([CQL Part 6](../cql/retrieves-and-contexts/)) | CDS Hooks: what the EHR tells a service about what the user is doing, such as the draft orders ([CDS Hooks Part 5](../cds-hooks/hooks-and-context/)) |
| **data element** | DHIS2: something counted, such as measles doses given ([DHIS2 Part 4](../dhis2/data-elements-data-sets-and-periods/)). A DAK uses it for one item in its data dictionary ([SMART Part 5](../smart/reading-a-dak-data-and-logic/)) | DICOM: one tag, value representation, length and value in a dataset ([DICOM Part 5](../dicom/data-elements/)) |
| **module** | SNOMED CT: a set of content maintained by one organisation, such as a national extension ([terminologies Part 2](../terminology/core-ideas/)) | DICOM: a group of related attributes within a kind of object, such as the Patient module ([DICOM Part 6](../dicom/iods-modules-and-sop-classes/)) |
| **category** | DHIS2: one way of splitting a count, such as sex or age group ([DHIS2 Part 5](../dhis2/category-model/)) | ICD: a code, such as `O14` in ICD-10, which may have subcategories ([terminologies Part 6](../terminology/icd-10-and-icd-11/)) |
| **extension** | FHIR: an element added to a resource for data the base specification does not have, identified by a URL ([FHIR Part 3](../fhir/anatomy-of-a-resource/)) | SNOMED CT: content a member country or organisation adds in its own namespace ([terminologies Part 4](../terminology/snomed-ct-in-practice/)). ICD-11 also has extension codes, added to a stem code |
| **equivalence** | CQL: the `~` operator, which compares codes by system and code and treats two nulls as equal ([CQL Part 5](../cql/types-and-null/)) | ConceptMap: how closely a source code matches its target, such as `equivalent`, `wider` or `narrower` ([terminologies Part 9](../terminology/mapping/)) |

Two more notes:

- **EHR and EMR.** An electronic health record and an electronic medical record. Some writers draw a line between them (one organisation's record against a record that follows the patient); these guides do not, and use EHR for the clinical system a health worker uses.
- **Profile.** FHIR and IHE both have profiles. A FHIR profile constrains a resource ([FHIR Part 10](../fhir/profiles-and-igs/)); an IHE profile describes how several systems work together for one use case, such as PIXm or MHD ([HIE Part 2](../hie/the-openhie-architecture/)). The two meet when an IHE profile is published as a FHIR implementation guide.

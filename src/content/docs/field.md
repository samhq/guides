---
title: The field at a glance
description: A map of health data work, what each of the nine guides covers, what they cover only in part, and what they do not cover, with a place to start for each.
template: splash
---

Health data work spans many systems. A clinic records care in one; a laboratory, a pharmacy and an imaging department each run their own; an exchange joins them; a ministry counts what happened; researchers analyse it; and standards connect every step. This page shows where the nine guides sit in that picture, and, just as important, what they leave out, so that you can tell a deliberate gap from something that does not matter.

```mermaid
flowchart TB
  std["Shared standards<br/>FHIR · terminologies · CQL · WHO SMART Guidelines"]
  poc["Point of care<br/>clinic and hospital systems (not covered)<br/>imaging: DICOM · decision support: CDS Hooks"]
  hie["Exchange between organisations<br/>HIE"]
  rep["National reporting<br/>DHIS2"]
  ana["Analysis and privacy<br/>analytics"]
  std -.-> poc
  poc --> hie
  hie --> rep
  hie --> ana
```

## What the guides cover

| Area | What it is | Guide |
|---|---|---|
| Clinical records and their API | How patient data is modelled, stored, searched and secured | [FHIR](../fhir/) |
| Codes | The code systems that give data a shared meaning, and the servers that hold them | [Clinical terminologies](../terminology/) |
| Clinical logic | Rules and quality measures written once and run anywhere | [CQL](../cql/) |
| Decision support in the workflow | Advice shown to a clinician while they work | [CDS Hooks](../cds-hooks/) |
| Guidelines as software | WHO recommendations turned into requirements, logic and indicators | [WHO SMART Guidelines](../smart/) |
| Exchange between organisations | Identity, registries, a shared record, documents, consent | [HIE](../hie/) |
| National reporting | Aggregate data, indicators and the national health information system | [DHIS2](../dhis2/) |
| Analysis and privacy | Records to tables, data quality, research models, releasing results safely | [Analytics and privacy](../analytics/) |
| Medical imaging | Image files, archives, viewers, reports and de-identification | [DICOM](../dicom/) |

## Covered only in part

| Topic | Where it appears |
|---|---|
| Mobile and offline-first apps | [FHIR Part 31](../fhir/offline-first-apps/), which explains sync and the tools for it; [FHIR Part 25](../fhir/building-apps-and-libraries/#offline-first-and-mobile-apps), [SMART Guidelines Part 12](../smart/implementing-l3-in-software/#offline-or-on-a-server), [HIE: in production](../hie/in-production/#facilities-that-go-offline) |
| AI and machine learning | Prediction models on records: [analytics: machine learning](../analytics/machine-learning/); imaging: [DICOM: in production](../dicom/in-production/#ai-in-the-workflow) |
| Medicines | ATC and a little RxNorm in [terminologies Part 7](../terminology/other-code-systems/); medication orders in the CQL and CDS Hooks rules. FHIR's [medications module](https://hl7.org/fhir/R4/medications-module.html) is the place to start |
| Data governance | [Analytics Part 8](../analytics/privacy-principles/), [HIE: in production](../hie/in-production/), [CDS Hooks: designing safe cards](../cds-hooks/designing-safe-cards/) |
| Disease surveillance and case-based reporting | [DHIS2 Part 9](../dhis2/tracker-basics/) introduces tracker, which countries use for it |
| Verifiable health documents | A mention of SMART Health Links in [FHIR Part 29](../fhir/patient-summaries/). HL7's [SMART Health Cards and Links](https://hl7.org/fhir/uv/smart-health-cards-and-links/) is the place to start |

## Not covered

| Topic | Why it matters | Start with |
|---|---|---|
| Clinic and hospital systems (EMRs) | This is where the data in every guide comes from | [OpenMRS](https://openmrs.org/), an open source medical record system widely used in low- and middle-income countries |
| openEHR | An open standard for building health record platforms, used nationally in several countries; often confused with FHIR, which is about exchange | [What is openEHR?](https://openehr.org/what_is_openehr) |
| HL7 CDA | The document standard before FHIR; many national summaries and IHE XDS networks still carry CDA documents | HL7's [CDA Release 2](https://hl7.org/cda/stds/core/overview.html) |
| Logistics and supply chains | Stock of medicines, vaccines and supplies; a large part of public health data work | [OpenLMIS](https://openlmis.org/) |
| Civil registration and vital statistics | Births, deaths and causes of death: the denominators behind many indicators | [WHO on CRVS](https://www.who.int/data/data-collection-tools/civil-registration-and-vital-statistics-%28crvs%29) |
| Health financing, claims and insurance | How care is paid for; systems differ by country | [openIMIS](https://openimis.org/), open source software for health insurance and social protection schemes |
| Ethics and governance of AI | How models should be built, checked and governed before they touch care | WHO, [Ethics and governance of artificial intelligence for health](https://www.who.int/publications/i/item/9789240029200) |

The guides are built around FHIR-era work in health systems that run open standards, with low- and middle-income countries in mind. Country-specific rules (such as US Core in the United States, or the European Health Data Space) appear only in passing.

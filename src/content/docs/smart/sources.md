---
title: "Sources"
description: "The WHO content, HL7 specifications, tools and test runs this guide was written and checked against, in December 2026, with their versions."
sidebar:
  order: 23
  label: "Sources"
---

Checked in December 2026. Every artifact, count and result in the guide comes from the releases below, read from their published packages and source repositories between 15 and 19 December 2026. Where the continuous build differs from the release, the guide says so.

## Versions used

| What | Version |
|---|---|
| WHO Immunizations IG | **1.0.0**, released 2 October 2026; package `smart.who.int.immunizations#1.0.0`; source tag `v1.0.0` |
| WHO DAK for immunizations | Published 27 January 2025, ISBN 9789240099456 |
| WHO SMART Base | 1.0.0 (`smart.who.int.base`) |
| WHO SMART Guidelines Starter Kit | 2.0.0 (published); 2.1.0 in development |
| HL7 Clinical Practice Guidelines (CPG) | 2.0.0 (STU2) |
| HL7 Structured Data Capture (SDC) | 3.0.0 |
| HL7 Using CQL with FHIR | 1.0.0 |
| HL7 CRMI | 1.0.0 |
| HL7 CQF Measures | 5.0.0 |
| FHIR | R4 (4.0.1) |
| IG Publisher | 3.0.11 |
| SUSHI | 3.21.1 |
| CQL translator and engine (capstone) | `@cqframework/cql` 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0 |
| HAPI FHIR (Part 13) | Docker image `hapiproject/hapi`, v9.0.0-1 |

## WHO

- [WHO SMART Guidelines overview](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines) and the list of published DAKs and IGs at [smart.who.int](https://smart.who.int/).
- Mehl GL, Tunçalp Ö, Ratanaprayul N, et al. *WHO SMART guidelines: optimising country-level use of guideline recommendations in the digital age.* The Lancet Digital Health 2021;3(4):e213–e216 ([thelancet.com](https://www.thelancet.com/journals/landig/article/PIIS2589-7500(21)00038-8/fulltext)).
- WHO, *Digital adaptation kit for immunizations: operational requirements for implementing WHO recommendations in digital systems*, 2025 ([who.int](https://www.who.int/publications/i/item/9789240099456)). Its spreadsheets were read from the IG source: `input/L2/` and `input/decision-logic/`; the requirements from [smart-dak-immz](https://github.com/WorldHealthOrganization/smart-dak-immz).
- WHO, *Measles vaccines: WHO position paper – April 2017*, Weekly Epidemiological Record 92(17):205–228 ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/position-papers/measles)).
- WHO Immunizations IG 1.0.0 ([smart.who.int/immunizations](https://smart.who.int/immunizations/)), its package ([packages.fhir.org](https://packages.fhir.org/smart.who.int.immunizations)) and its source ([github.com/WorldHealthOrganization/smart-immunizations](https://github.com/WorldHealthOrganization/smart-immunizations), tag `v1.0.0`, and `main` for the continuous build).
- WHO SMART Base 1.0.0 ([smart.who.int/base](https://smart.who.int/base/)).
- WHO SMART Guidelines Starter Kit ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)) and its source ([smart-ig-starter-kit](https://github.com/WorldHealthOrganization/smart-ig-starter-kit)), including the SOPs on IG setup, versioning, governance, QA and L4 compliance.
- WHO template repository [smart-ig-empty](https://github.com/WorldHealthOrganization/smart-ig-empty), and the ANC IG source ([smart-anc](https://github.com/WorldHealthOrganization/smart-anc)) for the CQF tooling scripts.
- WHO, *Enabling FHIR-based SMART guidelines natively on Android devices* ([who.int](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines/fhir-based-smart-guidelines)).

## HL7 and other standards

- [HL7 FHIR R4](https://hl7.org/fhir/R4/): PlanDefinition and `$apply`, ActivityDefinition, Library, Measure, MeasureReport and `$evaluate-measure`, Questionnaire, StructureMap and the FHIR Mapping Language, RelatedArtifact, and the clinical reasoning module.
- [HL7 Clinical Practice Guidelines IG 2.0.0](https://hl7.org/fhir/uv/cpg/), read from its source at tag `2.0.0` ([github.com/HL7/cqf-recommendations](https://github.com/HL7/cqf-recommendations)).
- [HL7 Structured Data Capture IG 3.0.0](https://hl7.org/fhir/uv/sdc/).
- [HL7 Using CQL with FHIR](https://hl7.org/fhir/uv/cql/), [CRMI](https://hl7.org/fhir/uv/crmi/) and [CQF Measures](https://hl7.org/fhir/us/cqfmeasures/).
- [Clinical Quality Language](https://cql.hl7.org/) and [FHIR Shorthand](https://build.fhir.org/ig/HL7/fhir-shorthand/) specifications.
- [FHIR package specification](https://confluence.hl7.org/display/FHIR/NPM+Package+Specification).
- Boxwala AA, et al. *A multi-layered framework for disseminating knowledge for computer-based decision support.* J Am Med Inform Assoc 2011;18:i132–i139.
- [OMG Decision Model and Notation](https://www.omg.org/dmn/), [IHE mADX](https://profiles.ihe.net/QRPH/mADX), and [ISCO-08](https://ilostat.ilo.org/methods/concepts-and-definitions/classification-occupation/).

## Tools and engines

- [HL7 IG Publisher](https://github.com/HL7/fhir-ig-publisher) and its [documentation](https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation); [SUSHI and FSH School](https://fshschool.org/); [CQF tooling](https://github.com/cqframework/cqf-tooling).
- [HAPI FHIR clinical reasoning](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/plan_definitions.html) and [CQF clinical reasoning](https://github.com/cqframework/clinical-reasoning).
- [Android FHIR SDK](https://google.github.io/android-fhir/) (workflow and structured data capture libraries), [OpenSRP FHIR Core](https://github.com/opensrp/fhircore), [Firely CQL SDK](https://github.com/FirelyTeam/firely-cql-sdk), [cql-execution](https://github.com/cqframework/cql-execution), [matchbox](https://github.com/ahdis/matchbox).

## Test runs

- The capstone (Part 13) ran WHO's measles PlanDefinition against the seven test patients in the IG source (`input/testing/features/plandefinition/IMMZMeasles/`), with “today” set to 12 November 2025 as in WHO's Karate tests, and reproduced every expected result. It runs in this site's CI.
- The same patients and content were loaded into a local HAPI FHIR server (v9.0.0) and run with `$apply`, `$r5.apply` and `$evaluate-measure` on 19 December 2026.
- The MeasureReport figures in Part 8 were computed by the capstone's `indicator.mjs` from those patients, for 2025.
- The immunizations IG 1.0.0 was compiled with SUSHI and built with the IG Publisher locally for Part 11.

## Code

- [examples/smart](https://github.com/samhq/guides/tree/main/examples/smart) in this site's repository: `read_dak.py` and the capstone, with a test that runs in CI. The CQL tooling is shared with the [CQL guide](../../cql/sources/).
- WHO's content is not copied into this repository: the capstone downloads it when it runs. This guide's text is CC BY 4.0 and its code MIT. The excerpts of WHO content shown in the guide (CQL, FSH, FML, FHIR JSON, spreadsheet rows, test cases and guidance text) stay under WHO's licence, CC BY-NC-SA 3.0 IGO, and are excluded from the guide's CC BY 4.0 licence.

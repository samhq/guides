---
title: "Sources"
description: "The WHO content, HL7 specifications, tools and test runs this guide was written and checked against, in December 2026, with their versions."
sidebar:
  order: 23
  label: "Sources"
---

Checked in December 2026. Every artifact, count and result in the guide comes from the releases below, read from their published packages and source repositories and run in the workbench between 15 and 26 December 2026. Where the continuous build differs from the release, the guide says so.

## Versions used

The HL7 IGs are at the versions WHO's immunizations IG 1.0.0 depends on, which is why the guide uses those and not later releases.

| What | Version |
|---|---|
| WHO Immunizations IG | **1.0.0**, released 2 October 2026; package `smart.who.int.immunizations#1.0.0`; source tag `v1.0.0` |
| WHO DAK for immunisations | Published 27 January 2025, ISBN 9789240099456 |
| WHO SMART Base | 1.0.0 (`smart.who.int.base`) |
| WHO SMART Guidelines Starter Kit | 2.0.0 |
| HL7 Clinical Practice Guidelines (CPG) | 2.0.0 (STU2) |
| HL7 Structured Data Capture (SDC) | 3.0.0 |
| HL7 Using CQL with FHIR | 1.0.0 |
| HL7 CRMI | 1.0.0 |
| HL7 CQF Measures | 5.0.0 |
| FHIR | R4 (4.0.1) |
| IG Publisher | 3.0.11 (with `fhir2.base.template` 1.1.1 for the national IG in Part 14) |
| HL7 FHIR validator (Part 9) | 7.0.10 |
| SUSHI | 3.21.1 |
| CQL translator and engine (capstone) | `@cqframework/cql` 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0 |
| HAPI FHIR (Part 13) | Docker image `hapiproject/hapi`, v9.0.0-1 |

## WHO

- [WHO SMART Guidelines overview](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines) and the list of published DAKs and IGs at [smart.who.int](https://smart.who.int/).
- Mehl GL, Tunçalp Ö, Ratanaprayul N, et al. *WHO SMART guidelines: optimising country-level use of guideline recommendations in the digital age.* The Lancet Digital Health 2021;3(4):e213–e216 ([thelancet.com](https://www.thelancet.com/journals/landig/article/PIIS2589-7500(21)00038-8/fulltext)).
- WHO, *Digital adaptation kit for immunizations: operational requirements for implementing WHO recommendations in digital systems*, 2025 ([who.int](https://www.who.int/publications/i/item/9789240099456)). Its spreadsheets were read from the IG source: `input/L2/` and `input/decision-logic/`; the requirements from [smart-dak-immz](https://github.com/WorldHealthOrganization/smart-dak-immz).
- WHO, *Measles vaccines: WHO position paper – April 2017*, Weekly Epidemiological Record 92(17):205–228 ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/position-papers/measles)).
- WHO Immunizations IG 1.0.0 ([smart.who.int/immunisations](https://smart.who.int/immunizations/)), its package ([packages.fhir.org](https://packages.fhir.org/smart.who.int.immunizations)) and its source ([github.com/WorldHealthOrganization/smart-immunisations](https://github.com/WorldHealthOrganization/smart-immunizations), tag `v1.0.0`, and `main` for the continuous build).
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
- The same patients and content were loaded into a local HAPI FHIR server (v9.0.0) and run with `$apply`, `$r5.apply` and `$evaluate-measure`, with the results compared with `apply.mjs` and `indicator.mjs`, on 24 December 2026.
- The MeasureReport figures in Part 8 were computed by the capstone's `indicator.mjs` from those patients, for 2025.
- The immunizations IG 1.0.0 was compiled with SUSHI 3.21.1 and built in full with IG Publisher 3.0.11 and Jekyll 4.3.2 in the workbench for Part 11, on 24 December 2026.
- The capstone's `workflow.mjs` ran WHO's D2, D5 and D18 measles plans on Measles09.3, with and without a recorded contraindication, on 24 December 2026.
- The data-capture lab in Part 9 ran WHO's `IMMZ.D1.QRToBundle` map with the HL7 validator 7.0.10 on WHO's example questionnaire response, then the measles decision and IMMZ.IND.12 on the result, on 26 December 2026.
- The national adaptation (Part 14) was compiled with SUSHI 3.21.1 against the immunizations IG 1.0.0 package, and its tests run WHO's seven measles test patients, plus two made from them, through WHO's and the national measles logic with “today” set to 12 November 2025, on 22 December 2026, and on a HAPI FHIR server on 24 December 2026. The app loop in Part 12 ran on Measles12.3 on 22 December 2026. The national IG was built with IG Publisher 3.0.11 and `fhir2.base.template` 1.1.1 on 26 December 2026 (Part 14, "What a real adaptation adds").
- On 26 December 2026 the capstone's `verify.mjs`, `app.mjs` and `workflow.mjs`, Part 10's package comparisons, the writing step of Part 13 (Step 11) on both engines, and the `curl` requests of Part 13, Step 8, were run again in the workbench, with the outputs shown.

## Code

- [examples/smart](https://github.com/samhq/guides/tree/main/examples/smart) in this site's repository (MIT licence). The site's CI runs, on every change:
  - `read_dak.py` (Part 5), on WHO's source at `v1.0.0`: a dictionary entry, the D2 and D5 measles tables, the D18 schedule and IMMZ.IND.12;
  - `count.py --check` (Part 6), on the 1.0.0 package;
  - `compare_packages.py` (Part 10), on SMART Base 0.2.0 and 1.0.0;
  - the data-capture lab in `capture/` (Part 9), with the HL7 validator;
  - the capstone (Part 13): `fetch.mjs`, `verify.mjs`, `app.mjs` (Part 12), `workflow.mjs`, and `hapi.mjs` on the workbench's HAPI FHIR server;
  - the national adaptation (Part 14): SUSHI, `run.mjs`, and `hapi.mjs` on the same server.
- Not run in CI: the full IG Publisher build of Part 11, which takes about nine minutes and 3.3 GB of memory, run by hand on 24 December 2026; and the national IG's IG Publisher build in Part 14, run by hand on 26 December 2026. The CQL tooling is shared with the [CQL guide](../../cql/sources/).
- WHO's content is not copied into this repository: the capstone downloads it when it runs. The one exception is the national adaptation in Part 14 (`examples/smart/adaptation/ig/`), which adapts WHO's measles logic and is therefore licensed CC BY-NC-SA 3.0 IGO, not MIT. Otherwise this guide's text is CC BY 4.0 and its code MIT. The excerpts of WHO content shown in the guide (CQL, FSH, FML, FHIR JSON, spreadsheet rows, test cases and guidance text) stay under WHO's licence, CC BY-NC-SA 3.0 IGO, and are excluded from the guide's CC BY 4.0 licence.

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| WHO SMART Guidelines (DAKs and implementation guides) | The immunizations IG: WHO content under CC BY-NC-SA 3.0 IGO and repository software under 3-clause BSD. WHO's repositories are not consistent (SMART Base states CC BY 3.0 IGO; package metadata says CC0) | Non-commercial reuse and adaptation with attribution, under the same licence; commercial use needs WHO's permission. Check each repository's licence and, when in doubt, follow the stricter. See the [SMART Guidelines guide, Part 2](../the-five-layers/#licences) |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| Clinical Quality Language specification (HL7) | Copyright HL7, all rights reserved; use governed by HL7's intellectual property policy | Read and implement it; quote only short attributed passages, and do not republish parts without HL7's written permission |
| ICD-11 and ICD-10 (WHO) | ICD-11: CC BY-ND 3.0 IGO and WHO's ICD-11 licence agreement; systems must show code, title and URI; mappings, crosswalks and translations need a separate written agreement with WHO. ICD-10: copyright WHO, not openly licensed; WHO licenses it for commercial products, for internal use in an organisation's systems, and for non-commercial research, and some national bodies sublicense it | ICD-11 can be used in any system with attribution, but not modified and redistributed. Building ICD-10 into a system needs a licence from WHO or a national body. See the [terminologies guide, Part 6](../../terminology/icd-10-and-icd-11/#licence) |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets (value sets by rule, subsumption, decision support) needs an Affiliate Licence. See the [terminologies guide, Part 4](../../terminology/snomed-ct-in-practice/#licensing) |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide, Part 5](../../terminology/loinc/#licence) |
| ATC classification (WHO Collaborating Centre, Oslo) | Copyright of the Centre; a reference to the Centre is required; no commercial copying or distribution of the index, and no changes to it, without permission | Ask the Centre before building the index into a product. See the [terminologies guide, Part 7](../../terminology/other-code-systems/#atc-medicines-by-class) |
| HL7 IGs used here: CPG, SDC, CRMI, Using CQL with FHIR | Published by HL7; each package's metadata declares CC0-1.0, the same terms as FHIR | Free to read, implement and reuse |
| HAPI FHIR, and its server image `hapiproject/hapi` | Apache 2.0 (the HAPI FHIR library and the JPA server starter the image is built from) | Free to use and change, including commercially, keeping the licence and notices |
| SUSHI, the FHIR validator and the IG Publisher | Apache 2.0; the base IG template `fhir2.base.template` is CC0 | Free to use, including in CI; the IGs you build with them are yours to license (the national IG in Part 14 takes WHO's licence because it adapts WHO's content) |
| CQL reference tooling (cqframework): the translator `@cqframework/cql`, `cql-execution`, `cql-exec-fhir`, installed by `npm ci` for the capstone | Apache 2.0 | Use, modify and embed freely, keeping the licence and notices |
| FHIR package registry (packages.fhir.org) | Run by HL7 International; the registry states no licence of its own for the packages it serves | Each package carries its own licence in its `package.json` (WHO's: see [Part 2](../the-five-layers/#licences)); downloading a package does not change it |
| tx.fhir.org and HL7's other public terminology servers | The FHIR terminology server registry says they support design-time and publication use, not production or operational systems | Fine for learning and testing; using a server does not license you to the content it serves |

Where these terms come from:

- WHO immunizations IG repository, `LICENSE.md` ([github.com](https://github.com/WorldHealthOrganization/smart-immunizations)); WHO SMART Base repository, `LICENSE.md` ([github.com](https://github.com/WorldHealthOrganization/smart-base)).
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)).
- HL7, *Clinical Quality Language Specification*, licence page ([cql.hl7.org](https://cql.hl7.org/license.html)).
- WHO, *ICD-11 Terms of Use and License Agreement*, sections 1.2–1.3 ([icd.who.int](https://icd.who.int/en/docs/ICD11-license.pdf)); WHO, *Frequently asked questions: licensing ICD-10* ([cdn.who.int](https://cdn.who.int/media/docs/default-source/publishing-policies/copyright/who-faq-licensing-icd-10.pdf)); WHO, *Copyright, licensing and permissions* ([who.int](https://www.who.int/copyright)).
- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)), *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)) and the GPS expansion announcement, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- WHO Collaborating Centre for Drug Statistics Methodology, *Copyright and disclaimer* ([atcddd.fhi.no](https://atcddd.fhi.no/copyright_disclaimer/)), read 26 December 2026.
- `license` in the `package.json` of `hl7.fhir.uv.cpg#2.0.0`, `hl7.fhir.uv.sdc#3.0.0`, `hl7.fhir.uv.crmi#1.0.0` and `hl7.fhir.uv.cql#1.0.0` (all `CC0-1.0`), read 26 December 2026.
- The Apache 2.0 licence files of HAPI FHIR ([hapi-fhir](https://github.com/hapifhir/hapi-fhir)), its JPA server starter ([hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter)), the validator ([org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core)) and the IG Publisher ([fhir-ig-publisher](https://github.com/HL7/fhir-ig-publisher)); and the `license` field (`Apache-2.0`) of `fsh-sushi` 3.21.1, `@cqframework/cql` 5.9.0, `cql-execution` 3.3.2 and `cql-exec-fhir` 2.2.0 in the npm registry; read 26 December 2026.
- HL7's FHIR package registry ([registry.fhir.org](https://registry.fhir.org/)) and [packages.fhir.org](https://packages.fhir.org/), read 26 December 2026.
- FHIR IG registry, terminology server list and its user warning ([fhir.github.io](https://fhir.github.io/ig-registry/tx-servers.json)); HL7, *FHIR Terminology Ecosystem IG* ([hl7.org](https://hl7.org/fhir/uv/tx-ecosystem/ecosystem.html)).

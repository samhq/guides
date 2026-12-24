---
title: "Sources"
description: "The versions the CQL guide was tested with, its test runs and sources, and the licences and terms of the resources it uses, checked in December 2026."
sidebar:
  order: 24
  label: "Sources"
---

## Versions used

| Tool or standard | Version |
|---|---|
| CQL | 1.5.3 (normative) for every example; 2.0.0 (trial use) in [Part 20](../cql-2-0/) |
| FHIR | R4 (4.0.1), with FHIRHelpers 4.0.1 |
| Reference translator, npm `@cqframework/cql` | 5.9.0 |
| `cql-execution` / `cql-exec-fhir` | 3.3.2 / 2.2.0 |
| HAPI FHIR with clinical reasoning | 9.0.0 (`hapiproject/hapi:v9.0.0-1`) |
| Node.js | 22 |

## Test runs

Every example library, test, mutant, tally and tooling script in `examples/cql`, and the server lab (`server/run.py`, twice) on HAPI FHIR 9.0.0, ran in the workbench on 24 December 2026; CI runs them on every change. The "Things to try" answers are in `libraries/Exercises.cql`, checked the same day.

## Sources

Checked in December 2026:

- [CQL specification (current publication, 2.0.0)](https://cql.hl7.org) and its [v2.0 change log](https://cql.hl7.org/v2.0-changelog.html), plus the specification source on GitHub
- [Using CQL with FHIR IG](https://hl7.org/fhir/uv/cql/)
- [Reference implementations appendix](https://build.fhir.org/ig/HL7/cql/10-c-referenceimplementations.html)
- Reference tooling source code, release 5.9.0: [clinical\_quality\_language](https://github.com/cqframework/clinical_quality_language), including the v4-to-v5 migration guide and engine documentation
- [clinical-reasoning](https://github.com/cqframework/clinical-reasoning) source code, for operation parameters
- [hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter) configuration, for enabling clinical reasoning
- [cql-tests](https://github.com/cqframework/cql-tests) and [cql-tests-runner](https://github.com/cqframework/cql-tests-runner)
- [eCQI Resource Center CQL tools page](https://ecqi.healthit.gov/cql/tools-resources)
- [Node.js test runner](https://nodejs.org/docs/latest-v22.x/api/test.html) and the [AHRQ CQL Testing Framework](https://github.com/AHRQ-CDS/CQL-Testing-Framework) 2.6.1, for [Part 16](../testing-your-cql/)
- [QI-Core](https://hl7.org/fhir/us/qicore/), [Common CQL Assets for FHIR (US-Based)](https://hl7.org/fhir/us/cql/) and [Da Vinci DEQM](https://hl7.org/fhir/us/davinci-deqm/), for profile models, negation and `$care-gaps` ([Parts 11](../working-with-fhir-data/) and [15](../worked-example/))
- [VS Code CQL extension](https://marketplace.visualstudio.com/items?itemName=cqframework.cql), for the test layout in [Part 16](../testing-your-cql/)
- [cql-execution](https://github.com/cqframework/cql-execution) and npm packages `@cqframework/cql` 5.9.0, `cql-execution` and `cql-exec-fhir`, used to test the examples

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| Clinical Quality Language specification (HL7) | Copyright HL7, all rights reserved; use governed by HL7's intellectual property policy | Read and implement it; quote only short attributed passages, and do not republish parts without HL7's written permission |
| CQL reference tooling (cqframework) | Apache 2.0 | Use, modify and embed freely, keeping the licence and notices |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| VSAC value sets (US NLM) | Access needs a free UMLS licence and account | Each value set's codes keep their code systems' terms |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets (value sets by rule, subsumption, decision support) needs an Affiliate Licence. See the [terminologies guide, Part 4](../../terminology/snomed-ct-in-practice/#licensing) |
| ICD-10 (WHO) | Copyright WHO; the codes and titles may be used in records and software, while reproducing the classification needs WHO's permission | The diabetes value set in Part 15 uses E11. See the [terminologies guide](../../terminology/other-code-systems/) |
| RxNorm (US NLM) | Free to use; most of its content is free, some sources inside it need a UMLS licence | Amina's metformin order uses RxNorm 861007 |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide, Part 5](../../terminology/loinc/#licence) |
| tx.fhir.org and HL7's other public terminology servers | The FHIR terminology server registry says they support design-time and publication use, not production or operational systems | Fine for learning and testing; using a server does not license you to the content it serves |

Where these terms come from:

- HL7, *Clinical Quality Language Specification*, licence page ([cql.hl7.org](https://cql.hl7.org/license.html)).
- cqframework, *clinical_quality_language* repository licence ([github.com](https://github.com/cqframework/clinical_quality_language)).
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)).
- NLM, *VSAC FAQ* ([nlm.nih.gov](https://www.nlm.nih.gov/vsac/support/faq/faq.html)).
- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)), *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)) and the GPS expansion announcement, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- FHIR IG registry, terminology server list and its user warning ([fhir.github.io](https://fhir.github.io/ig-registry/tx-servers.json)); HL7, *FHIR Terminology Ecosystem IG* ([hl7.org](https://hl7.org/fhir/uv/tx-ecosystem/ecosystem.html)).

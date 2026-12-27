---
title: "Sources"
description: "The code system releases, specifications, documentation, tools and test runs this guide was written and checked against, in December 2026, with their versions."
sidebar:
  order: 23
  label: "Sources"
---

Checked in December 2026. Every code, count, request and response in the guide comes from the releases and tools below, run or read between 18 and 20 December 2026, on 24 and 25 December 2026, and again on 26 and 27 December 2026. Each page lists the sources it relies on; this page collects them.

## Versions used

| What | Version |
|---|---|
| SNOMED CT International Edition | 20260701 (`http://snomed.info/sct/900000000000207008/version/20260701`); UK edition 20261021 for one comparison |
| LOINC | 2.83 (19 August 2026); 2.77 for the version comparisons |
| ICD-11 | MMS 2026-01 |
| ICD-10 | WHO 2019 edition (`2019-covid-expanded` on tx.fhir.org); ICD-10-CM 2026-04-01 for one comparison |
| UCUM | 2.2 (17 June 2024) |
| ATC | 2026 |
| CVX | 15 July 2025 |
| ECL | 2.3 |
| FHIR | R4 (4.0.1) |
| tx.fhir.org | FHIRsmith 1.2.4 (its `metadata`, 26 December 2026) |
| WHO ICD-API container | `whoicd/icd-api:2.6.0`, 2026-01 English release |
| HAPI FHIR | `hapiproject/hapi:v9.0.0-1`, with its search index (Hibernate Search) on |
| Teaching codes | The guide's invented code system, version 1.0.0 (`examples/terminology/teaching-codes.tsv`); not SNOMED CT |
| CQL tools | The reference translator and engine used in the [CQL guide](../../cql/) |

## SNOMED CT

- SNOMED International, *What is SNOMED CT?* ([snomed.org](https://www.snomed.org/what-is-snomed-ct)).
- SNOMED International, *SNOMED CT Starter Guide* ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-starter-guide)).
- SNOMED International, *Release File Specification*, including identifiers and map reference sets ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-release-file-specification)).
- SNOMED International, *Editorial Guide*, root and top-level concepts ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-editorial-guide/readme/concept-model-overview/root-and-top-level-concepts)).
- SNOMED International, *Compositional Grammar* specification ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-compositional-grammar-specification/)) and *Machine Readable Concept Model* FAQ ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/authoring-user-guide/faqs/machine-readable-concept-model-mrcm)).
- SNOMED International, *Expression Constraint Language – Specification and Guide*, version 2.3 ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-expression-constraint-language/)).
- SNOMED International, *SNOMED CT Browser* user guide ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/snomed-ct-browser-guide)).
- SNOMED International, *Licensing* and fee table ([snomed.org/licensing](https://www.snomed.org/licensing)), *Fee exemptions* ([snomed.org](https://www.snomed.org/fee-exemptions)), *Members* ([snomed.org/members](https://www.snomed.org/members)), and the help centre article on which licence you need ([ihtsdo.freshdesk.com](https://ihtsdo.freshdesk.com/support/solutions/articles/4000217735-what-license-do-i-need-in-order-to-use-snomed-ct-and-where-do-i-get-it-)).
- SNOMED International, *SNOMED International significantly expands the scope of the Global Patient Set*, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)), and the *Implementation Guide for the Global Patient Set* ([docs.snomed.org](https://docs.snomed.org/implementation-guides/gps-implementation-guide/technical-application)).
- SNOMED International, *ICD-10 Mapping Technical Guide* ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-to-icd-10-map-specification)), *Snap2SNOMED User Guide* ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/snap2snomed-user-guide/)) and *Data Analytics with SNOMED CT* ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-data-analytics-guide)).
- SNOMED International, *LOINC Implementation Guide* ([docs.snomed.org](https://docs.snomed.org/implementation-guides/loinc-implementation-guide)).
- SNOMED CT July 2026 International Edition release notes ([conf.spaces.snomed.org](https://conf.spaces.snomed.org/wiki/spaces/RMT/pages/972029981/SNOMED+CT+July+2026+International+Edition+-+SNOMED+International+Release+notes)).
- SNOMED International, *Snowstorm* ([github.com/IHTSDO/snowstorm](https://github.com/IHTSDO/snowstorm)), *Snowstorm Lite* ([github.com/IHTSDO/snowstorm-lite](https://github.com/IHTSDO/snowstorm-lite)) and *Terminology services* ([implementation.snomed.org](https://www.implementation.snomed.org/terminology-services)).
- World Bank country income classifications, used for SNOMED CT territory bands ([datahelpdesk.worldbank.org](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups)).

## LOINC

- Regenstrief Institute, *LOINC Users' Guide* ([loinc.org/kb/users-guide](https://loinc.org/kb/users-guide/)).
- Regenstrief Institute, *LOINC version 2.83* release announcement, 19 August 2026 ([regenstrief.org](https://www.regenstrief.org/?p=22558)).
- Regenstrief Institute, LOINC term pages, such as `85354-9` ([loinc.org](https://loinc.org/85354-9)).
- Regenstrief Institute, *LOINC Terminology Service using HL7 FHIR* ([loinc.org/fhir](https://loinc.org/fhir/)), *Search API* ([loinc.org/kb/search-api](https://loinc.org/kb/search-api)) and account registration ([loinc.org/join](https://loinc.org/join/)).
- Regenstrief Institute, *LOINC License*, last updated 6 August 2026 ([loinc.org/license](https://loinc.org/license/)).
- Regenstrief Institute, RELMA ([loinc.org/relma](https://loinc.org/relma/)).

## ICD

- WHO, *International Classification of Diseases* ([who.int](https://www.who.int/standards/classifications/classification-of-diseases)) and *ICD-11 Fact Sheet 2026* ([icd.who.int](https://icd.who.int/en/docs/ICD11_Fact_Sheet_2026.pdf)).
- WHO, *ICD-11 Reference Guide* ([icdcdn.who.int](https://icdcdn.who.int/icd11referenceguide/en/html/index.html)).
- WHO, *ICD-API* and its version 2 documentation, container installation and FHIR support ([icd.who.int/icdapi](https://icd.who.int/icdapi), [icd.who.int/docs/icd-api](https://icd.who.int/docs/icd-api/APIDoc-Version2/)).
- WHO, *ICD-10 Version 2019* browser ([icd.who.int/browse10](https://icd.who.int/browse10/2019/en)).
- WHO, *WHO explores collaboration with SNOMED International for linkage between ICD-11 and SNOMED CT*, 22 October 2024 ([who.int](https://www.who.int/news/item/22-10-2024-who-explores-collaboration-with-snomed-international-for-linkage-between-icd-11-and-snomed-ct)); SNOMED International, *World Health Organization* partnership page ([snomed.org](https://www.snomed.org/our-partnerships/world-health-organization)).
- Bangladesh Core FHIR Implementation Guide, ICD-11 and terminology infrastructure guidance ([fhir.dghs.gov.bd](https://fhir.dghs.gov.bd/core/spec2.html)).

## Other code systems

- Regenstrief Institute and the UCUM Organization, *The Unified Code for Units of Measure*, version 2.2 ([ucum.org](https://ucum.org/ucum)), and its licence ([ucum.org/license](https://ucum.org/license)).
- WHO Collaborating Centre for Drug Statistics Methodology, *ATC structure and principles* and copyright notice ([atcddd.fhi.no](https://atcddd.fhi.no/atc/)); WHO, *The ATC classification system with DDDs* ([who.int](https://www.who.int/standards/classifications/other-classifications/the-anatomical-therapeutic-chemical-classification-system-with-defined-daily-doses)).
- CDC, *CVX – Vaccines Administered* ([cdc.gov](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx)); HL7 Terminology, *CVX* ([terminology.hl7.org](https://terminology.hl7.org/CodeSystem-CVX.html)).
- WHO, *Measles: Vaccine-Preventable Diseases Surveillance Standards* ([who.int](https://www.who.int/publications/m/item/vaccine-preventable-diseases-surveillance-standards-measles)) and the *Manual for the Laboratory-based Surveillance of Measles, Rubella, and Congenital Rubella Syndrome*, chapter 4 ([who.int](https://www.who.int/docs/default-source/immunization/vpd_surveillance/lab_networks/measles_rubella/manual/part-4.pdf)).

## HL7 specifications

- HL7 FHIR R4, *Terminology module* and *Terminology Service* ([hl7.org](https://hl7.org/fhir/R4/terminology-service.html)), with the `CodeSystem`, `ValueSet` and `ConceptMap` resources and their operations ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/terminology-module.html)); `Questionnaire` ([hl7.org](https://hl7.org/fhir/R4/questionnaire.html)); data types ([hl7.org](https://hl7.org/fhir/R4/datatypes.html)); concept map equivalence codes ([hl7.org](https://hl7.org/fhir/R4/valueset-concept-map-equivalence.html)) and the R5 relationship codes ([hl7.org](https://hl7.org/fhir/R5/valueset-concept-map-relationship.html)).
- HL7 Terminology, *Using SNOMED CT*, *Using LOINC* and *Using ICD* with HL7 standards ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html), [LOINC](https://terminology.hl7.org/LOINC.html), [ICD](https://terminology.hl7.org/ICD.html)), and the ICD-11 MMS naming system ([terminology.hl7.org](https://terminology.hl7.org/NamingSystem-ICD11MMS.html)).
- HL7, *FHIR Terminology Ecosystem IG*, continuous build 1.12.1-SNAPSHOT, December 2026: server behaviour, ICD-11, approved servers ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/)).
- HL7, *Structured Data Capture* ([hl7.org/fhir/uv/sdc](https://hl7.org/fhir/uv/sdc/)).
- HL7, *Clinical Quality Language* ([cql.hl7.org](https://cql.hl7.org/)).

## Tools and servers

- tx.fhir.org ([tx.fhir.org](https://tx.fhir.org/)) and FHIRsmith ([github.com/HealthIntersections/FHIRsmith](https://github.com/HealthIntersections/FHIRsmith)).
- HAPI FHIR documentation and Docker image ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/), [hub.docker.com](https://hub.docker.com/r/hapiproject/hapi)).
- CSIRO, *Ontoserver* ([ontoserver.csiro.au](https://ontoserver.csiro.au/)); Metke-Jimenez A, et al. *Ontoserver: a syndicated terminology server.* J Biomed Semantics 2018;9:24 ([PMC6142703](https://pmc.ncbi.nlm.nih.gov/articles/PMC6142703/)); CSIRO, *Smart Forms* documentation ([smartforms.csiro.au](https://smartforms.csiro.au/docs/sdc/terminology)).
- Open Concept Lab ([openconceptlab.org](https://openconceptlab.org/)) and its Digital Public Goods Alliance registry entry ([digitalpublicgoods.net](https://digitalpublicgoods.net/r/open-concept-lab)).

## Test runs

- Requests to tx.fhir.org, 18 to 20 December 2026, as printed on each page.
- WHO ICD-API container 2.6.0, run locally with the 2026-01 English release.
- HAPI FHIR v9.0.0, run locally with its search index on, with the guide's invented teaching codes and the capstone's code system and concept map.
- The capstone in [examples/terminology/capstone](https://github.com/samhq/guides/tree/main/examples/terminology/capstone). The site's CI runs it offline and online on every change: `verify.py` with and without `--online`, `decision.mjs`, `map.py` and `practice.py` against tx.fhir.org.
- Printed outputs: CI reruns every output block that the pages mark as checked (`scripts/check-outputs.py`), against tx.fhir.org and a local HAPI FHIR server holding the teaching codes, and compares it line by line. Values that come from tx.fhir.org's current releases (counts, displays, versions) are compared every week, by the site's live-outputs workflow, rather than on every change, so that a new release there shows up as a page to update. `examples/terminology/check_pages.py` also runs requests whose answers the pages describe in words (ECL counts, lookups, validations, the association and status lookups, `metadata`), and those of [Part 11](../running-a-terminology-server/) on HAPI FHIR, and checks each result.
- What CI does not run: the requests to WHO's ICD-API in [Part 6](../icd-10-and-icd-11/#the-who-icd-11-api), local or hosted (they need WHO's licence accepted, or a WHO account); the `docker run` commands (the workbench runs the servers); outputs of edited files, such as Part 13's “Try breaking it” and the exercises that edit files; the JSON answers that the pages condense or shorten (in Parts 4, 10, 11 and 13); and the answers in “What you should see” blocks. These come from runs made on the dates above.
- Requests made for the review fixes, 24 to 27 December 2026, on tx.fhir.org and HAPI FHIR v9.0.0. On 27 December 2026 each teaching code's display was searched for in SNOMED CT on tx.fhir.org: none is a SNOMED CT preferred term.

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| SNOMED CT | Free in member countries and low-income countries with an Affiliate Licence; annual fees in other non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets (value sets by rule, subsumption, decision support) needs an Affiliate Licence. The rule this site follows: The site quotes only Global Patient Set content (a concept identifier with its fully specified name or preferred term, and its status, under CC BY-ND 4.0), as single facts. It does not quote synonyms, relationships or attribute values, and does not print or commit lists of codes worked out from the hierarchy; code that needs such a list builds it at run time. Labs teach hierarchy, subsumption, relationships and roll-up on the site's invented teaching code system, not on SNOMED CT. A lab may still run a hierarchy query (ECL) on SNOMED CT through a public server; the page then prints only the number of concepts and the edition, never the codes. The site does not describe any use as exempt from the licence (evaluation, learning, teaching), and using SNOMED CT's hierarchy in a system needs an Affiliate Licence. The Global Patient Set is licensed NoDerivatives: the guide quotes identifiers and terms unchanged and does not redistribute the set, which is this site's reading of the licence, not a ruling from SNOMED International. See [Part 4](../snomed-ct-in-practice/#licensing) |
| SNOMED CT Browser (SNOMED International) | Free to anyone for reference purposes, after accepting its licence agreement; its interface and APIs are not for production systems | Look things up; do not build a system on it |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See [Part 5](../loinc/#licence) |
| ICD-11 and ICD-10 (WHO) | ICD-11: CC BY-ND 3.0 IGO and WHO's ICD-11 licence agreement; systems must show code, title and URI; mappings, crosswalks and translations need a separate written agreement with WHO. ICD-10: copyright WHO, not openly licensed; WHO licenses it for commercial products, for internal use in an organisation's systems, and for non-commercial research, and some national bodies sublicense it | ICD-11 can be used in any system with attribution, but not modified and redistributed. Building ICD-10 into a system needs a licence from WHO or a national body. See [Part 6](../icd-10-and-icd-11/#licence) |
| WHO ICD-API and its container | Royalty-free licence to use it within your applications, under WHO's ICD-11 licence agreement, accepted when you install the container; it may not be sold as a standalone product, modified or reverse-engineered | Use it inside your system as delivered, with WHO's attribution |
| ATC classification (WHO Collaborating Centre, Oslo) | Copyright of the Centre; a reference to the Centre is required; no commercial copying or distribution of the index, and no changes to it, without permission | Ask the Centre before building the index into a product. See [Part 7](../other-code-systems/#atc-medicines-by-class) |
| UCUM | Copyright Regenstrief Institute, free under the UCUM licence; no modified versions | Keep the copyright notice and use the units unchanged |
| CVX (CDC) | Public domain | Free to use |
| RxNorm (US NLM) | The full release needs a free UMLS licence, and some sources inside it carry extra restrictions; the Current Prescribable Content subset needs no licence and is public domain. NLM asks products using RxNorm to include its acknowledgement statement | Use the free subset, or get a UMLS licence and check each source's restriction level |
| UMLS Metathesaurus (US NLM) | Free licence and account; annual usage report; source vocabularies carry their own restrictions | Needed for VSAC, the full RxNorm and the US edition of SNOMED CT through NLM |
| HL7 Terminology (THO) | CC0 for content HL7 developed; third-party code systems listed there keep their own terms | Free to use; check each external code system separately |
| tx.fhir.org and HL7's other public terminology servers | The FHIR terminology server registry says they support design-time and publication use, not production or operational systems | Fine for learning and testing; using a server does not license you to the content it serves |
| Snowstorm (SNOMED International) | Software under Apache 2.0 | The software is free; the SNOMED CT content you load needs a licence |
| Ontoserver (CSIRO) | Commercial licence; evaluation licences available; free in Australia through the Australian Digital Health Agency | Budget for a licence outside Australia |
| Open Concept Lab | Core software repositories under MPL 2.0 | Content hosted there keeps each publisher's terms |

Where these terms come from:

- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)), *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)) and the GPS expansion announcement, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)).
- SNOMED International, *SNOMED CT Browser* landing page and browser guide ([browser.ihtsdotools.org](https://browser.ihtsdotools.org); [docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/snomed-ct-browser-guide)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- WHO, *ICD-11 Terms of Use and License Agreement*, sections 1.2–1.3 ([icd.who.int](https://icd.who.int/en/docs/ICD11-license.pdf)); WHO, *Frequently asked questions: licensing ICD-10* ([cdn.who.int](https://cdn.who.int/media/docs/default-source/publishing-policies/copyright/who-faq-licensing-icd-10.pdf)); WHO, *Copyright, licensing and permissions* ([who.int](https://www.who.int/copyright)).
- WHO, *ICD-11 Terms of Use and License Agreement*, sections 2.3–2.4 ([icd.who.int](https://icd.who.int/en/docs/ICD11-license.pdf)).
- WHO Collaborating Centre for Drug Statistics Methodology, *Copyright/Disclaimer* ([atcddd.fhi.no](https://atcddd.fhi.no/atc/)).
- Regenstrief Institute, *UCUM License* ([ucum.org](https://ucum.org/license)).
- NLM, *CVX source information*: restriction level 0, public domain ([nlm.nih.gov](https://www.nlm.nih.gov/research/umls/rxnorm/sourcereleasedocs/cvx.html)).
- NLM, *RxNorm Terms of Service* ([nlm.nih.gov](https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html)) and *Current Prescribable Content* ([nlm.nih.gov](https://www.nlm.nih.gov/research/umls/rxnorm/docs/prescribe.html)).
- NLM, *UMLS licensing and access* ([nlm.nih.gov](https://www.nlm.nih.gov/databases/umls.html)).
- HL7, *THO License* ([terminology.hl7.org](https://terminology.hl7.org/license.html)).
- FHIR IG registry, terminology server list and its user warning ([fhir.github.io](https://fhir.github.io/ig-registry/tx-servers.json)); HL7, *FHIR Terminology Ecosystem IG* ([hl7.org](https://hl7.org/fhir/uv/tx-ecosystem/ecosystem.html)).
- SNOMED International, *Snowstorm* repository licence ([github.com](https://github.com/IHTSDO/snowstorm)).
- CSIRO, *Ontoserver licences* ([ontoserver.csiro.au](https://ontoserver.csiro.au/docs/6/licenses.html)) and *FAQs* ([ontoserver.csiro.au](https://ontoserver.csiro.au/site/faqs/)).
- Open Concept Lab repositories, such as oclapi2 ([github.com/OpenConceptLab](https://github.com/OpenConceptLab)).

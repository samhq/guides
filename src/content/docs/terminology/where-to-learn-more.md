---
title: "Where to learn more"
description: "Where to go after this guide: official browsers and documentation for SNOMED CT, LOINC and ICD, free courses, the HL7 terminology specifications, terminology servers to try, and the community."
sidebar:
  order: 22
  label: "Where to learn more"
---

- **SNOMED CT:** the [SNOMED CT browser](https://browser.ihtsdotools.org/) for looking things up; the [document library](https://docs.snomed.org/), especially the *Starter Guide*, the *ECL Specification and Guide*, the *Search and Data Entry Guide* and the *Data Analytics Guide*. SNOMED International's [e-learning platform](https://elearning.ihtsdotools.org/) has free introductory courses. For licensing in your country, start with [snomed.org/licensing](https://www.snomed.org/licensing) and, in a member country, your national release centre.
- **LOINC:** [LOINC search](https://loinc.org/search/) (a free account shows more detail), the [LOINC Users' Guide](https://loinc.org/kb/users-guide/), and the [LOINC FHIR terminology service](https://loinc.org/fhir/). Regenstrief publishes short training videos and holds regular conferences.
- **ICD:** the [ICD-11 browser](https://icd.who.int/browse/2026-01/mms/en) and [coding tool](https://icd.who.int/ct/icd11_mms/en/release), the [ICD-11 Reference Guide](https://icdcdn.who.int/icd11referenceguide/en/html/index.html), and the [ICD-API documentation](https://icd.who.int/icdapi). WHO's free [ICD-11 training package](https://icdcdn.who.int/icd11training/index.html) teaches the structure and coding rules, unit by unit.
- **UCUM, ATC and CVX:** the [UCUM specification](https://ucum.org/ucum) and the NLM [UCUM lookup and conversion tool](https://ucum.nlm.nih.gov/ucum-lhc/demo.html); the [ATC/DDD index](https://atcddd.fhi.no/atc_ddd_index/); the [CVX code set](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx) at CDC.
- **HL7 specifications:** the FHIR [terminology module](https://hl7.org/fhir/R4/terminology-module.html) and [terminology service](https://hl7.org/fhir/R4/terminology-service.html); [HL7 Terminology](https://terminology.hl7.org/) (THO), which documents how to use SNOMED CT, LOINC, ICD and other external code systems with HL7 standards; and the [FHIR Terminology Ecosystem IG](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/), which describes how servers should behave and tests them.
- **Terminology servers to try:** [tx.fhir.org](https://tx.fhir.org/) for learning; [HAPI FHIR](https://hapifhir.io/) (as in Part 11); [Snowstorm](https://github.com/IHTSDO/snowstorm) and [Snowstorm Lite](https://github.com/IHTSDO/snowstorm-lite) for SNOMED CT; [Ontoserver](https://ontoserver.csiro.au/), which offers evaluation licences; [Open Concept Lab](https://openconceptlab.org/) for managing your own code systems and maps.
- **Mapping tools:** [Snap2SNOMED](https://snap.snomedtools.org/) for SNOMED CT in member countries, and [RELMA](https://loinc.org/relma/) for local laboratory codes to LOINC (in maintenance mode, ahead of a future discontinuation).
- **Community:** the `terminology` channel on the [chat.fhir.org](https://chat.fhir.org/) Zulip is where terminology server developers and implementers answer questions, including about tx.fhir.org. HL7's Terminology Infrastructure work group maintains the FHIR terminology resources and HL7 Terminology. SNOMED International and Regenstrief run user forums and annual conferences.
- **On this site:**
  - The [FHIR guide](../../fhir/) for the terminology resources in FHIR.
  - The [CQL guide](../../cql/) for terminology in logic.
  - The [CDS Hooks guide](../../cds-hooks/) for rules that depend on value sets, delivered as cards.
  - The [HIE guide](../../hie/) for codes checked and mapped as records cross an exchange.
  - The [DICOM guide](../../dicom/) for the SNOMED CT and DICOM codes inside imaging reports.
  - The [DHIS2 guide](../../dhis2/) for where indicators end up.
  - The [WHO SMART Guidelines guide](../../smart/) for value sets inside WHO's digital guidelines.
  - The [analytics and privacy guide](../../analytics/) for counting with value sets across whole populations.

A suggested path after this guide: take one form your health system uses, list its coded fields, and for each one write down which code system it uses today, which value set it should be bound to, and where that value set lives. Then expand one of those value sets on a terminology server and compare the expansion with what the form really offers. The differences you find are the work a terminology project needs to do.

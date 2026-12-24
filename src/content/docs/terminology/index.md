---
title: "How to use this guide"
description: "This guide takes you from “codes are just numbers” to “I can choose the right code system, find and check codes, design value sets, map local codes and work with a terminology server.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “codes are just numbers” to “I can choose the right code system for a data element, find and check codes, design value sets, map local codes, and work with a terminology server.” It assumes you know a little programming and can send an HTTP request. It assumes nothing about clinical terminology.

The [FHIR guide](../fhir/terminology/) already explains, at a basic level, the FHIR resources that carry terminology: `CodeSystem`, `ValueSet`, `ConceptMap` and bindings. This guide goes deeper into the code systems themselves and into the work of using them. Where it needs a FHIR detail, it links to the FHIR guide instead of repeating it.

### Before you start: the FHIR you need

From [Part 1](./why-terminology-matters/) on, the guide shows codes inside FHIR records and FHIR terminology requests. If these words are new, read the FHIR guide's [first parts](../fhir/) up to its [terminology part](../fhir/terminology/) first, or keep this list at hand:

- A **resource** is one FHIR record, such as a `Patient`, an `Immunization` (one vaccine dose) or an `Observation` (one measurement or test result). Its fields are **elements**: `Immunization.vaccineCode` is the element that says which vaccine.
- A **Coding** is one code: `system` (the code system's URI), `code` and `display`. A **CodeableConcept** holds one or more Codings for the same thing, and optional text.
- A **Parameters** resource is the envelope FHIR operations use for their inputs and answers: a list of named values.
- An **extension** is an extra element defined outside the base specification, with a URL saying what it means.
- A **canonical URL** identifies a definition, such as a value set, everywhere it is used; with a version, it names one exact version.
- A **binding** links an element to a value set, saying which codes it may hold ([Part 8](./value-set-design/#binding-strengths)). An **implementation guide** is a published set of such rules for one use.

### Clinical words used in this guide

The running examples use a few clinical and laboratory words. The guide explains each where it matters; this is the short version:

- **Antigen**: the part of a germ or vaccine the immune system recognises. **Live attenuated** vaccines contain a weakened living virus; **monovalent** ones protect against one disease, combination vaccines (MMR, MMRV) against several.
- **Antibody**, **IgM** and **IgG**: proteins the body makes against an infection. IgM appears early and shows a recent infection, which is why it confirms measles; IgG lasts and shows immunity, from vaccination or past infection.
- **Immunoassay** (IA) and **ELISA**: laboratory methods that detect antibodies; a **titre** is a measured amount, reported as a number, not positive or negative. **Serum** is the liquid part of blood. **NAA** (nucleic acid amplification, of which PCR is one kind) detects the virus's genetic material.
- **Pre-eclampsia**: high blood pressure in pregnancy with signs of organ damage, often **proteinuria** (protein in the urine). **Eclampsia** is the same condition with seizures. **HELLP syndrome** is a severe form (haemolysis, elevated liver enzymes, low platelets). The **puerperium** is the weeks after birth.

The [glossary](./glossary/) has these and the guide's other terms.

By the end you will be able to:

- Explain why the same clinical fact needs one agreed code, and what breaks in data exchange, decision support and indicators when the code is wrong.
- Use the core ideas: code systems and codes, displays, hierarchies and subsumption, pre- and post-coordination, versions, value sets, expansions and mappings.
- Find your way around **SNOMED CT**: concepts, descriptions, relationships, the concept model, the Expression Constraint Language (ECL), reference sets, extensions, editions and its licence.
- Read a **LOINC** code by its six parts, tell lab codes from clinical ones, and use panels and answer lists.
- Explain what **ICD-10** and **ICD-11** are for, how ICD-11's foundation and linearisations work, and how ICD relates to SNOMED CT.
- Place the other systems you will meet: **UCUM** for units, **ATC** for medicines, **CVX** for vaccines, and national and local code lists.
- Design value sets that stay correct as code systems change, and map local codes to standard ones.
- Call a terminology server: `$lookup`, `$validate-code`, `$expand`, `$translate` and `$subsumes`, and know what to run yourself.
- Build, expand and test value sets for two real clinical topics, and map a clinic's local codes to them.

## How the guide is organised

[Part 1](./why-terminology-matters/) shows why terminology matters, and [Part 2](./core-ideas/) gives you the core ideas every later part uses. Parts 3 to 7 cover the code systems: SNOMED CT in two parts, then LOINC, ICD, and the other systems you will meet. Parts 8 and 9 are about the two jobs you will do most often: designing **value sets** and **mapping** codes. Parts 10 and 11 cover **terminology servers**, first the operations and then running one. [Part 12](./terminology-in-practice/) puts terminology to work in forms, decision support, indicators, validation and analytics, and [Part 13](./capstone/) is the capstone.

If you only have an afternoon, read Parts 1, 2, 8 and 10, and the *ICD-11 in FHIR* section of [Part 6](./icd-10-and-icd-11/#icd-11-in-fhir), then do the capstone: its hardest lesson depends on that section.

## The running examples

The guide follows two clinical topics from start to finish.

**Measles vaccination.** One dose of measles-containing vaccine can be recorded in at least five code systems, plus whatever local code a clinic uses. It is also the running example of the [DHIS2 guide](../dhis2/) and the [WHO SMART Guidelines guide](../smart/), so you can see the same codes from three directions. Measles laboratory tests bring in LOINC.

**Pre-eclampsia.** A pregnancy condition with a clear hierarchy (mild, severe, HELLP syndrome), a neighbour that is easy to confuse with it (eclampsia), codes in SNOMED CT, ICD-10 and ICD-11, and observations recorded with LOINC: blood pressure and urine protein.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose --profile terminology up -d` in the repository's `workbench` folder), or in your browser with GitHub Codespaces. It also starts the HAPI FHIR server for Part 11, and WHO's ICD-API for Part 6 once you accept WHO's licence.
:::

Most parts need only `curl` and `python3`, which you use to pretty-print JSON. The capstone needs Python 3.11 or later and nothing else: its scripts use only the standard library. Its CQL step (Step 5, which runs Clinical Quality Language, the HL7 language for clinical logic) also needs Node.js 22. Docker is optional, for running a terminology server yourself in [Part 11](./running-a-terminology-server/).

The hands-on parts use **tx.fhir.org**, the public FHIR terminology server run by HL7, which hosts SNOMED CT, LOINC, ICD-10, ICD-11, UCUM, ATC, CVX and more. You need no account. Try it now:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://loinc.org&code=8480-6" \
  | python3 -m json.tool | head -20
```

```json
{
    "resourceType": "Parameters",
    "parameter": [
        {
            "name": "name",
            "valueString": "LOINC"
        },
        {
            "name": "code",
            "valueCode": "8480-6"
        },
        {
            "name": "system",
            "valueUri": "http://loinc.org"
        },
        {
            "name": "version",
            "valueString": "2.83"
        },
        {
```

The answer is a FHIR `Parameters` resource: a list of named values. Further down it gives the display, *Systolic blood pressure*, and the code's properties. [Part 10](./terminology-server-operations/) explains every operation and its answer.

The `$` in `$lookup` must be escaped as `\$` inside double quotes, or your shell will treat it as a variable. Every request in this guide does that. tx.fhir.org is a shared service run for the FHIR community: use it for learning and testing, not as the terminology server for a production system ([Part 11](./running-a-terminology-server/) covers what to use instead).

## Conventions

- **Versions.** Everything here was checked in December 2026. The terminology server results come from tx.fhir.org, which at the time hosted:
  - SNOMED CT International Edition, July 2026 (`http://snomed.info/sct/900000000000207008/version/20260701`);
  - LOINC 2.83;
  - ICD-11 MMS 2026-01, and WHO's ICD-10 2019 edition;
  - UCUM 2.2, ATC 2026 and CVX as of 15 July 2025.

  Code systems release new versions often: SNOMED CT International every month, LOINC twice a year, ICD-11 every year. Your results may differ slightly from those printed here. That is not an error, and [Part 8](./value-set-design/) explains how to design for it.
- **Licences.** SNOMED CT, LOINC and ICD-11 each have their own licence. This guide quotes only short examples of their content, to explain how they work, and points you to the official browsers for the rest. [Part 4](./snomed-ct-in-practice/#licensing) covers SNOMED CT's licence in detail, and each code system's part covers its own.

  The codes and terms quoted here are not covered by this site's CC BY 4.0 licence; they remain under their owners' licences. SNOMED CT concept identifiers, fully specified names and preferred terms are © SNOMED International, from the SNOMED CT Global Patient Set, used under CC BY-ND 4.0; the few relationships and hierarchy query results shown to explain SNOMED CT are quoted for teaching and are not licensed for reuse; SNOMED CT was originally created by the College of American Pathologists, and “SNOMED” and “SNOMED CT” are registered trademarks of SNOMED International. This material contains content from LOINC (https://loinc.org); LOINC is copyright © Regenstrief Institute, Inc. and the LOINC Committee and is available at no cost under the license at https://loinc.org/license; LOINC® is a registered United States trademark of Regenstrief Institute, Inc. ICD-10 and ICD-11 content is © World Health Organization; ICD-11 is cited as International Classification of Diseases, Eleventh Revision (ICD-11), World Health Organization (WHO) 2019, used under CC BY-ND 3.0 IGO. ATC codes are © WHO Collaborating Centre for Drug Statistics Methodology; UCUM is © Regenstrief Institute, Inc.
- **Code examples** in the text look like `398254007 |Pre-eclampsia|`: the code, then its name between vertical bars. This is how SNOMED CT writes them, and the guide uses it for other code systems too where it helps.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all.

## Where this guide fits

This guide is part of the “New to all of it”, “Building clinical software”, “Data analysis and research”, “Decision support”, “Health information exchange” and “Imaging” [learning paths](../#learning-paths) on the home page. Some of those paths need only some of its parts, and say which. In “New to all of it” it comes after the [FHIR guide](../fhir/) and before the [CQL guide](../cql/).

## Sources

- tx.fhir.org, the HL7 FHIR terminology server ([tx.fhir.org](https://tx.fhir.org/)); code system versions from its `metadata?mode=terminology` endpoint, December 2026.
- HL7 FHIR R4, *Terminology Service* ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/terminology-service.html)).
- The FHIR guide on this site, [Terminology](../fhir/terminology/).

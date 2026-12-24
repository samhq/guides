---
title: "How to use this guide"
description: "This guide takes you from “I have heard of WHO SMART Guidelines” to “I can open any DAK and L3 implementation guide, understand every part, and explain how it becomes working software.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “I have heard of WHO SMART Guidelines” to “I can open any Digital Adaptation Kit and L3 implementation guide, understand what each part is for, and explain how it turns into working software.” It assumes you know a little programming. It assumes nothing about SMART Guidelines, and only a little about FHIR, CQL or DHIS2; where a part needs them, it explains just enough in place and links to the full guides on this site.

By the end you will be able to:

- Explain why WHO publishes guidelines in machine-readable form, and what goes wrong without it.
- Name the five layers, L1 to L5, say what each is for and who produces it.
- Read a **Digital Adaptation Kit** (DAK): its personas, scenarios, workflows, data dictionary, decision tables, scheduling logic, indicators and requirements.
- Read an **L3 implementation guide**: its profiles, logical models, value sets, Questionnaires, PlanDefinitions, CQL libraries, Measures and tests, and trace each one back to the DAK.
- Explain how a decision table becomes a `PlanDefinition` with CQL, what `$apply` does, and what comes out.
- Explain how a DAK indicator becomes a FHIR `Measure`, and how its results reach a national HMIS such as DHIS2.
- Understand what countries adapt, how the tooling builds and publishes IGs, and how engines run L3 content in real software.
- Follow one WHO recommendation from the guideline text to running code, and check the result against WHO's own test cases.

## How the guide is organised

[Part 1](./why-smart-guidelines/) explains the problem SMART Guidelines solve, and [Part 2](./the-five-layers/) the five layers. [Part 3](./just-enough-fhir-cql-and-fsh/) gives you just enough FHIR, CQL and FHIR Shorthand to read the rest. Parts 4 and 5 read a **DAK**, the L2 layer. Parts 6 to 9 read the **L3 implementation guide**: its artifacts in general, then decision support, indicators and data capture. Parts 10 to 12 cover what happens next: country adaptation, the tooling, and running L3 content in software. [Part 13](./capstone/) is the capstone, and [Part 14](./adapting-for-a-country/) builds a national adaptation of the capstone's measles logic, with its own IG and tests.

If you only have an afternoon, read Parts 1, 2, 3, 5 and 7, then do the capstone. Part 3 is the one to skip only if you already read FHIR resources and CQL comfortably.

## The running example

This guide follows one recommendation from start to finish:

> In countries where measles still spreads and the risk of infants dying from it is high, give the first dose of measles-containing vaccine (**MCV1**) at **9 months** of age.

That recommendation comes from WHO's 2017 measles position paper (L1). It appears as a decision table in the **WHO Digital Adaptation Kit for Immunizations** (L2), and as a `PlanDefinition` with CQL in the **WHO Immunizations implementation guide** (L3). It is small enough to follow line by line, and it already shows most of what makes guidelines hard to turn into software: an age threshold, a count of earlier doses, a spacing rule between live vaccines, and a message for the health worker.

The same IG also defines the indicator **IMMZ.IND.12**, “Immunization coverage for measles and rubella-containing vaccine, 1st dose”, which the [DHIS2 guide](../dhis2/dhis2-and-fhir/) uses as its running example. The two guides meet in Part 8.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose --profile smart up -d` in the repository's `workbench` folder), or in your browser with GitHub Codespaces. It also starts the HAPI FHIR server with clinical reasoning for Part 13, at `localhost:8080/fhir`.
:::

Most parts only need a web browser: every artifact discussed is published, and you can open it while you read. The hands-on parts need more:

- **git**, to clone the IG source repositories from GitHub.
- **Node.js 22 or later**, for the capstone's CQL engine (the same tooling as the [CQL guide](../cql/existing-tooling/)).
- **Python 3.11 or later**, with `openpyxl` (`pip install openpyxl`) to read the DAK spreadsheets.
- **Java 17 or later** and **Ruby with Jekyll**, only if you want to build an IG yourself in [Part 11](./the-tooling/).
- **Docker**, only for the optional HAPI FHIR server in Part 13.
- **SUSHI** (`npm install -g fsh-sushi`), for the national IG in [Part 14](./adapting-for-a-country/).

The labs run from the root of this guide's repository: in the workbench you are already there (`/workspace`); elsewhere, clone it first with `git clone https://github.com/samhq/guides.git` and `cd guides`. WHO's material goes in a folder called `smart-work/` there, which git ignores, so nothing under WHO's licence can be committed by mistake, and every part finds it in the same place.

From the root of the guides repository, clone the immunizations IG source at the release this guide uses:

```bash
mkdir -p smart-work && cd smart-work
git clone --depth 1 --branch v1.0.0 \
  https://github.com/WorldHealthOrganization/smart-immunizations.git
cd smart-immunizations
ls input
```

```text
L2  business-processes  cql  data  decision-logic  dictionary  examples  extensions  fsh
history  ignoreWarnings.txt  images  images-source  indicators  maps  models  pagecontent
profiles  resources  scenarios  scheduling-logic  system-requirements  testing  tests  vocabulary
```

You will meet most of those folders in the parts that follow.

## Conventions

- **Versions.** Everything here was checked in December 2026 against:
  - the **WHO Immunizations IG 1.0.0** (`smart.who.int.immunizations`), published 2 October 2026, and its source at the `v1.0.0` tag;
  - **SMART Base 1.0.0** (`smart.who.int.base`), the shared foundation that IG depends on;
  - the **SMART Guidelines Starter Kit**, version 2.0.0 as published, with 2.1.0 prepared in its repository;
  - the HL7 **Clinical Practice Guidelines IG (CPG) 2.0.0** (STU2), and the other HL7 IGs the immunizations IG depends on.

  SMART Guidelines change quickly. Where the published IG and its continuous build differ, the guide says so.
- **Licences.** WHO's SMART Guidelines content is published under Creative Commons Attribution-NonCommercial-ShareAlike 3.0 IGO, and the software in the IG repositories under a 3-clause BSD licence. This guide's own text is CC BY 4.0 and its code MIT, but the excerpts of WHO's content it shows (CQL, FSH, FHIR JSON, spreadsheet rows and the like, each named by file or artifact) remain WHO's, under WHO's licence, and are not covered by CC BY 4.0. Excerpts are kept short and link to their originals, and the guide's code downloads WHO's artifacts from WHO rather than copying them here.
- **FHIR, CQL and DHIS2.** Explained in place, with links to the [FHIR guide](../fhir/), the [CQL guide](../cql/) and the [DHIS2 guide](../dhis2/). You do not need to read them first.
- **Not clinical guidance.** The guide teaches how SMART Guidelines are built and run. Its measles examples follow WHO's content to explain it, and are not advice on vaccinating anyone; Part 14's country is imaginary. Clinical decisions belong to national programmes and health workers, following WHO's and national guidance.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all.

## Where this guide fits

This guide is part of the “New to all of it”, “Public health programmes” and “Decision support” [learning paths](../#learning-paths) on the home page. In “New to all of it” it comes after the [DHIS2 guide](../dhis2/) and before the [analytics and privacy guide](../analytics/).

## Sources

- WHO SMART Guidelines overview ([who.int](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines)) and the list of published DAKs and IGs ([smart.who.int](https://smart.who.int/)).
- WHO Immunizations IG 1.0.0 ([smart.who.int/immunizations](https://smart.who.int/immunizations/)) and its source ([github.com/WorldHealthOrganization/smart-immunizations](https://github.com/WorldHealthOrganization/smart-immunizations), tag `v1.0.0`).
- WHO, *Digital adaptation kit for immunizations* (January 2025) ([who.int](https://www.who.int/publications/i/item/9789240099456)).
- WHO, *Measles vaccines: WHO position paper – April 2017*, Weekly Epidemiological Record 92(17) ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/position-papers/measles)).
- Licence statement in the immunizations IG repository (`LICENSE.md`).

---
title: "The five layers"
description: "The five layers, from the narrative guideline (L1) and the Digital Adaptation Kit (L2) to the FHIR IG (L3), software (L4) and dynamic content (L5): what each is and who makes it."
sidebar:
  order: 2
  label: "2. The five layers"
---

SMART Guidelines organise everything between a WHO recommendation and a running system into five **layers**, L1 to L5. Each layer is more precise and more technical than the one before, and each is built from the one below it. Knowing the layers is the key to reading any SMART Guidelines product: the first thing to ask about a file, a page or a spreadsheet is which layer it belongs to.

```mermaid
flowchart LR
  L1["L1 Narrative<br/>guidelines"] --> L2["L2 Operational<br/>Digital Adaptation Kit"]
  L2 --> L3["L3 Machine-readable<br/>FHIR implementation guide"]
  L3 --> L4["L4 Executable<br/>software and services"]
  L4 --> L5["L5 Dynamic<br/>data-driven, personalised"]
```

## The layers at a glance

| Layer | Name | What it is | Form | For measles MCV1 |
|---|---|---|---|---|
| L1 | Narrative | The WHO guideline or position paper, written for people | PDF or web page | The 2017 measles position paper |
| L2 | Operational | The **Digital Adaptation Kit**: software-neutral requirements | Document plus spreadsheets (web annexes) | Decision table IMMZ.D2.DT.Measles, the data dictionary, indicator IMMZ.IND.12 |
| L3 | Machine-readable | A **FHIR implementation guide**: data models, terminology, logic and tests in computable form | FHIR resources, CQL, published as a website and a package | `PlanDefinition` IMMZD2DTMeaslesOngoingTransmission and its CQL library |
| L4 | Executable | Software that runs the L3 content in a real setting | Applications, services, libraries | A registry or app that shows “MCV1 due” |
| L5 | Dynamic | Systems that refine recommendations using data and analytics | Models and algorithms | Not yet published |

## L1: Narrative guidelines

L1 is what WHO has always produced: guidelines developed through its formal guideline process, plus related guidance such as position papers and handbooks. They state recommendations, the evidence behind them and the conditions under which they apply.

SMART Guidelines ask a little more of L1. Recommendations should be written so that they can be traced: each one identifiable, with its population, intervention and conditions stated clearly enough that later layers can point back to it. The immunizations IG's continuous build includes a worked example of this for measles: each sentence of the 2017 position paper recorded with its page number, population, intervention and conditions, ready to be linked to the DAK.

**Who produces it:** WHO technical programmes and their guideline development groups.

## L2: Operational, the Digital Adaptation Kit

L2 is the **Digital Adaptation Kit**. It translates the guideline into the language of a requirements analyst, without choosing any technology. SMART Base 1.0.0 defines a DAK as nine components:

1. Health interventions and recommendations
2. Generic personas
3. User scenarios
4. Business processes and workflows
5. Core data elements (the data dictionary)
6. Decision-support logic (decision tables and scheduling logic)
7. Program indicators
8. Functional and non-functional requirements
9. Test scenarios

WHO's DAK publications have traditionally listed the first eight; the ninth, test scenarios, is SMART Base's addition, so a DAK document you open may show eight components where this guide says nine.

A DAK is published as a WHO document with **web annexes**: spreadsheets for the data dictionary, the decision-support logic and the indicators. The spreadsheets matter most to implementers, because they are precise enough to build from. Many projects use a DAK with no FHIR at all, as a ready-made requirements specification for a tender or a system design.

**Who produces it:** WHO programme teams with WHO's digital health team, clinical experts and requirements analysts. Parts [4](../reading-a-dak-context/) and [5](../reading-a-dak-data-and-logic/) read one.

## L3: Machine-readable, the FHIR implementation guide

L3 maps the DAK onto interoperability standards. The immunizations IG describes it as building on L2 by mapping L2 content to value sets and HL7 FHIR resources. Concretely, an L3 IG contains:

- **logical models** and **profiles** that turn the data dictionary into FHIR structures;
- **code systems**, **value sets** and **concept maps** for the DAK's terms, mapped to ICD-11, LOINC, SNOMED CT and others;
- **Questionnaires** for data capture;
- **PlanDefinitions** and **ActivityDefinitions** for decision support and scheduling, with the logic in **CQL libraries**;
- **Measures** for indicators;
- **test cases** and example data.

It is published as a website (for immunizations, [smart.who.int/immunizations](https://smart.who.int/immunizations/)), as a FHIR **package** that tools can download, and as source code on GitHub.

**Who produces it:** WHO and the technical partners who work with it, using HL7 FHIR tooling. Parts [6](../reading-an-l3-ig/) to [9](../data-capture/) read one.

### Which WHO IGs are released

Not every DAK has a released L3 IG yet. The state on 24 December 2026, from each IG's `package-list.json` on smart.who.int:

| IG | Package id | Latest release | What it is |
|---|---|---|---|
| Immunizations | `smart.who.int.immunizations` | 1.0.0, 2 October 2026 | The IG this guide reads |
| HIV | `smart.who.int.hiv` | 1.0.0, 8 July 2025 | The best second IG to read: a released DAK-based L3 for another programme |
| SMART Base | `smart.who.int.base` | 1.0.0, 27 August 2026 | Shared definitions every SMART IG uses |
| SMART Trust | `smart.who.int.trust` | 1.7.4, 12 October 2026 | The specifications and on-boarding for WHO's **Global Digital Health Certification Network** (GDHCN), the trust network that lets countries verify each other's digital health certificates |
| International Certificate of Vaccination or Prophylaxis (ICVP) | `smart.who.int.icvp` | 0.3.0, draft, 17 October 2025 | A digital form of the yellow card, verified through SMART Trust |
| IPS Pilgrimage | `smart.who.int.ips-pilgrimage` | 2.0.3, 27 May 2025 | Patient summaries for pilgrims, signed and verified across borders |
| Antenatal care | `smart.who.int.anc` | none: continuous build only | The first DAK (2021); its L3 IG is still in development |

Check `smart.who.int` for the current list before you build on any of them. SMART Trust and ICVP are where the “issue a vaccination certificate” step of the DAK's *Administer vaccine* process (process D, [Part 4](../reading-a-dak-context/#process-d-administer-vaccine)) leads.

## L4: Executable

L4 is software. The immunizations IG describes it as applications and services that faithfully represent the requirements and logic of L1 to L3, and that can be localised to a country's context. Besides complete applications, L4 includes terminology services, software libraries and development kits, and APIs.

WHO plans to publish executable reference software, but for most domains it is not yet available; the IG pages say so plainly. In practice, L4 today is the work of software vendors, open-source communities and countries that build L3 content into their systems. [Part 12](../implementing-l3-in-software/) looks at the engines and platforms involved.

**Who produces it:** implementers: vendors, open-source projects, ministries and their partners.

## L5: Dynamic

L5 builds on L4 systems to explore what data can add: advanced analytics, precision health models, and algorithms that adapt recommendations to individuals or populations. It is the least defined layer, and no SMART Guidelines domain publishes L5 content yet.

**Who produces it:** researchers and advanced implementers. This guide mentions it for completeness only.

## How the layers connect

Three ideas tie the layers together.

**Traceability.** Every element of a higher layer should point back to its source below. A CQL expression names the decision table row it implements; the decision table names the recommendation and reference it comes from. When WHO revises a recommendation, traceability tells you exactly what to change. You will see these links everywhere from [Part 4](../reading-a-dak-context/) on.

**Adaptation happens at L2 and L3.** Countries change the DAK's content to match national policy, then change the L3 artifacts to match. Keeping the two in step is the subject of [Part 10](../country-adaptation/).

**Each layer is useful on its own.** A team that will never use FHIR can still build from the DAK. A team that will never run CQL can still use the IG's value sets and profiles. You do not have to adopt everything to benefit.

## Supporting products

Two more WHO products appear throughout this guide, though they are not layers:

- **SMART Base** (`smart.who.int.base`) is an IG that every SMART Guidelines IG depends on. It defines shared profiles and the DAK's own structure as FHIR logical models, one per component.
- **The SMART Guidelines Starter Kit** is a template repository plus standard operating procedures (SOPs) for authoring DAKs and IGs. [Part 11](../the-tooling/) covers both.

## Licences

The layers are published under different terms, which matters if you build on them:

- WHO's SMART Guidelines content, including DAKs and IG content, is under **Creative Commons Attribution-NonCommercial-ShareAlike 3.0 IGO**.
- Software in the IG repositories is under a **3-clause BSD** licence.
- The FHIR package metadata, in both the 1.0.0 release and the continuous build, declares **CC0-1.0**. That conflicts with the repository's licence statement; follow the licence statement (`LICENSE.md`).

Read the licence statement of the specific IG you use, and keep attribution when you adapt.

## Things to try

From the root of the guides repository, `cd smart-work/smart-immunizations`, the clone from the [guide's first page](../#setting-up).

1. Which IGs does the immunizations IG build on, and at which versions? Look at the `dependencies:` section of `sushi-config.yaml` (`grep -A9 "^dependencies" sushi-config.yaml`).

   <details><summary>What you should see</summary>

   Eight: `smart.who.int.base: 1.0.0` (SMART Base), then seven more: HL7's extensions pack, the CQL, CRMI, SDC (forms) and CPG (`hl7.fhir.uv.cpg: 2.0.0`) IGs, the US CQF Measures IG and the CQF common package. Every version is fixed, so the IG cannot change under you when one of them is updated.

   </details>

2. The repository holds more than one layer. Run `ls input/L2 input/decision-logic` and `ls input/cql | head -3`. Which layer is in each folder?

   <details><summary>What you should see</summary>

   `input/L2` and `input/decision-logic` hold the DAK's spreadsheets (the data dictionary, the indicators, the decision-support logic): **L2**, written for people. `input/cql` holds the logic libraries (`IMMZCommon.cql`, `IMMZConcepts.cql` and so on): **L3**, written for machines. Keeping both in one repository is what lets the L3 artifacts trace back to the L2 rows.

   </details>

## Sources

- WHO Immunizations IG 1.0.0, *Adapting Guidelines for Country use* (descriptions of L3 and L4) and the IG home page template (L1 to L5 sections) ([smart.who.int/immunizations](https://smart.who.int/immunizations/adapting.html)).
- SMART Base 1.0.0, home page and the DAK logical model ([smart.who.int/base](https://smart.who.int/base/), source tag `v1.0.0`).
- Mehl GL, et al. *WHO SMART guidelines: optimising country-level use of guideline recommendations in the digital age.* The Lancet Digital Health 2021;3(4):e213–e216 ([thelancet.com](https://www.thelancet.com/journals/landig/article/PIIS2589-7500(21)00038-8/fulltext)).
- WHO, *SMART Guidelines* overview ([who.int](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines)).
- The measles L1 worked example in the immunizations IG's continuous build (`examples/l1-recommendation-scenarios/measles`, [GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/main/examples/l1-recommendation-scenarios/measles)).
- WHO SMART Trust IG 1.7.4, home page: the GDHCN ([smart.who.int/trust](https://smart.who.int/trust/)), read 26 December 2026.
- Immunizations IG repository licence statement (`LICENSE.md`), `sushi-config.yaml`, and the `package.json` of the 1.0.0 package and the continuous build.

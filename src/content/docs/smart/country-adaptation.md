---
title: "Country adaptation"
description: "What a country changes when it adopts a SMART Guideline (data elements, decision logic, schedules, indicators, terminology), how adapted IGs are built on top of WHO's and versioned, and why every change should trace back to the DAK."
sidebar:
  order: 10
  label: "10. Country adaptation"
---

WHO's content is generic by design. The immunizations IG is explicit about this: WHO's content is a starting point, and each government has to interpret it and fit it to its own policies, procedures and digital systems before using it. A national registry does not run “the WHO measles logic”; it runs the country's measles logic, derived from WHO's. This chapter covers what changes, how to build an adapted IG, and how to keep the link back to WHO's content so that you can maintain it.

## Why adaptation is built in

The *A* in SMART stands for *Adaptive*. WHO recommendations often leave choices to countries:

- **Alternatives.** The measles DAK has separate tables for countries with ongoing transmission (MCV1 at 9 months) and with low transmission (MCV1 at 12 months). A country uses one.
- **Optional interventions.** The MCV0 and supplementary-dose tables say the dose should be considered according to national policy.
- **Blanks left on purpose.** Overdue and expiration dates are “to be determined by Member States”; indicator denominators are “as defined by the Member States”.

On top of those designed choices come the things no global document can know: national product codes, local languages, the national ID, the forms already in use, the HMIS's reporting categories.

## What countries change

| What | Typical changes | Measles example |
|---|---|---|
| **Decision logic** | Pick alternatives; change ages, intervals, dose counts; add national rules | Use the ongoing-transmission table but give MCV2 at 18 months instead of 15 |
| **Scheduling** | Fill in overdue and expiration; align due dates with the national schedule card | MCV1 overdue at 12 months, for defaulter tracing |
| **Data elements** | Add national fields, remove what does not apply, change required/optional | Add the national child ID and the vaccine lot recall flag |
| **Terminology** | Map national vaccine codes, add local products, translate displays | Add the national code for MR vaccine to the measles-containing vaccines value set |
| **Indicators** | Align with national definitions, disaggregations and HMIS categories | Report MCV1 doses by age at dose (<1y, ≥1y) and session type, as the HMIS form does |
| **Workflows and personas** | Match local roles and service delivery | Community health workers also record outreach doses |
| **Requirements** | Trim and extend for the setting and procurement | Add integration with the national HMIS and civil registration |

Two of these deserve a closer look, because they are where adaptations break things silently.

**Terminology.** The decision logic tests codes against value sets: `vaccineCode in "Measles-containing vaccines"`. If the national registry records a national product code that is not in that value set, the logic sees no measles doses at all, and recommends MCV1 to every child, every visit. Adapting terminology is not optional polish; it is a precondition for the logic to work. Do it with **concept maps** (national code → WHO or ICD-11 code) or by extending the **value sets**, and test with real codes from the field.

**Shared building blocks.** Libraries such as `IMMZD2DTMeaslesEncounterElements` and `IMMZCommon` are shared by several decision tables. Changing a shared expression, say the definition of “primary series dose”, changes every table that uses it. Adapt at the right level, and check what else depends on what you change.

## How an adapted IG is built

An adapted guideline is best published as its own IG, in its own repository, that **depends on** the WHO IG rather than copying it. The pattern, in outline:

```mermaid
flowchart TB
  WHO["WHO Immunizations IG<br/>smart.who.int.immunizations#1.0.0"] --> NAT["National immunization IG<br/>e.g. hl7.fhir.xx.smart.immz#1.0.0"]
  BASE["SMART Base<br/>smart.who.int.base#1.0.0"] --> WHO
  BASE --> NAT
  NAT --> SYS["National systems<br/>registry, apps, HMIS integration"]
```

1. **Start from WHO's empty IG template** ([Part 11](../the-tooling/)) and declare dependencies on SMART Base and on the WHO IG in `sushi-config.yaml`, at fixed versions. The starter kit recommends that a country's HL7 affiliate publishes national adaptations, with a package id such as `hl7.fhir.xx.smart.immz` (where `xx` is the country code).
2. **Reuse unchanged artifacts by reference.** Profiles, value sets and libraries you do not change stay WHO's, with WHO's canonical URLs. Your artifacts refer to them.
3. **Create your own versions of what changes.** Canonical resources cannot be edited in place by a consumer: a national measles PlanDefinition gets a **national canonical URL**, its own logic library (which can still `include` WHO's element libraries), and its own tests. Profiles can be **derived** from WHO's profiles to add national constraints.
4. **Extend terminology by composition.** A national value set can include WHO's value set and add codes, rather than duplicating it.
5. **Rebuild the tests.** Copy the WHO test cases for each adapted table, change the expected results where the logic changed, and add cases for the new rules. Keep the WHO cases that should still pass.

### Versioning

SMART Guidelines follow **semantic versioning**, as set out in the CRMI IG's artifact versioning rules, and the starter kit's versioning SOP describes the lifecycle: a new version starts as `draft` with a label such as `2.0.0-draft`, becomes `active` when published, and every change is tracked in an issue. The IG Publisher sets the version of every resource in the IG from the IG's version, so all artifacts of a release move together.

For an adapted IG, that gives two version lines to manage: your own, and the version of the WHO IG you depend on. Pin the dependency (`smart.who.int.immunizations: 1.0.0`, not `current`), and treat moving to a new WHO version as a planned change with its own review.

## Traceability: why it matters most here

The DAK and the L3 IG are full of links back to their sources: decision tables cite references, CQL comments repeat the DAK's labels and pseudocode, Questionnaire items carry DAK codes. When you adapt, keep that chain unbroken and extend it:

- **Keep the DAK identifiers.** A national table derived from `IMMZ.D2.DT.Measles.Ongoing transmission` should say so in its ID or metadata, even if it gets a national name.
- **Record the reason and the source.** For each change: what changed, why, and which national policy document requires it. FHIR's `relatedArtifact` element (with type `derived-from` or `citation`) on PlanDefinitions and Libraries is the natural place.
- **Keep a change log against WHO's content.** One table per release: WHO artifact, national artifact, change, reason.

The pay-off comes when WHO publishes an update. With traceability, you can list exactly which national artifacts derive from the WHO artifacts that changed, and review only those. Without it, every update is a full re-analysis, and in practice countries simply stop updating. Traceability is also what lets a national system, or an auditor, show that the software follows national and WHO policy, which is the basis of the self-attested compliance WHO asks of software ([Part 12](../implementing-l3-in-software/)).

## A small worked example

Suppose a country gives MCV1 at 9 months and MCV2 at 18 months. The adapted measles logic:

1. **Choose the base.** The WHO ongoing-transmission table matches MCV1. Record that choice.
2. **Change the DAK table first.** Copy the table to the national DAK, change “15 months” to “18 months” in the MCV2 rows, update the guidance text, and cite the national schedule.
3. **Change the L3 artifacts to match.** New library `NATD2DTMeaslesLogic` that includes WHO's `IMMZD2DTMeaslesEncounterElements` for the unchanged inputs and defines a national “age ≥ 18 months” input; new PlanDefinition pointing to it, with `relatedArtifact` *derived-from* the WHO PlanDefinition.
4. **Change the scheduling table and its PlanDefinition** the same way (due date: date of birth + 18 months), and fill in the overdue date the country uses.
5. **Update the tests.** WHO's Measles11.2 (one dose, 12 months old, not due) still holds. Measles12.3 (15 months old, due) must now expect *not due*; add a case at 18 months that expects *due*.
6. **Check the indicators.** IMMZ.IND for MCV2 coverage may need its age disaggregation changed to match.

The order matters: change the L2 description, then the L3 artifacts, then prove it with tests. That keeps the DAK the single source of truth that everyone, including non-programmers, can review. [Part 14](../adapting-for-a-country/) does steps 3 and 5 for real: a national IG that depends on WHO's, a national logic library and PlanDefinition, and tests run on WHO's test patients.

## Sources

- WHO Immunizations IG 1.0.0, *Adapting Guidelines for Country use* ([smart.who.int/immunizations](https://smart.who.int/immunizations/adapting.html)).
- DAK decision-support and scheduling tables for measles, `input/decision-logic/IMMZ DAK_decision-support logic.xlsx` in the immunizations IG source, tag `v1.0.0` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input/decision-logic)).
- SMART Guidelines Starter Kit, *Versioning*, *GitHub Setup* and *Governance* SOPs ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/versioning.html)).
- HL7 Canonical Resource Management Infrastructure IG (CRMI), artifact versioning ([hl7.org/fhir/uv/crmi](https://hl7.org/fhir/uv/crmi/artifact-lifecycle.html#artifact-versioning)).
- HL7 FHIR R4, `RelatedArtifact` data type ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/metadatatypes.html#RelatedArtifact)).

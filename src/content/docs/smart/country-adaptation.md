---
title: "Country adaptation"
description: "What a country changes when it adopts a SMART Guideline, how an adapted IG is built on WHO's and versioned, and why every change should trace back to the DAK."
sidebar:
  order: 10
  label: "10. Country adaptation"
---

WHO's content is generic by design. The immunizations IG is explicit about this: WHO's content is a starting point, and each government has to interpret it and fit it to its own policies, procedures and digital systems before using it. A national registry does not run “the WHO measles logic”; it runs the country's measles logic, derived from WHO's. This part covers what changes, how to build an adapted IG, and how to keep the link back to WHO's content so that you can maintain it.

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

### Terminology in practice

WHO's logic is bound to WHO's value sets by canonical URL. `IMMZConcepts` declares `valueset "Measles-containing vaccines": 'http://smart.who.int/immunizations/ValueSet/IMMZ.Z.DE9'`, and the measles element libraries test `I.vaccineCode in Concepts."Measles-containing vaccines"`. A national value set, with a national URL, is invisible to that test. That leaves three ways to make national codes count, in order of preference:

1. **Record the standard code beside the national one.** `vaccineCode` is a CodeableConcept, which can hold several codings for the same thing. A dose recorded with the national code *and* an ICD-11 code from WHO's value set is counted, unchanged logic and all. Tested with the capstone's engine on Measles14.1: with both of the child's doses recorded as a national code alone, the logic proposes MCV1 again; with the national code and `XM21H2` (measles and rubella vaccine) side by side, it says the series is complete.
2. **Translate on the way in.** If the registry cannot store two codes, translate national codes to WHO's when the data is captured or when it is sent to the engine, with a ConceptMap and `$translate` ([Clinical terminologies guide](../../terminology/mapping/)). The engine sees WHO's codes; the registry keeps its own. A map to ICD-11 that you publish may count as a mapping under WHO's ICD-11 licence, which needs a written agreement with WHO ([Clinical terminologies guide](../../terminology/icd-10-and-icd-11/#licence)); a map to WHO's own `IMMZ.Z` codes falls under the IG's licence instead.
3. **Change the binding.** A national value set that includes WHO's and adds national codes (step 4 of the pattern below) only takes effect if the logic uses it, which means a national copy of `IMMZConcepts` and of every library that includes it, under national URLs. That is a lot of WHO's content to copy and keep up to date, for a change that the first two options make without touching the logic.

Whichever you choose, test it the way the capstone does: real codes from the field, run through the logic, with the answers checked.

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
4. **Extend terminology by composition.** A national value set can include WHO's value set and add codes, rather than duplicating it. For the national value set to change a decision, the logic must use it ([Terminology in practice](#terminology-in-practice) above).
5. **Rebuild the tests.** Copy the WHO test cases for each adapted table, change the expected results where the logic changed, and add cases for the new rules. Keep the WHO cases that should still pass.

### Versioning

SMART Guidelines follow **semantic versioning**, as set out in the CRMI IG's artifact versioning rules, and the starter kit's versioning SOP describes the lifecycle: a new version starts as `draft` with a label such as `2.0.0-draft`, becomes `active` when published, and every change is tracked in an issue. The IG Publisher sets the version of every resource in the IG from the IG's version, so all artifacts of a release move together.

For an adapted IG, that gives two version lines to manage: your own, and the version of the WHO IG you depend on. Pin the dependency (`smart.who.int.immunizations: 1.0.0`, not `current`), and treat moving to a new WHO version as a planned change with its own review.

### Moving to a new WHO release

When WHO publishes a new version, the first question is what changed. Comparing the two packages answers it, and the guide's [`compare_packages.py`](https://github.com/samhq/guides/tree/main/examples/smart/compare_packages.py) does that: it downloads both versions into `smart-work/packages/` and lists the resources added, removed and changed, ignoring version numbers and dates. The immunizations IG has only one release so far, so here it compares the two releases of SMART Base. From the root of the guides repository:

```bash
python3 examples/smart/compare_packages.py smart.who.int.base 0.2.0 1.0.0
```

<!-- check-output dir=. run="python3 examples/smart/compare_packages.py smart.who.int.base 0.2.0 1.0.0" -->
```text
smart.who.int.base: 0.2.0 has 31 resources, 1.0.0 has 162

0 removed

28 changed
  ImplementationGuide    http://smart.who.int/base/ImplementationGuide/smart.who.int.base
  StructureDefinition    http://smart.who.int/base/StructureDefinition/LinkIdExt
  ...
  ... and 13 more

131 added
  ActivityDefinition     http://smart.who.int/base/ActivityDefinition/SGDecisionTableGuidance
  Basic                  Basic-DAK.Persona.CommunityHealthWorker.json
  ...
  ... and 116 more

3 unchanged apart from version and date
```

From that list, the review is mechanical if your traceability is in place: for each changed WHO artifact, find the national artifacts that are `derived-from` it or depend on it, read WHO's change, and decide whether to take it. Then move the dependency to the new version, rebuild, and rerun every test, WHO's and your own. The site's CI runs this comparison on every change.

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

## Beyond the logic

A national adaptation is more than changed CQL. Four things the worked example leaves out, which real programmes cannot:

- **Language.** The guidance texts are English strings inside the CQL (`'Should vaccinate client with MCV1 …'`), and the Questionnaires' labels are English too. Translating them means either national copies of the libraries with translated strings, or an app that maps each guidance text or code to its own translated message; Questionnaires can carry translations in the FHIR translation extension. WHO's licence asks that a translation says WHO did not make it and is not responsible for it ([Part 14](../adapting-for-a-country/#the-licence-of-an-adaptation)).
- **Exchange.** The SMART IG says what data the logic needs, not how it moves between systems. A national registry still needs agreements for that: which resources go to the national health information exchange, with which identifiers and security, and how a record is shared across borders. The [HIE guide](../../hie/) covers exchange, and WHO's *SMART Trust* IG covers signed, verifiable records such as vaccination certificates ([Part 2](../the-five-layers/#which-who-igs-are-released)).
- **Clinical validation.** Passing WHO's tests shows the software follows the logic; it does not show the logic suits the country. A national technical working group, usually the immunization programme with its advisory committee, should sign off each changed table, review the guidance wording with health workers, and test with real, de-identified records from the field before go-live, then watch the first months of use.
- **Governance.** Decide who owns the national IG, who may change it, how a change is requested and approved, and how releases reach every deployed system. The starter kit's *Governance* SOP describes WHO's own process, which a country can follow.

## Things to try

1. Try the first terminology option on WHO's test patient Measles14.1, who has had both measles doses. This needs the capstone's downloads ([Part 13](../capstone/#step-4-get-the-content-and-the-test-patients), Step 4); work in `examples/smart/capstone`. In `who/tests/tests-Measles14.1-bundle.json`, replace the `vaccineCode` of both Immunizations with a national code alone:

   ```json
   "vaccineCode": {"coding": [{"system": "https://example.org/national-vaccines", "code": "NAT001", "display": "MR vaccine (national)"}]}
   ```

   Run `node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-11-12 Measles14.1 | grep contentString`; the command prints the whole CarePlan for one patient ([Part 13](../capstone/#step-5-run-the-decision)), and `grep` keeps the line with the guidance. Then add the ICD-11 code for measles and rubella vaccine as a second coding, `{"system": "http://id.who.int/icd/release/11/mms", "code": "XM21H2"}`, to both, and run it again. To undo, delete the file and run `node fetch.mjs`.

   <details><summary>What you should see</summary>

   With the national code alone, the guidance is *Should vaccinate client with MCV1 as no measles doses were administered…*: both doses are invisible. With both codings, it is *Measles primary series is complete.* The national code is still there for the registry; the ICD-11 code is what WHO's value set recognises.

   </details>

2. Compare the two releases of HL7's Clinical Practice Guidelines IG; WHO's IG depends on the second. From the root of the guides repository: `python3 examples/smart/compare_packages.py hl7.fhir.uv.cpg 1.0.0 2.0.0`. How much changed? Each list shows only its first 15 resources; add `--all` to see every one, and look for the knowledge capability extension that WHO's PlanDefinitions use: `python3 examples/smart/compare_packages.py hl7.fhir.uv.cpg 1.0.0 2.0.0 --all | grep knowledgeCapability`.

   <details><summary>What you should see</summary>

   `hl7.fhir.uv.cpg: 1.0.0 has 164 resources, 2.0.0 has 136`, then `61 removed`, `103 changed`, `33 added`, and `0 unchanged apart from version and date`. The `grep` finds one line, in the list of removed resources:

   <!-- check-output dir=. run="python3 examples/smart/compare_packages.py hl7.fhir.uv.cpg 1.0.0 2.0.0 --all | grep knowledgeCapability" -->
   ```text
     StructureDefinition    http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-knowledgeCapability
   ```

   So the extension `cpg-knowledgeCapability` that WHO's PlanDefinitions still use is gone from CPG 2.0.0 ([Part 14](../adapting-for-a-country/#step-3-the-library-and-the-plandefinition)). A dependency's new release can remove things your content relies on; this is how you find out before you move.

   </details>

## Sources

- WHO Immunizations IG 1.0.0, *Adapting Guidelines for Country use* ([smart.who.int/immunizations](https://smart.who.int/immunizations/adapting.html)).
- DAK decision-support and scheduling tables for measles, `input/decision-logic/IMMZ DAK_decision-support logic.xlsx` in the immunizations IG source, tag `v1.0.0` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input/decision-logic)).
- SMART Base 0.2.0 and 1.0.0 packages (`smart.who.int.base`, [packages.fhir.org](https://packages.fhir.org/smart.who.int.base)), compared with `examples/smart/compare_packages.py` on 24 December 2026.
- The terminology options tested with the capstone's engine on WHO's test patient Measles14.1, December 2026.
- SMART Guidelines Starter Kit, *Versioning*, *GitHub Setup* and *Governance* SOPs ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/versioning.html)).
- HL7 Canonical Resource Management Infrastructure IG (CRMI), artifact versioning ([hl7.org/fhir/uv/crmi](https://hl7.org/fhir/uv/crmi/artifact-lifecycle.html#artifact-versioning)).
- HL7 FHIR R4, `RelatedArtifact` data type ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/metadatatypes.html#RelatedArtifact)).

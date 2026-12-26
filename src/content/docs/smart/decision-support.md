---
title: "Decision support: from decision table to PlanDefinition"
description: "How a DAK decision table becomes a PlanDefinition with CQL conditions, what the CPG IG adds, what $apply does, and what comes out: a CarePlan with a RequestGroup, or a Bundle."
sidebar:
  order: 7
  label: "7. Decision support"
---

Decision support is the heart of SMART Guidelines: the part that turns “give MCV1 at 9 months” into a system that says, for this child, today, “MCV1 is due”. This part follows the measles decision table from [Part 5](../reading-a-dak-data-and-logic/) into its L3 form, line by line, and then explains what happens when software runs it.

## The pieces

Three kinds of resource work together:

```mermaid
flowchart LR
  PD["PlanDefinition<br/>IMMZD2DTMeaslesOngoingTransmission<br/>(what to do, and when)"] -- library --> LIB["Library<br/>IMMZD2DTMeaslesOngoingTransmissionLogic<br/>(CQL: the conditions)"]
  PD -- "action.definitionCanonical" --> AD1["ActivityDefinition IMMZD2DTMR<br/>(propose a vaccine)"]
  PD -- "action.definitionCanonical" --> AD2["ActivityDefinition IMMZD2DTCR<br/>(propose a message)"]
  LIB -- include --> EL["Libraries ...EncounterElements, ...Elements,<br/>IMMZCommon, IMMZConcepts, WHOCommon ..."]
```

- The **PlanDefinition** lists **actions**. Each action has an applicability **condition** and a **definition** of what to create when the condition holds.
- The **Library** holds the CQL that the conditions refer to.
- The **ActivityDefinitions** are templates for the resources to create: a `MedicationRequest` proposing a vaccine, or a `CommunicationRequest` carrying a message for the health worker.

## The FHIR Clinical Practice Guidelines IG

SMART IGs do not invent their own way of doing this. They use the HL7 **Clinical Practice Guidelines IG** (CPG), version 2.0.0, which defines how to represent guidelines computably in FHIR. Its main idea is a small set of **profiles** of `PlanDefinition` for different scales of guidance:

| CPG profile | What it represents |
|---|---|
| **Recommendation definition** | One recommendation: an event–condition–action rule |
| **Strategy definition** | A group of recommendations, usually for one condition or state |
| **Pathway definition** | A group of strategies, giving the longitudinal view of a guideline |

CPG also defines **activity** profiles of `ActivityDefinition`: *immunization activity*, *communication activity*, *service request activity* and others, with matching request profiles for what they produce. And it defines **case features**, the patient facts a guideline reasons about, and **metrics**, the measures that monitor it.

The measles PlanDefinition is a CPG **recommendation definition**. Its ActivityDefinitions are a CPG *immunization activity* (producing a `cpg-immunizationrequest`) and a CPG *communication activity* (producing a `cpg-communicationrequest`).

## The PlanDefinition, line by line

This is the published `PlanDefinition-IMMZD2DTMeaslesOngoingTransmission.json`, trimmed to its structure. `…` marks where content was left out:

```json
{
  "resourceType": "PlanDefinition",
  "id": "IMMZD2DTMeaslesOngoingTransmission",
  "url": "http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission",
  "meta": { "profile": [
    "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-recommendationdefinition",
    "http://hl7.org/fhir/uv/crmi/StructureDefinition/crmi-shareableplandefinition",
    "http://hl7.org/fhir/uv/crmi/StructureDefinition/crmi-publishableplandefinition" ] },
  "type": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/plan-definition-type", "code": "eca-rule" }] },
  "library": [ "http://smart.who.int/immunizations/Library/IMMZD2DTMeaslesOngoingTransmissionLogic" ],
  "action": [
    { "title": "Determine if the client is due for MCV1 in countries with ongoing transmission.",
      "condition": [{ "kind": "applicability",
        "expression": { "language": "text/cql-identifier", "expression": "Client is due for MCV1" } }],
      "definitionCanonical": "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTMR",
      "dynamicValue": [
        { "path": "status", "expression": { "language": "text/cql-expression", "expression": "'draft'" } },
        { "path": "intent", "expression": { "language": "text/cql-expression", "expression": "'proposal'" } },
        { "path": "medication", "expression": { "language": "text/cql-expression",
          "expression": "Concept { codes: { Code { system: 'http://smart.who.int/immunizations/CodeSystem/IMMZ.Z', code: 'DE9', display: 'Measles-containing vaccines' } }, display: 'Measles-containing vaccines' }" } }
      ] },
    { "title": "Determine if the client is due for MCV2 in countries with ongoing transmission.",
      "condition": [{ "kind": "applicability",
        "expression": { "language": "text/cql-identifier", "expression": "Client is due for MCV2" } }],
      "definitionCanonical": "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTMR",
      "dynamicValue": [ "… the same status, intent and medication as for MCV1 …" ] },
    { "title": "Check for Guidance for the patient regarding IMMZ.D2.DT.Measles.Ongoing transmission.",
      "condition": [{ "kind": "applicability",
        "expression": { "language": "text/cql-identifier", "expression": "Has Guidance" } }],
      "definitionCanonical": "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTCR",
      "dynamicValue": [
        { "path": "status", "expression": { "language": "text/cql-expression", "expression": "'active'" } },
        { "path": "payload.contentString", "expression": { "language": "text/cql-identifier", "expression": "Guidance" } },
        "… category (alert) and priority (routine) …"
      ] }
  ]
}
```

What each part does:

- **`type: eca-rule`**. An *event–condition–action* rule: when an event happens (the trigger, activity D2), check conditions, then act.
- **`library`**. The one CQL library whose expressions the conditions name.
- **Three actions.** One proposes MCV1 when *Client is due for MCV1* is true, one proposes MCV2 when *Client is due for MCV2* is true, and one shows the guidance message whenever there is one.
- **`text/cql-identifier`**. The condition is the *name* of an expression in the library. Some dynamic values use **`text/cql-expression`** instead, a small piece of CQL inline, such as `'proposal'`.
- **`definitionCanonical`**. The ActivityDefinition to instantiate.
- **`dynamicValue`**. Elements to fill in on the created resource: `status`, `intent`, the vaccine to propose, and, for the message, its text, category and priority.

The published resource carries more than this. The two vaccine actions have a `cpg-rationale` extension quoting the recommendation; the PlanDefinition cites its source, *WHO recommendations for routine immunization – summary tables* (the January 2025 edition, where the DAK spreadsheet still cites March 2023: a small sign that L2 and L3 are maintained separately and can drift); and a contained `Library` lists the **effective data requirements**: every CQL expression the plan depends on, across all included libraries, with its source text. That last part is a gift for reviewers: one resource that shows all the logic behind a decision.

### Not every row becomes an action

The decision table has seven rows; the PlanDefinition has three actions. The two “due” rows become actions that propose a vaccine. The other five rows (“not due”, “primary series complete”) produce no request; their effect reaches the health worker only through the **guidance** message, which the third action shows whenever any row matches. The DAK's output data element, *Immunization recommendation status*, is not created as a separate resource. That is a modelling choice of this IG, and one to know about if your system needs the status itself.

## The CQL behind the conditions

The library mirrors the decision table. There is one `define` per output row, combining one `define` per input:

```cql
/*
@output: Client is due for MCV1
@pseudocode: "Immunization recommendation status" = "Due"
*/
define "Client is due for MCV1":
  Encounter."No measles primary series doses were administered"
    and Encounter."Client's age is more than or equal to 9 months"
    and Encounter."No live vaccine was administered in the last 4 weeks"
```

The structured comments are how traceability works in code. Tags such as `@input`, `@output`, `@pseudocode`, `@guidance` and `@decision` repeat the DAK's labels and pseudocode, and name the decision table each input belongs to. A reviewer can check each expression against the spreadsheet without guessing.

The inputs, in `IMMZD2DTMeaslesEncounterElements`, show how the DAK's data elements were mapped onto FHIR:

| DAK input | CQL | Notes |
|---|---|---|
| Client's age ≥ 9 months | `AgeInMonthsAt(Today) >= 9` | Whole calendar months, as CQL counts them |
| No MCV primary series doses | `Count(...) = 0` over completed, not subpotent (not marked as given below full strength or volume) `Immunization`s with `vaccineCode in "Measles-containing vaccines"` and `protocolApplied.series = 'Primary series'` | The DAK's *Type of dose* is `protocolApplied.series` |
| No live vaccine in the last 4 weeks | No `Immunization` with `vaccineCode in "Live Attenuated"` within 4 weeks before `Today` | The DAK's *Live vaccine* attribute is a value set of live vaccine codes |
| Guidance | `case when ... then '...' end` | The message text from the guidance column. The `case` tests the rows in table order and stops at the first match, so where rows overlap, the earlier row's message wins ([Part 5](../reading-a-dak-data-and-logic/#things-to-watch-for-in-decision-tables)) |

Two of those mappings are interpretations. The DAK defines *Live vaccine* as a yes/no attribute of the vaccine; the CQL decides it from the vaccine code against a value set (`IMMZ.Z.LiveAttenuated`). The DAK's *Type of dose* is a coded choice; the CQL compares a string in `protocolApplied.series`. Both are reasonable in principle, and both are things your data must match. Interpretations like these are exactly why L3 exists: they are written down once, where everyone can review them.

Reviewing the live-vaccine one shows why that matters. The value set `IMMZ.Z.LiveAttenuated` lists every live vaccine: measles-containing ones, yellow fever, varicella, rotavirus, BCG (tuberculosis), oral cholera and typhoid, and all three oral polio vaccines. The CQL then tests `duration in weeks between` the latest one and `Today` `< 4`. Two consequences, both tested with the capstone's engine on WHO's patient `Measles09.3`, a 9-month-old who is due for MCV1:

- **Oral polio vaccine blocks the measles dose.** WHO's summary tables make an exception to the four-week rule: oral polio vaccine can be given at any time before or after measles vaccine. The value set does not, so a child who had bivalent oral polio vaccine (bOPV) two weeks ago is told “Should not vaccinate client with MCV1 as live vaccine was administered in the past 4 weeks”. Rotavirus and BCG in the last four weeks have the same effect.
- **“The same day” is not implemented.** A live vaccine recorded earlier at the same visit is zero weeks ago, which is less than four. Record yellow fever first, as many countries give it with MR at 9 months, and the child is sent home without MCV1.

Both are logic stricter than the guidance, so a system that follows the IG risks missed vaccinations. An adapter should review the value set and the same-day case with the national Expanded Programme on Immunization (EPI), and report both upstream ([Part 12](../implementing-l3-in-software/#common-pitfalls) lists them among the pitfalls; [Part 13's Things to try](../capstone/#things-to-try) lets you see the second).

The parameter `Today` (a date, defaulting to today) lets tests fix the evaluation date. The CQL guide explains [parameters](../../cql/anatomy-of-a-library/) and [working with FHIR data](../../cql/working-with-fhir-data/).

## What `$apply` does

A PlanDefinition does nothing on its own. Software **applies** it to a patient with the **`$apply`** operation, defined in FHIR's clinical reasoning module and refined by CPG:

```http
POST [base]/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/$apply
Content-Type: application/fhir+json

{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "subject", "valueString": "Patient/Measles09.3" },
    { "name": "parameters", "resource": { "resourceType": "Parameters",
        "parameter": [{ "name": "Today", "valueDate": "2025-11-12" }] } }
  ]
}
```

You can send exactly this request once a server holds WHO's content and test patients: Step 8 of [Part 13](../capstone/#step-8-the-same-on-a-real-engine) loads them and sends it with `curl`.

The main inputs are the **subject** (the patient), optional context (encounter, practitioner, setting), **parameters** for the CQL (here `Today`), and the patient's **data**: either supplied in the request as bundles, or read from the server (`useServerData`, true by default), or from a separate data endpoint.

The engine then, for each action:

1. **Evaluates the conditions.** Each `text/cql-identifier` condition is looked up in the library and evaluated for the subject. If any applicability condition is false, the action is skipped.
2. **Applies the definition.** For an applicable action, it instantiates the ActivityDefinition: a new `MedicationRequest` or `CommunicationRequest`, filled with the ActivityDefinition's fixed values (kind, intent, profile).
3. **Evaluates the dynamic values**, and sets each result at its `path` on the new resource.
4. **Collects the results.**

Nothing is saved. `$apply` returns proposals; the system decides what to show, and what to record if the health worker accepts.

### What comes out

What the results are collected into depends on which definition of `$apply` the engine follows:

| Operation | Returns | Where defined |
|---|---|---|
| `$apply` (FHIR R4) | A **CarePlan** whose activity is a **RequestGroup** with one action per applicable action; the created requests are contained | FHIR R4 core |
| `$apply` (CPG 2.0.0) | A **Bundle** per subject, holding the created requests; they may be grouped in a RequestGroup, with `intent` *option* | CPG IG |
| `$apply` (FHIR R5) | A **Bundle**; R5 renames RequestGroup to **RequestOrchestration** | FHIR R5 core |

HAPI FHIR's clinical reasoning module, for example, returns the R4 CarePlan from `$apply`, and offers the Bundle-returning variant on R4 servers as `$r5.apply`. Its documentation describes the result as a Bundle; HAPI 9.0.0 actually sent a `Parameters` resource with the Bundle inside it ([Part 13](../capstone/#step-8-the-same-on-a-real-engine)), so code that reads the result should check its `resourceType` first.

The immunizations IG's own tests use the R4 form. For a child who is due for MCV1 they expect this (trimmed, with the guidance text shortened):

```json
{
  "resourceType": "CarePlan",
  "contained": [
    { "resourceType": "RequestGroup", "subject": { "reference": "Patient/Measles09.3" } },
    { "resourceType": "CommunicationRequest",
      "payload": [{ "contentString": "Should vaccinate client with MCV1 as no measles doses were administered, …" }] },
    { "resourceType": "MedicationRequest", "doNotPerform": false,
      "medicationCodeableConcept": { "coding": [{ "code": "DE9" }] } }
  ]
}
```

Three contained resources: the RequestGroup, the guidance message and the vaccine proposal. For a child who is *not* due, only the first two. [Part 13](../capstone/) produces exactly these results.

To put the result in front of a clinician while they work, a CDS Hooks service can call `$apply` and turn the actions into cards. The [CDS Hooks guide](../../cds-hooks/plandefinition-and-apply/) builds one.

## Scheduling logic

Scheduling tables become PlanDefinitions too, in the `IMMZD18S…` family. The measles schedule has one action per service (MCV1, MCV2). Each condition is the service's trigger (for MCV1, “no primary series doses yet”), and each action creates a `CommunicationRequest` whose text gives the create condition and the computed due date:

```cql
define "MCV dose 1 (MCV1) Due Date":
  if "MCV dose 1 (MCV1)" then Patient.birthDate + 9 months
  else null

define "MCV dose 1 (MCV1) Overdue":
  null
```

The due date is calculated in CQL, but in the current IG it reaches the output only inside the message text (“The client is due for MCV1 if the client is at least 9 months of age. Due Date: …”). Overdue and expiration are `null`, because the DAK leaves them to Member States. A system that needs structured due dates, for reminders or defaulter lists, takes them from the CQL expressions, or represents them in its own resources, such as FHIR's `ImmunizationRecommendation`.

## Contraindications

The `IMMZD5DT…` PlanDefinitions implement the contraindication tables. When a contraindication applies, they propose a `MedicationRequest` with `doNotPerform: true` (the `IMMZD5DTMR` activity), plus guidance. A system typically runs D2 first, then D5 for each vaccine that came out due, mirroring the workflow in [Part 4](../reading-a-dak-context/).

## Things to try

Run these in `smart-work`, with the package from [Part 6](../reading-an-l3-ig/#getting-the-package).

1. List the measles PlanDefinition's actions, with their conditions and ActivityDefinitions:

   ```bash
   jq -r '.action[] | "\(.title) | \([.condition[]?.expression.expression] | join(",")) | \(.definitionCanonical | split("/") | last)"' \
     immz/package/PlanDefinition-IMMZD2DTMeaslesOngoingTransmission.json
   ```

   <details><summary>What you should see</summary>

   ```text
   Determine if the client is due for MCV1 in countries with ongoing transmission. | Client is due for MCV1 | IMMZD2DTMR
   Determine if the client is due for MCV2 in countries with ongoing transmission. | Client is due for MCV2 | IMMZD2DTMR
   Check for Guidance for the patient regarding IMMZ.D2.DT.Measles.Ongoing transmission. | Has Guidance | IMMZD2DTCR
   ```

   Three actions. Two share one ActivityDefinition: both doses produce the same kind of request, a proposed measles vaccination. The third always fires when there is guidance to show.

   </details>

2. What kind of request does each ActivityDefinition make? Run `jq -r '"\(.id): \(.kind), intent \(.intent), profile \(.profile | split("/") | last)"' immz/package/ActivityDefinition-IMMZD2DT*.json`.

   <details><summary>What you should see</summary>

   `IMMZD2DTCR: CommunicationRequest, intent proposal, profile cpg-communicationrequest` and `IMMZD2DTMR: MedicationRequest, intent proposal, profile cpg-immunizationrequest`. Both are proposals, not orders: the health worker decides. The CPG profiles say how a proposed immunization and a message to show should look.

   </details>

## Sources

- WHO Immunizations IG 1.0.0: `PlanDefinition-IMMZD2DTMeaslesOngoingTransmission`, `ActivityDefinition-IMMZD2DTMR`, `ActivityDefinition-IMMZD2DTCR`, `ActivityDefinition-IMMZD5DTMR` ([smart.who.int/immunizations](https://smart.who.int/immunizations/artifacts.html)).
- Immunizations IG source, tag `v1.0.0`: `input/cql/IMMZD2DTMeaslesOngoingTransmissionLogic.cql`, `input/cql/IMMZD2DTMeaslesEncounterElements.cql`, `input/cql/IMMZEncounterElements.cql`, `input/cql/IMMZD18SMeaslesOngoingTransmissionLogic.cql`, `input/fsh/rulesets/rulesets-plandefinition.fsh`, and the Karate tests in `input/testing/features/plandefinition/` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input)).
- HL7 Clinical Practice Guidelines IG 2.0.0 (STU2): profiles and the *CPG PlanDefinition Apply* operation ([hl7.org/fhir/uv/cpg](https://hl7.org/fhir/uv/cpg/STU2/OperationDefinition-cpg-plandefinition-apply.html)); source at tag `2.0.0` ([GitHub](https://github.com/HL7/cqf-recommendations/tree/2.0.0)).
- HL7 FHIR R4, *PlanDefinition $apply* ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/plandefinition-operation-apply.html)).
- HAPI FHIR documentation, *Clinical Reasoning: Plan Definitions* ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/plan_definitions.html)).

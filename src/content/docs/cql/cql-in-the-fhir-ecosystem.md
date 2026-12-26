---
title: "CQL in the FHIR ecosystem"
description: "In FHIR, CQL travels in a Library resource, and Measure, PlanDefinition and Questionnaire resources point to its definitions by name. Standard operations evaluate them on a server."
sidebar:
  order: 14
  label: "14. CQL in the FHIR world"
---

In FHIR, CQL travels inside a **Library** resource. Other knowledge resources point to definitions in that library by name: **Measure** for quality measures, **PlanDefinition** for decision support and workflows, and **Questionnaire** for smart forms. Standard FHIR operations then evaluate them on a server.

The examples in this part are in `examples/cql/libraries/HbA1cReminder.cql`; run one with `node run.mjs HbA1cReminder amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## The populations of a measure

A **quality measure** counts patients, or events such as visits, in a few named groups, its **populations**, and turns the counts into a **score**. The most common kind, a **proportion** measure, divides one count by another. The FHIR code system `measure-population` defines the populations it uses; in short:

- **Initial population**: everyone the measure looks at at all. Every other population is drawn from it. In the measure of [Part 15](../worked-example/): adults aged 18 to 75 with diabetes and an office visit in the year.
- **Denominator**: the lower part of the fraction, either the whole initial population or a narrower part of it, when the measure's question applies to only some of the patients it looks at. In the worked example it is the same as the initial population.
- **Denominator exclusion**: patients taken out of the denominator before anyone is checked against the numerator, such as patients receiving palliative care.
- **Denominator exception**: patients taken out of the denominator *only if* they are not in the numerator, such as a patient who refused the test.
- **Numerator**: the upper part of the fraction: the patients in the denominator who have what the measure looks for. In the worked example, poor HbA1c control.
- **Numerator exclusion**: patients taken out of the numerator, used in some proportion and ratio measures.

The **score** of a proportion measure is the number of patients in the numerator (and not excluded from it) divided by the number in the denominator after exclusions and exceptions. In the worked example that is 2 / (4 − 1) = 0.667. Whether a higher score is better is the measure's **improvement notation**: `increase` means higher is better, `decrease` lower.

```mermaid
flowchart LR
  M["Measure"] -- "library +<br/>population criteria" --> L["Library<br/>CQL + ELM"]
  PD["PlanDefinition"] -- "library +<br/>action conditions" --> L
  Q["Questionnaire<br/>(SDC)"] -- "cqf-library +<br/>expressions" --> L
  M -- "$evaluate-measure" --> MR["MeasureReport"]
  PD -- "$apply" --> CP["CarePlan / proposed actions"]
  L -- "$evaluate" --> P["Parameters<br/>(expression results)"]
```

## Library: the container for CQL

```json
{
  "resourceType": "Library",
  "id": "DiabetesHbA1cPoorControl",
  "url": "http://example.org/fhir/Library/DiabetesHbA1cPoorControl",
  "version": "1.0.0",
  "name": "DiabetesHbA1cPoorControl",
  "status": "draft",
  "type": {
    "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/library-type", "code": "logic-library" }]
  },
  "relatedArtifact": [
    { "type": "depends-on", "resource": "http://example.org/fhir/Library/DiabetesCare|1.0.0" },
    { "type": "depends-on", "resource": "http://fhir.org/guides/cqf/common/Library/FHIRHelpers|4.0.1" }
  ],
  "parameter": [
    { "name": "Measurement Period", "use": "in", "min": 0, "max": "1", "type": "Period" }
  ],
  "content": [
    { "contentType": "text/cql", "data": "bGlicmFyeSBEaWFiZXRlc0hiQTFjUG9vckNvbnRyb2wg..." },
    { "contentType": "application/elm+json", "data": "eyJsaWJyYXJ5Ijp7ImlkZW50aWZpZXIi..." }
  ]
}
```

Key points:

- `content.data` is **base64-encoded**. Encode the CQL file with `base64 -w0 DiabetesHbA1cPoorControl.cql` on Linux. Include the ELM too where you can, so engines need not translate.
- `name` and `version` match the CQL `library` declaration. That is how a server resolves `include DiabetesCare version '1.0.0'`: it looks for a Library with that name and version.
- `relatedArtifact` lists dependencies. `parameter` and `dataRequirement` describe inputs and the data the logic needs. Tools can generate these from the ELM.

You rarely write these by hand. The HL7 IG Publisher (the [FHIR guide](../../fhir/writing-an-ig/) builds an IG with it) and the CQF tooling can build Library resources from `.cql` files in an IG’s `input/cql` folder, adding the ELM, the data requirements and the dependencies. The [CRMI IG](https://hl7.org/fhir/uv/crmi/) (Canonical Resource Management Infrastructure) describes how to version, package and release such artefacts.

## Measure: quality measures

A **Measure** says which library to use and which definitions are the populations:

```json
{
  "resourceType": "Measure",
  "id": "diabetes-hba1c-poor-control",
  "url": "http://example.org/fhir/Measure/diabetes-hba1c-poor-control",
  "version": "1.0.0",
  "name": "DiabetesHbA1cPoorControl",
  "title": "Diabetes: HbA1c poor control (> 9%)",
  "status": "draft",
  "library": ["http://example.org/fhir/Library/DiabetesHbA1cPoorControl"],
  "scoring": {
    "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-scoring", "code": "proportion" }]
  },
  "improvementNotation": {
    "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-improvement-notation", "code": "decrease" }]
  },
  "group": [{
    "id": "main",
    "population": [
      {
        "id": "initial-population",
        "code": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-population", "code": "initial-population" }] },
        "criteria": { "language": "text/cql-identifier", "expression": "Initial Population" }
      },
      {
        "id": "denominator",
        "code": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-population", "code": "denominator" }] },
        "criteria": { "language": "text/cql-identifier", "expression": "Denominator" }
      },
      {
        "id": "denominator-exclusion",
        "code": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-population", "code": "denominator-exclusion" }] },
        "criteria": { "language": "text/cql-identifier", "expression": "Denominator Exclusion" }
      },
      {
        "id": "numerator",
        "code": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-population", "code": "numerator" }] },
        "criteria": { "language": "text/cql-identifier", "expression": "Numerator" }
      }
    ],
    "stratifier": [{
      "id": "age-group",
      "code": { "text": "Age group at the start of the period" },
      "criteria": { "language": "text/cql-identifier", "expression": "Age Group" }
    }]
  }]
}
```

This is the Measure `server/build.py` writes for [Part 15](../worked-example/), where you load and evaluate it.

- **Scoring** types: `proportion` (numerator over denominator, the most common), `ratio`, `continuous-variable` (such as average length of stay) and `cohort` (just a list of patients).
- **Ids.** Give the group and every population, stratifier and supplemental data element an `id`. Engines use them to match the MeasureReport's parts to the Measure's, and HAPI's engine refuses a Measure without them ("id is required on all Elements").
- **Populations** for proportion measures: initial population, denominator, denominator exclusion, denominator exception, numerator and numerator exclusion. Each points to a CQL definition by name; `text/cql-identifier` means “the expression is the name of a definition.” In a measure that counts patients, as here, each definition is a Boolean. A measure can count encounters or other things instead, and then each definition returns a list ([Part 15, population basis](../worked-example/#population-basis-counting-encounters-not-patients)).
- **improvementNotation** says whether a higher or lower score is better. For “poor control,” lower is better, so `decrease`.
- **Stratifiers** break results down by group, such as age band, and **supplementalData** asks for extra facts per patient. Both also point to CQL definitions. Before publishing stratified results, check that small groups cannot identify patients ([analytics guide, Part 10](../../analytics/releasing-aggregates/)).

The analytics guide's [Part 6](../../analytics/indicators/#the-same-indicator-in-sql-and-in-cql) writes a public health indicator as a CQL library behind a Measure, and compares its result child by child with the same indicator in SQL.

## Evaluating a measure

:::caution[Run these requests after Part 15, Step 7]
The two `curl` requests in this part need the libraries, the Measure and the test patients on the server. Nothing has loaded them yet: [Part 15, Step 7](../worked-example/#step-7-load-and-evaluate-on-hapi) does. Before that, the server answers `Resource Measure/diabetes-hba1c-poor-control is not known`. Read on now, and run them once you have done Step 7, which points back here.
:::

A server evaluates a measure with the `$evaluate-measure` operation, `GET [base]/Measure/<id>/$evaluate-measure`, where `[base]` is the server's base address. On the workbench server, for Amina:

```bash
curl -s "http://localhost:8080/fhir/Measure/diabetes-hba1c-poor-control/\$evaluate-measure?periodStart=2026-01-01&periodEnd=2026-12-31&subject=Patient/amina-01"
```

The server evaluates the library for the subject. It sets `"Measurement Period"` from `periodStart` and `periodEnd`, and returns a **MeasureReport**, trimmed here to its main lines:

<!-- check-output dir=examples/cql run="python3 pages/run_block.py cql-in-the-fhir-ecosystem.md 'subject=Patient/amina-01'" -->
```text
{
  "resourceType": "MeasureReport",
...
  "status": "complete",
  "type": "individual",
  "measure": "http://example.org/fhir/Measure/diabetes-hba1c-poor-control|1.0.0",
  "subject": {
    "reference": "Patient/amina-01"
  },
...
      "id": "initial-population",
...
      "count": 1
    }, {
      "id": "denominator",
...
      "count": 1
    }, {
      "id": "denominator-exclusion",
...
      "count": 0
    }, {
      "id": "numerator",
...
      "count": 1
    } ],
    "measureScore": {
      "value": 0.0
    },
...
```

This is HAPI FHIR 9.0.0’s report for Amina. The full report also has the report's id and date, which change on every run, the stratifier, and a list of the resources that were evaluated. She is in the numerator, so her proportion is 1, but HAPI 9.0.0 reports 0.0: it inverts the score when `improvementNotation` is *decrease*. That and other limits of HAPI 9.0.0, which the [CDS Hooks guide](../../cds-hooks/plandefinition-and-apply/#read-the-answer-carefully) and the [SMART Guidelines guide](../../smart/indicators/) also met, are recorded in [Part 15](../worked-example/#known-limits-of-hapi-900). Always compute a score from the counts yourself. Leave out `subject` and set `reportType=population` to evaluate everyone on the server and get counts across the population. Use `reportType=subject-list` to also get the lists of patients in each population.

## Evaluating any library

To evaluate definitions without a Measure, use `Library/$evaluate`, `POST [base]/Library/<id>/$evaluate`, with a Parameters resource that names the subject and the definitions:

```bash
curl -s -X POST "http://localhost:8080/fhir/Library/DiabetesCare/\$evaluate" -H "Content-Type: application/fhir+json" -d '{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "subject", "valueString": "Patient/amina-01" },
    { "name": "expression", "valueString": "Poor Control" },
    { "name": "expression", "valueString": "Average HbA1c" }
  ]
}'
```

The response is a Parameters resource with one entry per expression:

<!-- check-output dir=examples/cql run="python3 pages/run_block.py cql-in-the-fhir-ecosystem.md 'Library/DiabetesCare'" -->
```json
{
  "resourceType": "Parameters",
  "parameter": [ {
    "name": "Average HbA1c",
    "valueDecimal": 8.75
  }, {
    "name": "Poor Control",
    "valueBoolean": true
  } ]
}
```

The `$cql` operation ([Part 3](../first-library/)) evaluates a single ad hoc expression. Both operations are defined in the *Using CQL with FHIR* implementation guide (2.0.0), and HAPI implements them in its clinical reasoning module.

## PlanDefinition: decision support and workflows

A **PlanDefinition** describes actions to take when conditions hold. Its conditions are CQL definitions:

```json
{
  "resourceType": "PlanDefinition",
  "id": "hba1c-reminder",
  "url": "http://example.org/fhir/PlanDefinition/hba1c-reminder",
  "status": "draft",
  "library": ["http://example.org/fhir/Library/HbA1cReminder"],
  "action": [{
    "title": "Order an HbA1c test",
    "description": "No HbA1c has been recorded in the last 6 months.",
    "condition": [{
      "kind": "applicability",
      "expression": { "language": "text/cql-identifier", "expression": "Needs HbA1c" }
    }]
  }]
}
```

The library behind it:

```cql
library HbA1cReminder version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

codesystem "LOINC": 'http://loinc.org'
code "HbA1c": '4548-4' from "LOINC"

context Patient

define "Recent HbA1c":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) 6 months or less before Now()

define "Needs HbA1c":
  DC."Has Diabetes" and not exists "Recent HbA1c"

define "Recommendation":
  if "Needs HbA1c"
    then 'Order an HbA1c test: none recorded in the last 6 months.'
  else null
```

Run on 18 December 2026, `"Needs HbA1c"` is `false` for Amina, because her October test is recent, so `"Recommendation"` is `null`. The library is simplified to show the shape: it measures “recent” from `Now()`, so the answer changes with the day you run it (from early April 2027, six months after her 2 October test, it is `true` for Amina), and it does not check that the test has a value. A real rule would take the evaluation date from the request, reuse `DC."HbA1c Tests"` with its checks, and say what happens with an HbA1c ordered but not yet resulted. `PlanDefinition/$apply` evaluates the conditions for a patient and returns the proposed actions, as a CarePlan in R4. A CDS Hooks service can wrap the same logic and return the actions as cards when a clinician opens the patient’s chart. The [CDS Hooks guide](../../cds-hooks/plandefinition-and-apply/) builds such a service, and also runs CQL directly inside one.

## Questionnaire: smart forms

Structured Data Capture (SDC) questionnaires can use CQL to pre-fill answers and compute values. The Questionnaire names a library with the `cqf-library` extension. Items then use expressions, such as an initial value taken from the latest HbA1c. The Da Vinci DTR IG uses this pattern to pre-fill prior authorisation forms from the patient’s record.

## Expression languages

Wherever FHIR has an `Expression`, the `language` says how to read it:

| Language | Meaning |
| --- | --- |
| `text/cql-identifier` | The expression is the name of a definition in the referenced library |
| `text/cql-expression` | The expression is a CQL expression, written inline in the resource |
| `text/cql` | The older R4 code for "CQL text"; ambiguous between a name and an expression, so newer IGs use the two codes above |
| `text/fhirpath` | The expression is FHIRPath |

Prefer `text/cql-identifier` pointing to named definitions. The logic then lives in one tested library rather than scattered through resources.

## WHO SMART Guidelines

WHO’s digital adaptation kits turn guidelines into FHIR IGs. Decision tables become PlanDefinitions with CQL conditions, and indicators become Measures with CQL populations. If you work in global health, these IGs are excellent real-world CQL to study; the [WHO SMART Guidelines guide](../../smart/) reads one end to end, and the [DHIS2 guide](../../dhis2/dhis2-and-fhir/#who-smart-guidelines-measures-and-dhis2-indicators) follows an indicator into a national health management information system (HMIS).

## Things to try

1. HAPI reports 0.333 for the measure over everyone, with counts of 4 in the denominator, 1 excluded and 2 in the numerator. What is the right score?

   <details><summary>What you should see</summary>

   2 / (4 - 1) = 0.667. Exclusions leave the denominator before the proportion is taken. HAPI 9.0.0 reports 1 minus that because `improvementNotation` is *decrease*.

   </details>

2. The measure gains a rule: “patients who refused the test are not counted against the clinic, unless they are in the numerator anyway.” Which population is that?

   <details><summary>What you should see</summary>

   A **denominator exception**: population code `denominator-exception`. It leaves the denominator only for patients not in the numerator, unlike an exclusion, which applies to everyone.

   </details>

## Sources

- HL7, [FHIR R4 Measure](https://hl7.org/fhir/R4/measure.html), [MeasureReport](https://hl7.org/fhir/R4/measurereport.html), [Library](https://hl7.org/fhir/R4/library.html) and [PlanDefinition](https://hl7.org/fhir/R4/plandefinition.html).
- HL7, [Quality Measure IG](https://hl7.org/fhir/us/cqfmeasures/measure-conformance.html), "Proportion measure scoring", on population types and how they combine into the score.
- HL7, FHIR R4 code systems [measure-population](https://hl7.org/fhir/R4/codesystem-measure-population.html), [measure-scoring](https://hl7.org/fhir/R4/codesystem-measure-scoring.html) and [measure-improvement-notation](https://hl7.org/fhir/R4/codesystem-measure-improvement-notation.html), read on 26 December 2026.
- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG.
- The Measure from `server/build.py`, evaluated on HAPI FHIR 9.0.0 on 26 December 2026.

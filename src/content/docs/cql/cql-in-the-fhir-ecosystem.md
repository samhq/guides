---
title: "CQL in the FHIR ecosystem"
description: "In FHIR, CQL travels inside a Library resource. Other knowledge resources point to definitions in that library by name: Measure for quality measures, PlanDefinition for decision support and..."
sidebar:
  order: 14
  label: "14. CQL in the FHIR world"
---

In FHIR, CQL travels inside a **Library** resource. Other knowledge resources point to definitions in that library by name: **Measure** for quality measures, **PlanDefinition** for decision support and workflows, and **Questionnaire** for smart forms. Standard FHIR operations then evaluate them on a server.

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

You rarely write these by hand. The HL7 IG Publisher and the CQF tooling can build Library resources from `.cql` files in an IG’s `input/cql` folder, adding the ELM, the data requirements and the dependencies. The [CRMI IG](https://hl7.org/fhir/uv/crmi/) (Canonical Resource Management Infrastructure) describes how to version, package and release such artefacts.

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
        "id": "numerator",
        "code": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-population", "code": "numerator" }] },
        "criteria": { "language": "text/cql-identifier", "expression": "Numerator" }
      }
    ]
  }]
}
```

- **Scoring** types: `proportion` (numerator over denominator, the most common), `ratio`, `continuous-variable` (such as average length of stay) and `cohort` (just a list of patients).
- **Ids.** Give the group and every population, stratifier and supplemental data element an `id`. Engines use them to match the MeasureReport's parts to the Measure's, and HAPI's engine refuses a Measure without them ("id is required on all Elements").
- **Populations** for proportion measures: initial population, denominator, denominator exclusion, denominator exception, numerator and numerator exclusion. Each points to a Boolean CQL definition by name. `text/cql-identifier` means “the expression is the name of a definition.”
- **improvementNotation** says whether a higher or lower score is better. For “poor control,” lower is better, so `decrease`.
- **Stratifiers** break results down by group, such as age band, and **supplementalData** asks for extra facts per patient. Both also point to CQL definitions. Before publishing stratified results, check that small groups cannot identify patients ([analytics guide, Part 10](../../analytics/releasing-aggregates/)).

## Evaluating a measure

```
GET [base]/Measure/diabetes-hba1c-poor-control/$evaluate-measure?periodStart=2026-01-01&periodEnd=2026-12-31&subject=Patient/amina-01
```

The server evaluates the library for the subject. It sets `"Measurement Period"` from `periodStart` and `periodEnd`, and returns a **MeasureReport**:

```json
{
  "resourceType": "MeasureReport",
  "status": "complete",
  "type": "individual",
  "measure": "http://example.org/fhir/Measure/diabetes-hba1c-poor-control",
  "subject": { "reference": "Patient/amina-01" },
  "period": { "start": "2026-01-01", "end": "2026-12-31" },
  "group": [{
    "population": [
      { "code": { "coding": [{ "code": "initial-population" }] }, "count": 1 },
      { "code": { "coding": [{ "code": "denominator" }] }, "count": 1 },
      { "code": { "coding": [{ "code": "numerator" }] }, "count": 1 }
    ],
    "measureScore": { "value": 1.0 }
  }]
}
```

This report is an abridged illustration; real reports also list the resources that were evaluated. Leave out `subject` and set `reportType=population` to evaluate everyone on the server and get counts across the population. Use `reportType=subject-list` to also get the lists of patients in each population.

## Evaluating any library

To evaluate definitions without a Measure, use `Library/$evaluate`:

```
POST [base]/Library/DiabetesCare/$evaluate
Content-Type: application/fhir+json

{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "subject", "valueString": "Patient/amina-01" },
    { "name": "expression", "valueString": "Poor Control" },
    { "name": "expression", "valueString": "Average HbA1c" }
  ]
}
```

The response is a Parameters resource with one entry per expression. The `$cql` operation ([Part 3](../first-library/)) evaluates a single ad hoc expression. Both operations come from the Clinical Practice Guidelines and Clinical Reasoning specifications, and HAPI implements them in its clinical reasoning module.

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
```

Run on 18 December 2026, `"Needs HbA1c"` is `false` for Amina, because her October test is recent. `PlanDefinition/$apply` evaluates the conditions for a patient and returns the proposed actions, as a CarePlan in R4. A CDS Hooks service can wrap the same logic and return the actions as cards when a clinician opens the patient’s chart. The [CDS Hooks guide](../../cds-hooks/plandefinition-and-apply/) builds such a service, and also runs CQL directly inside one.

## Questionnaire: smart forms

Structured Data Capture (SDC) questionnaires can use CQL to pre-fill answers and compute values. The Questionnaire names a library with the `cqf-library` extension. Items then use expressions, such as an initial value taken from the latest HbA1c. The Da Vinci DTR IG uses this pattern to pre-fill prior authorisation forms from the patient’s record.

## Expression languages

Wherever FHIR has an `Expression`, the `language` says how to read it:

| Language | Meaning |
| --- | --- |
| `text/cql-identifier` | The expression is the name of a definition in the referenced library |
| `text/cql` | The expression is CQL text |
| `text/fhirpath` | The expression is FHIRPath |

Prefer `text/cql-identifier` pointing to named definitions. The logic then lives in one tested library rather than scattered through resources.

## WHO SMART Guidelines

WHO’s digital adaptation kits turn guidelines into FHIR IGs. Decision tables become PlanDefinitions with CQL conditions, and indicators become Measures with CQL populations. If you work in global health, these IGs are excellent real-world CQL to study; the [WHO SMART Guidelines guide](../../smart/) reads one end to end, and the [DHIS2 guide](../../dhis2/dhis2-and-fhir/#who-smart-guidelines-measures-and-dhis2-indicators) follows an indicator into a national HMIS.

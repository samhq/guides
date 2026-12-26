---
title: "What CQL is and why it exists"
description: "CQL is an HL7 standard language for clinical logic, such as “adults with diabetes whose latest HbA1c is above 9%,” written so that both people and computers can read it."
sidebar:
  order: 1
  label: "1. What CQL is"
---

CQL is an HL7 standard language for writing clinical logic, such as “adults with diabetes whose latest HbA1c is above 9%,” in a form that both people and computers can read. The same logic can then be shared and run in many different systems, without each one re-coding it by hand.

The examples in this part are in `examples/cql/libraries/Taste.cql`; run one with `node run.mjs Taste amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## The problem CQL solves

Health care is full of rules:

- **Quality measures.** “What percentage of diabetic patients aged 18 to 75 had poor blood sugar control this year?”
- **Decision support.** “Remind the clinician to order an HbA1c test if the patient has diabetes and has not had one in six months.”
- **Guidelines.** “A pregnant woman with these risk factors should be offered this test at this visit.”
- **Research cohorts.** “Find all patients diagnosed with tuberculosis in 2025 who started treatment within two weeks.”

Traditionally these rules were written in prose, then re-implemented by programmers in every hospital system, in SQL, Java or a vendor’s rules engine. Every re-implementation could interpret the rule slightly differently. Results were hard to compare, and updating a rule meant changing code everywhere.

CQL fixes this by giving the rule a single, precise, shareable form. A measure developer writes the logic once in CQL. Any system with a CQL engine can run it against its own data.

```mermaid
flowchart LR
  Author["Measure or guideline author"] --> Lib["CQL library<br/>(+ compiled ELM)"]
  Lib --> E1["Hospital EHR<br/>decision support"]
  Lib --> E2["Quality reporting<br/>system"]
  Lib --> E3["Mobile app for<br/>health workers"]
  Lib --> E4["Research data<br/>platform"]
```

*The logic is written and reviewed once. Each system, such as a hospital’s electronic health record (EHR), runs the same library against its own data.*

## What CQL looks like

Here is a taste. Do not worry about the details yet:

```cql
library Taste version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "LOINC": 'http://loinc.org'
code "HbA1c": '4548-4' from "LOINC" display 'Hemoglobin A1c/Hemoglobin.total in Blood'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

define "HbA1c Tests":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) during "Measurement Period"

define "Most Recent HbA1c":
  Last("HbA1c Tests" O sort by (effective as dateTime).value)

define "Poor Control":
  ("Most Recent HbA1c".value as Quantity) > 9 '%'
```

Even without training, you can probably guess what it does. It finds this year’s final HbA1c test results (HbA1c is a blood test that shows average blood sugar over the past two to three months; 4548-4 is the test’s code in LOINC, the standard code system for laboratory tests), picks the most recent one, and checks whether it is above 9%. For Amina, “Poor Control” evaluates to `true`, because her October result was 9.4%. That readability is the point: clinicians can review the logic, and computers can run it exactly.

## Key properties of the language

- **Declarative.** You describe *what* you want, not *how* to compute it. Each `define` is a named expression, a bit like a cell in a spreadsheet.
- **Functional, with no side effects.** CQL only reads data and computes values. It never changes data or sends messages.
- **Strongly typed.** Every expression has a type, checked before the logic runs. Many mistakes are caught at compile time.
- **Null-aware.** Missing data is everywhere in health care. CQL handles it with a defined three-valued logic ([Part 5](../types-and-null/)).
- **Built for time.** Phrases like `during`, `overlaps` and `3 days or less before` are part of the language ([Part 8](../dates-times-and-intervals/)).
- **Terminology-aware.** Codes and value sets are part of the language ([Part 10](../terminology-in-cql/)).
- **Model-independent.** CQL itself knows nothing about FHIR. A **model info** file tells the compiler what a data model looks like. FHIR is the most common model, but CQL also works with QDM (the US quality data model) and others.

## CQL and ELM

CQL has two forms:

- **CQL** is the human-friendly text you write.
- **ELM (Expression Logical Model)** is a machine-friendly tree, serialised as JSON or XML. It is what engines actually execute.

A **translator** (also called the compiler) turns CQL into ELM. It checks syntax and types, resolves names and inserts automatic conversions. An **engine** then evaluates the ELM against data. Most real systems ship ELM alongside the CQL text, so an engine never needs to parse CQL itself. [Part 17](../under-the-hood/) explains this pipeline in detail.

## Where CQL is used

- **Electronic clinical quality measures (eCQMs).** US federal quality reporting programmes have used CQL-based measures since 2019. Newer measures are FHIR-based digital quality measures (dQMs).
- **Clinical decision support.** CQL drives CDS Hooks services and FHIR PlanDefinitions that suggest actions inside clinical systems ([CDS Hooks guide](../../cds-hooks/)).
- **WHO SMART Guidelines.** WHO publishes digital adaptation kits whose decision logic and indicators are written in CQL, for antenatal care, immunisation, HIV and more ([WHO SMART Guidelines guide](../../smart/)).
- **Payer workflows.** The Da Vinci Documentation Templates and Rules (DTR) implementation guide (IG) uses CQL to pre-fill prior authorisation forms from the patient record.
- **Smart forms.** Structured Data Capture questionnaires can use CQL to pre-populate answers and calculate scores.
- **Research and analytics.** Cohort definitions and population queries over FHIR data ([analytics guide](../../analytics/modelling/) for the same ideas in SQL).

## Versions

| Version | Status | Notes |
| --- | --- | --- |
| 1.0 to 1.4 | Historical | Trial-use releases from 2015 to 2019 |
| **1.5.x** | **Normative (ANSI standard since 2020)** | The version tools support today. 1.5.3 is the current errata release (published 7 March 2025); HL7 announced its reaffirmation as an ANSI standard on 3 December 2025. |
| 2.0 | Trial use, published 2026 | Adds new features without breaking changes ([Part 20](../cql-2-0/)) |

The specification lives at [cql.hl7.org](https://cql.hl7.org). Its **Author’s Guide** (chapter 2) is an excellent second read after this guide.

## CQL and FHIRPath

You may know **FHIRPath**, the path language used inside FHIR ([FHIR guide, Part 11](../../fhir/validation-and-fhirpath/)). The two are related: CQL’s path syntax was aligned with FHIRPath, and many FHIRPath functions have CQL equivalents. The difference is scope:

- **FHIRPath** works within one resource or a small set: “is this Observation’s value above 9?”
- **CQL** works across a patient’s whole record and beyond. It adds queries, terminology, parameters, libraries and full temporal logic.

## What CQL is not

- **Not a general-purpose programming language.** There are no loops, no variables you can reassign and no file or network access.
- **Not a way to write data.** CQL reads and computes. Systems around it decide what to do with the results.
- **Not SQL**, though queries look similar. CQL works on lists of objects, not database tables. It handles missing data and time differently from SQL.

## Things to try

1. Run `node run.mjs Taste amina.json valuesets.json` from `examples/cql`. What does `"Poor Control"` return, and which Observation decides it?

   <details><summary>What you should see</summary>

   `true`. `"Most Recent HbA1c"` is `a1c-oct`, 9.4 % on 2 October 2026, which is above 9 %. The 5.0 % test from November is newer, but its status is `entered-in-error`, so `"HbA1c Tests"` leaves it out.

   </details>

2. Work on a copy: `mkdir -p ~/my-cql && cp libraries/Taste.cql ~/my-cql/`, change the copy's default `"Measurement Period"` to 2025, and run it with `node run.mjs ~/my-cql/Taste.cql amina.json valuesets.json` (a path to a `.cql` file runs that file). What changes, and why?

   <details><summary>What you should see</summary>

   `"Poor Control"` becomes `false`. Only `a1c-2025` (8.8 %, 20 November 2025) falls in 2025, so it is the most recent, and 8.8 % is not above 9 %. The same logic gives a different answer for a different period, which is why measures take the period as a parameter.

   </details>

## Sources

- HL7, [Clinical Quality Language specification](https://cql.hl7.org/), Introduction and Author's Guide.
- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG.
- `examples/cql/libraries/Taste.cql` and `data/amina.json`. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

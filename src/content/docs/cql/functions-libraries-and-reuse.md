---
title: "Functions, libraries and reuse"
description: "Functions package logic you need with different inputs. Libraries package definitions and functions for sharing across measures and rules."
sidebar:
  order: 12
  label: "12. Functions and libraries"
---

Functions package logic you need with different inputs. Libraries package definitions and functions for sharing across measures and rules. Together they let a whole programme of measures and guidelines share one tested set of building blocks.

The examples in this part are in `examples/cql/libraries/Reuse.cql`, except `"Double"` and `"Doubled"`, which are in `libraries/Anatomy.cql`; run them with `node run.mjs Reuse amina.json valuesets.json` and `node run.mjs Anatomy amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## Defining functions

```cql
define function "Double"(x Integer) returns Integer:
  x * 2

define function "Is Above"(value System.Quantity, threshold System.Quantity):
  value > threshold

define "Doubled": "Double"(21)                                  // → 42
define "Above 9 Check": "Is Above"(DC."Most Recent HbA1c Value", 9 '%')   // → true
```

- Every parameter needs a type.
- `returns Type` is optional; the translator infers it. Writing it documents intent and catches mistakes.
- Functions can be **overloaded**: several functions can share a name if their parameter types differ. FHIRHelpers relies on this, with one `ToString` per FHIR code type.
- Functions can be `private`, like expressions.

## Fluent functions

CQL 1.5 added **fluent functions**, which you call with a dot, like a method:

```cql
define fluent function latest(observations List<Observation>):
  Last(observations O sort by (effective as dateTime).value)

define "Latest HbA1c Via Fluent":
  DC."HbA1c Tests".latest()
```

The first parameter is the value before the dot. Fluent functions make chains read naturally, such as `"HbA1c Tests".latest().value`. Profile helper libraries use them widely, for example `O.effective.toInterval()`.

## External functions

A function declared `external` has no CQL body; the engine supplies its implementation. FHIRHelpers declares several, such as `resolve`, `extension` and `memberOf`. Use external functions sparingly. Each one is a promise that every engine running your logic implements it the same way.

```mermaid
flowchart TD
  M["DiabetesHbA1cPoorControl 1.0.0<br/>(measure library)"] --> DC["DiabetesCare 1.0.0<br/>(clinical facts)"]
  Rem["HbA1cReminder 1.0.0<br/>(decision support)"] --> DC
  M --> FH["FHIRHelpers 4.0.1"]
  Rem --> FH
  DC --> FH
```

*The library structure used in this guide: one shared clinical library, reused by a measure and a reminder rule.*

## Including libraries

```cql
include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

define "Initial Population":
  AgeInYearsAt(date from start of "Measurement Period") between 18 and 75
    and DC."Has Diabetes"
    and exists "Qualifying Visits"
```

- `called` gives the alias you use in references: `DC."Has Diabetes"`, `FHIRHelpers.ToInterval(...)`.
- Only **public** definitions of the included library are visible.
- The version is matched exactly by most tools. Use semantic versioning, and change the major version when you change what a public definition means.
- Library names can carry a **namespace**, such as `hl7.fhir.uv.cql.FHIRCommon`, so libraries from different publishers do not clash.

## Parameters across libraries

Each library declares its own parameters. How parameter values reach included libraries depends on the engine. The two reference engines apply a value you pass to every library that declares a parameter with that name. Other engines may behave differently, so check yours. The safe conventions:

- Give shared parameters, such as `"Measurement Period"`, the same name and type in every library, and check how your engine passes them.
- Where you can, pass values to included logic as **function arguments** rather than relying on parameters.

In this guide’s measure, the main library and `DiabetesCare` both declare the same default measurement period, so the results agree.

## Well-known shared libraries

| Library | Purpose |
| --- | --- |
| FHIRHelpers | Conversions between FHIR and CQL types. Required for any FHIR-based CQL. |
| FHIRCommon | Common helpers for FHIR, defined in the Using CQL with FHIR IG |
| QICoreCommon, CQMCommon | Helpers for QI-Core-based US quality measures |
| SupplementalDataElements | Standard supplemental data, such as sex, race, ethnicity and payer, for US measures |
| WHO SMART Guidelines libraries | Shared logic and concepts in WHO’s digital adaptation kits |

Before writing a helper, check whether your IG already provides one. Shared, tested helpers are one of the main benefits of CQL.

## Designing libraries

- **One purpose per library.** For example: a common library of concepts and helpers, one library per measure, and one per decision rule.
- **Keep the public surface small.** Mark internal helpers `private`.
- **Name definitions after clinical meaning,** such as `"Active Diabetes"` or `"Qualifying Visits"`. Readers, clinicians included, should understand the logic from the names.
- **Version deliberately.** A measure that includes `DiabetesCare version '1.0.0'` should keep producing the same results until someone chooses to upgrade.

## Things to try

1. Write a fluent function `isValid` that is true for a final, amended or corrected Observation, and use it to count Amina's valid HbA1c results.

   <details><summary>What you should see</summary>

   ```cql
   define fluent function isValid(O Observation):
     O.status in { 'final', 'amended', 'corrected' }

   define "P12 Valid HbA1c Count": Count([Observation: "HbA1c"] O where O.isValid())
   ```

   3.

   </details>

2. A library you include is released as 1.0.1 with a bug fix. Your library says `include DiabetesCare version '1.0.0'`. Which version does the engine use?

   <details><summary>What you should see</summary>

   1.0.0. An `include` names an exact version, so nothing changes under you; you move to 1.0.1 by editing the `include`, after testing.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on functions, fluent functions and libraries.
- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG, on shared libraries (FHIRHelpers, FHIRCommon).
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

---
title: "Anatomy of a library"
description: "A library has a fixed shape: a header that names it, declarations of the models, libraries, codes and parameters it uses, then the expressions and functions that do the work."
sidebar:
  order: 4
  label: "4. Anatomy of a library"
---

A library has a fixed shape: a header that names it, declarations of the models, libraries, codes and parameters it uses, then the expressions and functions that do the work. By convention the declarations appear in a set order.

The examples in this part are in `examples/cql/libraries/Anatomy.cql`; run one with `node run.mjs Anatomy amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## A library with every kind of declaration

```cql
/*
  Anatomy of a CQL library
*/
library Anatomy version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

codesystem "LOINC": 'http://loinc.org'
codesystem "SNOMEDCT": 'http://snomed.info/sct' version 'http://snomed.info/sct/900000000000207008/version/20250901'

valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'
valueset "Diabetes Pinned": 'http://example.org/fhir/ValueSet/diabetes' version '1.0.0'

code "HbA1c": '4548-4' from "LOINC" display 'Hemoglobin A1c/Hemoglobin.total in Blood'
code "Type 2 diabetes": '44054006' from "SNOMEDCT" display 'Diabetes mellitus type 2'

concept "HbA1c Tests": { "HbA1c" } display 'HbA1c'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)
parameter "Threshold" Decimal default 9.0
parameter "Site Name" String

context Patient

// A public expression (the default)
define "Has Diabetes":
  DC."Has Diabetes"

// A private expression, hidden from libraries that include this one
define private "Helper":
  "Threshold" + 0.0

define public "Threshold Used":
  "Helper"

define function "Double"(x Integer) returns Integer:
  x * 2

define "Doubled": "Double"(21)
```

For Amina this gives `Has Diabetes → true`, `Threshold Used → 9.0` and `Doubled → 42`.

## The declarations, in order

| Declaration | Purpose | Notes |
| --- | --- | --- |
| `library Name version 'x.y.z'` | Names and versions the library | Optional, but always include it for shared logic |
| `using Model version '...'` | Loads a data model | `using FHIR version '4.0.1'` is the usual one. The `System` model is always available. |
| `include Lib version '...' called Alias` | Imports another library | Refer to its definitions as `Alias."Name"` |
| `codesystem "Name": 'uri'` | Names a code system | Optional `version`. Use the official URI. |
| `valueset "Name": 'url'` | Names a value set by its canonical URL | Optional `version`. A terminology service expands it at run time. |
| `code "Name": 'code' from "CodeSystem"` | Names a single code | Optional `display`. Called a **direct reference code**. |
| `concept "Name": { "Code1", "Code2" }` | Groups codes that mean the same thing | Optional `display` |
| `parameter "Name" Type default value` | An input supplied when the library runs | The default is optional. A parameter without a value, or a default, is `null`. |
| `context Patient` | Sets the context for what follows | Patient, Practitioner, Unfiltered and others ([Part 6](../retrieves-and-contexts/)) |
| `define "Name": expression` | A named expression | The heart of every library |
| `define function "Name"(args) returns Type: body` | A reusable function | The `returns` part is optional ([Part 12](../functions-libraries-and-reuse/)) |

The order shown is the convention. The actual rules are that every declaration comes before the first context or define statement, and each declaration comes before anything that uses it, such as a code after its code system. After them come `context` and `define` statements, which you can interleave. You can switch context more than once in a library.

## Identifiers

- **Simple identifiers** look like code: `DC`, `Patient`, `x`, `myValue`.
- **Quoted identifiers** use double quotes and may contain spaces and punctuation: `"Most Recent HbA1c"`, `"Age 18-75"`.
- Identifiers are **case-sensitive**: `"Has Diabetes"` and `"has diabetes"` are different.
- Keywords such as `duration`, `minutes`, `start` and `day` cannot be used as simple identifiers. Quote them if you must, or pick another name.

## Access levels

Every definition is `public` by default. Other libraries can reference it. Mark helpers `private` to keep them out of a library’s public surface. This is the CQL equivalent of a private method: it makes clear which definitions callers should rely on.

## Comments

`//` starts a single-line comment. `/* ... */` wraps a block comment. The translator can keep comments as annotations in the ELM, which helps tools show the original text next to results.

## Libraries and files

By convention, a library named `DiabetesCare` with version `1.0.0` lives in a file named `DiabetesCare.cql` or `DiabetesCare-1.0.0.cql`. Tools find included libraries through a **library source provider**: a folder, a FHIR server or a package. In FHIR, libraries are stored as `Library` resources ([Part 14](../cql-in-the-fhir-ecosystem/)).

## Things to try

1. Write a function `"Triple"` like `"Double"`, and call it with 14.

   <details><summary>What you should see</summary>

   ```cql
   define function "Triple"(x Integer) returns Integer:
     x * 3

   define "P4 Tripled": "Triple"(14)
   ```

   `P4 Tripled → 42` (in `Exercises.cql`).

   </details>

2. In another library, `include Anatomy version '1.0.0' called A` and refer to `A."Helper"`. What happens?

   <details><summary>What you should see</summary>

   Translation fails: `Identifier Helper in library A is marked private and cannot be referenced from another library.` `A."Threshold Used"`, which is `public`, works. `private` keeps a helper out of a library's interface, so you can change it without breaking anyone who includes the library.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), sections on libraries, declarations and access modifiers.
- `examples/cql/libraries/Anatomy.cql`. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 24 December 2026.

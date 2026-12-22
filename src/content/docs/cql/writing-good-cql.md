---
title: "Writing good CQL"
description: "Good CQL reads like the clinical rule it encodes, is built from small named definitions, and is tested against patients designed to break it."
sidebar:
  order: 13
  label: "13. Writing good CQL"
---

Good CQL reads like the clinical rule it encodes, is built from small named definitions, and is tested against patients designed to break it. This part collects formatting conventions, a testing approach and the mistakes that catch almost everyone.

## Formatting conventions

The CQL specification has an appendix on formatting and best practice. Its main points:

- **Names in Title Case, quoted:** `"Active Diabetes"`, `"Most Recent HbA1c"`.
- **Short aliases,** often one or two capital letters that hint at the type: `O` for Observation, `E` for Encounter, `MR` for MedicationRequest.
- **One clause per line,** indented two spaces under the source:

  ```cql
  define "HbA1c Tests":
    [Observation: "HbA1c"] O
      where O.status in { 'final', 'amended', 'corrected' }
        and (O.effective as dateTime) during "Measurement Period"
  ```
- **Keywords in lower case:** `define`, `where`, `and`, `during`.
- **A comment above each non-obvious definition,** explaining the clinical intent, not the syntax.

The reference tooling repository includes a CQL formatter that applies these conventions.

## Testing CQL

Treat CQL like code: every important definition needs tests.

1. **Write test patients** as FHIR Bundles, one per scenario. For each definition, make a patient that should match, one that should not, and patients at the edges: exactly 18 years old, a result on the last day of the period, a missing value, an `entered-in-error` record, a period with no end.
2. **Write down the expected result** for every definition and every patient before you run anything.
3. **Run and compare** automatically. The VS Code CQL extension can run a library against test patients stored in a folder next to the CQL. The HAPI server can evaluate libraries and measures against loaded data. Measure authoring tools, such as CMS’s MADiE, have test case features built in.
4. **Measure coverage.** The reference engine can report which CQL lines were evaluated during a test run, in the standard LCOV format. Lines never reached by any test patient are untested logic.

[Part 16](../testing-your-cql/) does all of this for the measure in Part 15, with Node's built-in test runner, and adds mutation testing to check the tests themselves.

Amina’s test data in this guide contains a result outside the period, an entered-in-error result, results in the “wrong” order and an observation with an `effectivePeriod`. Each of those caught or guarded against a real mistake while the examples were being prepared.

## The mistakes that catch almost everyone

| Mistake | Symptom | Fix |
| --- | --- | --- |
| Double quotes around a string: `"final"` | “Could not resolve identifier” | Strings use single quotes: `'final'` |
| No `include FHIRHelpers` | Type errors comparing FHIR values | Always include it in FHIR-based libraries |
| Not filtering status | Entered-in-error or refuted data counts | Filter status in every query ([Part 11](../working-with-fhir-data/)) |
| `O.effective during ...` without `as` | Compiles, but Period values are silently dropped | Use `as dateTime`, or normalise with a function |
| `Quantity` in a function signature | “Could not resolve call” mixing `FHIR.` and `System.` | Use `System.Quantity` and friends |
| Sorting on a FHIR type | “Most recent” picks the wrong item | Sort on `.value` or a converted value; test with shuffled data |
| `not (X > 9)` | Items with a missing `X` disappear | Decide what null should mean and test it explicitly |
| `difference in years` for age | Off by one before the birthday | Use `years between` or `AgeInYearsAt` |
| `AgeInYearsAt(start of "Measurement Period")` | `null` for patients whose birthday is the period's first day | Take the age at a Date: `AgeInYearsAt(date from start of "Measurement Period")` |
| Most recent result with no value | A missing value hides an earlier valid result, and the patient drops out as `null` | Keep only results with a value: `(O.value as Quantity) is not null` |
| Comparing dates of different precision | Unexpected `null`, items dropped | Use `same day as`, `same month or before` and similar |
| Closed end on a measurement period | Events at midnight on 1 January counted twice | Use half-open intervals: `[start, next start)` |
| Expecting duplicates from `return` | Fewer items than expected | Use `return all` |
| `sort by O.date` | Compile error | Sort by element names without the alias |
| `singleton from` on real data | Run-time error when a second item appears | Use `First` or `Last` on a sorted list |
| `Sum` of an empty list | `null` instead of 0 | `Coalesce(Sum(...), 0)` |
| Keyword as a name: `let duration: ...` | Syntax error | Choose another name or quote it |
| Value sets not pinned | Results change when the value set is updated | Pin versions or use an expansion manifest |

## Performance habits

- **Filter retrieves by terminology.** It is the single biggest performance win, because good engines push the filter to the data source.
- **Avoid large multi-source queries.** Use `with` and `without` for filtering. Keep `from A, B` for small lists.
- **Reuse definitions.** Engines cache a definition’s result within one evaluation, so referring to `"HbA1c Tests"` five times costs about the same as once.
- **Stay in Patient context** unless you truly need population-level logic. Patient-context logic can run in parallel, one patient at a time.

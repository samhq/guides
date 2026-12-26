---
title: "Writing good CQL"
description: "Good CQL reads like the clinical rule it encodes, is built from small named definitions, and is tested against patients designed to break it."
sidebar:
  order: 13
  label: "13. Writing good CQL"
---

Good CQL reads like the clinical rule it encodes, is built from small named definitions, and is tested against patients designed to break it. This part collects formatting conventions, a testing approach and the mistakes that catch almost everyone.

The examples in this part are in `examples/cql/libraries/DiabetesCare.cql`; run one with `node run.mjs DiabetesCare amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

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
4. **Measure coverage.** The reference Java/Kotlin engine can report which CQL lines were evaluated during a test run, in the standard LCOV format ([its documentation](https://github.com/cqframework/clinical_quality_language/blob/main/engine/cql-code-coverage.md)); the JavaScript engine this guide uses cannot. Lines never reached by any test patient are untested logic.

[Part 16](../testing-your-cql/) does all of this for the measure in [Part 15](../worked-example/), with Node's built-in test runner, and adds mutation testing to check the tests themselves.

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

## Raising a warning or an error

`Message(source, condition, code, severity, message)` returns `source` unchanged, and when `condition` is true it also reports the message. Severity is `'Trace'`, `'Message'`, `'Warning'` or `'Error'`. The specification says an `'Error'` stops the evaluation; the workbench engine (cql-execution 3.3.2) reports it and carries on, returning `source` as usual, so check what your engine does. It is the CQL way to log while debugging, and to fail loudly on data your logic cannot handle:

```cql
define "Checked Number": Message(5, true, 'NUMBER-1', 'Warning', 'checked the number')
```

`node run.mjs Basics` from `examples/cql` prints `Checked Number → 5` as a result, and `Warning: [NUMBER-1] checked the number` on stderr. Where messages go is up to the engine: the workbench runner prints them; the JavaScript engine drops them unless you give it a message listener; HAPI writes them to its log. So use `Message` for diagnosis, and never as the only way a result reaches a user.

A practical pattern is guarding an assumption. This define in `Reuse.cql` passes the most recent HbA1c value through unchanged, but raises a clear error if it is not in %, for example a result reported in mmol/mol, instead of letting `> 9 '%'` give a confusing answer further on:

```cql
define "Checked HbA1c Value":
  Message(DC."Most Recent HbA1c Value",
    DC."Most Recent HbA1c Value" is not null
      and (DC."Most Recent HbA1c Value".system = 'http://unitsofmeasure.org'
        and DC."Most Recent HbA1c Value".code = '%') is not true,
    'HBA1C-UNIT', 'Error', 'The most recent HbA1c is not in %')
```

The guard reads the coded unit, the Quantity's `system` and `code`, which is also what FHIRHelpers converts for `> 9 '%'` when the system is UCUM. A FHIR Quantity's `unit` is only a label for people, and a valid result in % may carry `"unit": "percent"`; matching on it would be matching on display text, which [Part 10](../terminology-in-cql/#good-terminology-habits) warns against. `is not true` makes the guard fail closed: a result with no `system` or no `code` raises the error too, instead of passing as `null`. With no HbA1c at all, the value is `null` and nothing is reported.

To see it fire, work on a copy: `mkdir -p ~/my-cql && cp data/amina.json ~/my-cql/`, change the October result (`a1c-oct`) in the copy to `"value": 75`, with `"unit"` and `"code"` both `"mmol/mol"`, and run `node run.mjs Reuse ~/my-cql/amina.json valuesets.json`. The runner prints `Error: [HBA1C-UNIT] The most recent HbA1c is not in %` and then, because this engine does not stop, the rest of the results.

## Performance habits

- **Filter retrieves by terminology.** It is the single biggest performance win, because good engines push the filter to the data source.
- **Avoid large multi-source queries.** Use `with` and `without` for filtering. Keep `from A, B` for small lists.
- **Reuse definitions.** Engines cache a definition’s result within one evaluation, so referring to `"HbA1c Tests"` five times costs about the same as once.
- **Stay in Patient context** unless you truly need population-level logic. Patient-context logic can run in parallel, one patient at a time.

## Things to try

1. Translate `define "Final": [Observation] O where O.status = "final"`. What does the translator say, and what is wrong?

   <details><summary>What you should see</summary>

   `Could not resolve identifier final in the current library.` Double quotes make an identifier, so the translator looks for a definition called `final`. Strings take single quotes: `'final'`.

   </details>

2. Wrap `DC."Most Recent HbA1c Value"` in `Message` with severity `'Trace'` so that it reports the value every time, and run it on Amina.

   <details><summary>What you should see</summary>

   For example `Message(DC."Most Recent HbA1c Value", true, 'TRACE', 'Trace', 'latest HbA1c checked')`. The runner prints `Trace: [TRACE] latest HbA1c checked` on stderr and the value, 9.4 %, as the result. Remove traces before you publish.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on Message and on formatting.
- HL7, [CQL formatting and usage wiki](https://github.com/cqframework/CQL-Formatting-and-Usage-Wiki/wiki), for conventions.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

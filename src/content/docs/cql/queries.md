---
title: "Queries"
description: "A query takes a list, usually a retrieve, and filters, relates, reshapes and sorts it. Queries are where most clinical logic lives."
sidebar:
  order: 7
  label: "7. Queries"
---

A query takes a list, usually a retrieve, and filters, relates, reshapes and sorts it. Queries are where most clinical logic lives. If you know SQL, the shape will feel familiar, but a query works on lists of objects rather than tables.

The examples in this part are in `examples/cql/libraries/QueryBasics.cql` and `libraries/Queries.cql`; run them with `node run.mjs QueryBasics` and `node run.mjs Queries amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## The shape of a query

```cql
<source> <alias>
  let ...                  // optional: named intermediate values
  with ... such that ...   // optional: keep items that have a related item
  without ... such that ...// optional: keep items that have no related item
  where ...                // optional: filter
  return ... | aggregate ...// optional: reshape, or fold into one value
  sort by ...              // optional: order
```

```mermaid
flowchart TD
  S["Source + alias<br/>[Observation] O"] --> L["let<br/>name values"]
  L --> W["with / without<br/>related items"]
  W --> F["where<br/>keep if true"]
  F --> R["return or aggregate<br/>reshape"]
  R --> So["sort<br/>order"]
```

*Every clause after the source is optional. Each one works on the result of the one before.*

The clauses must appear in this order. Only the source and alias are required.

## Source, alias and where

```cql
define "HbA1c Tests":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) during "Measurement Period"
```

`O` is the **alias**: a name for “the current item” as the query walks the list. Each Observation is kept only if the `where` condition is `true`. For Amina this returns the March and October 2026 tests. November 2025 is outside the period, and the November 2026 test is entered in error.

The source can be any list, not only a retrieve:

```cql
({ 3, 1, 2 }) X where X > 1      // → { 3, 2 }
```

If the source is a single value rather than a list, the query returns a single value: `(4) X return X * 2` gives `8`.

Several examples below use Amina’s office visits in the measurement period:

```cql
valueset "Office Visit": 'http://example.org/fhir/ValueSet/office-visit'

define "Visits":
  [Encounter: "Office Visit"] E
    where E.status = 'finished'
      and E.period during "Measurement Period"
```

She had two: one on 14 March 2026 (60 minutes) and one on 20 July 2026 (30 minutes).

## Return

`return` turns each item into something else:

```cql
define "Visit Dates":
  "Visits" E
    return date from start of E.period
// → { @2026-03-14, @2026-07-20 }
```

**`return` removes duplicates by default.** `({ 1, 1, 2 }) X return X` gives `{ 1, 2 }`. Write `return all X` to keep them: `{ 1, 1, 2 }`. This surprises SQL users, who expect duplicates unless they write `DISTINCT`.

Returning a tuple is a common way to build a small report:

```cql
define "Visit Summaries":
  "Visits" E
    let visitMinutes: duration in minutes of E.period
    return Tuple { id: E.id, date: date from start of E.period, visitMinutes: visitMinutes }
    sort by date
```

For Amina: `{ { id: 'enc-mar', date: @2026-03-14, visitMinutes: 60 }, { id: 'enc-jul', date: @2026-07-20, visitMinutes: 30 } }`.

## Let

`let` names an intermediate value for each item, which keeps complex conditions readable. In the example above, `visitMinutes` is computed once per visit and used in the `return`.

## Sort

- For lists of simple values: `sort asc` or `sort desc`. `({ 3, 1, 2 }) X sort desc` gives `{ 3, 2, 1 }`.
- For lists of structures: `sort by <element>`, optionally with `asc` or `desc`.

In `sort by`, element names refer to the **result items** directly, with no alias: `sort by date`, not `sort by E.date`. This is a frequent source of compile errors.

## The “most recent” pattern

Finding the latest item is so common it deserves its own example:

```cql
define "Most Recent HbA1c":
  Last(
    "HbA1c Tests" O
      sort by (effective as dateTime).value
  )
```

Sort ascending by date, then take the `Last`. Equivalently, sort descending and take `First`. For Amina it returns the October test, 9.4%. The `.value` matters, and [Part 11](../working-with-fhir-data/) explains why.

## With and without: relating lists

`with` keeps items that have **at least one** related item in another list. `without` keeps items that have **none**.

```cql
define "Visits With HbA1c Same Day":
  "Visits" E
    with [Observation: "HbA1c"] O
      such that (O.effective as dateTime) same day as start of E.period

define "Visits Without HbA1c":
  "Visits" E
    without [Observation: "HbA1c"] O
      such that (O.effective as dateTime) same day as start of E.period
```

Amina had visits in March and July 2026, and an HbA1c test on the day of the March visit. The first expression returns the March visit; the second returns the July visit.

`with` only filters. The result still contains Encounters, not pairs. It works like a SQL semi-join (`EXISTS`). Use `without` for “had X but not Y” logic, such as “visits with no blood pressure recorded.”

## Multi-source queries

To combine items from two lists, use `from` with several sources. Each combination is visited, like a cross join:

```cql
define "Visit And Med Pairs":
  from
    "Visits" E,
    [MedicationRequest: "Diabetes Medications"] M
  where M.authoredOn same day as start of E.period
  return Tuple { visit: E.id, medication: M.id }
```

For Amina: `{ { visit: 'enc-mar', medication: 'metformin' } }`, because metformin was prescribed on the day of the March visit. Her order carries the medicine's code. An order that points to a separate Medication resource instead is found too, because the translator adds that case to the retrieve ([Part 11, Pitfall 4](../working-with-fhir-data/#pitfall-4-a-medicine-can-be-a-code-or-a-reference) shows how).

Multi-source queries can be expensive: two lists of 1,000 items make a million combinations. Prefer `with` when you only need to filter.

## Aggregate: folding a list into one value

The `aggregate` clause (added in CQL 1.5) walks the list and builds up a single result, like `reduce` in other languages:

```cql
define "Total Visit Minutes":
  "Visits" E
    aggregate total starting 0: total + duration in minutes of E.period
// → 90

define "Product":
  ({ 1, 2, 3, 4 }) X
    aggregate result starting 1: result * X
// → 24
```

`starting` gives the initial value. Most of the time a built-in aggregate function, such as `Sum` or `Count` ([Part 9](../lists-and-aggregates/)), is simpler. Use `aggregate` for anything they cannot express.

## Queries over other queries

Because every `define` is a named expression, you build logic in layers:

```cql
define "Visit Count": Count("Visits")                    // → 2
define "On Diabetes Medication":
  exists ([MedicationRequest: "Diabetes Medications"] M where M.status = 'active')   // → true
```

Small, well-named definitions that build on each other are the hallmark of good CQL. They are easier to read, test and reuse than one giant query.

## Things to try

1. Write a query that returns Amina's valid HbA1c values, highest first.

   <details><summary>What you should see</summary>

   A first attempt usually looks like this, and returns `[8.8, 8.1, 9.4]`, unsorted:

   ```cql
   define "P7 Unsorted Attempt":
     [Observation: "HbA1c"] O
       where O.status in { 'final', 'amended', 'corrected' }
       return (O.value as Quantity).value
       sort desc
   ```

   `(O.value as Quantity).value` is a FHIR `decimal`, an object, and the engine does not sort objects ([Part 11, Pitfall 3](../working-with-fhir-data/#pitfall-3-sort-by-a-cql-value-not-a-fhir-object)). Return the CQL value inside it, and the sort works:

   ```cql
   define "P7 Valid HbA1c Values Descending":
     [Observation: "HbA1c"] O
       where O.status in { 'final', 'amended', 'corrected' }
       return (O.value as Quantity).value.value
       sort desc
   ```

   `[9.4, 8.8, 8.1]`.

   </details>

2. How many valid HbA1c results does Amina have during 2026?

   <details><summary>What you should see</summary>

   2 (March and October); the 2025 result is outside the period and the November one is entered in error. `P7 Valid HbA1c In Period` in `Exercises.cql` adds `(O.effective as dateTime) during "Measurement Period"` to the `where`.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on queries.
- HL7, CQL specification, [Appendix B, CQL reference](https://cql.hl7.org/09-b-cqlreference.html), on sorting.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

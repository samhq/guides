---
title: "Lists and aggregate functions"
description: "Retrieves and queries return lists, so list operations are everywhere in CQL. Most of them are what you would expect. The details worth learning are how they treat null and empty lists."
sidebar:
  order: 9
  label: "9. Lists and aggregate functions"
---

Retrieves and queries return lists, so list operations are everywhere in CQL. Most of them are what you would expect. The details worth learning are how they treat `null` and empty lists.

Most examples in this part are in `examples/cql/libraries/Basics.cql`, the edge cases with empty lists and nulls in `libraries/ListEdgeCases.cql`, and `"Average HbA1c"` in `libraries/DiabetesCare.cql`; run them with `node run.mjs Basics`, `node run.mjs ListEdgeCases` and `node run.mjs DiabetesCare amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## Building lists

```cql
{ 1, 2, 3 }                // List<Integer>
{ 'a', 'b' }               // List<String>
List<Integer> { }          // an empty list with a declared type
```

## Testing and picking

| Expression | Result | Notes |
| --- | --- | --- |
| `exists { 1, 2 }` | `true` |  |
| `exists { }` | `false` |  |
| `exists ({ null } as List<Integer>)` | `false` | `exists` ignores nulls |
| `First({ 'a', 'b', 'c' })` | `'a'` | `null` for an empty list |
| `Last({ 'a', 'b', 'c' })` | `'c'` |  |
| `{ 'a', 'b', 'c' }[1]` | `'b'` | Indexes start at 0 |
| `singleton from { 'only' }` | `'only'` | An **error** if the list has more than one item |
| `IndexOf({ 'a', 'b' }, 'b')` | `1` | `-1` if not found |
| `Skip({ 1, 2, 3, 4 }, 2)` | `{ 3, 4 }` |  |
| `Take({ 1, 2, 3, 4 }, 2)` | `{ 1, 2 }` |  |
| `Tail({ 1, 2, 3 })` | `{ 2, 3 }` |  |

`exists` is the idiomatic way to ask “is there any?”. It reads better than `Count(X) > 0` and lets engines stop at the first match.

Use `singleton from` only when the data guarantees one item, such as a patient’s single Patient resource. For “the latest one” use `First` or `Last` on a sorted list ([Part 7](../queries/)).

## Membership and set operations

| Expression | Result |
| --- | --- |
| `2 in { 1, 2, 3 }` | `true` |
| `{ 1, 2, 3 } contains 2` | `true` |
| `{ 1, 2, 3 } includes { 1, 3 }` | `true` |
| `{ 1, 2 } union { 2, 3 }` | `{ 1, 2, 3 }` |
| `{ 1, 2, 3 } intersect { 2, 3, 4 }` | `{ 2, 3 }` |
| `{ 1, 2, 3 } except { 2 }` | `{ 1, 3 }` |
| `distinct { 1, 1, 2 }` | `{ 1, 2 }` |
| `flatten { { 1, 2 }, { 3 } }` | `{ 1, 2, 3 }` |

`union` removes duplicates. Combining two retrieves with `union` is a common way to gather data from several value sets, for example `[Condition: "Diabetes"] union [Condition: "Prediabetes"]`; across resource types, the two lists have different types, so the result is a list of `Choice<Condition, Observation>`, which later expressions must handle.

## Aggregate functions

| Expression | Result | Notes |
| --- | --- | --- |
| `Count({ 1, 2, null, 4 })` | `3` | Nulls are not counted |
| `Sum({ 1, 2, 3 })` | `6` |  |
| `Sum(List<Integer> { })` | `null` | Not 0. Wrap in `Coalesce(..., 0)` if you need zero. |
| `Avg({ 1.0, 2.0, 6.0 })` | `3.0` |  |
| `Min({ 5, 3, 9 })` | `3` |  |
| `Max({ @2026-01-01, @2026-06-01 })` | `@2026-06-01` | Works on dates, times and quantities too |
| `Median({ 1, 3, 5, 100 })` | `4.0` |  |
| `AllTrue({ true, true })` | `true` | `true` for an empty list |
| `AnyTrue({ false, true })` | `true` | `false` for an empty list |

CQL also has `Mode`, `Variance`, `StdDev`, `PopulationVariance`, `PopulationStdDev`, `Product` and `GeometricMean`.

With FHIR data you usually aggregate a query result:

```cql
define "HbA1c Values":
  "HbA1c Tests" O
    return (O.value as Quantity).value

define "Average HbA1c":
  Avg("HbA1c Values")
```

For Amina, `"Average HbA1c"` is `8.75`: the average of her two valid 2026 results, 8.1 and 9.4.

## List equality

Two lists are equal if they have the same items **in the same order**: `{ 1, 2 } = { 1, 2 }` is `true`, but `{ 1, 2 } = { 2, 1 }` is `false`. If either list contains a `null`, `=` may return `null`; `~` treats nulls as equal and returns `true` or `false`.

## Things to try

1. Using `"P7 Valid HbA1c Values Descending"` from the exercise in [Part 7](../queries/#things-to-try), find the highest, lowest and average value, the average rounded to two places.

   <details><summary>What you should see</summary>

   `Max` 9.4, `Min` 8.1, `Round(Avg(...), 2)` 8.77 (the definitions `P9 ...` in `Exercises.cql`).

   </details>

2. What do `Sum(List<Integer> { })` and `Count(List<Integer> { })` return? Then try `Sum({})`.

   <details><summary>What you should see</summary>

   `null` and `0` (`P9 Empty Sum` and `P9 Empty Count` in `Exercises.cql`). Most aggregates of an empty list are null; `Count` is the exception. `Sum({})` does not translate: `Call to operator Sum(list<System.Any>) is ambiguous`. A bare `{ }` has no element type, and `Sum` has versions for lists of Integer, Long and Decimal, so the translator cannot choose; this is the same lesson as `null ~ null` in [Part 5](../types-and-null/#things-to-try). Declaring the type, as `List<Integer> { }`, settles it. Use `Coalesce(Sum(...), 0)` when you want a total of zero ([Part 13](../writing-good-cql/#the-mistakes-that-catch-almost-everyone)).

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on lists.
- HL7, CQL specification, [Appendix B, CQL reference](https://cql.hl7.org/09-b-cqlreference.html), on list operators and aggregate functions.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

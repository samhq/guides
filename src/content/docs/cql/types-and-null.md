---
title: "Types, literals, operators and null"
description: "CQL is strongly typed: every value has a type, and the compiler checks that operators fit their operands. It also treats missing data as a first-class idea, using null and a three-valued logic."
sidebar:
  order: 5
  label: "5. Types, operators and null"
---

CQL is strongly typed: every value has a type, and the compiler checks that operators fit their operands. It also treats missing data as a first-class idea, using `null` and a three-valued logic. Getting comfortable with both is the foundation for everything else.

The examples in this part are in `examples/cql/libraries/Basics.cql` and `libraries/EqualityAndNull.cql`; run them with `node run.mjs Basics` and `node run.mjs EqualityAndNull` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## The built-in types

| Type | Example literal | Notes |
| --- | --- | --- |
| Boolean | `true`, `false` |  |
| Integer | `42` | 32-bit |
| Long | `42L` | 64-bit; added in 1.5 |
| Decimal | `3.14` | Exact decimal, not floating point |
| String | `'Hello'` | Single quotes. Escape a quote as `\'`. |
| Date | `@2026-11-03` | Also partial: `@2026`, `@2026-11` |
| DateTime | `@2026-11-03T09:30:00.0+06:00` | Precision from year down to millisecond; optional time zone offset |
| Time | `@T09:30:00` | A time of day |
| Quantity | `7.2 '%'`, `70 'kg'`, `3 days` | A number with a UCUM unit, or a calendar duration |
| Ratio | `1 'mg' : 2 'mL'` | Two quantities |
| Code | `Code '4548-4' from "LOINC"` | A single code |
| Concept | `Concept { Code ..., Code ... }` | One or more codes meaning the same thing |
| List\<T> | `{ 1, 2, 3 }` | Ordered; may contain duplicates and nulls |
| Interval\<T> | `Interval[1, 10)` | A range of ordered values ([Part 8](../dates-times-and-intervals/#intervals)) |
| Tuple | `Tuple { name: 'Amina', age: 38 }` | A structure with named fields |
| Choice\<A, B> | (from models) | A value that may be one of several types |
| Any |  | The supertype of everything |

These are the **System** types, built into CQL. A model such as FHIR adds its own types: `FHIR.Patient`, `FHIR.Observation`, `FHIR.Quantity`, `FHIR.dateTime`. [Part 11](../working-with-fhir-data/) explains how the two families meet.

## Arithmetic

| Expression | Result |
| --- | --- |
| `7 div 2` | `3` (integer division) |
| `7 mod 2` | `1` |
| `7 / 2` | `3.5` (`/` always produces a Decimal) |
| `2 ^ 10` | `1024` |
| `Round(3.14159, 2)` | `3.14` |
| `Truncate(3.9)` | `3` |
| `Abs(-5)` | `5` |
| `(1.5 'kg' + 500 'g') = 2 'kg'` | `true` (units are converted) |
| `convert 5 'mg' to 'g'` | `0.005 'g'` |
| `1 'kg' > 900 'g'` | `true` |

Arithmetic with `null` gives `null`: `1 + null` is `null`. Overflow and division by zero also give `null` rather than an error.

## Comparison, equality and equivalence

CQL has **two** kinds of equality, and the difference matters:

| Expression | `=` (equal) | `~` (equivalent) |
| --- | --- | --- |
| `1 = 1` / `1 ~ 1` | `true` | `true` |
| `'abc'` vs `'ABC'` | `false` | `true` (case is ignored, and different whitespace characters count as equal) |
| `(null as Integer)` vs `(null as Integer)` | `null` | `true` |
| `1.0` vs `1.00` | `true` | `true` |
| Two Codes with the same system and code but different display | `false` | `true` (display is ignored) |
| `@2026-06` vs `@2026-06-15` | `null` (precision differs) | `false` |

Rules of thumb:

- Use `=` for numbers, dates and strings where exactness matters.
- Use `~` for **codes and concepts**. Equivalence ignores display text and version, which is what you want for clinical codes.
- `~` never returns `null`. That makes it handy when either side might be missing.

Comparisons `<`, `<=`, `>`, `>=` work on numbers, strings, dates, times and quantities with comparable units.

## Null and three-valued logic

In CQL, `null` means “unknown.” Boolean logic therefore has three values: `true`, `false` and `null`. The rules follow common sense. If the unknown part could change the answer, the answer is unknown:

| A | B | A and B | A or B |
| --- | --- | --- | --- |
| true | true | true | true |
| true | false | false | true |
| true | null | **null** | true |
| false | null | false | **null** |
| null | null | null | null |

And: `not null` is `null`. `false implies null` is `true`.

Tools for working with null:

| Expression | Result | Use |
| --- | --- | --- |
| `X is null` / `X is not null` | `true` or `false` | Test for missing values |
| `Coalesce(null, null, 'fallback')` | `'fallback'` | First non-null value |
| `X is true` / `X is false` | `true` or `false` | Treat null as “no”: `(null as Boolean) is true` is `false` |
| `if X then A else B` |  | If `X` is null, you get `B` |

**Where null hits you.** A `where` clause keeps an item only when its condition is `true`. Both `false` *and* `null` drop the item. That is usually what you want: a lab result with no date will not match “during the measurement period.” But it also means a `not` condition can surprise you. `where not (O.value > 9 '%')` silently drops observations with no value. Think about nulls every time you write a condition.

## Strings

| Expression | Result |
| --- | --- |
| `'Amina' + ' ' + 'Rahman'` | `'Amina Rahman'` |
| `'Amina' + null` | `null` |
| `'Amina' & null` | `'Amina'` (`&` treats null as empty) |
| `Length('Amina')` | `5` |
| `Upper('amina')` | `'AMINA'` |
| `Substring('Hemoglobin', 0, 4)` | `'Hemo'` (indexes start at 0) |
| `StartsWith('Hemoglobin A1c', 'Hemo')` | `true` |
| `PositionOf('A1c', 'Hemoglobin A1c')` | `11` |
| `Matches('A1c-123', 'A1c-[0-9]+')` | `true` (regular expression; the current spec calls for partial matching and engines have differed, so anchor with ^ and $ when you mean the whole string) |
| `Split('a,b,c', ',')` | `{ 'a', 'b', 'c' }` |
| `Combine({ 'a', 'b', 'c' }, '-')` | `'a-b-c'` |

## Conditionals

```cql
define "Size": if 5 > 3 then 'big' else 'small'

define "HbA1c Band":
  case
    when 7.2 < 5.7 then 'normal'
    when 7.2 < 6.5 then 'prediabetes range'
    else 'diabetes range'
  end

define "Gender Letter":
  case 'female'
    when 'male' then 'M'
    when 'female' then 'F'
    else 'U'
  end
```

Results: `'big'`, `'diabetes range'` and `'F'`. `else` is required in both forms.

## Type operators and conversions

| Expression | Meaning |
| --- | --- |
| `X is Quantity` | Is `X` of this type? |
| `X as Quantity` | Treat `X` as this type, or `null` if it is not |
| `cast X as Quantity` | Like `as`, but an error if `X` is not of that type |
| `convert '42' to Integer` | Explicit conversion |
| `ToString(42)` | `'42'` |
| `ToInteger('42')` | `42` |
| `ToDecimal('abc')` | `null`: invalid conversions give null, not errors |

The compiler also performs **implicit conversions**, such as Integer to Decimal (`1 + 2.5` works) and FHIR types to System types through FHIRHelpers ([Part 11](../working-with-fhir-data/)).

## Tuples

Tuples group named values. They are handy for returning several facts at once:

```cql
define "Summary": Tuple { name: 'Amina', age: 38 }
define "Summary Age": "Summary".age
```

`"Summary Age"` is `38`. Queries often return tuples ([Part 7](../queries/)).

## Things to try

1. Predict, then check: `null and false`, `null or true`, `1 = null`, `Coalesce(null, 3)`.

   <details><summary>What you should see</summary>

   `false`, `true`, `null`, `3`. `and` is false as soon as one side is false, and `or` is true as soon as one side is true, whatever the other side is; `=` with a null side is null; `Coalesce` returns its first non-null argument. The definitions are in `Exercises.cql` (`P5 ...`).

   </details>

2. Try `define "X": null ~ null`. Why does it fail, and how do you make it work?

   <details><summary>What you should see</summary>

   Translation fails: `Call to operator Equivalent(System.Any, System.Any) is ambiguous`. A bare `null` has no type, so the translator cannot choose an overload. Give it one: `(null as Integer) ~ (null as Integer)` is `true`, because equivalence treats two nulls as the same.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on types and missing information.
- HL7, CQL specification, [Appendix B, CQL reference](https://cql.hl7.org/09-b-cqlreference.html), for the logical operators, `Coalesce`, `=` and `~`.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

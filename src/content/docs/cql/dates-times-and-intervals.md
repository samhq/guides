---
title: "Dates, times and intervals"
description: "Time is at the centre of clinical logic. CQL has precise date arithmetic, timing phrases such as “within 30 days of”, a full interval type and a clear rule for partial dates."
sidebar:
  order: 8
  label: "8. Dates, times and intervals"
---

Time is at the centre of clinical logic: “in the measurement period,” “within 30 days of discharge,” “before the age of two.” CQL has precise date arithmetic, a rich set of timing phrases and a full interval type. It also handles **partial dates**, which are common in health records, through a clear rule about uncertainty.

The examples in this part are in `examples/cql/libraries/Dates.cql` and `libraries/Timing.cql`; run them with `node run.mjs Dates` and `node run.mjs Timing amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## Date and time values

| Literal | Type | Precision |
| --- | --- | --- |
| `@2026` | Date | Year |
| `@2026-11` | Date | Month |
| `@2026-11-03` | Date | Day |
| `@2026-11-03T09:30` | DateTime | Minute |
| `@2026-11-03T09:30:00.0+06:00` | DateTime | Millisecond, with a time zone offset |
| `@T09:30:00` | Time | Second |

Three functions give the current moment: `Today()`, `Now()` and `TimeOfDay()`. They return the same value throughout one evaluation, so logic never sees the clock move halfway through.

**Time zones.** A DateTime literal without an offset, such as `@2026-01-01T00:00:00.0`, takes the time zone of the evaluation request. Measurement periods are usually written this way, so “1 January” means 1 January where the measure is being run.

## Arithmetic with durations

CQL has calendar durations: `year`, `month`, `week`, `day`, `hour`, `minute`, `second` and `millisecond`, singular or plural.

| Expression | Result |
| --- | --- |
| `@2026-01-31 + 1 month` | `@2026-02-28` (clamped to the end of the month) |
| `@2026-11-03T09:30:00.0+06:00 + 90 days` | `@2027-02-01T09:30:00.0+06:00` |
| `days between @2026-01-01 and @2026-03-01` | `59` |
| `weeks between @2026-01-01 and @2026-01-20` | `2` |
| `date from @2026-11-03T09:30:00.0+06:00` | `@2026-11-03` |
| `year from @2026-11-03` | `2026` |

Calendar durations differ from UCUM time units. `1 year` is a calendar year. `1 'a'` is a UCUM year of exactly 365.25 days. Use the calendar keywords in clinical logic.

## “Between” versus “difference in”

This is a classic trap:

| Expression | Result | Meaning |
| --- | --- | --- |
| `years between @1988-04-12 and @2026-04-11` | `37` | Whole years elapsed. Her 38th birthday is one day later. |
| `difference in years between @1988-04-12 and @2026-04-11` | `38` | Number of year boundaries crossed (1989, 1990, ... 2026) |

For ages and “how long ago,” use `between`. Use `difference in` only when you really mean calendar boundaries crossed.

For ages there are shortcuts that use the current patient’s birth date: `AgeInYears()`, `AgeInMonths()` and `AgeInYearsAt(@2026-12-18)`, which gives `38` for Amina. For any birth date, use `CalculateAgeInYearsAt(birthDate, asOf)`.

## Uncertainty: comparing dates of different precision

What is the answer to `@2026 < @2026-06-15`? “Some day in 2026” might be before 15 June or after it. CQL says the answer is **unknown**:

| Expression | Result |
| --- | --- |
| `@2026 < @2026-06-15` | `null` |
| `@2026-06 = @2026-06-15` | `null` |
| `@2026-06-01 same month as @2026-06-30` | `true` |
| `@2026-06-01T10:00:00.0 same day or before @2026-06-01T23:00:00.0` | `true` |

Precision-qualified comparisons, such as `same day as` or `same month or before`, compare only down to the precision you name. They are the cure for unwanted nulls when your data mixes precisions. Remember that a `where` clause drops items whose condition is `null`.

## Timing phrases

CQL reads almost like English for timing relationships:

| Expression | Result |
| --- | --- |
| `@2026-01-01 before @2026-02-01` | `true` |
| `@2026-01-01 3 days or less before @2026-01-03` | `true` |
| `@2026-01-10 within 7 days of @2026-01-14` | `true` |
| `X on or after Y` | `true` if `X` is at or after `Y` |
| `X same day as Y` | Compare at day precision |
| `X 30 days or more after Y` | At least 30 days later |

These phrases combine with interval operators, as the next sections show.

## Intervals

An **interval** is a range of ordered values with a start and an end. Square brackets mean the boundary is included (**closed**); round brackets mean it is excluded (**open**):

| Literal | Contains |
| --- | --- |
| `Interval[1, 10]` | 1 to 10, both included |
| `Interval[1, 10)` | 1 to 9 |
| `Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)` | Every moment of 2026, but not the first moment of 2027 |

The half-open form `[start, next start)` is the standard way to write a measurement period. It avoids gaps and overlaps between consecutive periods.

## Interval operators

<figure class="guide-figure">
<svg viewBox="0 0 720 360" role="img" aria-label="How interval A relates to interval B for each timing operator">
  <line class="g-dash" x1="400" y1="40" x2="400" y2="340"/>
  <line class="g-dash" x1="560" y1="40" x2="560" y2="340"/>
  <text class="g-quiet" x="400" y="30" text-anchor="middle">start of B</text>
  <text class="g-quiet" x="560" y="30" text-anchor="middle">end of B</text>
  <text class="g-ink g-strong" x="24" y="68">B (the reference)</text>
  <rect class="g-accent" x="400" y="54" width="160" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="108">A before B</text>
  <rect class="g-bar" x="270" y="94" width="90" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="142">A meets B</text>
  <rect class="g-bar" x="300" y="128" width="100" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="176">A overlaps before B</text>
  <rect class="g-bar" x="330" y="162" width="130" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="210">A starts B</text>
  <rect class="g-bar" x="400" y="196" width="70" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="244">A during B</text>
  <rect class="g-bar" x="430" y="230" width="90" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="278">A ends B</text>
  <rect class="g-bar" x="490" y="264" width="70" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="312">A overlaps after B</text>
  <rect class="g-bar" x="500" y="298" width="120" height="20" rx="4"/>
  <text class="g-ink g-code" x="24" y="346">A after B</text>
  <rect class="g-bar" x="600" y="332" width="90" height="20" rx="4"/>
</svg>
<figcaption>Each row shows where interval A sits relative to B for an operator that returns true. <code>A overlaps B</code> is true for both overlap rows; <code>A starts B</code>, <code>A during B</code> and <code>A ends B</code> are all cases of <code>A included in B</code>.</figcaption>
</figure>

| Expression | Result |
| --- | --- |
| `Interval[1, 10] contains 5` | `true` |
| `Interval[1, 10) contains 10` | `false` |
| `@2026-03-15T00:00:00.0 in "Measurement Period"` | `true` |
| `Interval[@2026-03-01, @2026-03-10] during Interval[@2026-01-01, @2026-12-31]` | `true` |
| `Interval[1, 5] overlaps Interval[4, 8]` | `true` |
| `Interval[1, 5] overlaps before Interval[4, 8]` | `true` (starts before, overlaps) |
| `Interval[1, 5] meets Interval[6, 8]` | `true` (no gap, no overlap) |
| `Interval[1, 3] starts Interval[1, 8]` | `true` |
| `Interval[@2026-03-01, @2026-03-10] ends during Interval[@2026-03-05, @2026-03-31]` | `true` |
| `Interval[1, 10] includes Interval[2, 5]` | `true` |
| `start of Interval[@2026-01-01, @2026-12-31]` | `@2026-01-01` |
| `end of Interval[1, 10)` | `9` |
| `width of Interval[3, 10]` | `7` |
| `duration in days of Interval[@2026-01-01, @2026-01-31]` | `30` |
| `Interval[1, 5] union Interval[4, 8]` | `Interval[1, 8]` |
| `Interval[1, 5] intersect Interval[4, 8]` | `Interval[4, 5]` |
| `Interval[1, 10] except Interval[6, 10]` | `Interval[1, 6)`, the same integers as `Interval[1, 5]`, which other engines may print |
| `collapse { Interval[1, 3], Interval[2, 5], Interval[8, 9] }` | `{ Interval[1, 5], Interval[8, 9] }` |
| `expand { Interval[1, 3] }` | `{ Interval[1, 1], Interval[2, 2], Interval[3, 3] }` |

`collapse` is very useful in clinical logic. It merges overlapping periods, such as medication supply periods, into continuous coverage, from which you can calculate gaps.

### More operators

These come up less often, but you will meet them in published libraries. Each one is a define in `Dates.cql`, and the results are from the workbench engine:

| Expression | Result |
| --- | --- |
| `collapse { Interval[@2026-01-01T00:00:00.0, @2026-01-03T00:00:00.0], Interval[@2026-01-04T00:00:00.0, @2026-01-06T00:00:00.0] } per day` | one interval, midnight on 1 January to midnight on 6 January: counted in whole days, the two intervals meet. Without `per day` the engine returns both, because their boundaries are at millisecond precision and a day separates them |
| `expand { Interval[@2026-01-01, @2026-01-03] } per day` | three one-day intervals, one per day |
| `Interval[1, 10] properly includes Interval[1, 10]` | `false`: “properly” means the included interval must be strictly smaller (`includes` gives `true`) |
| `successor of @2026-12-31` | `@2027-01-01`, the next value at the same precision |
| `predecessor of 10` | `9` |
| `Interval[@2026-03-01, @2026-03-10] occurs during Interval[@2026-01-01, @2026-12-31]` | `true`; `occurs` is an optional word in timing phrases and changes nothing |
| `months between @2026-01 and @2026-03-15` | an *uncertainty*: the engine returns `{ low: 1, high: 2 }`, because “some day in January” to 15 March is either 1 or 2 whole months |
| `point from Interval[4, 4]` | the specification says `4`; the workbench engine (cql-execution 3.3.2) does not implement `point from` and returns `null` |

The uncertainty result is the same idea as the comparisons above: when precision runs out, CQL keeps both possible answers instead of guessing. Comparing an uncertainty with a number gives `true` or `false` only if every value in it agrees; otherwise `null`.

## Null boundaries

A boundary can be `null`, and its meaning depends on whether it is closed or open:

- **Closed and null** (`Interval[@2026-01-01, null]`) means “no end”: the interval extends to the end of time. `Interval[1, null] contains 1000` is `true`.
- **Open and null** (`Interval[@2026-01-01, null)`) means “end unknown.” Operations that depend on the end may return `null`.

This maps neatly onto FHIR. A Period with a `start` but no `end`, such as an ongoing hospital stay or an active medication, becomes a closed interval with a null end through FHIRHelpers. It therefore counts as ongoing.

## Combining timing phrases and intervals

The phrases from earlier can be qualified with interval boundaries and precision:

```cql
E.period ends during day of "Measurement Period"
(O.effective as dateTime) 3 days or less after start of E.period
(C.onset as dateTime) before end of "Measurement Period"
MR.authoredOn same day as start of E.period
Interval[@2026-01-05T00:00:00.0, @2026-02-01T00:00:00.0] starts 7 days or less after day of start of "Measurement Period"
```

Read them aloud and they say exactly what they do. That is one of CQL’s real strengths: timing rules that took paragraphs of prose fit on one readable line.

## Things to try

1. How old is Amina, born 12 April 1988, on 31 December 2026? Write it with `years between`.

   <details><summary>What you should see</summary>

   `years between @1988-04-12 and @2026-12-31` is `38`. Both are Dates, so there is no uncertainty.

   </details>

2. Is Amina's October HbA1c (2 October 2026, 09:00 in Dhaka) `3 months or less before` midnight on 31 December 2026, Dhaka time?

   <details><summary>What you should see</summary>

   `true`. Three months before 31 December is 30 September, and 2 October is after it. `P8 October Test Within 3 Months` in `Exercises.cql` checks it. Note the time zone on the comparison point: a DateTime literal with no offset takes the evaluator's.

   </details>

3. Predict `months between @2026-01 and @2026-03-15 > 0` and `months between @2026-01 and @2026-03-15 = 1`.

   <details><summary>What you should see</summary>

   `true` and `null`. The difference is the uncertainty 1 to 2 months. Every value in it is above 0, so the first is certain; it might or might not be 1, so the second is unknown.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on date and time, intervals and timing phrases.
- HL7, CQL specification, [Appendix B, CQL reference](https://cql.hl7.org/09-b-cqlreference.html), on date/time and interval operators.
- The cql-execution 3.3.2 source, for `point from`. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

---
title: "Cheat sheet"
description: "Cheat sheet for the CQL guide."
sidebar:
  order: 22
  label: "Cheat sheet"
---

```cql
// ---- Header ----
library MyLibrary version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
codesystem "LOINC": 'http://loinc.org'
valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'
code "HbA1c": '4548-4' from "LOINC"
parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)
context Patient

// ---- Retrieves ----
[Condition: "Diabetes"]              [Observation: code ~ "HbA1c"]
[Encounter]                          [Observation: category in "Lab"]

// ---- Queries ----
[Observation: "HbA1c"] O
  let v: (O.value as Quantity).value.value       // a System.Decimal, safe to sort
  with [Encounter] E such that (O.effective as dateTime) same day as start of E.period
  where O.status in { 'final', 'amended', 'corrected' }
  return Tuple { id: O.id.value, result: v }
  sort by result desc

// ---- Patterns ----
exists "Active Diabetes"                                     // any?
Last("Tests" T sort by (effective as dateTime).value)        // most recent
Count("Visits")                                              // how many
AgeInYearsAt(date from start of "Measurement Period") between 18 and 75
Coalesce(Sum("Values"), 0)                                   // empty sum as 0

// ---- Time ----
X during "Measurement Period"        X 30 days or less before Y
X same day as Y                      X within 7 days of Y
years between A and B                A + 1 month
start of I    end of I    I overlaps J    I includes J    collapse Is

// ---- Null ----
X is null    X is not null    X is true    Coalesce(X, Y)

// ---- Types ----
X is Quantity    X as Quantity    System.Quantity (in signatures)

// ---- Terminology ----
C.code in "Value Set"     C.code ~ "Code"     C.clinicalStatus ~ "Active"

// ---- Not done, other records, debugging ----
[Procedure] P where P.status = 'not-done'          // check statusReason too
["Mother" -> Observation]                           // related-context retrieve
Message(X, true, 'CODE-1', 'Trace', 'text')        // returns X, reports the text
```

From `examples/cql`: `node run.mjs Library data.json valuesets.json` runs a library (a file name with a `/`, such as `~/my-cql/patient.json` or `~/my-cql/Mine.cql`, is a path to your own file), `node elm.mjs Library "Name"` prints one definition's ELM, `npm run verify`, `npm test` and `npm run mutate` check everything.

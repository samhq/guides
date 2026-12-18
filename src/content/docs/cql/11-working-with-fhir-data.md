---
title: "Working with FHIR data"
description: "Most CQL bugs with FHIR data come from one fact: FHIR’s types are not CQL’s types. FHIRHelpers bridges the two, and the translator usually inserts the conversions for you."
sidebar:
  order: 11
  label: "11. Working with FHIR data"
---

Most CQL bugs with FHIR data come from one fact: FHIR’s types are not CQL’s types. FHIRHelpers bridges the two, and the translator usually inserts the conversions for you. Knowing where that automatic help stops is what separates CQL that works from CQL that quietly returns wrong answers.

## Two type families

```mermaid
flowchart LR
  subgraph F["FHIR model types"]
    direction TB
    fd["FHIR.date"]
    fdt["FHIR.dateTime"]
    fq["FHIR.Quantity"]
    fcc["FHIR.CodeableConcept"]
    fp["FHIR.Period"]
  end
  subgraph S["CQL System types"]
    direction TB
    sd["System.Date"]
    sdt["System.DateTime"]
    sq["System.Quantity"]
    sc["System.Concept"]
    si["Interval&lt;DateTime&gt;"]
  end
  fd -- ToDate --> sd
  fdt -- ToDateTime --> sdt
  fq -- ToQuantity --> sq
  fcc -- ToConcept --> sc
  fp -- ToInterval --> si
  style F fill:transparent,stroke:#8b8b9a,stroke-dasharray:4 4
  style S fill:transparent,stroke:#8b8b9a,stroke-dasharray:4 4
```

*FHIRHelpers functions bridge the two families. The translator inserts them automatically in most places, but not everywhere (see the pitfalls below).*

| FHIR type (`FHIR.` prefix) | CQL type (`System.` prefix) | FHIRHelpers conversion |
| --- | --- | --- |
| `FHIR.string`, `FHIR.code`, `FHIR.id`, `FHIR.uri` | `System.String` | `ToString` |
| `FHIR.boolean` | `System.Boolean` | `ToBoolean` |
| `FHIR.integer` | `System.Integer` | `ToInteger` |
| `FHIR.decimal` | `System.Decimal` | `ToDecimal` |
| `FHIR.date` | `System.Date` | `ToDate` |
| `FHIR.dateTime`, `FHIR.instant` | `System.DateTime` | `ToDateTime` |
| `FHIR.Quantity` | `System.Quantity` | `ToQuantity` |
| `FHIR.Coding` | `System.Code` | `ToCode` |
| `FHIR.CodeableConcept` | `System.Concept` | `ToConcept` |
| `FHIR.Period`, `FHIR.Range` | `Interval<...>` | `ToInterval` |
| `FHIR.Ratio` | `System.Ratio` | `ToRatio` |

`Patient.birthDate` is a `FHIR.date`, an object with a `value` inside. When you write `Patient.birthDate < @2000-01-01`, the translator sees a `FHIR.date` compared with a `System.Date`. It inserts `FHIRHelpers.ToDate(...)` for you, because the FHIR model info declares these as implicit conversions. That is why every FHIR library must `include FHIRHelpers`.

You can see this in the compiled ELM. The condition `C.clinicalStatus ~ "Active"` becomes:

```json
{
  "type": "Equivalent",
  "operand": [
    {
      "type": "FunctionRef",
      "name": "ToConcept",
      "libraryName": "FHIRHelpers",
      "operand": [{ "type": "Property", "path": "clinicalStatus", "scope": "C" }]
    },
    { "type": "ToConcept", "operand": { "type": "CodeRef", "name": "Active" } }
  ]
}
```

The translator wrapped the FHIR element in `FHIRHelpers.ToConcept` and turned the declared code into a Concept, so the two sides could be compared.

## Pitfall 1: unqualified type names mean FHIR types

Inside a library with `using FHIR`, a bare type name such as `Quantity` refers to **`FHIR.Quantity`**, not `System.Quantity`. This bites when you write functions:

```cql
// Fails to compile: the call passes a System.Quantity (9 '%'),
// but the parameter expects FHIR.Quantity.
define function "Is Above"(value Quantity, threshold Quantity):
  value > threshold

// Works: say System explicitly.
define function "Is Above"(value System.Quantity, threshold System.Quantity):
  value > threshold

define "Above 9 Check":
  "Is Above"("Most Recent HbA1c Value", 9 '%')   // → true for Amina
```

The translator’s error for the first version says it could not resolve the call with signature `(FHIR.Quantity, System.Quantity)`. When you see `FHIR.` and `System.` side by side in an error, this is usually the cause. Use `System.` types for function parameters that take CQL values.

## Pitfall 2: choice elements need `as` or `is`

`Observation.effective` can be a dateTime, Period, Timing or instant. Pick one with `as`, which returns `null` when the value is a different type:

```cql
where (O.effective as dateTime) during "Measurement Period"
```

That silently ignores observations recorded with an `effectivePeriod`. If your data might use several types, normalise them with a function:

What if you leave out `as` and write `O.effective during "Measurement Period"`? It compiles without a warning. The translator reads `during` as “a point in an interval.” It converts the dateTime and instant choices, and turns every other choice into `null`. In testing, this kept Amina’s three HbA1c tests (including the entered-in-error one, since nothing filtered status) and silently dropped her blood pressure reading recorded with an `effectivePeriod`. Code that compiles is not the same as code that does what you meant.

```cql
define function "Effective Interval"(obs Observation):
  case
    when obs.effective is dateTime
      then Interval[obs.effective as dateTime, obs.effective as dateTime]
    when obs.effective is Period
      then FHIRHelpers.ToInterval(obs.effective as Period)
    when obs.effective is instant
      then Interval[obs.effective as instant, obs.effective as instant]
    else null
  end

define "All Observations In Period":
  [Observation] O
    where "Effective Interval"(O) during "Measurement Period"
```

Amina has a blood pressure reading recorded with an `effectivePeriod`. With the function it is included; with `as dateTime` alone it would be dropped. Shared libraries for profiles often provide such helpers, as fluent functions like `toInterval()`. Check what your IG offers before writing your own.

## Pitfall 3: sort by a CQL value, not a FHIR object

While testing this guide, `sort by (effective as dateTime)` did **not** order Amina’s HbA1c tests by date in the JavaScript engine. The sort key was a `FHIR.dateTime` object, and the translator does not insert the conversion inside `sort by`. Sorting on the underlying value fixed it:

```cql
define "Most Recent HbA1c":
  Last("HbA1c Tests" O sort by (effective as dateTime).value)
```

The general lesson: where the translator does not insert a conversion, compare and sort on System values. Use `.value` on FHIR primitives, or call a FHIRHelpers function explicitly. **Always test “most recent” logic with data whose order differs from the input order.**

## Navigating FHIR structures

Paths work like FHIRPath. A path through a repeating element returns a list:

```cql
Patient.name.given.first()       // → 'Amina' (a FHIR.string)
Patient.gender = 'female'        // → true
```

Components, such as systolic blood pressure, need a small query:

```cql
code "Systolic BP": '8480-6' from "LOINC"

define "Systolic Values":
  [Observation: "Blood pressure panel"] BP
    return singleton from (
      BP.component C
        where C.code ~ "Systolic BP"
        return C.value as Quantity
    )
// → { 128 'mm[Hg]' }
```

Extensions are lists of Extension elements with a `url`:

```cql
define "Birth Place City":
  Patient.extension E
    where E.url = 'http://hl7.org/fhir/StructureDefinition/patient-birthPlace'
    return (E.value as Address).city
// → { 'Sylhet' }
```

## Following references

CQL has no built-in way to follow a FHIR reference. Relate resources by comparing reference strings with ids:

```cql
define "BP With Encounter":
  from [Observation: "Blood pressure panel"] O, [Encounter] E
    where O.encounter.reference = 'Encounter/' + E.id
    return E.id
// → { 'enc-jul' }
```

This works for relative references. It needs care with absolute URLs and versioned references. Some engines also offer a `resolve()` function through FHIRHelpers, but that depends on the engine, so test it in yours before relying on it.

## Always respect status

A FHIR resource can be wrong, cancelled or refuted, and nothing about its code tells you. Filter on status in every query that feeds a decision:

- **Observation:** keep `final`, `amended` and `corrected`; drop `entered-in-error`, `cancelled` and usually `preliminary`.
- **Condition:** check `clinicalStatus` (active, recurrence, relapse) and `verificationStatus` (drop `refuted` and `entered-in-error`).
- **MedicationRequest:** check `status` (active, completed) and `intent` (order versus plan or proposal).
- **Encounter:** usually `finished` for completed visits.

## Base FHIR or a profile model

The examples here use base FHIR with FHIRHelpers. US quality measures use the **QI-Core** model (`using QICore version '...'`). Its model info reflects QI-Core profiles, and companion libraries such as QICoreCommon provide common helpers. The HL7 [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG defines the conventions for CQL over FHIR, including FHIRHelpers and the shared FHIRCommon library. Read it before you publish CQL for others to use.

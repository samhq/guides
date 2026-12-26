---
title: "Working with FHIR data"
description: "Most CQL bugs with FHIR data come from one fact: FHIR’s types are not CQL’s types. FHIRHelpers bridges the two, and the translator usually inserts the conversions for you."
sidebar:
  order: 11
  label: "11. Working with FHIR data"
---

Most CQL bugs with FHIR data come from one fact: FHIR’s types are not CQL’s types. FHIRHelpers bridges the two, and the translator usually inserts the conversions for you. Knowing where that automatic help stops is what separates CQL that works from CQL that quietly returns wrong answers.

The examples in this part are in `examples/cql/libraries/FhirWork.cql`; run one with `node run.mjs FhirWork amina.json,faisal.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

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
// In Reuse.cql, which includes DiabetesCare as DC.
// Fails to compile: the call passes a System.Quantity (9 '%'),
// but the parameter expects FHIR.Quantity.
define function "Is Above"(value Quantity, threshold Quantity):
  value > threshold

// Works: say System explicitly.
define function "Is Above"(value System.Quantity, threshold System.Quantity):
  value > threshold

define "Above 9 Check":
  "Is Above"(DC."Most Recent HbA1c Value", 9 '%')   // → true for Amina
```

The translator’s error for the first version says it could not resolve the call with signature `(FHIR.Quantity, System.Quantity)`. When you see `FHIR.` and `System.` side by side in an error, this is usually the cause. Use `System.` types for function parameters that take CQL values.

## Pitfall 2: choice elements need `as` or `is`

`Observation.effective` can be a dateTime, Period, Timing or instant. Pick one with `as`, which returns `null` when the value is a different type:

```cql
where (O.effective as dateTime) during "Measurement Period"
```

That silently ignores observations recorded with an `effectivePeriod`.

What if you leave out `as` and write `O.effective during "Measurement Period"`? It compiles without a warning. The translator reads `during` as “a point in an interval.” It converts the dateTime and instant choices, and turns every other choice into `null`. In testing, this kept Amina’s three HbA1c tests (including the entered-in-error one, since nothing filtered status) and silently dropped her blood pressure reading recorded with an `effectivePeriod`. Code that compiles is not the same as code that does what you meant.

If your data might use several types, normalise them with a function:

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

Amina has a blood pressure reading recorded with an `effectivePeriod`. With the function it is included; with `as dateTime` alone it would be dropped. Shared libraries for profiles often provide such helpers, as **fluent functions**, functions called with a dot after their first argument, like `O.effective.toInterval()` ([Part 12](../functions-libraries-and-reuse/#fluent-functions) explains them). Check what your IG offers before writing your own.

## Pitfall 3: sort by a CQL value, not a FHIR object

While testing this guide, `sort by (effective as dateTime)` did **not** order Amina’s HbA1c tests by date in the JavaScript engine. The sort key was a `FHIR.dateTime` object, and the translator does not insert the conversion inside `sort by`. Sorting on the underlying value fixed it:

```cql
define "Most Recent HbA1c":
  Last("HbA1c Tests" O sort by (effective as dateTime).value)
```

The general lesson: where the translator does not insert a conversion, compare and sort on System values. Use `.value` on FHIR primitives, or call a FHIRHelpers function explicitly. **Always test “most recent” logic with data whose order differs from the input order.**

## Pitfall 4: a medicine can be a code or a reference

`MedicationRequest.medication[x]` is a choice too: either `medicationCodeableConcept`, with the code in the order itself, or `medicationReference`, pointing at a separate **Medication** resource that holds the code. Many systems use the second. `data/faisal.json` is a patient whose metformin order points at a Medication. The examples are in `libraries/FhirWork.cql`:

```cql
define "Orders By Code":
  [MedicationRequest: "Diabetes Medications"]
```

The retrieve filters on MedicationRequest's primary code path, `medication`, yet for Faisal `"Orders By Code"` holds his order, `mr-f1`. The translator did this, and the ELM shows it: `node elm.mjs FhirWork "Orders By Code"` prints (trimmed here to the lines that matter):

<!-- check-output dir=examples/cql run="node elm.mjs FhirWork 'Orders By Code'" -->
```text
...
    "type": "Union",
...
        "type": "Retrieve",
...
        "dataType": "{http://hl7.org/fhir}MedicationRequest",
        "templateId": "http://hl7.org/fhir/StructureDefinition/MedicationRequest",
        "codeProperty": "medication",
        "codeComparator": "in",
...
        "type": "Query",
...
            "alias": "MR",
...
            "type": "With",
...
            "alias": "M",
...
              "dataType": "{http://hl7.org/fhir}Medication",
...
                          "path": "id",
...
                      "type": "Last",
...
                              "path": "medication.reference",
...
                  "type": "InValueSet",
...
```

Translator 5.9.0 turned the retrieve into a `Union` of two lists. The first is the retrieve as written, matching orders whose `medication` code is in the value set. The second is a query that reads, in CQL:

```cql
[MedicationRequest] MR
  with [Medication] M
    such that M.id = Last(Split(MR.medication.reference, '/'))
      and M.code in "Diabetes Medications"
```

that is, every order whose reference, after its last `/`, is the id of a Medication whose code is in the value set. Two things follow. The Medication must be in the data the engine can retrieve: here it is in Faisal's Bundle. And the work is done by the translator, so look at the ELM your own translator writes ([Part 17](../under-the-hood/#what-elm-looks-like)) before you rely on it. If the union is not there, write the join yourself:

```cql
define "Orders By Reference":
  from [MedicationRequest] M, [Medication: "Diabetes Medications"] Med
    where M.medication is Reference
      and EndsWith((M.medication as Reference).reference.value, '/' + Med.id)
    return M

define "Diabetes Orders":
  "Orders By Code" union "Orders By Reference"
```

For Faisal, `"Orders By Code"`, `"Orders By Reference"` and `"Diabetes Orders"` each hold his one order (`union` removes the duplicate); for Amina, whose order carries its code, `"Orders By Reference"` is empty and the other two have hers. A decision support service has to get the Medication resources into its data first; the [CDS Hooks guide](../../cds-hooks/prefetch/#medicines-in-real-records) shows how a service does that.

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

## Things that did not happen

Measures often need “not done, for a reason”: an eye exam the patient refused, a vaccine not given because of a contraindication. A reason excuses the patient, so the logic must find the record and its reason, not just notice an absence. FHIR records this with a status and a reason on the same resource type that would record the act:

- **Procedure:** `status` = `not-done`, with `statusReason`.
- **MedicationRequest:** `doNotPerform` = `true`, with `reasonCode`; **MedicationAdministration:** `status` = `not-done`, with `statusReason`.
- **Immunization:** `status` = `not-done`, with `statusReason`.
- **Observation:** `status` = `cancelled`, often with `dataAbsentReason`.

There is a twist. A clinician who did not do an eye exam did not choose one particular code, so negation records often name a **value set** instead: `code` carries no coding, only the [`cqf-notDoneValueSet`](https://hl7.org/fhir/extensions/StructureDefinition-cqf-notDoneValueSet.html) extension with the value set’s canonical URL. QI-Core’s negation profiles, such as [ProcedureNotDone](https://hl7.org/fhir/us/qicore/negation.html), use this. A retrieve such as `[Procedure: "Retinal Exam"]` will not find these records, because there is no code to match. Faisal’s record (`data/faisal.json`) has one, and `FhirWork.cql` finds it by status and extension:

```cql
define "Retinal Exam Not Done":
  [Procedure] P
    where P.status = 'not-done'
      and exists (
        P.code.extension E
          where E.url = 'http://hl7.org/fhir/StructureDefinition/cqf-notDoneValueSet'
            and (E.value as FHIR.canonical).value = 'http://example.org/fhir/ValueSet/retinal-exam'
      )

define "Retinal Exam Refused": exists ("Retinal Exam Not Done" P where P.statusReason is not null)
```

`node run.mjs FhirWork faisal.json valuesets.json` gives one Procedure and `true`. A real measure would also check that the reason is one it accepts, using a value set of reasons, and match records that carry a code from the value set, since both forms occur in practice.

## Base FHIR or a profile model

The examples here use base FHIR with FHIRHelpers: `using FHIR version '4.0.1'` loads the *model info* for base FHIR R4, the file that tells the translator which types exist and what elements they have. It ships with the translator.

A profile IG can publish its own model info, as a Library of type `model-definition`. In it each profile becomes a type, so retrieves, type checks and element lists follow the profiles you are writing for. US quality measures use the **QI-Core** model this way: the [QI-Core IG](https://hl7.org/fhir/us/qicore/) includes `QICore-ModelInfo`, used with `using QICore version '...'`, and companion libraries such as QICoreCommon. US Core includes model info from version 8.0.0, and the [Common CQL Assets for FHIR (US-Based)](https://hl7.org/fhir/us/cql/) IG publishes model info and shared libraries for both. The QI-Core IG’s model info page describes the tooling that generates model info for any IG.

Two practical consequences:

- **Your translator needs the model info file.** The JavaScript translator in the workbench has base FHIR only: `using QICore version '6.0.0'` fails with “Could not load model information for model QICore”. Check how your translator is given extra model info before you start a QI-Core project.
- **Outside the US, base FHIR is the usual choice.** Few national IGs publish model info. Base FHIR with FHIRHelpers works with data that conforms to any profile, because a profile only constrains a base resource; you lose the profile names as types, and write the constraints, such as a fixed category, into your queries.

The HL7 [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG defines the conventions for CQL over FHIR, including FHIRHelpers, model info and the shared FHIRCommon library. Read it before you publish CQL for others to use.

## Things to try

1. How many of Amina's Observations record their time as a Period? Use `is`.

   <details><summary>What you should see</summary>

   ```cql
   define "P11 Observations With A Period": Count([Observation] O where O.effective is Period)
   ```

   1, the blood pressure `bp-period`.

   </details>

2. Work on a copy: `mkdir -p ~/my-cql && cp data/faisal.json ~/my-cql/`, change the not-done Procedure's status to `completed` in the copy, and run `node run.mjs FhirWork ~/my-cql/faisal.json valuesets.json`. What do `"Retinal Exam Not Done"` and `"Retinal Exam Refused"` return?

   <details><summary>What you should see</summary>

   An empty list and `false`. The definition requires `status = 'not-done'`. A completed procedure with no code, only a not-done value set extension, is a data error, so it is worth a check in its own right.

   </details>

## Sources

- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG, on FHIRHelpers, model info and choice types.
- HL7, [QI-Core](https://hl7.org/fhir/us/qicore/) IG, negation profiles and model info; HL7, [Common CQL Assets for FHIR (US-Based)](https://hl7.org/fhir/us/cql/).
- HL7, [cqf-notDoneValueSet extension](https://hl7.org/fhir/extensions/StructureDefinition-cqf-notDoneValueSet.html).
- The ELM of `"Orders By Code"`, from `node elm.mjs FhirWork "Orders By Code"` with translator 5.9.0.
- `examples/cql/libraries/FhirWork.cql`, `data/faisal.json`. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

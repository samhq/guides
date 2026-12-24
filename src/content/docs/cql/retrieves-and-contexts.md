---
title: "Retrieves and contexts: getting data in"
description: "All clinical data enters CQL through one construct, the retrieve, written in square brackets. The context decides whose data a retrieve can see: one patient’s, or everyone’s."
sidebar:
  order: 6
  label: "6. Retrieves and contexts"
---

All clinical data enters CQL through one construct, the **retrieve**, written in square brackets. The **context** decides whose data a retrieve can see: one patient’s, or everyone’s.

## The retrieve

The simplest retrieve names a resource type and returns a list of all matching resources in the current context:

```cql
define "All Conditions": [Condition]
```

Most retrieves also filter by **terminology**:

```cql
valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'
code "HbA1c": '4548-4' from "LOINC"
code "Type 2 diabetes": '44054006' from "SNOMEDCT"

define "By Value Set":        [Condition: "Diabetes"]
define "By Code":             [Condition: "Type 2 diabetes"]
define "Explicit Path In":    [Condition: code in "Diabetes"]
define "Explicit Path Equiv": [Observation: code ~ "HbA1c"]
```

For Amina, the first three each return her one diabetes Condition. The last returns all four HbA1c Observations, including the entered-in-error one. A retrieve filters only by type and code. Status, dates and everything else are your job, in a query ([Part 7](../queries/)).

## Which element does the code filter use?

When you write `[Condition: "Diabetes"]` without naming an element, the filter uses the type’s **primary code path**, defined in the model info. For FHIR R4:

| Resource | Primary code path |
| --- | --- |
| Condition | `code` |
| Observation | `code` |
| Procedure | `code` |
| ServiceRequest | `code` |
| Encounter | `type` |
| MedicationRequest | `medication` |
| Immunization | `vaccineCode` |

To filter on a different element, name it: `[Observation: category in "Lab Categories"]`. Only three comparisons are allowed inside a retrieve: `in` (value set membership), `~` (equivalence) and `=` (exact equality, including version and display).

## Context

The `context` statement sets whose data the following expressions see.

- **`context Patient`**: each expression is evaluated once per patient, and retrieves return only that patient’s data. Nearly all measure and decision support logic uses this context. It also defines an expression called `Patient`, which returns the current patient’s resource.
- **`context Unfiltered`**: retrieves return data for everyone. Use it for population-level logic, such as counts across all patients.
- Models can define other contexts. FHIR’s model info also defines `Practitioner` and others, which work the same way for their own compartments.

If a library has no `context` statement, it runs in `Unfiltered`.

The spec allows expressions in the Unfiltered context to reference Patient-context expressions. The engine then runs the Patient-context expression for every patient and combines the results into a list. Support for this varies between engines. The JavaScript engine used to test this guide does not support it, for example. The spec recommends keeping each library in a single context and declaring it first.

## How engines carry out a retrieve

A retrieve is deliberately abstract. It says *what* data is needed, not *where* it comes from. The engine hands each retrieve to a **retrieve provider** with these details:

- the context and the current patient’s id
- the data type, such as `Observation`
- the code path and the codes or value set to match
- optionally, a date path and date range, when the compiler can work one out from the surrounding query

```mermaid
flowchart TD
  R["[Observation: #quot;HbA1c#quot;]<br/>in Patient context"] --> E["Engine"]
  E -- "type, codes or value set,<br/>patient id, date range" --> P["Retrieve provider"]
  P --> S1["FHIR server<br/>search API"]
  P --> S2["Bundle in memory<br/>(e.g. CDS Hooks prefetch)"]
  P --> S3["Database or data lake<br/>(SQL)"]
```

The provider can answer in different ways:

- **From a FHIR server**, with a search such as `GET /Observation?subject=Patient/amina-01&code:in=http://example.org/fhir/ValueSet/hba1c`.
- **From memory**, filtering a Bundle of the patient’s data. This is common in CDS Hooks, where the data arrives as prefetch ([CDS Hooks guide](../../cds-hooks/building-the-service/#running-cql-inside-the-service)).
- **From a database or data lake**, translated into SQL.

This separation keeps CQL portable. The same library runs whether the data sits on a server, in a phone app or in a warehouse. [Part 17](../under-the-hood/) shows the actual interface engines implement.

## Practical tips

- **Always filter retrieves by terminology** when you can. `[Observation]` fetches every observation a patient has ever had, which can be thousands.
- **Then filter by status and dates in a query.** Retrieves do not know about either.
- **Write each retrieve once.** Define `"HbA1c Tests"` once and reuse it, rather than repeating the same retrieve in many places. Engines usually cache retrieve results, but clear names help readers too.

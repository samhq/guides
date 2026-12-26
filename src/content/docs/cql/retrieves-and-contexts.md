---
title: "Retrieves and contexts: getting data in"
description: "All clinical data enters CQL through one construct, the retrieve, written in square brackets. The context decides whose data a retrieve can see: one patient’s, or everyone’s."
sidebar:
  order: 6
  label: "6. Retrieves and contexts"
---

All clinical data enters CQL through one construct, the **retrieve**, written in square brackets. The **context** decides whose data a retrieve can see: one patient’s, or everyone’s.

The examples in this part are in `examples/cql/libraries/Retrieves.cql`; run one with `node run.mjs Retrieves amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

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
- Models can define other contexts. FHIR’s model info also defines `Practitioner` and others, which work the same way for their own compartments. A **compartment** is the set of resources that belong to one patient (or one practitioner), such as the Observations whose `subject` is that patient.

If a library has no `context` statement, it runs in `Unfiltered`.

The spec allows expressions in the Unfiltered context to reference Patient-context expressions. The engine then runs the Patient-context expression for every patient and combines the results into a list. Support for this varies between engines. The JavaScript engine used to test this guide does not support it, for example. The spec recommends keeping each library in a single context and declaring it first.

### Retrieving in another context

Sometimes logic about one patient needs data from another record, such as a newborn’s measure that looks at the mother’s pregnancy observations. CQL 1.5 has a *related-context retrieve* for this: an expression that returns the other record, an arrow, then the type.

```cql
define "This Patient": [Patient]
define "Observations Via Related Context": ["This Patient" -> Observation]
```

In `Retrieves.cql` the related record is the current patient, so the result is the same as `[Observation]`; the point is that the translator and engine accept the form. A real library would put a define such as `"Mother"` before the arrow, found through a RelatedPerson or a `Patient.link`. Whether the engine can then fetch the other patient’s data depends on its data provider: the workbench runner loads one patient’s bundle at a time, so it cannot, and a FHIR server engine needs read access to both records. Check your engine before relying on it.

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

## Things to try

1. Write a retrieve for Amina's metformin order by its RxNorm code, 861007, and count it.

   <details><summary>What you should see</summary>

   ```cql
   codesystem "RxNorm": 'http://www.nlm.nih.gov/research/umls/rxnorm'
   code "Metformin 500 mg": '861007' from "RxNorm"

   define "P6 Metformin Orders": Count([MedicationRequest: "Metformin 500 mg"])
   ```

   1. The code filter uses MedicationRequest's primary code path, `medication`, which for this order is a CodeableConcept. Faisal's order points to a Medication resource instead; translator 5.9.0 writes this retrieve so that it also follows such a reference, and on `faisal.json` the same definition gives 1 too ([Part 11, Pitfall 4](../working-with-fhir-data/#pitfall-4-a-medicine-can-be-a-code-or-a-reference)).

   </details>

2. `Count([Observation: "HbA1c"])` for Amina is 4. Why not 3?

   <details><summary>What you should see</summary>

   A retrieve filters by type and code only. The entered-in-error result has the HbA1c code, so it comes back too; status is your job, in a `where` clause.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on retrieve and context.
- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG, on primary code paths and related-context retrieves.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

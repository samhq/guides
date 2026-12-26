---
title: "Just enough FHIR and CQL"
description: "The FHIR resources, references, searches and Bundles a CDS Hooks service reads and writes, and the CQL you need to read this guide's two rules."
sidebar:
  order: 2
  label: "2. Just enough FHIR and CQL"
---

A CDS Hooks call carries FHIR data in and suggests FHIR data out. This part gives you just enough FHIR to read those calls, and just enough CQL to read the guide's two rules. If you know both, skip to [Part 3](../your-first-service/).

## FHIR in one page

**FHIR** (Fast Healthcare Interoperability Resources) is HL7's standard for health data on the web. Data comes in **resources**: small JSON documents, each with a `resourceType` and an `id`. A FHIR server keeps them and offers a REST API: `GET /Patient/cds-asha` reads one, `POST /Observation` creates one. The [FHIR guide](../../fhir/) explains all of it, and the site's shared primer, [FHIR for the other guides](../../fhir-primer/), covers the essentials on one page; here is what this guide uses.

| Resource | What it holds | Where it appears here |
|---|---|---|
| `Patient` | who the patient is | every call |
| `Practitioner` | a clinician | the user in every call |
| `Observation` | a measurement or result: a blood pressure, an eGFR | the rules read them |
| `MedicationRequest` | an order for a medicine, or a draft of one | read by the rules; drafted by suggestions |
| `ServiceRequest` | an order for a service: a test, a review | created by a suggestion |
| `DetectedIssue` | a clinical problem found with an order | created by a system action |
| `Bundle` | a list of resources: search results, or a set of draft orders | prefetch, and `order-sign`'s context |

A blood pressure is an `Observation` with two **components**, each with its own code: **systolic**, the pressure as the heart beats, and **diastolic**, the pressure between beats (148/91 is a systolic of 148 and a diastolic of 91):

```json
{
  "resourceType": "Observation",
  "id": "cds-asha-bp-3",
  "status": "final",
  "code": { "coding": [{ "system": "http://loinc.org", "code": "85354-9", "display": "Blood pressure panel with all children optional" }] },
  "subject": { "reference": "Patient/cds-asha" },
  "effectiveDateTime": "2026-12-12T19:05:22+00:00",
  "component": [
    { "code": { "coding": [{ "system": "http://loinc.org", "code": "8480-6" }] },
      "valueQuantity": { "value": 148, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]" } },
    { "code": { "coding": [{ "system": "http://loinc.org", "code": "8462-4" }] },
      "valueQuantity": { "value": 91, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]" } }
  ]
}
```

Four ideas carry you through the rest of the guide.

**Codes.** Clinical meaning is carried by codes from standard code systems: `85354-9` from **LOINC** means "blood pressure panel"; `197361` from **RxNorm** means "amlodipine 5 MG Oral Tablet". A code is always paired with its system's URL. A **value set** is a named list of codes, such as "the blood pressure medicines". The [terminologies guide](../../terminology/) explains code systems and value sets in depth.

**References.** One resource points at another with a reference such as `"subject": { "reference": "Patient/cds-asha" }`. In CDS Hooks, the context carries bare ids (`"patientId": "cds-asha"`) and the resources carry references.

**Status.** Most resources have a `status`. A `MedicationRequest` with status `draft` is an order the clinician is still writing; `active` is a signed, current order. The rules check status: a stopped order is not treatment, and a reading entered in error is not a reading.

**Search.** `GET /Observation?subject=Patient/cds-asha&code=http://loinc.org|85354-9&_sort=-date` finds Asha's blood pressures, newest first, and returns a `Bundle` of type `searchset`. In a search, a code is written `system|code`; a comma means "or" (`code=http://loinc.org|98979-8,http://loinc.org|62238-1` finds either eGFR code); `_sort=-date` asks for newest first; `_count` sets the size of each page of results. Prefetch templates, in [Part 6](../prefetch/), are searches like this one. The [FHIR guide's search part](../../fhir/search/) has the details.

A few more pieces appear in the examples:

- A **`Coding`** is one code with its system (and usually a display); a **`CodeableConcept`** is a list of `Coding`s plus optional text, so one medicine can carry several codes. `code` and `medicationCodeableConcept` are `CodeableConcept`s.
- A **`Quantity`** is a number with a unit: `{"value": 148, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}`. The system is **UCUM**, the standard code system for units.
- **`intent`** says what a request is for: `order` for an order, `plan` for a plan, `proposal` for a suggestion. [Part 6](../prefetch/#medicines-in-real-records) explains why it matters to the rules.
- A **choice element** has a type in its name: `effectiveDateTime` in the JSON is `effective` in CQL, read as a date-time with `(O.effective as dateTime)`.

## CQL in one page

**CQL** (Clinical Quality Language) is HL7's language for clinical logic. A CQL **library** is a list of named **definitions**; each is an expression, and later ones use earlier ones. The [CQL guide](../../cql/) teaches it from the start. Here is the core of the blood pressure rule, from `examples/cds/service/cql/BloodPressureFollowUp.cql`:

```cql
define "Readings":
  [Observation: "Blood pressure panel"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) during Interval[Now() - 1 year, Now()]
    sort by (effective as dateTime).value desc

define "Last two readings":
  Take("Readings", 2)

define "Raised twice":
  Count("Last two readings") = 2
    and AllTrue("Last two readings" O return "Is raised"(O))

define "On treatment":
  exists "Active antihypertensive orders"

define "Needs follow-up":
  "Raised twice" and not "On treatment"
```

You can read it almost as English:

- `[Observation: "Blood pressure panel"]` is a **retrieve**: every Observation for this patient with that code. The square brackets ask the data for resources of a type, filtered by a code or value set.
- `O` names each item, and `where`, `sort by` and `return` work as they do in SQL.
- `Interval[Now() - 1 year, Now()]` is the past year, and `during` asks whether a date falls inside it.
- `Take("Readings", 2)` keeps the first two items: here, the newest two readings.
- `"Needs follow-up"` is true or false for one patient. The service runs the library for the patient in the call and reads this definition.

This is enough to **read** the guide's rules. It is not enough to write one from a blank file: the header lines (`using FHIR`, `include FHIRHelpers`, `codesystem`, `valueset`, `code ... from`, `parameter`, `context Patient`) and functions such as `Last`, `singleton from`, `~` (equivalence) and `Tuple` all appear in the real files. Before the exercises that ask you to write CQL ([Part 12](../building-the-service/#add-a-service-of-your-own) and the capstone's projects), work through the [CQL guide](../../cql/)'s Parts 1 to 6, or adapt `NsaidKidneyCheck.cql` line by line, as Part 12 suggests.

The service evaluates the library with the same JavaScript CQL engine the CQL guide uses, against the FHIR resources it has for the call. [Part 12](../building-the-service/) shows how, and [Part 15](../plandefinition-and-apply/) runs the very same library on a FHIR server instead.

## The codes in this guide

| Code | System | Meaning |
|---|---|---|
| `85354-9` | LOINC | Blood pressure panel with all children optional (the CQL calls it "Blood pressure panel") |
| `8480-6`, `8462-4` | LOINC | Systolic, diastolic blood pressure |
| `98979-8` | LOINC | eGFR, CKD-EPI 2021 formula |
| `62238-1` | LOINC | eGFR, older CKD-EPI formula |
| `197361` | RxNorm | amlodipine 5 MG Oral Tablet |
| `314076` | RxNorm | lisinopril 10 MG Oral Tablet |
| `198014` | RxNorm | naproxen 500 MG Oral Tablet |
| `198440` | RxNorm | acetaminophen 500 MG Oral Tablet (paracetamol) |
| `46973005` | SNOMED CT | Blood pressure taking |

The value sets in `examples/cds/terminology/` are deliberately tiny: two blood pressure medicines, one NSAID. A real service would use published value sets with every product that belongs, from a source such as the US National Library of Medicine's Value Set Authority Center, and keep them up to date as new products appear.

## Things to try

1. In `NsaidKidneyCheck.cql`, what is `"Severity"` for an NSAID order and a latest eGFR of exactly 30?

   <details><summary>What you should see</summary>

   `'warning'`. The first test is `< 30`, which is false for 30, and the next is `< 60`, which is true. The service's test "eGFR from 30 to under 60 gives a warning" checks exactly this boundary.

   </details>

2. Ben's amlodipine order is a `MedicationRequest`. Which element holds the medicine's code, and what other form can that element take?

   <details><summary>What you should see</summary>

   `medicationCodeableConcept`, a `CodeableConcept` with an RxNorm coding. The element is a choice, `medication[x]`: it can instead be `medicationReference`, pointing at a `Medication` resource that holds the code. Fay's order is recorded that way ([Part 6](../prefetch/#medicines-in-real-records)).

   </details>

3. Read `BloodPressureFollowUp.cql` from the top. Which lines are about setting up (models, code systems, value sets, parameters) and which are the rule?

   <details><summary>What you should see</summary>

   Everything before `context Patient` sets up: `using FHIR` and `include FHIRHelpers` say which data model the library reads, `codesystem`, `valueset` and `code` name the codes, and `parameter` declares the limits with defaults. From `context Patient` on, each `define` is part of the rule, evaluated for one patient. Writing CQL from a blank file needs more than this part gives: the [CQL guide](../../cql/), Parts 1 to 6, teaches it.

   </details>

## Sources

- HL7, [FHIR R4](https://hl7.org/fhir/R4/): the resources named on this page.
- The [CQL guide](../../cql/) on this site, and the engine it uses (`@cqframework/cql` 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0).
- [LOINC](https://loinc.org/), [RxNorm](https://www.nlm.nih.gov/research/umls/rxnorm/) and [SNOMED CT](https://www.snomed.org/), with their licences as listed in [Sources](../sources/#codes).

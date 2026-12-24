---
title: "References: how resources link together"
description: "Resources link to each other through Reference elements, and the links almost always point from the detail to the thing it is about."
sidebar:
  order: 5
  label: "5. References"
---

Resources link to each other through **Reference** elements, and the links almost always point from the detail to the thing it is about. An Observation points to its Patient; the Patient does not list its Observations. Understanding this direction explains how FHIR search works.

```mermaid
flowchart TD
  Obs[Observation] -- subject --> Pat(["Patient (Amina)"])
  Cond[Condition] -- subject --> Pat
  Med[MedicationRequest] -- subject --> Pat
  Obs -- encounter --> Enc[Encounter]
  Enc -- subject --> Pat
  Enc -- "participant.individual" --> Prac[Practitioner]
  Pat -- managingOrganization --> Org[Organization]
```

*Each arrow is a Reference element, named on the line. Nothing points from Patient to her Observations, which is why you search for them: `GET /Observation?subject=Patient/amina-01`.*

## The shapes of a reference

A Reference has four optional parts:

```json
{
  "reference": "Patient/amina-01",
  "type": "Patient",
  "identifier": { "system": "http://example.org/national-id", "value": "1988123456789" },
  "display": "Amina Rahman"
}
```

In practice you see these forms:

| Form | Example | When to use it |
| --- | --- | --- |
| Relative | `"Patient/amina-01"` | The target lives on the same server. The most common form. |
| Absolute | `"https://other.example.org/fhir/Patient/77"` | The target lives on another server |
| Version-specific | `"Patient/amina-01/_history/3"` | You must point at one exact version, for example for audit |
| Logical, by identifier | `"identifier": {...}` only | You know the business identifier but not where the resource lives |
| Contained | `"#med1"` | The target is inside this resource’s `contained` array |
| Temporary, in a Bundle | `"urn:uuid:9b6e..."` | The target is being created in the same transaction ([Part 9](../bundles-and-transactions/)) |

`display` is a human-readable label. It is handy for showing a list without fetching every target. It is not a substitute for the real link.

## Allowed targets

The spec says which resource types an element may point to. `Observation.subject` is written as `Reference(Patient | Group | Device | Location)`. Pointing it at a `Medication` is invalid. Profiles often narrow this further, for example to `Reference(Patient)` only.

## Direction matters

Because references point from detail to subject, you cannot open a Patient resource and find its lab results inside. You **search** for them instead:

```
GET [base]/Observation?subject=Patient/amina-01
```

This design keeps each resource small and avoids a giant Patient resource that changes every time anything happens. The price is that you often need more than one request, or search features such as `_include` and `_revinclude`, to gather related data. [Part 8](../search/) covers both.

## Compartments

A **compartment** is the set of resources that “belong” to someone through their references. The **Patient compartment** for Amina includes every Observation, Condition, Encounter and so on that references her in specific elements. The spec defines exactly which elements count.

Compartments matter for two things. Access control (“this app may only see Amina’s compartment”). And operations like `Patient/amina-01/$everything`, which returns everything related to her: her compartment, plus resources they reference, such as her doctors and the clinic, in pages like any search.

## Canonical references: a different kind of link

Conformance resources, such as profiles, value sets and questionnaires, are referenced differently. They use a **canonical URL** instead of a server location:

```json
"questionnaire": "http://example.org/fhir/Questionnaire/anc-intake|1.2.0"
```

A canonical URL is a stable, global name for a definition, with an optional `|version`. The same ValueSet can be copied to hundreds of servers and still have one canonical URL. Never treat a canonical as a REST address you can always fetch. Treat it as a name you look up.

## Practical advice

- **Prefer relative references** within one server. They survive changes to the server’s base URL.
- **Keep references consistent in a Bundle.** Every reference should resolve to something in the Bundle or on the server, unless you deliberately point outside.
- **Do not over-use `contained`.** Contained resources cannot be searched or referenced from outside. Use them only for data that truly has no life of its own.
- **Resolve references lazily and cache.** An app that fetches every referenced Practitioner one by one gets slow fast. Use `_include` or batch reads.

*R5/R6 note:* R5 adds a **CodeableReference** type. It holds either a code or a reference, or both, in one element. For example, a reason for a prescription can be a SNOMED code *or* a link to a Condition. In R4 these were two separate elements, such as `reasonCode` and `reasonReference`.

## Things to try

1. A Bundle holds an Observation whose `subject` is `{"reference": "urn:uuid:4f8e..."}`. When does that reference get a real id, and who gives it?

   <details><summary>What you should see</summary>

   When the Bundle is posted as a transaction: the server creates the Patient, then rewrites every `urn:uuid:` reference to it into `Patient/<new id>` before storing the Observation. [Part 9](../bundles-and-transactions/) shows it.

   </details>

2. Why do the labs search with `Observation?subject:Patient.identifier=…` instead of storing patient ids in their own code?

   <details><summary>What you should see</summary>

   Because ids belong to one server: the same patient has a different id on every server, and an id can change if data is reloaded. The identifier (the national id, the clinic number) is what the patient keeps everywhere ([Part 3](../anatomy-of-a-resource/#logical-ids-versus-identifiers)).

   </details>

## Sources

- HL7 FHIR R4, *References*, *Compartments* and the Patient `$everything` operation ([hl7.org/fhir/R4/references.html](https://hl7.org/fhir/R4/references.html), [compartmentdefinition.html](https://hl7.org/fhir/R4/compartmentdefinition.html), [patient-operation-everything.html](https://hl7.org/fhir/R4/patient-operation-everything.html)).

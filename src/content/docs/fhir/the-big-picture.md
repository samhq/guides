---
title: "The big picture"
description: "FHIR rests on four ideas: resources hold the data, a REST API moves it, terminology gives it meaning, and profiles tailor it to a specific use. Once these four click, the rest of the spec is detail."
sidebar:
  order: 2
  label: "2. The big picture"
---

```mermaid
flowchart LR
  App["Your app"] -- "HTTP + JSON<br/>(REST API)" --> Server["FHIR server"]
  Server --- Res["Resources<br/>Patient, Observation, ..."]
  Term["Terminology<br/>LOINC, SNOMED CT, value sets"] -. "gives codes meaning" .-> Res
  Prof["Profiles and IGs<br/>rules for a use case"] -. "constrain" .-> Res
```

*Resources hold the data, the REST API moves it, terminology gives it meaning and profiles tailor it.*

FHIR rests on four ideas: **resources** hold the data, a **REST API** moves it, **terminology** gives it meaning, and **profiles** tailor it to a specific use. Once these four click, the rest of the spec is detail.

## Idea 1: Resources are the building blocks

A **resource** is a small, self-contained unit of health information with a defined structure. Each one has a type, such as `Patient`, `Observation` or `Encounter`, and an id that is unique on its server.

Here is a tiny Patient:

```json
{
  "resourceType": "Patient",
  "id": "amina-01",
  "name": [{ "family": "Rahman", "given": ["Amina"] }],
  "gender": "female",
  "birthDate": "1988-04-12"
}
```

And a blood pressure reading that points back to her:

```json
{
  "resourceType": "Observation",
  "id": "bp-2026-11-03",
  "status": "final",
  "code": { "text": "Blood pressure" },
  "subject": { "reference": "Patient/amina-01" },
  "effectiveDateTime": "2026-11-03T09:30:00+06:00"
}
```

Notice the `subject` element. Resources link to each other with **references**, much like links between web pages. A patient’s record is not one giant document. It is a graph of small resources pointing at each other.

Resources are grouped into broad areas. You do not need to memorise them, but it helps to know the map:

| Area | What lives there | Examples |
| --- | --- | --- |
| Foundation | The machinery of FHIR itself | Bundle, OperationOutcome, Binary |
| Base: individuals | People and their roles | Patient, Practitioner, PractitionerRole, RelatedPerson, Person |
| Base: entities | Places, organisations and things | Organization, Location, Device, HealthcareService |
| Base: workflow | Scheduling and tasks | Appointment, Schedule, Slot, Task, Encounter, EpisodeOfCare |
| Clinical | Facts about a patient’s health | Observation, Condition, Procedure, AllergyIntolerance, DiagnosticReport, CarePlan |
| Medications | Medicines and how they are used | Medication, MedicationRequest, MedicationAdministration, MedicationStatement, Immunization |
| Financial | Insurance and billing | Coverage, Claim, ExplanationOfBenefit |
| Conformance | Rules about FHIR itself | CapabilityStatement, StructureDefinition, ValueSet, CodeSystem, ImplementationGuide |
| Clinical reasoning | Computable knowledge | Library, Measure, PlanDefinition, ActivityDefinition |

## Idea 2: A REST API moves the resources

Every resource type has a URL on a FHIR server. You use normal HTTP verbs on those URLs:

| You want to | HTTP request |
| --- | --- |
| Read Amina’s record | `GET [base]/Patient/amina-01` |
| Create a new patient | `POST [base]/Patient` |
| Update her record | `PUT [base]/Patient/amina-01` |
| Delete it | `DELETE [base]/Patient/amina-01` |
| Find patients named Rahman | `GET [base]/Patient?family=Rahman` |

If you have used any REST API, this feels familiar on purpose. FHIR also supports other ways to exchange resources: **documents**, **messages** and **services**. REST is by far the most common, so this guide spends most of its time there.

## Idea 3: Terminology gives data meaning

A string like “Blood pressure” is fine for humans but useless for computers. Different people type different words. FHIR therefore uses **codes** from shared code systems:

```json
"code": {
  "coding": [{
    "system": "http://loinc.org",
    "code": "85354-9",
    "display": "Blood pressure panel with all children optional"
  }]
}
```

The `system` says which code system the code comes from; here it is LOINC. Any system in the world that sees `http://loinc.org` + `85354-9` knows exactly what was measured. [Part 6](../terminology/) covers terminology in depth.

## Idea 4: Profiles tailor FHIR to a use case

The base specification is deliberately loose. Almost every element is optional, so FHIR can fit a rural clinic in Bangladesh and a hospital in Germany. Real projects need tighter rules. “Every patient must have a national ID” is one example. “Blood pressure must use these exact codes” is another.

A **profile** is a set of constraints and extensions on a base resource. Profiles are bundled into **Implementation Guides (IGs)**, which are published, versioned packages. Examples include the International Patient Summary (IPS), US Core and the WHO SMART Guidelines. When someone says “we support FHIR,” the next question should be “which version and which IG?” [Part 10](../profiles-and-igs/) covers this.

## FHIR versions at a glance

FHIR has gone through several releases. Each release is a separate, published specification:

| Release | Current version | First published | Status today |
| --- | --- | --- | --- |
| DSTU2 | 1.0.2 | 2015 | Legacy, still found in older systems |
| STU3 | 3.0.2 | 2017 | Legacy, still found in some systems |
| **R4** | **4.0.1** | **2018** | **The most widely deployed version** |
| R4B | 4.3.0 | 2022 | Small update of R4, mostly for medicines regulation |
| R5 | 5.0.0 | 2023 | Latest published release |
| R6 | 6.0.0 | In ballot | Not yet released; HL7 planning in 2026 pointed to 2027 or later. A *ballot* is HL7's formal vote on a draft: members comment, the authors resolve every comment, and only then is it published |

The current version of a release can be a later technical correction: STU3 was first published as 3.0.0 in 2017 and corrected to 3.0.2 in 2019; R4 was published as 4.0.0 in December 2018 and corrected to 4.0.1 in October 2019. Corrections fix errors without changing what the release means, so "R4" and "4.0.1" name the same thing in practice.

Versions are **not wire-compatible**. An R4 client cannot assume an R5 server’s resources look the same. That is why the version is always the first thing to agree on.

## Maturity: how stable is each part?

Every part of the spec carries a maturity label, so you know how much it might change:

- **FMM 0 to 5 (FHIR Maturity Model).** A trial-use scale. Level 0 is a draft. Level 5 means the content has been used in many real implementations across several countries.
- **Normative.** The content is locked. Future versions must stay backward compatible with it. In R4, core pieces such as the REST API, the data types, Patient, Observation, Bundle and StructureDefinition are normative.

A practical rule: build freely on normative and high-FMM content. Expect changes in low-FMM resources when you move to a newer version. A major goal of R6 is to make most commonly used resources normative.

## How to read the specification

Each resource page in the spec, for example [Patient](https://hl7.org/fhir/R4/patient.html), has the same tabs:

- **Content.** A description, scope, boundaries and the element table. Start here.
- **Examples.** Real JSON and XML samples. Often the fastest way to understand a resource.
- **Detailed Descriptions.** The meaning of every element.
- **Mappings.** How the resource maps to HL7 v2, CDA and other standards.
- **Profiles & Extensions.** Profiles and extensions defined in the core spec.
- **Operations.** Special actions available on the resource.

The element table uses a compact notation. Here is how to read one row:

| Column | Example | Meaning |
| --- | --- | --- |
| Name | `birthDate` | The element’s name |
| Flags | `Σ` | Σ = part of the summary, ?! = modifier element (one that changes the meaning of the rest; [Part 3](../anatomy-of-a-resource/) explains), I = has rules, N = normative |
| Card. | `0..1` | Cardinality: minimum..maximum occurrences |
| Type | `date` | The data type |
| Description | “The date of birth for the individual” | Short definition and any binding to a code list |

Cardinality is worth a moment. `0..1` means optional, at most one. `1..1` means required, exactly one. `0..*` means optional and repeating, so it is always a JSON array. `1..*` means at least one.

## Things to try

1. Open the specification's page for Observation ([hl7.org/fhir/R4/observation.html](https://hl7.org/fhir/R4/observation.html)). What is its maturity level, and what does that tell you?

   <details><summary>What you should see</summary>

   Observation is **Normative** in R4: its content is stable, and later versions will not change it in ways that break existing systems. Patient is normative too. Many resources are still at FMM levels 1 to 5 and can change between versions, which matters when you choose what to build on ([Part 26](../versions-in-practice/)).

   </details>

2. A supplier says "our system supports FHIR". What two questions do you ask first?

   <details><summary>What you should see</summary>

   Which version (R4, R4B, R5), and which implementation guides and profiles (IPS? your national base IG? US Core?). The answers decide whether the two systems can talk at all. A third good question: may I see your CapabilityStatement (`[base]/metadata`)?

   </details>

## Sources

- HL7 FHIR R4, *Overview*, *Resource list*, *Maturity model* and *Version history* ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)); the version directory with publication dates ([hl7.org/fhir/directory.html](https://hl7.org/fhir/directory.html)), read 24 December 2026.
- HL7 FHIR R6 ballot, *Version history* ([hl7.org/fhir/6.0.0-ballot5/versions.html](https://hl7.org/fhir/6.0.0-ballot5/versions.html)), read 24 December 2026.

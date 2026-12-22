---
title: "Extensions, profiles and Implementation Guides"
description: "Base FHIR is a loose, general model. Extensions add the data it lacks, profiles tighten its rules for a specific use, and Implementation Guides publish a set of profiles, extensions, value sets..."
sidebar:
  order: 10
  label: "10. Profiles and IGs"
---

Base FHIR is a loose, general model. **Extensions** add the data it lacks, **profiles** tighten its rules for a specific use, and **Implementation Guides** publish a set of profiles, extensions, value sets and examples as one versioned package. In real projects you almost always work with an IG, not with bare FHIR.

## Extensions

An extension is a piece of extra data with a URL that names its definition:

```json
"extension": [{
  "url": "http://example.org/fhir/StructureDefinition/preferred-script",
  "valueCode": "beng"
}]
```

The URL is a canonical: it points to a **StructureDefinition** that describes the extension. The definition says what type the value has, where the extension may be used (its **context**, for example only on Patient) and how many times it may appear.

Extensions can be **complex**, holding nested extensions instead of one value:

```json
"extension": [{
  "url": "http://example.org/fhir/StructureDefinition/household",
  "extension": [
    { "url": "householdId", "valueString": "HH-0091" },
    { "url": "role", "valueCode": "head" }
  ]
}]
```

The nested `url` values are short names, relative to the parent extension.

Good habits with extensions:

- **Look before you invent.** HL7 publishes a large library of extensions: the core spec has a registry, and newer ones live in the [HL7 extensions pack](https://hl7.org/fhir/extensions/). IGs you depend on define more. Reuse beats reinvention, because other systems already understand shared extensions.
- **Never use an extension for data that has a core element.** If FHIR already has `Patient.birthDate`, do not add a birth-date extension.
- **Use `modifierExtension` only when you truly change meaning**, for example “this record is a hypothetical scenario.” Systems are allowed to reject resources with modifiers they do not understand.
- **Ignore unknown normal extensions safely.** When you *receive* data, extensions you do not know can be ignored. Keep them when you store and forward the data.

## Profiles

A **profile** is a StructureDefinition that constrains a base resource or data type. It says, for a particular use case, “a Patient here must look like this.” A profile can:

- **Tighten cardinality.** `identifier 0..*` becomes `1..*`. It can never loosen it.
- **Remove elements.** `photo 0..*` becomes `0..0`.
- **Mark elements Must Support.** The IG then says what systems must do with them, usually “be able to store and display it if present.”
- **Fix or pattern values.** `category` must contain the code `vital-signs`.
- **Tighten bindings.** `code` must come from a given value set, with a required binding.
- **Restrict types.** `value[x]` may only be a `Quantity`.
- **Restrict reference targets.** `subject` may only reference this IG’s Patient profile.
- **Add extensions.** Patient may carry a `preferred-script` extension.
- **Add invariants.** Rules written in FHIRPath, such as “if `status` is `final`, `value[x]` must be present.”
- **Slice repeating elements** (explained next).

A resource *claims* a profile by listing it in `meta.profile`. A validator can then check that it really conforms. A resource can conform to a profile without claiming it, and many systems check against a profile whatever the claim says.

## Differential and snapshot

A profile can be shown two ways:

- The **differential** lists only what the profile changes. It is short and easy to review.
- The **snapshot** is the complete, computed result: every element with all rules applied. Validators and code generators use it.

You author the differential; tools generate the snapshot.

## Slicing, in plain words

**Slicing** splits a repeating element into named parts with their own rules. Suppose a patient’s `identifier` list must contain exactly one national ID and may contain any number of clinic record numbers. A profile can define two slices:

- `nationalId`: the identifier whose `system` is `http://example.org/national-id`, `1..1`.
- `clinicMrn`: identifiers whose `system` is `http://example.org/clinic-mrn`, `0..*`.

The **discriminator** tells a validator how to decide which slice an item belongs to. Here it is the value of `system`. Every slicing declares its rules, and most profiles declare it open (the FSH default), so other identifiers are still allowed unless the profile closes it.

Slicing is the hardest part of profiling to read at first. Start by reading slices in published IGs, such as how US Core slices `Observation.category`, before writing your own.

```mermaid
flowchart TD
  Core["FHIR core spec R4<br/>package hl7.fhir.r4.core#4.0.1"] --> Intl["International IGs<br/>IPS, SMART App Launch, SDC"]
  Core --> Nat["National base IGs<br/>US Core, AU Base, ..."]
  Intl --> UC["Use-case IG<br/>profiles, extensions, value sets, examples"]
  Nat --> UC
  UC --> Pkg["Published as a website<br/>and an npm-style package"]
  Pkg --> Sys["Validators, servers and code generators<br/>load the package by name and version"]
```

*Each layer builds on the one above it. A use-case IG usually depends on the core spec and one or more base IGs.*

## Implementation Guides

An **Implementation Guide (IG)** is a published set of profiles, extensions, value sets, code systems, examples and plain-language guidance for a use case or a country. It is published as:

- A **website**, for humans, generated by the HL7 IG Publisher.
- A **package**, for machines: a `.tgz` file in an npm-like format with a `package.json`, named like `hl7.fhir.uv.ips#2.0.0`.

Packages are distributed through registries such as [packages.fhir.org](https://packages.fhir.org) and Simplifier.net. Validators, servers and code generators load packages by name and version. The core spec itself is a package: `hl7.fhir.r4.core#4.0.1`.

IGs worth knowing about:

| IG | What it is for |
| --- | --- |
| International Patient Summary (IPS) | A minimal, cross-border patient summary |
| SMART App Launch | How apps authorise and launch against FHIR servers ([Part 12](../security/)) |
| Bulk Data Access | Exporting large datasets ([Part 13](../beyond-basic-rest/)) |
| Structured Data Capture (SDC) | Smart forms: Questionnaires that pre-fill and extract data |
| Clinical Practice Guidelines (CPG) | Computable guidelines and decision support |
| WHO SMART Guidelines | WHO recommendations (antenatal care, immunisation and more) as FHIR IGs ([WHO SMART Guidelines guide](../../smart/)) |
| IHE profiles (PDQm, PIXm, MHD, mCSD and others) | Patient lookup, identity cross-referencing, document sharing, facility and worker registries |
| US Core, AU Base, and other national base IGs | Country-level profiles that local systems must follow |

When you join a FHIR project, ask early: **which FHIR version, which IG, which IG version?** Those answers decide what your data must look like.

## Writing profiles: FHIR Shorthand

Profiles are StructureDefinitions, which are long and painful to write by hand in JSON. Most people now use **FHIR Shorthand (FSH)**, a compact text language, compiled by a tool called **SUSHI**:

```
Profile: ClinicPatient
Parent: Patient
Id: clinic-patient
Title: "Clinic Patient"
Description: "A patient registered at our clinics."
* identifier 1..* MS
* name 1..* MS
* gender 1..1 MS
* birthDate MS
* extension contains PreferredScript named preferredScript 0..1

Extension: PreferredScript
Id: preferred-script
Title: "Preferred script"
Description: "The script the patient prefers for written material."
Context: Patient
* value[x] only code
```

SUSHI turns this into StructureDefinition JSON. The IG Publisher then builds the website and package. Graphical alternatives exist, such as Firely’s Forge and Simplifier.net, but FSH in a Git repository has become the common way to work on IGs. [Part 12](../writing-an-ig/) builds a whole IG this way, starting from these two definitions.

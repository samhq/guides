---
title: "Just enough FHIR, CQL and FSH"
description: "The minimum of FHIR, Clinical Quality Language and FHIR Shorthand you need to read a SMART Guidelines implementation guide, with links to the full guides."
sidebar:
  order: 3
  label: "3. Just enough FHIR, CQL and FSH"
---

An L3 implementation guide is written in three languages: **FHIR** for data and definitions, **CQL** for logic, and **FHIR Shorthand (FSH)** for the source files. You do not need to master any of them to read this guide, but you need to recognise them. This chapter gives you that, using real content from the immunizations IG. Each section links to the guide on this site that covers the topic properly.

## FHIR in five ideas

**FHIR** (Fast Healthcare Interoperability Resources) is HL7's standard for health data. The [FHIR guide](../../fhir/the-big-picture/) explains it from zero; here is what you need for SMART Guidelines.

**1. Everything is a resource.** A resource is a small JSON (or XML) document with a type: `Patient`, `Immunization`, `Observation`, `Encounter`. Resources refer to each other: an `Immunization` has `"patient": {"reference": "Patient/Measles09.3"}`.

**2. Some resources describe data; others describe knowledge.** Most FHIR you meet in a clinic is *instance* data about a person. SMART Guidelines are mostly *definitional* resources that describe what to collect, how to decide and what to count. Many come in pairs, a definition and what it produces:

| Definition (in the IG) | Produces (at run time) | Purpose |
|---|---|---|
| `StructureDefinition` (profile, logical model) | Conforming instances | Shape of the data |
| `CodeSystem`, `ValueSet`, `ConceptMap` | Codes in instances | Meaning of the data |
| `Questionnaire` | `QuestionnaireResponse` | Data capture forms |
| `PlanDefinition`, `ActivityDefinition` | `CarePlan`, `RequestGroup`, `MedicationRequest`, `CommunicationRequest` | Decision support and scheduling |
| `Library` | Results of CQL expressions | Logic |
| `Measure` | `MeasureReport` | Indicators |

**3. Definitions have canonical URLs and versions.** Every definitional resource has a permanent identifier such as `http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission`, plus a version. Other resources point to it by that URL, optionally with `|version`. The URL is an identifier first; it may or may not resolve in a browser. See [canonical references](../../fhir/references/) in the FHIR guide.

**4. Profiles and extensions narrow and extend the base.** A **profile** is a set of constraints on a resource for a use case, written as a `StructureDefinition`. An **extension** adds an element the base resource does not have. A **logical model** is a `StructureDefinition` that describes a data structure without being a FHIR resource itself; SMART IGs use them to represent the DAK's data dictionary. See [profiles and IGs](../../fhir/profiles-and-igs/).

**5. Codes come from code systems, grouped into value sets.** A **code system** defines codes, such as ICD-11. A **value set** selects codes for a purpose, possibly from several code systems: “measles-containing vaccines” is a value set. A **concept map** links codes between systems. See [terminology](../../fhir/terminology/) in the FHIR guide, and the [clinical terminologies guide](../../terminology/) for ICD-11, SNOMED CT and LOINC themselves.

### Implementation guides and packages

An **implementation guide** (IG) is a published set of FHIR definitions plus narrative pages, for one use case. It is published in two forms: a **website** for people, and a **package** (a `.tgz` file of JSON resources) for software. Packages have a name and version, such as `smart.who.int.immunizations#1.0.0`, and declare their dependencies on other packages, just like npm packages. The immunizations IG depends, among others, on:

- `smart.who.int.base` (SMART Base),
- `hl7.fhir.uv.cpg` (Clinical Practice Guidelines),
- `hl7.fhir.uv.cql` (using CQL with FHIR),
- `hl7.fhir.uv.crmi` (Canonical Resource Management Infrastructure, rules for versioning and packaging knowledge artifacts),
- `hl7.fhir.uv.sdc` (Structured Data Capture, for forms).

## CQL in a few minutes

**CQL** (Clinical Quality Language) is HL7's language for clinical logic. It reads a patient's FHIR data and computes values: true or false, numbers, lists of resources. The [CQL guide](../../cql/) teaches it from the first line; here is enough to read the IG's libraries.

A **library** is a file of named expressions. This is the core of the measles decision logic, from `IMMZD2DTMeaslesOngoingTransmissionLogic.cql`, trimmed:

```cql
library IMMZD2DTMeaslesOngoingTransmissionLogic

using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1'
include IMMZD2DTMeaslesEncounterElements called Encounter

parameter Today Date default Today()

context Patient

define "Client is due for MCV1":
  Encounter."No measles primary series doses were administered"
    and Encounter."Client's age is more than or equal to 9 months"
    and Encounter."No live vaccine was administered in the last 4 weeks"
```

Reading it line by line:

- `using FHIR version '4.0.1'` says the data is FHIR R4.
- `include … called Encounter` pulls in another library and gives it a short name. Expressions from it are written `Encounter."…"`.
- `parameter Today` is an input with a default; tests set it to a fixed date.
- `context Patient` means every expression is evaluated for one patient at a time.
- `define "…":` names an expression. Names can be whole sentences in double quotes, and WHO uses that to keep the CQL readable next to the DAK.

Deeper in the include chain, expressions read data with **retrieves**. `[Immunization]` fetches the patient's immunizations; `I.vaccineCode in Concepts."Measles-containing vaccines"` tests a code against a value set:

```cql
define "Measles Doses Administered to Patient":
  Encounter."Doses Administered to Patient" I
    where I.vaccineCode in Concepts."Measles-containing vaccines"
```

Libraries are stored in FHIR as `Library` resources, which carry the CQL text and its compiled form, **ELM**. Engines run ELM. See [the anatomy of a library](../../cql/anatomy-of-a-library/) and [retrieves and contexts](../../cql/retrieves-and-contexts/).

## FHIR Shorthand: what the source files look like

Writing FHIR definitions directly in JSON is slow and error-prone, so SMART IG repositories are written in **FHIR Shorthand (FSH)**, a compact text language. A tool called **SUSHI** compiles FSH into FHIR JSON, and the IG Publisher builds the website and package from it. When you browse an IG repository on GitHub, `input/fsh/` is where most definitions live. The FHIR guide has [a short introduction](../../fhir/profiles-and-igs/#writing-profiles-fhir-shorthand), and [a part that writes a small IG in FSH from scratch](../../fhir/writing-an-ig/).

Here is the start of the measles-containing vaccines value set, `input/fsh/valuesets/IMMZ.Z.DE9.fsh`:

```text
ValueSet: IMMZ.Z.DE9
Title: "IMMZ.Z.DE9 ValueSet for Measles-containing vaccines"
Description: "ValueSet for Measles-containing vaccines for IMMZ.Z.DE9"

* ^status = #active
* ^name = "IMMZ_Z_DE9"
* ^expansion.timestamp = 2025-06-25T16:39:07.092Z

* insert AddWithExpandCanonical( IMMZ.Z, #DE9, [[Measles-containing vaccines]] )
* insert AddWithExpand( $ICD11, #XM28X5, [[Measles vaccines]] )
* insert AddWithExpand( $SCT, #836382004, [[Measles morbillivirus antigen-containing vaccine product]] )
* insert AddWithExpand( $ATC, #J07BD, [[Measles vaccines]] )
…
```

What to recognise:

- The first line declares the kind of definition (`ValueSet:`, `Profile:`, `Logical:`, `Instance:`) and its id.
- Lines starting with `*` are rules. `^status` sets a metadata element of the definition itself.
- `$ICD11`, `$SCT` and `$ATC` are **aliases**, defined in `input/fsh/Aliases.fsh`, for the canonical URLs of ICD-11, SNOMED CT and the ATC classification.
- `insert AddWithExpand(…)` (and `AddWithExpandCanonical`, for the IG's own code system) applies a **rule set**, a reusable block of rules with parameters, defined elsewhere in `input/fsh/rulesets/`. Here it adds a code to the value set and to its pre-computed expansion.

Resources such as `PlanDefinition` are written as `Instance:` blocks. The measles decision table starts like this (the description is left out):

```text
Instance: IMMZD2DTMeaslesOngoingTransmission
InstanceOf: http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-recommendationdefinition
Title: "IMMZ.D2.DT.Measles.Ongoing transmission"
Description: """
…
"""
Usage: #definition

* insert PlanDefMain( IMMZD2DTMeaslesOngoingTransmission, 0.1.0 )
```

`InstanceOf` names the profile the resource conforms to, here CPG's *recommendation definition*. `Usage: #definition` marks it as a definitional resource. Most of the actual content comes from rule sets, which makes the FSH short but means you often need to read the compiled JSON, or the published IG page, to see everything. When in doubt, read the published resource: it is what software actually loads.

## Where to read each kind of artifact

| You want to… | Read |
|---|---|
| Understand the intent | The DAK, or the IG's narrative pages |
| See exactly what software loads | The published resource (JSON tab on the IG page) or the package |
| See how it is authored, and its history | The FSH and CQL source on GitHub |

## Sources

- HL7 FHIR R4 ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)) and the [FHIR guide](../../fhir/) on this site.
- HL7 Clinical Quality Language specification ([cql.hl7.org](https://cql.hl7.org/)) and the [CQL guide](../../cql/) on this site.
- HL7 FHIR Shorthand specification ([build.fhir.org/ig/HL7/fhir-shorthand](https://build.fhir.org/ig/HL7/fhir-shorthand/)).
- WHO Immunizations IG source, tag `v1.0.0`: `input/cql/IMMZD2DTMeaslesOngoingTransmissionLogic.cql`, `input/cql/IMMZD2DTMeaslesEncounterElements.cql`, `input/fsh/valuesets/IMMZ.Z.DE9.fsh`, `input/fsh/plandefinitions/IMMZD2DTMeaslesOngoingTransmission.fsh`, `input/fsh/Aliases.fsh`, `sushi-config.yaml` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0)).

---
title: "Just enough FHIR, CQL and FSH"
description: "The minimum of FHIR, Clinical Quality Language and FHIR Shorthand you need to read a SMART Guidelines implementation guide, with links to the full guides."
sidebar:
  order: 3
  label: "3. Just enough FHIR, CQL and FSH"
---

An L3 implementation guide is written in three languages: **FHIR** for data and definitions, **CQL** for logic, and **FHIR Shorthand (FSH)** for the source files. You do not need to master any of them to read this guide, but you need to recognise them. This part gives you that, using real content from the immunizations IG. Each section links to the guide on this site that covers the topic properly; the site's [FHIR for the other guides](../../fhir-primer/) puts the FHIR ideas on one page.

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

**5. Codes come from code systems, grouped into value sets.** A **code system** defines codes, such as ICD-11. A **value set** selects codes for a purpose, possibly from several code systems: “measles-containing vaccines” is a value set. A **concept map** links codes between systems. A value set's **expansion** is the full list of codes it contains, worked out from its rules; a **terminology server** is a FHIR server that answers questions about codes, such as expanding a value set or checking whether a code is in it. WHO's IG stores an expansion in 190 of its 192 value sets, including every one the measles logic tests, so an engine can test a code without a terminology server ([Part 12](../implementing-l3-in-software/#offline-or-on-a-server)). See [terminology](../../fhir/terminology/) in the FHIR guide, and the [terminologies guide](../../terminology/) for ICD-11, SNOMED CT and LOINC themselves.

### What a patient record looks like

WHO's test patients come as **Bundles**: one JSON document holding several resources. Here is `Measles12.3`, trimmed, a girl born on 12 August 2024 with one measles dose and one flu dose:

```json
{
  "resourceType": "Bundle",
  "type": "transaction",
  "entry": [
    { "resource": { "resourceType": "Patient", "id": "Measles12.3", "gender": "female", "birthDate": "2024-08-12" } },
    { "resource": {
        "resourceType": "Immunization", "id": "measles1-Measles12.3",
        "status": "completed",
        "vaccineCode": { "coding": [{ "system": "http://id.who.int/icd/release/11/mms", "code": "XM8TF3",
                                      "display": "Measles, combinations with mumps and rubella, live attenuated" }] },
        "patient": { "reference": "Patient/Measles12.3" },
        "occurrenceDateTime": "2025-05-12",
        "protocolApplied": [{ "series": "Primary series", "doseNumberString": "1", "seriesDosesString": "2" }]
    } },
    { "resource": { "resourceType": "Immunization", "id": "flu-Measles12.3", "status": "completed",
                    "vaccineCode": { "coding": [{ "system": "http://id.who.int/icd/release/11/mms", "code": "XM5V64" }] },
                    "patient": { "reference": "Patient/Measles12.3" }, "occurrenceDateTime": "2025-10-01" } }
  ]
}
```

Each **Immunization** records one dose: `status` (`completed`, or `not-done`), `vaccineCode` (here an ICD-11 code), the patient it belongs to, the date, and `protocolApplied`, which places the dose in a series (dose 1 of 2 of the primary series). The decision logic reads exactly these elements.

`vaccineCode` is a **CodeableConcept**: a list of **codings**, each with a `system` (the code system's URL), a `code` and an optional `display`, plus an optional `text`. The list lets one record carry the same vaccine in more than one code system, such as an ICD-11 code beside a national product code ([Part 10](../country-adaptation/#terminology-in-practice) uses exactly that). An **Encounter**, which these test patients do not have, is a contact between a patient and the health system, such as today's clinic visit; WHO's CQL calls one of its libraries *Encounter elements* because it describes the data as of that visit, not because it reads Encounter resources.

### Bundles, operations and contained resources

Three more ideas come up in Parts 7 and 13:

- **A Bundle** is a container of resources. Its `type` says what it is for: `transaction` (store all of these together, as WHO's test bundles are written), `collection`, `searchset` (search results). See [FHIR guide, Part 9](../../fhir/bundles-and-transactions/).
- **An operation** is a named action a server performs, written with a `$`, such as `$apply` or `$evaluate-measure`. `[base]` stands for the server's address, for example `http://localhost:8080/fhir`, so `POST [base]/PlanDefinition/X/$apply` means “run the apply operation on the PlanDefinition with id X”. The request and response are usually a **Parameters** resource: a list of named values, each a simple value or a whole resource. See [the REST API](../../fhir/the-rest-api/).
- **A contained resource** lives inside another resource, with no life of its own on the server. A reference to it starts with `#`: `"reference": "#MedicationRequest-1"` points to the resource with that id in the same document's `contained` list. `$apply` returns its proposals this way.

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

Deeper in the include chain, expressions read data with **retrieves**. `[Immunization]` fetches the patient's immunisations; `I.vaccineCode in Concepts."Measles-containing vaccines"` tests a code against a value set:

```cql
define "Measles Doses Administered to Patient":
  Encounter."Doses Administered to Patient" I
    where I.vaccineCode in Concepts."Measles-containing vaccines"
```

A few more constructs appear in later parts:

| Construct | Meaning | Where it appears | In the CQL guide |
|---|---|---|---|
| `case when … then … else … end` | the first `when` that is true gives the result | the `Guidance` expression, Parts 5 and 7 | [Types and null](../../cql/types-and-null/) |
| `null` | unknown; in a condition, it counts as not true | scheduling (Part 7), `$apply` (Part 13) | [Types and null](../../cql/types-and-null/) |
| `exists (…)` | true if the list has at least one item | the numerator, Part 8 | [Queries](../../cql/queries/) |
| `Interval[…]` and `parameter "Measurement Period"` | a range of dates, passed in by the engine | indicators, Part 8 | [Dates, times and intervals](../../cql/dates-times-and-intervals/) |
| `X.getDose('1')` | a **fluent function**: a function called with a dot, as if it were a property | Part 8 | [Functions and libraries](../../cql/functions-libraries-and-reuse/) |
| `AgeInMonthsAt(…)` | whole months from the birth date to a date | the age conditions | [Dates, times and intervals](../../cql/dates-times-and-intervals/) |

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

## Things to try

From the root of the guides repository, `cd smart-work/smart-immunizations`, the clone from the [guide's first page](../#setting-up). `jq` is in the workbench; elsewhere, install it or read the files in an editor.

1. Read a test patient. WHO's measles test patients are bundles in `input/testing/features/plandefinition/IMMZMeasles/data/`. List Measles14.1's vaccinations:

   ```bash
   jq -r '.entry[].resource | select(.resourceType=="Immunization")
     | "\(.occurrenceDateTime)  \(.vaccineCode.coding[0].code)  \(.protocolApplied[0].series)"' \
     input/testing/features/plandefinition/IMMZMeasles/data/tests-Measles14.1-bundle.json
   ```

   The child was born on 2024-03-12. How old were they at each dose?

   <details><summary>What you should see</summary>

   ```text
   2025-06-12  XM8TF3  Primary series
   2024-12-12  XM8TF3  Primary series
   ```

   Two doses of MMR (ICD-11 `XM8TF3`), both in the primary series: the first at 9 months, the second at 15 months, exactly WHO's schedule. The bundle has only the Patient and these two Immunization resources; a decision needs nothing more.

   </details>

2. Find the `case` that picks the guidance message: `grep -n -A10 'define "Guidance"' input/cql/IMMZD2DTMeaslesOngoingTransmissionLogic.cql`. How many `when` branches does it have, and what does it return when none matches?

   <details><summary>What you should see</summary>

   Seven `when` branches, one per row of the decision table, from *not due for MCV1* down to *primary series is complete*, and `else ''`, an empty string. The branches are tested from the top, so the first true one wins; `"Has Guidance"` then checks that the result is not empty. [Part 5](../reading-a-dak-data-and-logic/#things-to-watch-for-in-decision-tables) shows why the order matters.

   </details>

## Sources

- HL7 FHIR R4 ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)) and the [FHIR guide](../../fhir/) on this site.
- HL7 Clinical Quality Language specification ([cql.hl7.org](https://cql.hl7.org/)) and the [CQL guide](../../cql/) on this site.
- HL7 FHIR Shorthand specification ([build.fhir.org/ig/HL7/fhir-shorthand](https://build.fhir.org/ig/HL7/fhir-shorthand/)).
- WHO Immunizations IG source, tag `v1.0.0`: `input/cql/IMMZD2DTMeaslesOngoingTransmissionLogic.cql`, `input/cql/IMMZD2DTMeaslesEncounterElements.cql`, `input/fsh/valuesets/IMMZ.Z.DE9.fsh`, `input/fsh/plandefinitions/IMMZD2DTMeaslesOngoingTransmission.fsh`, `input/fsh/Aliases.fsh`, `sushi-config.yaml` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0)).

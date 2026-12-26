---
title: "Reading an L3 implementation guide"
description: "What is in a SMART Guidelines L3 IG: models, profiles, terminology, Questionnaires, maps, PlanDefinitions, Libraries, Measures and tests, and how each traces back to the DAK."
sidebar:
  order: 6
  label: "6. Reading an L3 IG"
---

The L3 implementation guide expresses the DAK in FHIR. Opening one for the first time is intimidating: the immunizations IG holds over 700 resources. This part gives you a map. It explains each kind of artifact, shows the measles example of each, and, most importantly, shows which DAK component each one comes from, so you always know why an artifact exists.

## Finding your way around

Open [smart.who.int/immunizations](https://smart.who.int/immunizations/). SMART IGs share a menu, built from the same template:

| Menu | What is there |
|---|---|
| **Home** | Summary, changes, dependencies, references, and guidance on adapting for country use |
| **Business Requirements** | The DAK, component by component: concepts, personas, scenarios, business processes, data dictionary, decision-support logic, indicators, requirements |
| **Data Models and Exchange** | System actors, sequence diagrams, transactions, indicators and measures, codings |
| **Deployment** | Security and privacy, testing, test data, reference implementations, downloads |
| **Indices** | The **Artifact Index**, listing every resource by type, and mappings |

The **Data Models and Exchange** pages are where an IG says how systems talk to each other: which actors exist (registry, app, HMIS, shared health record), which transactions pass between them, and in what order. In the immunizations IG 1.0.0 they are still thin. *System Actors* describes the actors in prose and points to the actor definitions of the DDCC IG (WHO's *Digital Documentation of COVID-19 Certificates*, [smart.who.int/ddcc](https://smart.who.int/ddcc/)); *Transactions* says it “will describe” transactions and points to DDCC's; *Sequence Diagrams* holds only template text; and *Security and Privacy Considerations* under Deployment is a placeholder that points to the DAK's non-functional requirements. So the IG tells you what data the logic needs, not how to move it: for that, a national programme uses its own exchange specifications or IHE profiles (specifications from Integrating the Healthcare Enterprise of how to use standards together for one job, such as sharing documents), which the [HIE guide](../../hie/) covers.

The **Artifact Index** is the page you will use most. Each artifact has its own page with tabs: a readable narrative, and the raw **XML**, **JSON** and **TTL**. The JSON tab is exactly what software loads.

### Getting the package

For software, the IG is published as a FHIR package. From the root of the guides repository, download the 1.0.0 package from the FHIR package registry into `smart-work/` and unpack it:

```bash
cd smart-work
curl -sL https://packages.fhir.org/smart.who.int.immunizations/1.0.0 -o immz.tgz
mkdir immz && tar xzf immz.tgz -C immz
ls immz/package | head
```

Every package has an index, `.index.json`, listing each file with its resource type, id, URL and version. Counting by type gives you the shape of the IG. The guide's [`count.py`](https://github.com/samhq/guides/tree/main/examples/smart/count.py) does it, still in `smart-work/`:

```bash
python3 ../examples/smart/count.py           # reads immz/package
```

Its core is a few lines:

```python
import json, collections
idx = json.load(open("immz/package/.index.json"))
counts = collections.Counter()
for f in idx["files"]:
    kind = f["resourceType"]
    if kind == "StructureDefinition":
        sd = json.load(open("immz/package/" + f["filename"]))
        kind += " (logical model)" if sd["kind"] == "logical" else (
            " (extension)" if sd["type"] == "Extension" else " (profile)")
    counts[kind] += 1
for kind, n in sorted(counts.items()):
    print(f"{n:5}  {kind}")
```

```text
    3  ActivityDefinition
    6  CodeSystem
    3  ConceptMap
    1  ImplementationGuide
  279  Library
   41  Measure
  138  PlanDefinition
   10  Questionnaire
    8  StructureDefinition (extension)
   10  StructureDefinition (logical model)
    5  StructureDefinition (profile)
   16  StructureMap
  192  ValueSet
```

`python3 ../examples/smart/count.py immz/package --check` also compares the counts with the ones above and prints `ok`; the site's CI runs that on every change. Examples, such as test patients and completed questionnaires, are in a separate folder, `immz/package/example/`. The IG's continuous build has gone further than 1.0.0 in places: for instance, it also records the DAK's personas as structured resources (`IMMZ.Persona.HealthWorker` and others).

## The map: from DAK component to L3 artifact

| DAK component | L3 artifacts | For measles |
|---|---|---|
| Data dictionary (5) | **Code systems** for the DAK's own concepts, **logical models** per activity, **value sets** for each choice, **concept maps** to standard terminologies | `IMMZ.Z` code `DE9`; value set `IMMZ.Z.DE9`; logical model `IMMZD2` |
| Data dictionary, as stored data | **Profiles** and **extensions** on FHIR resources | `IMMZImmunization` profile (id `IMMZ.Immunization`) |
| Data dictionary, as forms | **Questionnaires** and **StructureMaps** | `QIMMZD1` (capture client history) |
| Decision-support tables (6) | **PlanDefinitions** (recommendation definitions), **ActivityDefinitions**, **Libraries** | `IMMZD2DTMeaslesOngoingTransmission` + `IMMZD2DTMeaslesOngoingTransmissionLogic` |
| Scheduling logic (6) | **PlanDefinitions** (schedules) and Libraries | `IMMZD18SMeaslesOngoingTransmission` |
| Indicators (7) | **Measures** and Libraries | `IMMZIND12` + `IMMZIND12Logic` |
| Test scenarios (9) | Test cases and test bundles | `Measles08.1` to `Measles14.1` |
| Personas (2) | Narrative page; in the continuous build, also one resource per persona | *Generic Personas* page |
| Scenarios, workflows, requirements (3, 4, 8) | Narrative pages and diagrams | The *Business Processes* page |

The rest of this part walks through the artifact types in that order.

## Code systems: the DAK's own vocabulary

Every data element and every answer option in the DAK becomes a **code** in a code system owned by the IG. The immunizations IG has one code system per sheet of the data dictionary, plus two helpers (below):

| Code system | Content | Codes |
|---|---|---|
| `IMMZ.C` | Client registration | 17 |
| `IMMZ.D` | Administer vaccine | 194 |
| `IMMZ.I` | Report generation | 27 |
| `IMMZ.Z` | Vaccine library | 35 |

The vaccine library has one code more than the spreadsheet's 34: the IG adds `DE0` “Vaccine”, a general code that the ActivityDefinitions use as their product. The other two code systems are `IMMZ.Ex`, three example values, and `IMMZDAK`, which gives a code to every input and output of the decision tables (694 in all), so the six in the package count are accounted for.

So `IMMZ.D#DE19` is “Vaccine type”, `IMMZ.D#DE156` is “Immunization recommendation status”, and `IMMZ.Z#DE9` is “Measles-containing vaccines”. Their canonical URLs follow the pattern `http://smart.who.int/immunizations/CodeSystem/IMMZ.D`.

Why invent codes when ICD-11 and SNOMED CT exist? Because not every DAK concept has an exact match in a standard terminology, and the DAK needs a stable identifier for each one regardless. The mappings to standards come separately, in concept maps.

## Concept maps and value sets: connecting to standard terminologies

A **concept map** records how the DAK's codes relate to codes in other systems, with the relationship stated: *equivalent*, *narrower*, *related to*. `IMMZ.Z.ConceptMap` maps the vaccine library to ICD-11, LOINC, SNOMED CT and ATC codes, in both directions, repeating the mapping columns of the data dictionary.

A **value set** selects the codes allowed in one place. The immunizations IG has 192, mostly one per choice-type data element. The measles-containing vaccines value set, `IMMZ.Z.DE9`, contains the IG's own code and codes from four standard terminologies:

| System | Codes |
|---|---|
| `IMMZ.Z` | `DE9` Measles-containing vaccines |
| ICD-11 | `XM28X5` Measles vaccines; `XM8L15` measles, live attenuated; `XM8TF3` with mumps and rubella; `XM21H2` with rubella; `XM4AJ8` with mumps, rubella and varicella; `XM9439` with mumps |
| SNOMED CT | `836382004` Measles morbillivirus antigen-containing vaccine product |
| ATC | `J07BD` measles vaccines, and its subcodes for the same combinations |
| LOINC | `30940-1`, a *dose count* for the measles, mumps and rubella combination vaccine |

The LOINC entry is an oddity: it is the code for counting doses, not for a vaccine, so a record would rarely carry it as a vaccine code. Reading value sets closely turns up such things; they are worth reporting to the authors.

When the CQL tests `I.vaccineCode in Concepts."Measles-containing vaccines"`, it is this list that decides. A system that records vaccines with a code outside it, a national product code for instance, will never see a measles dose. That is why terminology is one of the first things a country adapts ([Part 10](../country-adaptation/)).

The codes in these value sets keep their own terms of use, whatever the IG's licence says. Reading them in the IG is fine. ICD-11 and LOINC can be used in a system without fees, under WHO's ICD-11 licence (with attribution; mappings and translations of ICD-11 need a separate written agreement with WHO) and Regenstrief's LOINC licence ([Clinical terminologies guide](../../terminology/icd-10-and-icd-11/#licence)). SNOMED CT needs care: storing, exchanging and validating its codes is allowed everywhere under its Global Patient Set licence, but using its hierarchy, for instance to build a value set from it or to test whether a code falls under another, needs an Affiliate Licence, free in member countries and subject to fees elsewhere ([Clinical terminologies guide, Part 4](../../terminology/snomed-ct-in-practice/#licensing)). WHO's measles value set lists its codes one by one, so a system that only checks membership needs no hierarchy.

## Logical models: the data dictionary as structures

A **logical model** is a `StructureDefinition` that describes a data structure without tying it to a FHIR resource. The IG has one per workflow activity that captures data, named after the activity: `IMMZC4` (create client record), `IMMZD1` (capture or update client history), `IMMZD2` (determine required vaccinations), up to `IMMZD21`.

The `IMMZD2` logical model is short: a reference to the patient, and the element `immunizationRecommendationStatus`, bound to the value set of its answer options (`IMMZ.D.DE156`). Each element carries the DAK code it represents, so a logical model is the data dictionary sheet, filtered to one activity, in a form tools can process.

Logical models are not what systems store or exchange. They are the bridge between the DAK and the FHIR resources that systems do store.

## Profiles and extensions: the data as FHIR resources

A **profile** constrains a FHIR resource for this use case. The immunizations IG profiles five: `Patient`, `Immunization`, `Observation`, `AdverseEvent` and `RelatedPerson`. Some highlights of `IMMZImmunization` (its id and URL use `IMMZ.Immunization`, which is how the Artifact Index lists it):

- `vaccineCode` must come from the vaccine library value set (`IMMZ.Z.VS`).
- `occurrence[x]` must be a `dateTime`.
- `protocolApplied` must have at least one entry with `series` and `doseNumber`, where **`series` holds the type of dose**: “Primary series”, “Dose 0”, and so on.
- **Extensions** add what base FHIR lacks: vaccine brand, market authorisation holder, whether the vaccine is live, the due date of the next dose, and type-of-dose details for some antigens.

This is where you see the DAK's data elements land in real FHIR elements. The DAK's *Type of dose* becomes `Immunization.protocolApplied.series`; the CQL then counts doses with `series = 'Primary series'`. If your system puts the dose type somewhere else, the logic will miscount.

## Questionnaires and StructureMaps: forms and extraction

A **Questionnaire** defines a form. The IG has one per data-capturing activity, such as `QIMMZD1` for capturing client history. They follow the Structured Data Capture (SDC) IG, so that a form can be rendered by any SDC-capable form engine, and the answers, a `QuestionnaireResponse`, can be **extracted** into FHIR resources.

The extraction is done by **StructureMaps**, transformation programs written in the FHIR Mapping Language. There are 16 maps: a family of three for each of five activities (C4, D1, D5, D13 and D17), plus shared helpers in `IMMZ.Helpers`. For D1 the family is `IMMZ.D1.QRToLM` (questionnaire response to logical model), `IMMZ.D1.LMToBundle` (logical model to a bundle of profiled resources), and a combined `IMMZ.D1.QRToBundle`; D5, D13 and D17 follow the same pattern. Client registration, C4, makes only a Patient, so its maps end in a Patient instead of a bundle: `IMMZ.C4.QRToLM`, `IMMZ.C4.LMToPatient` and `IMMZ.C4.QRToPatient`. The other five Questionnaires have no extraction map in 1.0.0. [Part 9](../data-capture/) explains this pipeline.

## PlanDefinitions, ActivityDefinitions and Libraries: the logic

Each decision table and each scheduling table becomes a **PlanDefinition**:

| Family | From | Count |
|---|---|---|
| `IMMZD2DT…` | D2 decision tables: what is due | 59 |
| `IMMZD5DT…` | D5 contraindication tables | 22 |
| `IMMZD18S…` | D18 scheduling tables | 57 |

A PlanDefinition lists **actions**, each with an applicability **condition** (a CQL expression name) and a **definition**: an **ActivityDefinition** that describes what to create when the condition is true. The IG has only three ActivityDefinitions, reused everywhere: `IMMZD2DTMR` proposes a vaccine (a `MedicationRequest`), `IMMZD2DTCR` proposes a message for the health worker (a `CommunicationRequest`), and `IMMZD5DTMR` proposes *not* giving a vaccine because of a contraindication (a `MedicationRequest` with `doNotPerform` set to true).

The CQL sits in **Library** resources: 279 of them. Each decision table has its own logic library, and the tables for one antigen at one step share two element libraries (the four measles tables at D2 share `IMMZD2DTMeaslesEncounterElements` and `IMMZD2DTMeaslesElements`):

- `…Logic`, one per table: one expression per output row of the table, plus the guidance text;
- `…EncounterElements`, shared: one expression per input, written against the data as of the encounter;
- `…Elements`, shared: common building blocks.

Shared libraries (`IMMZCommon`, `IMMZConcepts`, `WHOCommon` and others) provide value sets and helper functions. [Part 7](../decision-support/) opens the measles PlanDefinition and its CQL line by line.

## Measures: the indicators

Each computable indicator becomes a **Measure** with a CQL library: `IMMZIND12` with `IMMZIND12Logic`. There are 41 Measures for the DAK's 45 indicators; not every indicator can be computed from individual records. [Part 8](../indicators/) covers them.

## Tests and examples

The repository holds test cases for the logic (`input/tests/`), generated FHIR test bundles and executable test scripts (`input/testing/`), and example resources such as completed `QuestionnaireResponse`s for each antigen (`input/fsh/examples/`). The IG's *Testing* page explains how to start test servers with Docker. Part 13 uses the test bundles.

## How to read any L3 IG

1. Start from the **DAK component** you care about, then find its artifacts with the map above.
2. Use the **Artifact Index** to find the resource, and read its narrative first.
3. Open the **JSON** for the details software sees, and the **source** (FSH, CQL) on GitHub for comments and history.
4. Follow **canonical references**: a PlanDefinition names its library; a library names the libraries and value sets it uses.
5. Check the **version and status** of everything. SMART IGs mark most content `draft` or for demonstration, even in releases.

## Things to try

Run these in `smart-work`, where you unpacked the package above.

1. How many examples are in the package, and of what kinds? Try `ls immz/package/example | sed 's/-.*//' | sort | uniq -c`.

   <details><summary>What you should see</summary>

   36: 33 QuestionnaireResponses, 2 Patients and 1 RelatedPerson. They are completed forms for the data-capture maps of [Part 9](../data-capture/). The decision-table test patients are not in the package; they are in the IG's source, which is why the capstone downloads them from GitHub.

   </details>

2. How many codes does the measles-containing vaccines value set expand to, from which systems?

   ```bash
   jq -r '.expansion.contains | group_by(.system) | .[] | "\(length) \(.[0].system)"' \
     immz/package/ValueSet-IMMZ.Z.DE9.json
   ```

   <details><summary>What you should see</summary>

   ```text
   6 http://id.who.int/icd/release/11/mms
   1 http://loinc.org
   1 http://smart.who.int/immunizations/CodeSystem/IMMZ.Z
   1 http://snomed.info/sct
   6 http://www.whocc.no/atc
   ```

   15 codes in all, as the table above lists. The expansion is stored in the package, so an engine can test membership without a terminology server ([Part 12](../implementing-l3-in-software/#offline-or-on-a-server)).

   </details>

## Sources

- WHO Digital Documentation of COVID-19 Certificates (DDCC) IG ([smart.who.int/ddcc](https://smart.who.int/ddcc/)).
- WHO Immunizations IG 1.0.0: home page, menu, *Artifact Index*, *Testing* ([smart.who.int/immunizations](https://smart.who.int/immunizations/artifacts.html)).
- Immunizations IG source, tag `v1.0.0`: `input/fsh/codesystems/`, `input/fsh/valuesets/IMMZ.Z.DE9.fsh`, `input/fsh/conceptmaps/IMMZ.Z.ConceptMap.fsh`, `input/fsh/models/IMMZD2.fsh`, `input/fsh/profiles/IMMZImmunization.fsh`, `input/fsh/questionnaires/`, `input/maps/`, `input/fsh/plandefinitions/`, `input/fsh/activitydefinitions/`, `input/cql/`, `input/fsh/measures/` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input)).
- The immunizations package `smart.who.int.immunizations`, its `.index.json` ([packages.fhir.org](https://packages.fhir.org/smart.who.int.immunizations)).
- HL7 Structured Data Capture IG ([hl7.org/fhir/uv/sdc](https://hl7.org/fhir/uv/sdc/)) and the FHIR Mapping Language ([hl7.org/fhir/R4/mapping-language.html](https://hl7.org/fhir/R4/mapping-language.html)).
- HL7 FHIR package specification, `.index.json` ([confluence.hl7.org](https://confluence.hl7.org/display/FHIR/NPM+Package+Specification)).

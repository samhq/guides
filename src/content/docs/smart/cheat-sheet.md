---
title: "Cheat sheet"
description: "Cheat sheet for the WHO SMART Guidelines guide: the layers, DAK components and their L3 artifacts, identifiers, addresses, operations and commands."
sidebar:
  order: 21
  label: "Cheat sheet"
---

Checked against the WHO Immunizations IG **1.0.0** (October 2026) and SMART Base 1.0.0, in December 2026.

## The layers

| Layer | What | Who | Immunization example |
|---|---|---|---|
| L1 | Narrative guideline | WHO | 2017 measles position paper |
| L2 | Digital Adaptation Kit | WHO | DAK for immunizations (January 2025) |
| L3 | Machine-readable FHIR IG | WHO | `smart.who.int.immunizations#1.0.0` |
| L4 | Executable software | Implementers | A registry, an app, a server |
| L5 | Dynamic, data-driven updates | Future | Not yet in practice |

## DAK component → L3 artifact

| DAK component | L3 artifacts |
|---|---|
| 1 Health interventions and recommendations | Links to L1 sources, narrative pages |
| 2 Generic personas | Narrative pages (structured resources in later builds) |
| 3 User scenarios | Narrative pages |
| 4 Business processes and workflows | BPMN diagrams, narrative pages |
| 5 Core data elements (data dictionary) | Code systems, logical models, value sets, concept maps, profiles, extensions, Questionnaires, StructureMaps |
| 6 Decision-support logic | PlanDefinitions (recommendation definitions, schedules), ActivityDefinitions, Libraries |
| 7 Program indicators | Measures and Libraries |
| 8 Functional and non-functional requirements | Narrative pages (requirements resources in later builds) |
| 9 Test scenarios | Test cases and test bundles |

## Reading identifiers

| Identifier | Means |
|---|---|
| `IMMZ` | The guideline: immunizations (`ANC` antenatal care, `HIV`, …) |
| `IMMZ.D` | Business process D, *Administer vaccine* |
| `IMMZ.D2` | Activity 2 in process D, *Determine required vaccination(s)* |
| `IMMZ.D2.DT.Measles.Ongoing transmission` | A decision table used at step D2 |
| `IMMZ.D18.S.Measles.Ongoing transmission schedule` | A scheduling table, used in activity D18 |
| `IMMZ.D.DE.19` / `DE19` | A data element in the DAK spreadsheet / its code in the IG's `IMMZ.D` code system |
| `IMMZ.IND.12` / `IMMZIND12` | An indicator in the DAK / its Measure id in the IG |
| `IMMZD2DTMeaslesOngoingTransmission` | The PlanDefinition for the table (dots and spaces removed) |
| `…Logic` | The Library holding the table's CQL |

## Addresses

```text
https://smart.who.int/                                  list of published SMART IGs
https://smart.who.int/immunizations/                    the published IG
https://smart.who.int/immunizations/v1.0.0/             a specific release
https://smart.who.int/immunizations/package-list.json   its releases
https://packages.fhir.org/smart.who.int.immunizations/1.0.0       the package
https://build.fhir.org/ig/WorldHealthOrganization/smart-immunizations/  continuous build (HL7)
https://worldhealthorganization.github.io/smart-immunizations/          continuous build (GitHub Pages)
https://github.com/WorldHealthOrganization/smart-immunizations    source
https://smart.who.int/ig-starter-kit/                   the starter kit
```

## Where things are in an IG source repository

```text
sushi-config.yaml           id, canonical, version, dependencies, menu
ig.ini                      which template
input/fsh/                  profiles, extensions, value sets, instances in FSH
input/cql/                  CQL libraries
input/L2/, input/decision-logic/   the DAK spreadsheets (immunizations)
input/pagecontent/          narrative pages
input/tests/, input/testing/       test cases and expected results
_genonce.sh                 WHO's build script (Part 11 runs the pinned publisher instead)
```

## Operations

```http
POST [base]/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/$apply     (Parameters: subject, parameters)
GET  [base]/Measure/IMMZIND12/$evaluate-measure?periodStart=2025-01-01&periodEnd=2025-12-31
```

| Operation | Returns |
|---|---|
| `$apply` (R4) | CarePlan with contained RequestGroup and requests |
| `$apply` (CPG) | Bundle with RequestGroup and requests |
| `$apply` (R5) | Bundle of requests (RequestGroup is renamed RequestOrchestration) |
| `$r5.apply` (HAPI) | Parameters holding a Bundle |
| `$evaluate-measure` | MeasureReport (`individual`, `subject-list` or `summary`) |

## Commands

All from the root of the guides repository unless a comment says otherwise.

```bash
# WHO's IG source at the release the guide uses (guide index)
mkdir -p smart-work && cd smart-work
git clone --depth 1 --branch v1.0.0 https://github.com/WorldHealthOrganization/smart-immunizations.git

# Read the DAK spreadsheets (Part 5), in smart-work/smart-immunizations
python3 ../../examples/smart/read_dak.py dictionary "Date of birth"
python3 ../../examples/smart/read_dak.py table "IMMZ.D2.DT.Measles.Ongoing transmission"
python3 ../../examples/smart/read_dak.py schedule "IMMZ.D18.S.Measles.Ongoing transmission schedule"
python3 ../../examples/smart/read_dak.py indicator IMMZ.IND.12

# Download the package and count its resources (Part 6), in smart-work
curl -sL https://packages.fhir.org/smart.who.int.immunizations/1.0.0 -o immz.tgz
mkdir immz && tar xzf immz.tgz -C immz
python3 ../examples/smart/count.py immz/package --check

# Extraction map to decision and indicator (Part 9), after the capstone's fetch.mjs
cd examples/smart/capture && ./run.sh

# Compare two releases of a package (Part 10); --all lists every resource
python3 examples/smart/compare_packages.py smart.who.int.base 0.2.0 1.0.0

# Compile FSH, then build the whole IG (Part 11), in smart-work/smart-immunizations
sushi .
publisher -ig . -trust-template fhir.base.template
# outside the workbench, with the 3.0.11 publisher.jar:
java -Xmx4g -jar publisher.jar -ig . -trust-template fhir.base.template

# The capstone (Parts 12 and 13), in examples/smart/capstone
node fetch.mjs && node apply.mjs && node verify.mjs
node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-11-12 Measles09.3
node app.mjs
node workflow.mjs
node indicator.mjs IMMZIND12 2025-01-01 2025-12-31
node hapi.mjs                       # with the workbench's HAPI FHIR server

# The national adaptation (Part 14), in examples/smart/adaptation
(cd ig && sushi .)
node run.mjs
node hapi.mjs

# Remove the workbench's containers and data (Part 14, Cleaning up), in workbench
docker compose --profile smart down -v
```

## Checks before trusting a result

- Same IG version and dependency versions everywhere.
- Codes in the data are in the IG's value sets, or mapped to them.
- Data conforms to the profiles (for example `protocolApplied.series = "Primary series"`).
- “Today” and the measurement period are what you intend.
- Results match WHO's test cases, and stratified counts match a case worked by hand.

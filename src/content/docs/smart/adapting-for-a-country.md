---
title: "Adapting WHO's logic for a country"
description: "Build a national adaptation of the immunizations IG: a national IG that depends on WHO's, a measles logic library that changes only the MCV2 age, a PlanDefinition derived from WHO's, and tests that run WHO's test patients through both and check every changed result."
sidebar:
  order: 14
  label: "14. Adapting for a country"
---

[Part 10](../country-adaptation/) explained how a country adapts a SMART guideline, and ended with a worked example in six steps: a country that gives the second dose of measles vaccine (MCV2) at 18 months instead of WHO's 15. This part builds it. It reuses the engine from the [capstone](../capstone/), so do the capstone first.

The country is imaginary. The schedule is not unusual: WHO's recommendation for countries with ongoing measles transmission gives MCV1 at 9 months and MCV2 at 15 to 18 months, and WHO's decision table picks 15. Our country picks 18.

The code is in `examples/smart/adaptation/`:

```text
adaptation/
├── ig/                               the national IG
│   ├── sushi-config.yaml             depends on WHO's IG, at a fixed version
│   └── input/
│       ├── cql/NATD2DTMeaslesLogic.cql   the national logic
│       ├── fsh/measles.fsh              the Library and the PlanDefinition
│       └── pagecontent/index.md
├── tests/expected.json               what the national logic must decide, patient by patient
└── run.mjs                           runs WHO's decision and the national one, and checks
```

Every push compiles the national IG and runs the tests.

## Step 1: a national IG that depends on WHO's

The national IG is its own IG, with its own package id and canonical URL, and **depends on** WHO's rather than copying it:

```yaml
id: healthdataguides.example.immz
canonical: https://healthdataguides.com/ig/national-immz
name: ExampleNationalImmunizations
title: Example National Immunizations IG
status: draft
version: 0.1.0
fhirVersion: 4.0.1
license: CC-BY-NC-SA-3.0-IGO   # adapted from WHO content: see "The licence of an adaptation"

# The WHO IG this adaptation builds on, at a fixed version.
dependencies:
  smart.who.int.immunizations: 1.0.0
```

Everything the country does not change stays WHO's, with WHO's canonical URLs: the measles value sets, the element libraries, the ActivityDefinitions, the profiles. A real national IG would use WHO's IG template and also declare SMART Base ([Part 10](../country-adaptation/#how-an-adapted-ig-is-built)); this one keeps to the minimum. The FHIR guide covers writing an IG from an empty folder ([FHIR guide, Part 12](../../fhir/writing-an-ig/)).

Pin the version. `smart.who.int.immunizations: 1.0.0` means a new WHO release never changes this IG by surprise; moving to it is a decision, with its own review and test run.

### The licence of an adaptation

WHO's SMART Guidelines content is licensed [CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/), and an adaptation of it must be licensed **under the same or an equivalent licence**. This IG's CQL copies the structure, expression names and guidance of WHO's, so it is an adaptation, and it carries WHO's licence, not the MIT licence of the rest of this site's code. In practice:

- **Declare the licence.** `license: CC-BY-NC-SA-3.0-IGO` in `sushi-config.yaml`, a `copyright` statement crediting WHO, and the same in a header on each adapted CQL and FSH file.
- **Credit WHO and say what changed.** Cite the source IG and version, and list the changes, as the header of `NATD2DTMeaslesLogic.cql` does.
- **Do not suggest WHO endorses it.** Say that WHO did not create the adaptation and is not responsible for it, and do not use the WHO logo. If you translate WHO's text, WHO's licence asks for its translation disclaimer too.
- **Non-commercial.** The licence does not allow commercial use. A ministry publishing a national IG is usually fine; a company selling a product built on it needs to ask WHO.

What you write yourself without adapting WHO's text (your own tools, tests and code that only *calls* WHO's logic) can carry any licence you choose. This is a summary, not legal advice; read WHO's licence file in the IG repository before you publish.

## Step 2: the national logic

WHO's decision logic, `IMMZD2DTMeaslesOngoingTransmissionLogic`, reads its inputs from `IMMZD2DTMeaslesEncounterElements`: *Client's age is less than 15 months*, *MCV1 was administered*, *Live vaccine was administered in the last 4 weeks* and the rest. The national library includes that same element library, and defines only the two inputs that change:

```cql
library NATD2DTMeaslesLogic

using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1'

include IMMZEncounterElements called Encounter
include IMMZD2DTMeaslesEncounterElements called WHO

parameter Today Date default Today()

context Patient

/*
@input: Client's age is less than 18 months (national; replaces WHO's 15 months)
*/
define "Client's age is less than 18 months":
  Encounter."Current Patient Age In Months" < 18

/*
@input: Client's age is more than or equal to 18 months (national; replaces WHO's 15 months)
*/
define "Client's age is more than or equal to 18 months":
  Encounter."Current Patient Age In Months" >= 18
```

The outputs follow WHO's table row by row. The MCV1 rows use WHO's inputs unchanged:

```cql
define "Client is due for MCV1":
  WHO."No measles primary series doses were administered"
    and WHO."Client's age is more than or equal to 9 months"
    and WHO."No live vaccine was administered in the last 4 weeks"
```

The MCV2 rows use the national age, and their guidance says so:

```cql
define "Client is not due for second dose of measles-containing vaccine (MCV2)":
  WHO."MCV1 was administered"
    and "Client's age is less than 18 months"

define "Client is not due for second dose of measles-containing vaccine (MCV2) Guidance":
  'Should not vaccinate client with MCV2 as client\'s age is less than 18 months.
Check for any vaccines due and inform the caregiver of when to come back for MCV2.'

define "Client is due for MCV2":
  WHO."MCV1 was administered"
    and "Client's age is more than or equal to 18 months"
    and WHO."No live vaccine was administered in the last 4 weeks"
```

`Guidance` and `Has Guidance`, which the PlanDefinition reads, are the same `case` expression as WHO's. The national library is about 110 lines, and every line either reuses a WHO element or exists because the schedule changed. That is the point of WHO's element libraries: a country changes the rows that differ, and inherits the definitions of *MCV1 was administered* or *live vaccine in the last 4 weeks*, with all the care that went into them ([Part 5](../reading-a-dak-data-and-logic/)).

Why not edit WHO's library? Because it is WHO's. Its canonical URL, `http://smart.who.int/immunizations/Library/IMMZD2DTMeaslesOngoingTransmissionLogic`, means *WHO's ongoing-transmission logic, version 1.0.0*, everywhere. A changed copy under the same URL would make two different things claim one name. A new library, with a national URL, keeps both honest.

## Step 3: the Library and the PlanDefinition

In FSH, the Library says where the logic came from:

```fsh
Instance: NATD2DTMeaslesLogic
InstanceOf: Library
Title: "NAT.D2.DT.Measles logic"
Description: "The national measles decision logic: WHO's ongoing-transmission logic with MCV2 at 18 months."
Usage: #definition
* url = "https://healthdataguides.com/ig/national-immz/Library/NATD2DTMeaslesLogic"
* name = "NATD2DTMeaslesLogic"
* version = "0.1.0"
* status = #draft
* type = $libtype#logic-library
* relatedArtifact[+].type = #derived-from
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/Library/IMMZD2DTMeaslesOngoingTransmissionLogic|1.0.0"
* relatedArtifact[+].type = #depends-on
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/Library/IMMZD2DTMeaslesEncounterElements|1.0.0"
// The IG Publisher replaces this with the CQL in input/cql, translated to ELM.
* content[+].id = "ig-loader-NATD2DTMeaslesLogic.cql"
```

`content.id = "ig-loader-..."` is the convention WHO's IGs use: the IG Publisher finds the CQL file of that name in `input/cql`, translates it, and puts both the CQL and the ELM into the Library ([Part 11](../the-tooling/)).

The PlanDefinition has the same three actions as WHO's: propose a measles vaccine when MCV1 is due, propose one when MCV2 is due, and show the guidance. It points at the national library, and records what it was derived from:

```fsh
Instance: NATD2DTMeasles
InstanceOf: PlanDefinition
Title: "NAT.D2.DT.Measles"
Usage: #definition
* url = "https://healthdataguides.com/ig/national-immz/PlanDefinition/NATD2DTMeasles"
* name = "NATD2DTMeasles"
* status = #draft
* type = $pdtype#eca-rule
* relatedArtifact[+].type = #derived-from
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission|1.0.0"
* relatedArtifact[+].type = #citation
* relatedArtifact[=].citation = "National immunization schedule (example): MCV1 at 9 months, MCV2 at 18 months."
* library = Canonical(NATD2DTMeaslesLogic)

* action[+].title = "Determine if the client is due for MCV2, at 18 months."
* action[=].condition[+].kind = #applicability
* action[=].condition[=].expression.language = #text/cql-identifier
* action[=].condition[=].expression.expression = "Client is due for MCV2"
* action[=].definitionCanonical = "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTMR"
...
```

The actions still use WHO's ActivityDefinitions (`IMMZD2DTMR`, `IMMZD2DTCR`), unchanged. The two `relatedArtifact` entries are the traceability [Part 10](../country-adaptation/#traceability-why-it-matters-most-here) asks for: anyone reading the national PlanDefinition can see which WHO artifact it adapts and which national policy it follows.

WHO writes its PlanDefinitions with FSH **RuleSets** (`PlanDefMain`, `PlanDefMRAction`) that fill in these lines. RuleSets are part of an IG's FSH source, not of its package, so a national IG that depends on WHO's package cannot use them; it writes the rules out, as here, or copies the RuleSets into its own source.

Compile it:

```bash
cd examples/smart/adaptation/ig
sushi .
```

```text
| |      ValueSets     |    CodeSystems    |     Instances      | |
| |         0          |         0         |         2          | |
...                                            0 Errors      0 Warnings
```

SUSHI downloads WHO's package and its dependencies to resolve the WHO URLs the national IG refers to.

## Step 4: tests first

Before running anything, write down what the national logic must decide, patient by patient. WHO's seven measles test patients are the starting point, on 2025-11-12, the date WHO's tests use:

| Patient | Age | History | WHO decides | The country must decide |
|---|---|---|---|---|
| Measles08.1 | 6 months | none | not due for MCV1 (under 9 months) | same |
| Measles09.3 | 9 months | none | **due for MCV1** | same |
| Measles10.3 | 9 months | live vaccine 2 weeks ago | not due for MCV1 (live vaccine) | same |
| Measles11.2 | 12 months | MCV1 | not due for MCV2, under **15** months | not due for MCV2, under **18** months |
| Measles12.3 | 15 months | MCV1 | **due for MCV2** | not due for MCV2, under 18 months |
| Measles13.3 | 15 months | MCV1, live vaccine 2 weeks ago | not due for MCV2 (live vaccine) | not due for MCV2, under 18 months |
| Measles14.1 | 20 months | MCV1 and MCV2 | series complete | same |

Three of WHO's seven expectations change. Measles12.3 is the one that matters most: WHO's logic proposes a vaccine, the national logic must not. Measles13.3 changes more subtly: both say *not due*, but for different reasons, and the guidance tells the caregiver when to come back.

WHO's patients do not cover the national rule itself: nobody in them is 18 months old with one dose. So the tests add two, made from Measles12.3 and Measles13.3 by moving their birth dates 3 months earlier:

| Patient | Age | History | The country must decide |
|---|---|---|---|
| NAT18.1 | 18 months | MCV1 | **due for MCV2** |
| NAT18.2 | 18 months | MCV1, live vaccine 2 weeks ago | not due for MCV2 (live vaccine) |

Only the birth dates move, so NAT18.2 still had its live vaccine two weeks before the test date. Together, the nine patients reach every row of the national table.

The expectations go in `tests/expected.json`, one entry per patient: the first line of the guidance, and whether a measles vaccine is proposed:

```json
"Measles12.3": { "guidance": "Should not vaccinate client with MCV2 as client's age is less than 18 months.", "mcv": false },
"NAT18.1": { "guidance": "Should vaccinate client with MCV2 as client is within appropriate age range and no live vaccine administered in the past 4 weeks.", "mcv": true },
```

WHO's test bundles are under WHO's licence, so the repository does not copy them: `run.mjs` downloads them with the capstone's `fetch.mjs`, and makes the two national patients from them when it runs.

## Step 5: run both, and compare

```bash
(cd ../../cql && npm ci) && (cd ../capstone && node fetch.mjs)   # once
node run.mjs
```

`run.mjs` loads the national IG's compiled resources and CQL alongside WHO's package, then applies WHO's PlanDefinition and the national one to the same nine patients with the capstone's `apply.mjs`:

```text
ok   Measles08.1  same     WHO: Should not vaccinate client as client's age is less than 9 months.
                           national: Should not vaccinate client as client's age is less than 9 months.
ok   Measles09.3  same     WHO: MCV, Should vaccinate client with MCV1 as no measles doses were administere
                           national: MCV, Should vaccinate client with MCV1 as no measles doses were administere
ok   Measles10.3  same     WHO: Should not vaccinate client with MCV1 as live vaccine was administered
                           national: Should not vaccinate client with MCV1 as live vaccine was administered
ok   Measles11.2  CHANGED  WHO: Should not vaccinate client with MCV2 as client's age is less than 15
                           national: Should not vaccinate client with MCV2 as client's age is less than 18
ok   Measles12.3  CHANGED  WHO: MCV, Should vaccinate client with MCV2 as client is within appropriate age
                           national: Should not vaccinate client with MCV2 as client's age is less than 18
ok   Measles13.3  CHANGED  WHO: Should not vaccinate client with MCV2 as live vaccine was administered
                           national: Should not vaccinate client with MCV2 as client's age is less than 18
ok   Measles14.1  same     WHO: Measles primary series is complete. Two measles primary series doses w
                           national: Measles primary series is complete. Two measles primary series doses w
ok   NAT18.1      same     WHO: MCV, Should vaccinate client with MCV2 as client is within appropriate age
                           national: MCV, Should vaccinate client with MCV2 as client is within appropriate age
ok   NAT18.2      same     WHO: Should not vaccinate client with MCV2 as live vaccine was administered
                           national: Should not vaccinate client with MCV2 as live vaccine was administered

All national expectations pass.
```

`ok` means the national result is what `expected.json` says. `CHANGED` marks where the national logic disagrees with WHO's, which is a review list as much as a test result: every `CHANGED` line should trace to the national policy, and no other line should change. The two national patients come out `same` because at 18 months both schedules agree.

Running WHO's logic beside the national one is cheap, and catches a mistake that national tests alone miss: a change that leaks into rows it should not touch. If the national library had misspelt one of WHO's inputs for MCV1, the MCV1 patients would show `CHANGED` and fail.

## What a real adaptation adds

- **The DAK first.** Change the national DAK's decision table and guidance before the CQL, and cite the national policy, so that people who do not read CQL can review the change ([Part 10](../country-adaptation/#a-small-worked-example)).
- **The rest of the measles content.** The scheduling table (when the next dose is due) needs the same change, and so may the indicators: an MCV2 coverage indicator counts children by age, and its age group must follow the schedule.
- **National terminology.** Local vaccine product codes, mapped to WHO's value sets by composition rather than copies ([Part 10](../country-adaptation/#what-countries-change)).
- **The full build.** Run the IG Publisher, which translates the CQL into the Library and checks every artifact, and review the QA report ([Part 11](../the-tooling/#building-an-ig-yourself)).
- **Governance and versions.** Publish through the country's HL7 affiliate or health ministry, version the national IG separately from WHO's, and plan each move to a new WHO release as a change with its own test run.

## Things to try

1. Change the two national ages back to 15 (`< 15` and `>= 15`), leave the guidance text alone, and run the tests. Measles12.3 and Measles13.3 fail. Measles11.2 still passes: the logic now decides at 15 months, but its guidance text still says *less than 18 months*, which is what its expectation checks. Add a patient at 16 months, and the mistake is caught. Tests are only as good as the patients near each boundary.
2. Adapt the low-transmission table (`IMMZD2DTMeaslesLowTransmission`, MCV1 at 12 months) the same way, with its own tests.
3. Add a third national patient at exactly 17 months and 30 days, and check which side of the boundary it falls on. `AgeInMonthsAt` counts whole calendar months ([Part 12](../implementing-l3-in-software/#common-pitfalls)).

## Sources

- WHO, *SMART Guidelines immunizations IG*, version 1.0.0: `IMMZ.D2.DT.Measles.Ongoing transmission`, its PlanDefinition, logic and element libraries, and the measles test bundles and Karate test ([smart.who.int/immunizations](https://smart.who.int/immunizations/); source at [github.com/WorldHealthOrganization/smart-immunizations](https://github.com/WorldHealthOrganization/smart-immunizations), tag `v1.0.0`). Content under CC BY-NC-SA 3.0 IGO, downloaded at run time and not copied into this repository.
- WHO, *Recommendations for routine immunization: summary tables*, as cited by the measles PlanDefinition's rationale (MCV2 at 15–18 months in countries with ongoing transmission).
- WHO, *SMART Guidelines starter kit*: adaptation and versioning SOPs ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)).
- HL7, *FHIR Shorthand* 3.0.0 ([hl7.org/fhir/uv/shorthand](https://hl7.org/fhir/uv/shorthand/)); SUSHI 3.21.1.
- The national adaptation in `examples/smart/adaptation/`, run with the capstone's `apply.mjs` and the CQL reference translator and `cql-execution`, December 2026.

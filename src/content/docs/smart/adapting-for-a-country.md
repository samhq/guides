---
title: "Adapting WHO's logic for a country"
description: "Build a national adaptation of WHO's measles logic: an IG that depends on WHO's, a library and PlanDefinition that change the MCV2 age, and tests that run WHO's patients through both."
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
│   ├── ig.ini                        the template, for the IG Publisher's full build
│   └── input/
│       ├── cql/NATD2DTMeaslesLogic.cql   the national logic
│       ├── fsh/measles.fsh              the Library and the PlanDefinition
│       └── pagecontent/index.md
├── tests/expected.json               what the national logic must decide, patient by patient
├── patients.mjs                      makes the two national test patients from WHO's
├── run.mjs                           runs WHO's decision and the national one, and checks
└── hapi.mjs                          runs the national plan on a HAPI FHIR server, and checks
```

Every push compiles the national IG and runs both checks.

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

# The WHO IG this adaptation builds on, at a fixed version, and the IGs that
# define the profiles its PlanDefinition claims (Step 3).
dependencies:
  smart.who.int.immunizations: 1.0.0
  smart.who.int.base: 1.0.0
  hl7.fhir.uv.cpg: 2.0.0
  hl7.fhir.uv.crmi: 1.0.0
  hl7.fhir.uv.extensions.r4: 5.1.0
```

Everything the country does not change stays WHO's, with WHO's canonical URLs: the measles value sets, the element libraries, the ActivityDefinitions, the profiles. The other four dependencies are ones WHO's IG itself builds on: SMART Base; the HL7 Clinical Practice Guidelines (CPG) and Canonical Resource Management Infrastructure (CRMI) IGs, whose profiles the national PlanDefinition claims; and the FHIR extensions pack, for one extension it uses. A real national IG would also use WHO's IG template ([Part 10](../country-adaptation/#how-an-adapted-ig-is-built)). This one's `ig.ini` names HL7's base template, `fhir2.base.template` version 1.1.1, for the IG Publisher's [full build](#what-a-real-adaptation-adds); the labs need only SUSHI. The FHIR guide covers writing an IG from an empty folder ([FHIR guide, Part 12](../../fhir/writing-an-ig/)).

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

`Guidance` and `Has Guidance`, which the PlanDefinition reads, are the same `case` expression as WHO's. The national library is about 120 lines, and every line either reuses a WHO element or exists because the schedule changed. That is the point of WHO's element libraries: a country changes the rows that differ, and inherits the definitions of *MCV1 was administered* or *live vaccine in the last 4 weeks*, with all the care that went into them ([Part 5](../reading-a-dak-data-and-logic/)).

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

`content.id = "ig-loader-..."` is the convention WHO's IGs use: with the IG parameter `path-binary` set to `input/cql` in `sushi-config.yaml`, as here, the IG Publisher finds the CQL file of that name, puts it into the Library, and translates it to ELM ([Part 11](../the-tooling/)). For this IG the translation fails, as the [full build](#what-a-real-adaptation-adds) below shows, so the built Library carries the CQL without ELM. The labs do not depend on it: `run.mjs` and HAPI translate the CQL themselves.

The PlanDefinition has the same three actions as WHO's: propose a measles vaccine when MCV1 is due, propose one when MCV2 is due, and show the guidance. It points at the national library, and records what it was derived from:

```fsh
Instance: NATD2DTMeasles
InstanceOf: PlanDefinition
Title: "NAT.D2.DT.Measles"
Usage: #definition
* meta.profile[+] = "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-recommendationdefinition"
* meta.profile[+] = "http://hl7.org/fhir/uv/crmi/StructureDefinition/crmi-shareableplandefinition"
* meta.profile[+] = "http://hl7.org/fhir/uv/crmi/StructureDefinition/crmi-publishableplandefinition"
* extension[+].url = "http://hl7.org/fhir/StructureDefinition/cqf-knowledgeCapability"
* extension[=].valueCode = #computable
* extension[+].url = "http://hl7.org/fhir/StructureDefinition/cqf-knowledgeCapability"
* extension[=].valueCode = #shareable
* extension[+].url = "http://hl7.org/fhir/StructureDefinition/cqf-knowledgeCapability"
* extension[=].valueCode = #publishable
* url = "https://healthdataguides.com/ig/national-immz/PlanDefinition/NATD2DTMeasles"
* name = "NATD2DTMeasles"
* status = #draft
* type = $pdtype#eca-rule
* relatedArtifact[+].type = #derived-from
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission|1.0.0"
* relatedArtifact[+].type = #citation
* relatedArtifact[=].citation = "National immunization schedule (example): MCV1 at 9 months, MCV2 at 18 months."
* library = Canonical(NATD2DTMeaslesLogic)

...
* action[+].title = "Determine if the client is due for MCV2, at 18 months."
* action[=].condition[+].kind = #applicability
* action[=].condition[=].expression.language = #text/cql-identifier
* action[=].condition[=].expression.expression = "Client is due for MCV2"
* action[=].definitionCanonical = "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTMR"
* action[=].dynamicValue[+].path = "status"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "'draft'"
...
```

The profiles are the ones WHO's decision tables declare: a CPG *recommendation definition*, shareable and publishable under CRMI ([Part 7](../decision-support/)). The **knowledge capability** lines say what the artifact is fit for. Here the national plan deliberately differs from WHO's. WHO's PlanDefinitions state `computable` with `cpg-knowledgeCapability`, an extension from CPG 1.0.0 that CPG 2.0.0, the version WHO's IG depends on, no longer defines. Its replacement is `cqf-knowledgeCapability` from the FHIR extensions pack, which WHO's own Libraries already use, and the CRMI rules behind the 573 `pub-1` and `shr-1` errors in WHO's build ([Part 11](../the-tooling/#reading-the-qa-report)) ask an artifact that states capabilities to include `shareable` and `publishable`. So the national plan uses the current extension with all three values, and the IG adds the extensions pack to its dependencies. When you adapt, copy WHO's meaning, not its slips. The actions still use WHO's ActivityDefinitions (`IMMZD2DTMR`, `IMMZD2DTCR`), unchanged, and carry over every **dynamic value** WHO's plan sets: `status`, `intent` and `medication` on the vaccine proposals, and the status, text, category and priority of the guidance. Leave one out and the requests come out differently from WHO's, which an engine such as HAPI shows at once (Step 6). The two `relatedArtifact` entries are the traceability [Part 10](../country-adaptation/#traceability-why-it-matters-most-here) asks for: anyone reading the national PlanDefinition can see which WHO artifact it adapts and which national policy it follows.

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

From `examples/smart/adaptation` (after Step 3, `cd ..` from `ig`):

```bash
(cd ../capstone && node fetch.mjs)   # once: WHO's package and test patients
node run.mjs
```

Outside the workbench, also run `(cd ../../cql && npm ci)` once, for the CQL translator and engine.

`run.mjs` loads the national IG's compiled resources and CQL alongside WHO's package, then applies WHO's PlanDefinition and the national one to the same nine patients with the capstone's `apply.mjs`:

<!-- check-output dir=examples/smart/adaptation run="node run.mjs 2>/dev/null" -->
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

## Step 6: the same plan on a real engine

`run.mjs` uses the capstone's small engine. `hapi.mjs` loads the same content into the HAPI FHIR server from [Part 13](../capstone/#step-8-the-same-on-a-real-engine): WHO's libraries, value sets, code systems and ActivityDefinitions from the package, then the national Library (with its CQL attached, so HAPI translates it) and the national PlanDefinition, and all nine patients. It calls `$apply` on the national plan for each patient and compares HAPI's requests with `apply.mjs`'s, including each request's `status`.

In the workbench the `smart` profile runs the server; elsewhere, start it as [Part 13](../capstone/#step-8-the-same-on-a-real-engine) shows. From `examples/smart/adaptation`, after Step 3's SUSHI run:

```bash
node hapi.mjs
```

<!-- check-output dir=examples/smart/adaptation run="node hapi.mjs 2>/dev/null" -->
```text
loaded 480 WHO knowledge resources and the national Library and PlanDefinition
ok   Measles08.1  CommunicationRequest(active, "Should not vaccinate client as client's age is les…")
ok   Measles09.3  MedicationRequest(DE9, draft), CommunicationRequest(active, "Should vaccinate client with MCV1 as no measles do…")
ok   Measles10.3  CommunicationRequest(active, "Should not vaccinate client with MCV1 as live vacc…")
ok   Measles11.2  CommunicationRequest(active, "Should not vaccinate client with MCV2 as client's …")
ok   Measles12.3  CommunicationRequest(active, "Should not vaccinate client with MCV2 as client's …")
ok   Measles13.3  CommunicationRequest(active, "Should not vaccinate client with MCV2 as client's …")
ok   Measles14.1  CommunicationRequest(active, "Measles primary series is complete. Two measles pr…")
ok   NAT18.1      MedicationRequest(DE9, draft), CommunicationRequest(active, "Should vaccinate client with MCV2 as client is wit…")
ok   NAT18.2      CommunicationRequest(active, "Should not vaccinate client with MCV2 as live vacc…")

HAPI makes the same national decisions as apply.mjs, with the same request statuses.
```

Each line shows the requests with their status: the vaccine proposal is a `draft` MedicationRequest, for the health worker to confirm, and the guidance is an `active` CommunicationRequest, to show now. Those statuses come from the plan's dynamic values, which is why Step 3 copies all of WHO's. When it finishes it deletes the two national patients again, so the capstone's indicator check in Part 13 still counts seven children. The site's CI runs `hapi.mjs` on every change, after `run.mjs`.

Two engines agreeing is stronger evidence than one engine passing: `run.mjs` checks the decisions against the national expectations, and `hapi.mjs` checks that a production engine reads the national content the same way. A national programme would run its tests on the engine it deploys.

## What a real adaptation adds

- **The DAK first.** Change the national DAK's decision table and guidance before the CQL, and cite the national policy, so that people who do not read CQL can review the change ([Part 10](../country-adaptation/#a-small-worked-example)).
- **The rest of the measles content.** The scheduling table (when the next dose is due) needs the same change, and so may the indicators: an MCV2 coverage indicator counts children by age, and its age group must follow the schedule.
- **National terminology.** Local vaccine product codes, mapped to WHO's value sets by composition rather than copies ([Part 10](../country-adaptation/#what-countries-change)).
- **The full build.** Run the IG Publisher, which renders the site, puts the CQL into the Library and translates it, checks every artifact and writes a QA report ([Part 11](../the-tooling/#building-an-ig-yourself)). In `ig`, after `sushi .`, that is `publisher -ig .`. On this IG it ran in between one and a half and three minutes in the workbench, over several runs (IG Publisher 3.0.11, 26 December 2026), wrote the site to `ig/output/`, and reported 28 errors. Fourteen are the CQL: the translator inside the publisher does not find the WHO libraries that the national one includes (`Could not load source for library IMMZEncounterElements`), so the Library gets no ELM. The publisher's log sums these up as `Translation failed with (13) errors`; the QA report lists the thirteen and one more line, `CQL Processing failed with (13) errors`. Thirteen follow from that, in the PlanDefinition's generated page: links to expressions that were never translated. The last says the file of suppressed messages, `input/ignoreWarnings.txt`, does not exist. The publisher did not report the licence identifier `CC-BY-NC-SA-3.0-IGO`. Getting the publisher to translate a library that includes another package's CQL is a task of its own, which this guide leaves out; review the QA report of every build all the same. The build also writes `output/`, `temp/`, `input-cache/`, `template/`, `translations/` and `Requirements-fromNarrative.json` into `ig`, all ignored by git, and installs the built package, as `healthdataguides.example.immz#dev`, in the FHIR package cache in your home folder (`~/.fhir/packages`).
- **Governance and versions.** Publish through the country's HL7 affiliate or health ministry, version the national IG separately from WHO's, and plan each move to a new WHO release as a change with its own test run.

## Cleaning up

When you have finished the guide, including this part's Things to try below, everything the labs wrote can go. Git ignores all of it, and the labs download or rebuild what they need when you run them again. The folders, from the root of the guides repository, with their sizes after a run of the labs on 26 December 2026:

- `smart-work/`: WHO's clone, the package unpacked in Part 6 and the packages compared in Part 10, about 270 MB; after Part 11's full build, which writes `output/`, `temp/` and other files into the clone, over 2 GB.
- `examples/smart/capstone/who/`: WHO's package and test patients, from `fetch.mjs`, 57 MB.
- `examples/smart/capture/out/`: Part 9's responses, bundles and logs, under 1 MB.
- `examples/smart/adaptation/ig/fsh-generated/`: SUSHI's output, under 1 MB. If you ran the full build, also `output/`, `temp/`, `input-cache/`, `template/`, `translations/` and `Requirements-fromNarrative.json` in the same folder, about 125 MB together.

Outside the repository, SUSHI, the validator and the IG Publisher keep the FHIR packages they download in `~/.fhir/packages` in your home folder, and the publisher records the templates you trusted in `~/.fhir/fhir-settings.json` ([Part 11](../the-tooling/#step-2-build-the-ig)). Other guides' labs use the same cache. Deleting `~/.fhir/packages` is safe, since the tools download what they need again, but it makes the next build slow; the folder `healthdataguides.example.immz#dev` in it is the national IG's own build and can go on its own. In the workbench these files are inside the tools container, and go with it.

The HAPI FHIR server still holds WHO's content and the seven test patients. In the workbench, stop the `smart` profile and delete its data, from the repository's `workbench` folder:

```bash
docker compose --profile smart down -v
```

Outside the workbench, `docker rm -f hapi` removes the server you started in [Part 13](../capstone/#step-8-the-same-on-a-real-engine).

## Things to try

Each of these edits a file in `examples/smart/adaptation`. Undo with `git checkout <file>` afterwards; after editing the FSH, also run `sushi .` in `ig` again.

1. **Break the boundary.** In `ig/input/cql/NATD2DTMeaslesLogic.cql`, change the two national ages back to 15 (`< 18` to `< 15`, and `>= 18` to `>= 15`), leave the guidance text alone, and run `node run.mjs`. Which tests fail, and does every test that passes deserve to?

   <details><summary>What you should see</summary>

   `FAIL Measles12.3` and `FAIL Measles13.3`, and `2 failure(s)`: the logic now decides at 15 months, like WHO's. Measles11.2 still passes, for the wrong reason. At 12 months it is under both ages, so the logic takes the "not due" row, whose guidance text still says *less than 18 months*, and the text is what its expectation checks. NAT18.1 and NAT18.2 pass too, because at 18 months both ages give the same answer. Nothing tests a child between 15 and 18 months; exercise 2 adds one.

   </details>

2. **Test the day before the boundary.** Add a patient one day short of 18 months. In `run.mjs`, import `bornOn` as well as `olderCopy` from `./patients.mjs`, and add `bornOn(find("Measles12.3"), "NAT17.30", "2024-05-13")` to the `bundles` list. Decide what the national logic should say for this child on 2025-11-12, add it to `tests/expected.json`, and run `node run.mjs`. Then repeat exercise 1 with this patient in place.

   <details><summary>What you should see</summary>

   The child is 17 months and 30 days old. `AgeInMonthsAt` counts whole calendar months ([Part 12](../implementing-l3-in-software/#common-pitfalls)), so the age is 17 and the answer is *not due*: `"NAT17.30": { "guidance": "Should not vaccinate client with MCV2 as client's age is less than 18 months.", "mcv": false }`. The run prints `ok   NAT17.30     CHANGED`, because WHO's logic would vaccinate. With the ages broken as in exercise 1, it prints `FAIL NAT17.30`, and the national logic proposes MCV2: the new patient catches the mistake. Tests are only as good as the patients near each boundary.

   </details>

3. **Drop a dynamic value.** In `ig/input/fsh/measles.fsh`, delete the three lines that set `status` to `'draft'` in the action titled *Determine if the client is due for MCV2, at 18 months.* (the second action; the first, for MCV1, has the same three lines), run `sushi .` in `ig`, then `node run.mjs` and `node hapi.mjs`.

   <details><summary>What you should see</summary>

   `run.mjs` still prints `All national expectations pass.`: it checks the guidance and whether a vaccine is proposed, not the request's status. `hapi.mjs` prints `FAIL NAT18.1` with `MedicationRequest(DE9, active)` from HAPI against `MedicationRequest(DE9, draft)` from `apply.mjs`, and exits with `1 difference(s) between HAPI and apply.mjs`. Without the dynamic value, HAPI marks the proposal active, which reads as an order rather than a suggestion for the health worker to confirm; `apply.mjs` makes every request a draft unless told otherwise. Engines fill gaps differently, so copy every dynamic value and compare more than the decision.

   </details>

## Sources

- WHO, *SMART Guidelines immunizations IG*, version 1.0.0: `IMMZ.D2.DT.Measles.Ongoing transmission`, its PlanDefinition, logic and element libraries, and the measles test bundles and Karate test ([smart.who.int/immunisations](https://smart.who.int/immunizations/); source at [github.com/WorldHealthOrganization/smart-immunisations](https://github.com/WorldHealthOrganization/smart-immunizations), tag `v1.0.0`). Content under CC BY-NC-SA 3.0 IGO, downloaded at run time and not copied into this repository.
- WHO, *Recommendations for routine immunization: summary tables*, as cited by the measles PlanDefinition's rationale (MCV2 at 15–18 months in countries with ongoing transmission).
- WHO, *SMART Guidelines starter kit*: adaptation and versioning SOPs ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)).
- HL7, *FHIR Shorthand* 3.0.0 ([hl7.org/fhir/uv/shorthand](https://hl7.org/fhir/uv/shorthand/)); SUSHI 3.21.1.
- HL7, *Clinical Practice Guidelines* IG 2.0.0 ([hl7.org/fhir/uv/cpg](https://hl7.org/fhir/uv/cpg/)) and *Canonical Resource Management Infrastructure* IG 1.0.0 ([hl7.org/fhir/uv/crmi](https://hl7.org/fhir/uv/crmi/)): the profiles the national PlanDefinition claims.
- HL7 IG Publisher 3.0.11 ([github.com/HL7/fhir-ig-publisher](https://github.com/HL7/fhir-ig-publisher)) with the template `fhir2.base.template` 1.1.1 from the FHIR package registry: the full build of the national IG in the workbench, 26 December 2026, and its QA report and log.
- HAPI FHIR server `hapiproject/hapi:v9.0.0-1` with clinical reasoning, as in [Part 13](../capstone/#step-8-the-same-on-a-real-engine).
- The national adaptation in `examples/smart/adaptation/`, run with the capstone's `apply.mjs` and the CQL reference translator and `cql-execution`, and on HAPI FHIR, December 2026.

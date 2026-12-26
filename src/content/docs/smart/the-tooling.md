---
title: "The tooling"
description: "How SMART Guidelines IGs are authored and published: the IG Publisher, SUSHI, the CQF tooling, the starter kit and its SOPs, where published IGs live, and how to build an IG on your own machine."
sidebar:
  order: 11
  label: "11. The tooling"
---

You do not need to author IGs to use them, but knowing how they are built explains much of what you see: why the source is in FSH, why each IG has three web addresses, why a resource's version matches the IG's. This part covers the tools, the starter kit that standardises their use, where the results are published, and how to build an IG yourself.

## The toolchain

```mermaid
flowchart LR
  FSH["FSH source<br/>input/fsh/"] --> SUSHI["SUSHI"]
  CQL["CQL source<br/>input/cql/"] --> PUB
  XLS["DAK spreadsheets"] -. "CQF tooling<br/>(some IGs)" .-> FSH
  SUSHI --> JSON["FHIR JSON<br/>fsh-generated/"]
  JSON --> PUB["IG Publisher"]
  PAGES["Narrative pages<br/>input/pagecontent/"] --> PUB
  PUB --> SITE["Website + package.tgz<br/>output/"]
```

- **SUSHI** compiles FSH into FHIR JSON. It is a Node.js tool (`npm install -g fsh-sushi`), configured by `sushi-config.yaml`, which holds the IG's id, canonical URL, version, dependencies and page tree.
- **The IG Publisher** is HL7's Java tool that builds an IG: it loads the resources and their dependencies, validates everything, translates CQL into ELM and embeds it in the `Library` resources, renders the narrative pages through a **template**, and writes the website and the package. Its report, `qa.html`, lists every error and warning found during the build.
- **Jekyll**, a Ruby static site generator, is used by the IG Publisher to render the pages, as the last step of a build.
- **The CQF tooling**, from the CQF (Clinical Quality Framework) community, adds knowledge-artifact steps. Some SMART repositories use it to generate L3 content from the DAK spreadsheets: the ANC repository, for instance, has scripts `_processDecisionTables.sh` and `_processDataDictionary.sh` that turn the spreadsheets into PlanDefinitions, libraries and data elements. The immunizations IG instead writes FSH and CQL directly.

WHO IGs build with the WHO template, `who.template.root`, which is why they share a menu and look.

## The starter kit and its SOPs

The **SMART Guidelines Starter Kit** is WHO's guide for authors. It is itself published as an IG ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)), version 2.0.0 when this guide was checked (December 2026), and is a set of standard operating procedures (SOPs):

| Section | What it covers |
|---|---|
| **IG setup** | GitHub repositories, setup, configuration, publication |
| **L2 authoring** | Authoring a DAK, the L2 templates, an FAQ |
| **L3 authoring** | Governance, narrative content, conventions, and one SOP per artifact type: personas, scenarios, processes, logical models, value sets, code systems, concept maps, profiles, decision tables, indicators, libraries, CQL, forms, structure maps, testing, requirements, examples; plus versioning and ArchiMate diagrams (ArchiMate is a diagram and modelling language published by The Open Group) |
| **Validating IG** | The QA check |

Some rules from the SOPs that explain what you see in published IGs:

- **New IGs start from a template repository**, [smart-ig-empty](https://github.com/WorldHealthOrganization/smart-ig-empty), with its build scripts and GitHub workflow. That is why every SMART repository has the same `_genonce.sh`, `_updatePublisher.sh` and folder layout.
- **Naming.** WHO IGs have a canonical URL `http://smart.who.int/<code>` and a package id `smart.who.int.<code>`: `smart.who.int.immunizations`, `smart.who.int.anc`, `smart.who.int.hiv`.
- **Versioning** follows semantic versioning ([Part 10](../country-adaptation/#versioning)), and the IG's version is stamped on every resource it contains.
- **Common governance.** Some artifacts are maintained across guidelines rather than inside one: shared code systems, value sets and libraries. SMART Base is the main home for them.

## Where published IGs live

A SMART IG has several addresses, each for a different purpose:

| Where | What | Example |
|---|---|---|
| `smart.who.int/<code>` | The **published** releases, with a version history | [smart.who.int/immunizations](https://smart.who.int/immunizations/) (1.0.0) |
| GitHub Pages | The **continuous build** of every commit, per branch | `worldhealthorganization.github.io/smart-immunizations` |
| `build.fhir.org/ig/WorldHealthOrganization/<repo>` | HL7's continuous build, which registries and tools watch | [build.fhir.org/ig/WorldHealthOrganization/smart-anc](https://build.fhir.org/ig/WorldHealthOrganization/smart-anc/), the antenatal care IG, which has no release yet |
| `packages.fhir.org` | The **package registry**, where software gets released packages | `smart.who.int.immunizations#1.0.0` |
| GitHub | The **source** | [github.com/WorldHealthOrganization/smart-immunizations](https://github.com/WorldHealthOrganization/smart-immunizations) |

Use a published release for anything you build on. The continuous builds change with every commit, and say so on every page. Each IG's `package-list.json` lists its releases; for immunizations it shows the continuous build and the 1.0.0 release of 2 October 2026.

## Building an IG yourself

Building an IG locally is the best way to understand it, and the only way to check your own changes. This section builds WHO's immunizations IG as it is; to learn FSH and the build by writing a small IG from an empty folder, see [Writing an IG from scratch](../../fhir/writing-an-ig/) in the FHIR guide. The workbench has everything; outside it you need:

- **Java 17 or later**, for the IG Publisher, with about 4 GB of memory for it;
- **Node.js** and SUSHI (`npm install -g fsh-sushi`);
- **Ruby and Jekyll** (`gem install jekyll`), for the last step, which renders the pages;
- network access to the FHIR package registry, to download dependencies, and ideally to the terminology server `tx.fhir.org`;
- about 6 GB of memory for Docker if you use the workbench, 2 GB of disk, and patience.

### Step 1: compile the FSH

Work in the clone of WHO's repository from [the guide's first page](../#setting-up), in `smart-work/`, which git ignores. From the root of the guides repository:

```bash
cd smart-work/smart-immunizations
sushi .
```

If you do not have the clone yet, make it first with `mkdir -p smart-work && cd smart-work && git clone --depth 1 --branch v1.0.0 https://github.com/WorldHealthOrganization/smart-immunizations.git`.

```text
info  Converted 510 FHIR instances.
info  Exported 731 FHIR resources as JSON.
...
| |    Profiles   |  Extensions  |   Logicals   |   Resources   | |
| |       5       |      8       |      10      |       0       | |
| |      ValueSets     |    CodeSystems    |     Instances      | |
| |        192         |         6         |        510         | |
...                                                  0 Errors       1 Warning
```

This was SUSHI 3.21.1, in about a minute. The counts per kind match the published package in [Part 6](../reading-an-l3-ig/#getting-the-package): the FSH you cloned is the IG you read. The totals differ only in bookkeeping: SUSHI's 731 includes the 36 examples, which the package keeps in a separate folder, and leaves out the 16 StructureMaps (written in FML, not FSH) and the ImplementationGuide resource, which SUSHI generates separately (`Generated ImplementationGuide-smart.who.int.immunizations.json` in its log). 731 − 36 + 16 + 1 = 712, the number of resources in the package. The resources are in `fsh-generated/resources/`.

### Step 2: build the IG

Keep the publisher version as fixed as the dependency versions. The workbench has IG Publisher 3.0.11 as the `publisher` command, with 4 GB of memory for Java:

```bash
publisher -ig . -trust-template fhir.base.template
```

Outside the workbench, download that exact version (`publisher.jar` from the [3.0.11 release](https://github.com/HL7/fhir-ig-publisher/releases/tag/3.0.11)) and run `java -Xmx4g -jar publisher.jar -ig . -trust-template fhir.base.template`. The repository's own scripts do the same job, but `_updatePublisher.sh` always fetches the newest publisher, and `_genonce.sh` runs Java with its default memory, a quarter of the machine's, which ran out (`OutOfMemoryError: Java heap space`) after nine minutes on an 8 GB machine.

What happened when this guide built 1.0.0 this way in the workbench, on 24 December 2026, on a two-core machine:

- **The first run without the option stopped at once.** WHO's template builds on HL7's base template, `fhir.base.template`, which runs build scripts, and the publisher refuses to run a template's scripts until you say you trust it; `-trust-template fhir.base.template` does, and the answer is recorded in `~/.fhir/fhir-settings.json`. The publisher also warns that this template “is no longer considered secure to use”, pointing to a [security notice](https://www.fhir.org/guides/security-notices/2026-03-npm-dependencies.html) of 17 March 2026. The notice is about someone publishing a malicious package under the same name on npmjs.com, which the ordinary `npm` client could then install and run; the FHIR tools (the IG Publisher, the validator and SUSHI) fetch packages from the FHIR package servers and are not affected. The notice asks IG authors to move to `fhir2.base.template`, and warns that the publisher will one day refuse to build IGs that still depend on the old one. So: building WHO's release this way is acceptable today, preferably inside the workbench container, and a new IG of yours should use the newer template.
- **The build took 8 minutes 39 seconds** and used at most 3.3 GB of memory (it ran with `PUBLISHER_JAVA_OPTS=-Xmx5g` set, to leave room; that variable changes the wrapper's 4 GB): loading the IG and its dependencies, translating the CQL, validating every resource, rendering the pages with Jekyll, and checking the links.
- **All 279 CQL libraries translated, but for 139 of them ELM generation then failed** with “Unknown FHIRTypes code 'Any'”: the logic library behind every decision table and schedule, including the measles one. The released package has ELM for every library, so the publisher that built the release in October handled them and 3.0.11 does not. We have not found a newer version that does. Until one does, a rebuilt package lacks usable ELM for the decision logic: use the released package for anything you run, as the capstone does, and keep rebuilding for checking your changes.
- **The site and the QA report were written**, `output/index.html` and `output/qa.html`, with the package at `output/package.tgz`. The QA summary: **1,296 errors, 13,563 warnings, 7,338 hints and 302 broken links**. WHO's own build of the release, on 2 October 2026, reported 1,300 errors and 3,309 warnings; the extra warnings come from the newer publisher's stricter checks.

For changes to FSH alone, Step 1 is usually enough. Run the full build before you share anything. The site's CI does not run this build, because of its time and memory; it was run by hand, on 24 December 2026.

### Reading the QA report

Every IG build has warnings, and published SMART IGs are no exception: 1,296 errors in a released WHO IG does not mean 1,296 bugs that matter to you. Look at errors first, then at warnings about the things you changed. In this build the errors fall into a few groups, most common first:

| Errors | What they are |
|---|---|
| 294 and 279 | Two CRMI constraints, `pub-1` and `shr-1`: if an artifact states knowledge capabilities with the `cqf-knowledgeCapability` extension, they must include `publishable` and `shareable`. WHO's 279 Libraries and 15 StructureDefinitions state only `computable`. (WHO's PlanDefinitions escape these checks only because they use an older extension, `cpg-knowledgeCapability`, that CPG 2.0.0 no longer defines: [Part 14](../adapting-for-a-country/#step-3-the-library-and-the-plandefinition)) |
| 138 and 138 | Invalid and empty hyperlinks in generated narrative |
| 131 and 108 | Links in the logical models' mapping pages that cannot be resolved |
| 61 | “The target parameter 'field' was not found” in the data-capture StructureMaps of Part 9: a rule passes a variable that the map does not declare |

None of these stops the content from working, as the capstone shows. The categories worth understanding in your own builds: unresolved references (a canonical that cannot be found, often a missing dependency), terminology errors (a code not in its value set), invalid FHIRPath or CQL, and broken links in pages. The starter kit's *QA Check* page describes the checks WHO applies. Compare your QA report with the previous build's, so a new error stands out among the old ones.

## Things to try

Both work in `smart-work/smart-immunizations`, after Step 1.

1. Count what SUSHI wrote: `ls fsh-generated/resources | wc -l`. Why is it not 731?

   <details><summary>What you should see</summary>

   `732`. SUSHI's 731 counts the resources converted from FSH; it also generates the ImplementationGuide resource, as its log says (`Generated ImplementationGuide-smart.who.int.immunizations.json`), and writes it to the same folder.

   </details>

2. Break an alias and see how SUSHI reports it. In `input/fsh/valuesets/IMMZ.Z.LiveAttenuated.fsh`, change `$ATC` to `$ATX` on the line for `#J07BD01`, and run `sushi .` again. Undo with `git checkout input/fsh/valuesets/IMMZ.Z.LiveAttenuated.fsh`.

   <details><summary>What you should see</summary>

   Three errors, among them `Cannot find definition for Instance: $ATX. Skipping rule.` and `Resolved value "$ATX" is not a valid URI.`, and the summary `3 Errors 1 Warning`. SUSHI still writes 731 files, one fewer than before, so a script that only checks for output would miss the problem. Its exit status is the number of errors, here 3, so a CI job that runs `sushi .` fails, as it would for the national IG in [Part 14](../adapting-for-a-country/).

   </details>

## Sources

- The Open Group, *About the ArchiMate Modeling Language* ([opengroup.org](https://www.opengroup.org/archimate-forum/archimate-overview)).
- SMART Guidelines Starter Kit, *IG Setup*, *GitHub Setup*, *Configuration*, *Publication*, *Versioning*, *Governance* and *QA Check* SOPs ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)); source in [smart-ig-starter-kit](https://github.com/WorldHealthOrganization/smart-ig-starter-kit).
- WHO template repository [smart-ig-empty](https://github.com/WorldHealthOrganization/smart-ig-empty).
- Immunizations IG source, tag `v1.0.0`: `ig.ini`, `sushi-config.yaml`, `_genonce.sh`, `_updatePublisher.sh`; and `package-list.json` on [smart.who.int/immunizations](https://smart.who.int/immunizations/package-list.json).
- ANC IG source: `_processDecisionTables.sh`, `_processDataDictionary.sh` ([github.com/WorldHealthOrganization/smart-anc](https://github.com/WorldHealthOrganization/smart-anc)).
- HL7 IG Publisher ([github.com/HL7/fhir-ig-publisher](https://github.com/HL7/fhir-ig-publisher)), version 3.0.11, and its documentation ([confluence.hl7.org](https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation)).
- HL7 FHIR Foundation, *Potential Exploit: NPM Package Dependencies*, security notice of 17 March 2026 ([fhir.org](https://www.fhir.org/guides/security-notices/2026-03-npm-dependencies.html)).
- The build of the immunizations IG 1.0.0 in the workbench on 24 December 2026, with SUSHI 3.21.1, IG Publisher 3.0.11 and Jekyll 4.3.2 (the version in that local image; the workbench's Dockerfile pins 4.4.1), and the release's own QA summary (`qa.json` on smart.who.int).
- SUSHI and FHIR Shorthand ([fshschool.org](https://fshschool.org/)).
- CQF tooling ([github.com/cqframework/cqf-tooling](https://github.com/cqframework/cqf-tooling)).

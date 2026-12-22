---
title: "The tooling"
description: "How SMART Guidelines IGs are authored and published: the IG Publisher, SUSHI, the CQF tooling, the starter kit and its SOPs, where published IGs live, and how to build an IG on your own machine."
sidebar:
  order: 11
  label: "11. The tooling"
---

You do not need to author IGs to use them, but knowing how they are built explains much of what you see: why the source is in FSH, why each IG has three web addresses, why a resource's version matches the IG's. This chapter covers the tools, the starter kit that standardises their use, where the results are published, and how to build an IG yourself.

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

The **SMART Guidelines Starter Kit** is WHO's guide for authors. It is itself published as an IG ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)), version 2.0.0 at the time of writing, and is a set of standard operating procedures (SOPs):

| Section | What it covers |
|---|---|
| **IG setup** | GitHub repositories, setup, configuration, publication |
| **L2 authoring** | Authoring a DAK, the L2 templates, an FAQ |
| **L3 authoring** | Governance, narrative content, conventions, and one SOP per artifact type: personas, scenarios, processes, logical models, value sets, code systems, concept maps, profiles, decision tables, indicators, libraries, CQL, forms, structure maps, testing, requirements, examples; plus versioning and ArchiMate diagrams |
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
| `build.fhir.org/ig/WorldHealthOrganization/<repo>` | HL7's continuous build, which registries and tools watch | [build.fhir.org/ig/WorldHealthOrganization/smart-anc](https://build.fhir.org/ig/WorldHealthOrganization/smart-anc/) |
| `packages.fhir.org` | The **package registry**, where software gets released packages | `smart.who.int.immunizations#1.0.0` |
| GitHub | The **source** | [github.com/WorldHealthOrganization/smart-immunizations](https://github.com/WorldHealthOrganization/smart-immunizations) |

Use a published release for anything you build on. The continuous builds change with every commit, and say so on every page. Each IG's `package-list.json` lists its releases; for immunizations it shows the continuous build and the 1.0.0 release of 2 October 2026.

## Building an IG yourself

Building an IG locally is the best way to understand it, and the only way to check your own changes. This section builds WHO's immunizations IG as it is; to learn FSH and the build by writing a small IG from an empty folder, see [Writing an IG from scratch](../../fhir/writing-an-ig/) in the FHIR guide. You need:

- **Java 17 or later**, for the IG Publisher;
- **Node.js** and SUSHI (`npm install -g fsh-sushi`);
- **Ruby and Jekyll** (`gem install jekyll`), for the last step, which renders the pages;
- network access to the FHIR package registry, to download dependencies, and ideally to the terminology server `tx.fhir.org`;
- a few gigabytes of memory, and patience.

### Step 1: compile the FSH

SUSHI alone is quick, and catches most authoring mistakes:

```bash
git clone --depth 1 --branch v1.0.0 https://github.com/WorldHealthOrganization/smart-immunizations.git
cd smart-immunizations
sushi .
```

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

This was SUSHI 3.21.1, in about a minute. The counts per kind match the published package in [Part 6](../reading-an-l3-ig/#getting-the-package): the FSH you cloned is the IG you read. The totals differ only in bookkeeping: SUSHI's 731 includes the 36 examples, which the package keeps in a separate folder, and leaves out the 16 StructureMaps (written in FML, not FSH) and the ImplementationGuide resource, which the publisher adds. 731 − 36 + 16 + 1 = 712, the number of resources in the package. The resources are in `fsh-generated/resources/`.

### Step 2: build the IG

```bash
./_updatePublisher.sh -y     # downloads the latest IG Publisher (about 250 MB) into input-cache/
./_genonce.sh                # runs the IG Publisher, which runs SUSHI first
```

`_genonce.sh` checks whether `tx.fhir.org` is reachable and, if not, runs the publisher with `-tx n/a`, skipping terminology validation. When it finishes, open `output/index.html` for the site, `output/qa.html` for the QA report, and find the package at `output/package.tgz`.

What happened when this guide built 1.0.0 with IG Publisher 3.0.11 (December 2026), on a two-core machine:

- **The first run stopped at once.** The WHO template builds on HL7's base template, which runs build scripts, and recent publishers refuse to run a template's scripts until you say you trust it. The message names the option: `./_genonce.sh -trust-template fhir.base.template`. Your answer is recorded in `~/.fhir/fhir-settings.json`. The publisher also warned that the repository contains scripts of its own (`_genonce.sh` and the rest), and that a future version will refuse to build until they are removed or accepted with `-allow-committed-scripts`.
- **The second run took about seven minutes** to load the IG and its dependencies, translate the CQL, validate every resource and prepare the pages for rendering. The Java process used about 4 GB of memory at its peak (with `-Xmx5g` set in `JAVA_TOOL_OPTIONS`).
- **All 279 CQL libraries translated, but for 139 of them ELM generation then failed** with “Unknown FHIRTypes code 'Any'”: the logic library behind every decision table and schedule, including the measles one. In the released package, every library has its ELM, so the publisher that built the release handled them; the newest one, a few months later, did not. `_updatePublisher.sh` always fetches the newest publisher, so a rebuild today is not guaranteed to match a release. When you need to reproduce one, keep the publisher version as fixed as the dependency versions.
- **The last step needs Jekyll.** This guide's build machine could not install it, so the build stopped there, with `Cannot run program "jekyll"`, and wrote no site and no `qa.html`. Everything before that step had run; with Jekyll installed, the publisher goes on to render the site and the QA report.

For changes to FSH alone, Step 1 is usually enough. Run the full build before you share anything.

### Reading the QA report

Every IG build has warnings, and published SMART IGs are no exception. Look at errors first, then at warnings about the things you changed. The categories worth understanding: unresolved references (a canonical that cannot be found, often a missing dependency), terminology errors (a code not in its value set), invalid FHIRPath or CQL, and broken links in pages. The starter kit's *QA Check* page describes the checks WHO applies.

## Sources

- SMART Guidelines Starter Kit, *IG Setup*, *GitHub Setup*, *Configuration*, *Publication*, *Versioning*, *Governance* and *QA Check* SOPs ([smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/)); source in [smart-ig-starter-kit](https://github.com/WorldHealthOrganization/smart-ig-starter-kit).
- WHO template repository [smart-ig-empty](https://github.com/WorldHealthOrganization/smart-ig-empty).
- Immunizations IG source, tag `v1.0.0`: `ig.ini`, `sushi-config.yaml`, `_genonce.sh`, `_updatePublisher.sh`; and `package-list.json` on [smart.who.int/immunizations](https://smart.who.int/immunizations/package-list.json).
- ANC IG source: `_processDecisionTables.sh`, `_processDataDictionary.sh` ([github.com/WorldHealthOrganization/smart-anc](https://github.com/WorldHealthOrganization/smart-anc)).
- HL7 IG Publisher ([github.com/HL7/fhir-ig-publisher](https://github.com/HL7/fhir-ig-publisher)) and its documentation ([confluence.hl7.org](https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation)).
- SUSHI and FHIR Shorthand ([fshschool.org](https://fshschool.org/)).
- A local build of the immunizations IG 1.0.0 with SUSHI 3.21.1 and IG Publisher 3.0.11 (built 9 December 2026), on 19 December 2026.
- CQF tooling ([github.com/cqframework/cqf-tooling](https://github.com/cqframework/cqf-tooling)).

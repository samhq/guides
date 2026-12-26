---
title: "How to use this guide"
description: "This guide takes you from “what is a health information exchange?” to “I can build one: route and log every request, give each patient one identity, keep a shared record, share documents, send notifications, and enforce consent.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “what is a health information exchange?” to “I can build one.” No health knowledge assumed. It assumes you know a little Python and can send an HTTP request. From [Part 5](./mediators/) on, the labs send and read FHIR resources: if you have not met FHIR, read the site's [FHIR primer](../fhir-primer/) first (about fifteen minutes), and for Parts [11](./the-shared-health-record/) to [16](./consent/), Parts 1 to 9 of the [FHIR guide](../fhir/) help a lot. This guide explains what is specific to an exchange as it goes.

A **health information exchange (HIE)** lets the separate systems of a health system share information: a clinic, a district hospital, a laboratory, a national registry. Each keeps running its own software. The exchange sits between them and does the jobs no single system can do alone. It works out that two records from two places are the same person. It keeps a shared record that each facility can add to and read. It sends results and referrals where they need to go. And it checks, for every request, who is asking and whether they may see the answer.

By the end you will be able to:

- Explain what an HIE does, the main ways to build one, and the **OpenHIE** architecture most low- and middle-income countries use as a reference: the **interoperability layer**, the **client registry**, the **facility registry**, the **shared health record**, and the systems at the point of care.
- Run a real interoperability layer, **OpenHIM**: **clients**, **channels**, **routes**, roles, and the **transaction log** that records every request.
- Write a **mediator**: a small service that OpenHIM sends requests to, which calls other systems on the request's behalf and reports what it did.
- Match patient records across facilities: why it is hard, how **record linkage** works (blocking, comparison, **Fellegi-Sunter** weights, thresholds, clusters), and how to measure it. You will do it by hand in Python and then with **Splink**.
- Run a **client registry** with HAPI FHIR's **MDM**: golden records, enterprise IDs, rules, and the **data steward** who settles the doubtful cases. Answer IHE **PIXm** and **PDQm** queries.
- Keep a **facility registry** in IHE **mCSD** form, and a **shared health record** where records from every facility meet under one patient, with an **International Patient Summary** on demand.
- Share documents with IHE **MHD**, send **notifications** with FHIR subscriptions, and track **orders and referrals** across facilities with FHIR Task.
- Secure the exchange with **TLS**, **certificates** and **audit**, and enforce **consent** at the exchange, including breaking the glass in an emergency.

## How the guide is organised

**Getting started.** [Part 1](./what-is-hie/) explains what an HIE is for and how they are built. [Part 2](./the-openhie-architecture/) maps the OpenHIE architecture and the standards behind each piece. In [Part 3](./your-exchange/) you start the whole exchange.

**The interoperability layer.** [Part 4](./the-interoperability-layer/) is OpenHIM: channels, clients and the transaction log. [Part 5](./mediators/) writes a mediator.

**Patient identity.** [Part 6](./patient-identity/) sets out the problem and the district's data. [Part 7](./record-linkage-by-hand/) builds record linkage from scratch, [Part 8](./record-linkage-with-splink/) does it with Splink, and [Part 9](./the-client-registry/) runs it as a service.

**Registries and records.** [Part 10](./the-facility-registry/) is the facility registry, [Part 11](./the-shared-health-record/) the shared health record, and [Part 12](./documents/) document sharing.

**Workflows.** [Part 13](./notifications/) sends notifications; [Part 14](./orders-and-referrals/) follows a laboratory order and a referral from one facility to another.

**Security and privacy.** [Part 15](./security/) secures the exchange; [Part 16](./consent/) enforces patients' consent.

**Putting it together.** [Part 17](./capstone/) runs the whole exchange end to end. [Part 18](./in-production/) covers what changes when the exchange is real.

If you only have an afternoon, read Parts 1, 4, 6 and 9, then do the capstone.

## The running example

The **Northbrook district** is imaginary. About 2,000 people live there, and they get care at three places: **Riverside Clinic**, a primary care clinic you may know from the FHIR, terminologies, CDS Hooks and DICOM guides; **Northbrook District Hospital**; and **Southfield General Hospital**. A district laboratory runs tests for all of them. Each facility has its own software and gives its patients its own numbers.

The guide follows **Nasrin Akter**, 32, who has high blood pressure. Riverside Clinic registered her years ago as Nasrin Akter, CN-000512. In November she was admitted to the district hospital with dangerously high blood pressure, and a clerk there registered her as **Nasreen Akhter**, DH-80431. Same woman, two spellings, two numbers. Getting her clinic and her hospital to see one record is the work of this guide.

Every person and record here is **synthetic**. A script, `data/generate.py`, makes the district's 2,000 people and the 3,177 registrations the three facilities hold for them, with the mistakes real registrations have: names spelled several ways, wrong birth dates, changed phone numbers, people registered twice. It also plants hard cases on purpose: twins, fathers and sons with the same name, and namesakes. No real patient is involved anywhere.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/): on your computer with Docker (`docker compose --profile hie up -d` in the repository's `workbench` folder, then `docker compose exec tools bash`), or in your browser with GitHub Codespaces. The `hie` profile starts OpenHIM (with its console and database), the shared health record and the client registry. [Part 3](./your-exchange/) walks through it.
:::

Without the workbench, you need:

- **Python 3.11 or later**, with `pip install -r examples/hie/requirements.txt`: requests, cryptography, DuckDB and Splink.
- **Docker**, for the servers: `docker compose -f examples/hie/docker-compose.yml up -d`, then `export HIE_CALLBACK_HOST=host.docker.internal` so that OpenHIM can reach the programs you run on your computer.

The tools, all free and open source:

| Tool | What it is | Licence |
|---|---|---|
| [OpenHIM](https://openhim.org/) | an interoperability layer: the exchange's front door, with a console | MPL-2.0 |
| [MongoDB Community Server](https://www.mongodb.com/products/self-managed/community-edition) | the database OpenHIM keeps its configuration and log in | SSPL |
| [HAPI FHIR](https://hapifhir.io/) | a FHIR server; here both the shared health record and the client registry, with its MDM module | Apache-2.0 |
| [Splink](https://moj-analytical-services.github.io/splink/) | a record-linkage library, from the UK Ministry of Justice | MIT |
| [DuckDB](https://duckdb.org/) | an in-process database that Splink runs its SQL on | MIT |
| [pyca/cryptography](https://cryptography.io/) | certificates for [Part 15](./security/) and signed user tokens for [Part 16](./consent/) | Apache-2.0 or BSD |

All the code is in [`examples/hie`](https://github.com/samhq/guides/tree/main/examples/hie) in the guide's repository. Every lab is checked on each change, end to end, against the same servers.

## Conventions

- **Versions.** Everything here was run on 25 December 2026, with OpenHIM 8.5.0, HAPI FHIR 9.0.0 (twice: the shared health record and the client registry, with MDM), MongoDB 7.0, Splink 5.0.0 and DuckDB 2.0.1, on FHIR R4. The IHE profiles are the versions published then; [Part 2](./the-openhie-architecture/#what-the-labs-were-tested-against) says which were described and where the labs depart from them. The [sources page](./sources/) lists every version.
- **Examples** are Python scripts in `examples/hie`, run from that folder in the workbench's `bash` shell, plus a few `curl` commands. Every script prints what it did; the outputs on these pages are copied from a real run, and `run.py` checks them on every change.
- **Values that change between runs.** Enterprise IDs (EUIDs), FHIR resource ids, OpenHIM transaction ids and times are different on your run; names, numbers and counts are not, because the data comes from a fixed seed.
- **`...` in an output** is a line left out: on its own line in an output block, it stands for any number of lines, none included, that the script may print there (more each time you run it, for example). It is never printed by the scripts themselves.
- **Identifiers you will meet.** Riverside's patient numbers (`CN-...`), the district hospital's (`DH-...`), Southfield's (`SG-...`), the national ID, and the EUID the client registry gives each person. Facilities are named by codes such as `RIVERSIDE` and `NORTHBROOK-DH`, defined in the facility registry.
- **"Transaction"** means three things here: a FHIR transaction Bundle, an OpenHIM log entry, and an IHE transaction such as ITI-83. The text says which; [Words that change meaning](../words/) lists them.
- **Other guides' subjects explained in place**: just enough FHIR, record linkage, consent and security labels, and IHE profiles. HL7 version 2, patient summaries and terminologies are left to their own guides, with links.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all, with a table of licences and terms.

## Where this guide fits

This guide is part of the “New to all of it”, “Public health programmes” and “Health information exchange” [learning paths](../#learning-paths) on the home page. In “New to all of it” it comes after the [CDS Hooks guide](../cds-hooks/) and before the [DICOM guide](../dicom/).

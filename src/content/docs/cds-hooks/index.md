---
title: "How to use this guide"
description: "This guide takes you from “what is a CDS hook?” to “I can build, secure, test and run a CDS Hooks service and the client that calls it.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “what is a CDS hook?” to “I can build, secure, test and run a CDS Hooks service, and the client that calls it.” It assumes you know a little programming and can send an HTTP request. It assumes nothing about clinical decision support. No health knowledge assumed.

**CDS Hooks** is an HL7 standard for one job: when something happens in an electronic health record (a clinician opens a chart, or is about to sign an order), the record calls out to a decision support service, and the service answers with **cards** the clinician sees at that moment. A card can carry advice, a suggested change the clinician can accept in one click, and links to an app or a guideline.

The guide uses a few other standards and links to their guides instead of repeating them: [FHIR](../fhir/) for the data, [CQL](../cql/) for the clinical logic, and [SMART App Launch](../fhir/smart-app-launch/) for the apps a card can open. You need only the basics of each, and [Part 2](./just-enough-fhir-and-cql/) gives you those.

By the end you will be able to:

- Explain what CDS Hooks is for, who the parties are (the **CDS client**, the **CDS service** and the **FHIR server**), and where it fits beside SMART apps, CQL and FHIR's clinical reasoning resources.
- Read and write every part of the protocol: **discovery**, **hooks and their context**, **prefetch**, **cards**, **suggestions and actions**, **links**, **system actions** and **feedback**.
- Secure a service properly: check the client's **signed JWT**, handle the **FHIR access token** the client passes on, and refuse what should be refused.
- Design cards that clinicians act on instead of learning to ignore.
- Build a service in **Node.js** whose logic is written in CQL, and a client in **Python** that signs its calls, fills prefetch and applies suggestions.
- Test a service, from single rules to the whole exchange.
- Run the same rule as a FHIR **PlanDefinition** with `$apply`, and turn the result into cards.

## How the guide is organised

**Getting started.** [Part 1](./what-is-cds-hooks/) explains what CDS Hooks is and why it exists. [Part 2](./just-enough-fhir-and-cql/) gives you just enough FHIR and CQL. In [Part 3](./your-first-service/) you run a service in a few minutes and call it with `curl`.

**The protocol.** Parts 4 to 9 take each piece in turn: [discovery](./discovery/), [hooks and context](./hooks-and-context/), [prefetch](./prefetch/), [cards](./cards/), [suggestions, actions and links](./suggestions-actions-and-links/), and [feedback](./feedback-and-override-reasons/).

**Security and safety.** [Part 10](./security/) covers trust between client and service: TLS, the signed JWT, and the FHIR access token. [Part 11](./designing-safe-cards/) covers the other kind of safety: cards that help instead of harm.

**Hands-on.** You build the service in Node.js ([Part 12](./building-the-service/)) and the client in Python ([Part 13](./building-the-client/)), test both ([Part 14](./testing-a-service/)), and run the same rule as a FHIR PlanDefinition ([Part 15](./plandefinition-and-apply/)).

**Putting it together.** [Part 16](./capstone/) is the capstone: the whole Riverside Clinic system end to end, with an optional section on the CDS Hooks sandbox. [Part 17](./in-production/) covers what changes when you run a service for real, and where CDS Hooks 3.0 stands.

If you only have an afternoon, read Parts 1, 3, 7 and 10, then do the capstone.

## The running example

The guide follows the Riverside Clinic, an imaginary clinic, and two decision support rules. Both are teaching examples, not clinical advice.

**Blood pressure follow-up** (`patient-view`). When a clinician opens a chart, check the last two blood pressure readings. If both are at or above 140/90 and the patient has no active order for a blood pressure medicine, show a warning, and suggest booking a review or starting a medicine.

**NSAIDs and kidney function** (`order-sign`). When a clinician is about to sign an order for an NSAID (a painkiller such as naproxen), check the latest kidney function result, the eGFR. Below 30, show a critical card and suggest paracetamol instead; from 30 to under 60, show a warning.

Six example patients exercise the rules: Asha, Ben, Chen, Dara, Eli and Fay; the capstone's clinic morning sees the first five. Fay's medicine is recorded as a reference to a Medication resource, as many record systems do it, so that the rules are tested on both forms. The examples load them into a local FHIR server.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose --profile cds up -d` in the repository's `workbench` folder, then `docker compose exec tools bash`), or in your browser with GitHub Codespaces. The `cds` profile starts the FHIR server; you start the CDS service yourself, as the guide shows.
:::

Without the workbench, you need:

- **Node.js 22** for the service. Its logic runs on the same CQL engine as the CQL guide, so run `npm ci` once in `examples/cql`.
- **Python 3.11 or later** for the client, with `pip install -r examples/cds/client/requirements.txt` (`requests` and `cryptography`).
- **Docker**, for a local HAPI FHIR server: `docker compose -f examples/cds/docker-compose.yml up -d`.

All the code is in [`examples/cds`](https://github.com/samhq/guides/tree/main/examples/cds) in the guide's repository, and every example is checked on each change: the service's tests, and an end-to-end run of client, service and FHIR server.

The specification this guide follows is **CDS Hooks 2.0.1**, the current published release (Standard for Trial Use 2). The next release, 3.0, is in ballot; where its ballot changes something, the guide says so.

## Conventions

- **Versions.** Everything here was run between 21 and 26 December 2026, against CDS Hooks 2.0.1 and the CDS Hooks Library 1.0.1, FHIR R4, HAPI FHIR 9.0.0 and Node.js 22. Where the CDS Hooks 3.0 ballot (15 December 2025) changes something, the page says so. The [sources page](./sources/) lists every version.
- **Examples.** The service is JavaScript for Node.js in `examples/cds/service`; the client is Python in `examples/cds/client`; single requests are `curl` commands. All run in the workbench's `bash` shell, from the folder each block names.
- **Values that change between runs.** Dates in the data are relative to the day you run the examples, and `hookInstance` values, tokens and times are new on every call. Card text, counts and decisions are not.
- **Identifiers you will meet.** The services are `bp-follow-up`, `nsaid-kidney` and `bp-follow-up-plandefinition`; the patients are `cds-asha` to `cds-fay`; the client's signed tokens name it with the issuer `http://localhost:8093`.
- **Other guides' subjects explained in place**: just enough FHIR and CQL ([Part 2](./just-enough-fhir-and-cql/)), JSON Web Tokens, and the SMART scopes a client passes on. Writing CQL, FHIR security and SMART App Launch are left to the [CQL](../cql/) and [FHIR](../fhir/) guides, with links.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all, with a table of licences and terms.

## Where this guide fits

This guide is part of the “New to all of it”, “Building clinical software” and “Decision support” [learning paths](../#learning-paths) on the home page. In “New to all of it” it comes after the [CQL guide](../cql/) and before the [HIE guide](../hie/).

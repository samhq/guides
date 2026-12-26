---
title: "How to use this guide"
description: "This guide teaches Clinical Quality Language (CQL) from scratch: first how to read and write it, then how engines run it, and finally what it takes to build CQL tooling yourself."
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide teaches Clinical Quality Language (CQL) from scratch: first how to read and write it, then how engines run it, and finally what it takes to build CQL tooling yourself. It assumes basic programming knowledge and no knowledge of CQL. No health knowledge assumed: the clinical words the examples use are explained where they first appear and in the [glossary](./glossary/).

By the end you will be able to:

- Explain what CQL is for and where it fits next to FHIR.
- Read real-world CQL, such as published quality measures and decision support rules.
- Write your own libraries: retrieves, queries, date logic, terminology and functions.
- Avoid the mistakes that catch almost everyone at first, especially around nulls, dates and FHIR types.
- Package CQL into FHIR Library and Measure resources and run them on a server.
- Understand how CQL becomes ELM and how an engine evaluates it.
- Use the reference tooling from Java, Kotlin, JavaScript and Python, and plan your own engine or translator.

## How this guide relates to the FHIR guide

CQL usually runs over FHIR data, so you need some FHIR. This guide is standalone: [Part 2](./just-enough-fhir/) explains the FHIR you need in a few pages. Whenever a topic needs more depth, the text points to the companion [FHIR guide](../fhir/) by part number. For example: “see [FHIR guide, Part 6](../fhir/terminology/)” for terminology.

## How the guide is organised

- **[Part 1](./what-is-cql/) to [Part 3](./first-library/)** set the scene and get your first library running.
- **[Part 4](./anatomy-of-a-library/) to [Part 12](./functions-libraries-and-reuse/)** teach the language, one area at a time. Each has small, runnable examples.
- **[Part 13](./writing-good-cql/)** collects style advice and common mistakes.
- **[Part 14](./cql-in-the-fhir-ecosystem/) to [Part 16](./testing-your-cql/)** connect CQL to the FHIR world, ending with a complete quality measure and [tests for it](./testing-your-cql/). [Part 15](./worked-example/), the worked example, is the guide's capstone: one measure built and run end to end. It sits mid-guide because [Part 16](./testing-your-cql/) tests it and later parts use it.
- **[Part 17](./under-the-hood/) to [Part 19](./building-your-own/)** go under the hood: ELM, engines, the reference tooling and building your own.
- **[Part 20](./cql-2-0/)** summarises the new CQL 2.0 features.

If you only want to *write* CQL, read [Part 1](./what-is-cql/) to [Part 13](./writing-good-cql/), and [Part 16](./testing-your-cql/) on testing. If you want to *build* CQL software, read everything, but do not skip [Part 5](./types-and-null/), [Part 8](./dates-times-and-intervals/) and [Part 11](./working-with-fhir-data/). Those hold most of the semantics an engine must get right.

## The running example

Most examples follow one fictional patient, Amina Rahman, born 12 April 1988, who has type 2 diabetes. She has HbA1c blood tests: 8.8% in November 2025, 8.1% in March 2026 and 9.4% in October 2026. One more test, recorded in November 2026, was marked as entered in error. HbA1c is a lab test that reflects average blood sugar over the past two to three months, reported as a percentage. Six smaller test patients (Tariq, Purnima, Zahid, Nadia, Salma and Faisal) each test one rule; [Part 2](./just-enough-fhir/#aminas-record) lists Amina's record, and [Part 15](./worked-example/#step-4-test-patients-and-expected-results) the others.

## Setting up

### Running the examples

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose --profile cql up -d` in the repository's `workbench` folder), or in your browser with GitHub Codespaces. It also starts a HAPI FHIR server with clinical reasoning, at `localhost:8080/fhir`, for [Part 3](./first-library/#running-cql-on-a-local-fhir-server) and [Part 15](./worked-example/#step-7-load-and-evaluate-on-hapi).
:::

## Conventions

- **Versions.** The examples use **CQL 1.5** syntax, the normative version that tools widely support, with **FHIR R4 (4.0.1)** data and **FHIRHelpers 4.0.1**, the reference translator 5.9.0, `cql-execution` 3.3.2 and HAPI FHIR 9.0.0, checked between 24 and 26 December 2026. [Part 20](./cql-2-0/) covers CQL 2.0. The [sources page](./sources/) lists every version.
- **Tested examples.** Every CQL example in this guide was compiled with the reference CQL-to-ELM translator (version 5.9.0) and run against sample data, unless the text says otherwise. Where the guide shows a result, it is the result the engine returned. The libraries, test patients and a script that checks every result are in the repository's [`examples/cql`](https://github.com/samhq/guides/tree/main/examples/cql) folder, and CI re-runs them on every change.
- **Notation.** `// comment` and `/* comment */` are CQL comments. A result is shown as `→ value`.
- **Sources.** Every part ends with the sources it relies on. The [sources page](./sources/) collects them, with the versions used, the test runs and a table of licences and terms.

## Where this guide fits

This guide is part of the “New to all of it”, “Building clinical software” and “Decision support” [learning paths](../#learning-paths) on the home page. Some of those paths need only some of its parts, and say which. In “New to all of it” it comes after the [clinical terminologies guide](../terminology/) and before the [CDS Hooks guide](../cds-hooks/).

---
title: "How to use this guide"
description: "This guide takes you from “I have never heard of FHIR” to “I can build software that speaks FHIR.” It assumes you know a little programming and how a web API works."
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “I have never heard of FHIR” to “I can build software that speaks FHIR.” It assumes you know a little programming and how a web API works. It assumes nothing about healthcare.

By the end you will be able to:

- Explain what FHIR is, why it exists and where it fits in healthcare IT.
- Read any FHIR resource in JSON and understand every part of it.
- Create, read, update, delete and search data on a real FHIR server.
- Work with codes and terminologies such as LOINC and SNOMED CT without getting lost.
- Understand profiles and Implementation Guides, the way FHIR gets tailored for a country or a use case, and design and write a small IG of your own, tested on a real server.
- Secure an app with SMART on FHIR, build one that launches against a local authorization server, and secure the server side too.
- Write FHIR code in Python, in Java or Kotlin, and in JavaScript, build a client that a real server accepts, and know what goes into building your own FHIR library.

## How the guide is organised

Parts 1 and 2 give you the big picture. Read them first, even if you are impatient to code. Parts 3 to 9 cover the core: resources, data types, references, terminology, the REST API, search and bundles. Most day-to-day FHIR work uses only these parts.

Parts 10 to 15 cover the tools that make FHIR fit real projects: profiles, validation, writing and designing an implementation guide, security and the bigger features. Parts 16 to 20 are hands-on: labs with curl, Python and Java or Kotlin, running your own server, and Subscriptions and Bulk Data ([Part 20](./subscriptions-and-bulk-data/)). [Part 21](./capstone/), the capstone, builds a clinic app for the IG from Part 13 and runs it against a real server; [Part 22](./smart-app-launch/) gives an app its access token with SMART App Launch; [Part 23](./securing-a-server/) secures the server side with a token-checking gateway; and [Part 24](./labs-javascript/) writes the app again in JavaScript with the fhirclient library. [Part 25](./building-apps-and-libraries/) is advice for people building applications and libraries. [Part 26](./versions-in-practice/) explains how the FHIR versions differ. Parts 27 to 30 cover the records around the core: forms with Questionnaire and SDC ([Part 27](./forms/)), HL7 version 2 messages and how to turn them into FHIR ([Part 28](./hl7-v2/)), patient summaries with IPS ([Part 29](./patient-summaries/)), and Consent and Provenance ([Part 30](./consent-and-provenance/)). [Part 31](./offline-first-apps/) builds the sync behind an app that works without a connection.

If you only have an afternoon, read Parts 1, 2, 3, 7 and 8, then do the curl lab in [Part 16](./labs-curl/).

## The running example

The guide follows one imaginary health system, so the same names come back:

| Who or what | First met | Role |
| --- | --- | --- |
| **Amina Rahman**, born 12 April 1988 | [Part 1](./why-fhir-exists/) | The patient of the core parts and the labs, up to [Part 20](./subscriptions-and-bulk-data/), and of the example in [Part 26](./versions-in-practice/): type 2 diabetes, HbA1c tests |
| **Riverside clinic** and its network | [Part 12](./writing-an-ig/) | A network of clinics that writes its own IG (Parts 12 and 13) and app (the capstone) |
| **Rina Akter** | [Part 12](./writing-an-ig/) | A clinic patient whose blood pressure the IG's examples and the capstone record |
| **Northbrook District Hospital** | [Part 28](./hl7-v2/) | The hospital the clinic refers patients to; its lab sends HL7 v2 results |
| **Dr Kwame Osei**, **Grace Okafor**, **Tomás Rivera** | [Part 22](./smart-app-launch/) | A doctor, his patient with hypertension, and a patient using an app at home |
| **Laila Rahman**, **Shirin Sultana**, **Farida Yasmin**, **Nasima Begum** | [Part 27](./forms/) to [Part 30](./consent-and-provenance/) | Clinic patients in the forms, v2, patient summary and consent parts |
| **Parvin Sultana**, **Elora Gomes**; **Hasina Khatun**, **Mitu Barua**, **Rafiq Uddin**, **Sabina Ferdous**, **Hanif Molla** | [Part 31](./offline-first-apps/) | A community health worker and a nurse at Riverside Clinic; patients in the worker's catchment |

They are all invented, and so are their identifiers. The early parts write identifier systems as `http://example.org/...`, which is obviously not real; from [Part 12](./writing-an-ig/) on, the clinic's systems live under `https://healthdataguides.com/ig/clinic/`.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose --profile fhir up -d` in the repository's `workbench` folder), or in your browser with GitHub Codespaces. It also starts the FHIR server the labs use, at `localhost:8080/fhir`, and the SMART launcher for [Part 22](./smart-app-launch/).
:::

The FHIR server is not ready when `up -d` returns: it takes a minute or two to start, sometimes more. Until it is, the labs fail with *Connection refused*. Check it before the first lab; this prints `200` once the server answers:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8080/fhir/metadata
```

## Conventions

- **Version.** Everything here is FHIR **R4** (version 4.0.1) unless it says otherwise. R4 is what most systems run today. Notes marked *R5/R6* point out where newer versions differ.
- **Checked against.** HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`), the FHIR validator 7.0.10, SUSHI 3.21.1, the IG Publisher 3.0.11, IPS 2.0.1, SMART App Launch 2.2.0 with the SMART launcher 2.0.1, fhirclient 3.0.2, Python 3.11 or later and Node.js 22, all run in December 2026. The [sources page](./sources/#versions-used) lists every version and when the labs were last run.
- **Examples.** Requests are shown as plain HTTP or `curl`, with JSON bodies. Python and Java/Kotlin versions appear in the labs, from [Part 16](./labs-curl/).
- **Base URL.** `[base]` means the root address of a FHIR server, for example `https://hapi.fhir.org/baseR4`.
- **Names.** Resource names are written in `PascalCase` (`Patient`, `Observation`). Element names are written in `camelCase` (`birthDate`).
- **The spec.** The official specification lives at [hl7.org/fhir/R4](https://hl7.org/fhir/R4/). This guide links to it often. Treat it as your reference book and this guide as your teacher.

A word of encouragement: FHIR looks huge at first. The specification has around 145 resource types and thousands of pages. You do not need most of it. A small core explains almost everything else, and this guide focuses on that core.

## Where this guide fits

This guide is part of the “New to all of it”, “Building clinical software”, “Public health programmes”, “Data analysis and research”, “Decision support”, “Health information exchange” and “Imaging” [learning paths](../#learning-paths) on the home page. Some of those paths need only some of its parts, and say which. In “New to all of it” it comes first, before the [clinical terminologies guide](../terminology/).

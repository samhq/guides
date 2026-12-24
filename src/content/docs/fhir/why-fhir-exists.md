---
title: "Why FHIR exists"
description: "FHIR exists because health data is scattered across many systems that were never designed to talk to each other. FHIR gives them a shared, web-friendly way to exchange that data."
sidebar:
  order: 1
  label: "1. Why FHIR exists"
---

FHIR exists because health data is scattered across many systems that were never designed to talk to each other. FHIR gives them a shared, web-friendly way to exchange that data.

## The problem: everyone speaks a different language

Picture one patient, Amina, over a single year. She visits a community clinic, gets blood tests at a private lab and fills a prescription at a pharmacy. Then she is admitted to a hospital, and a health worker follows up at home with a phone app.

Each of those places runs its own software. Each stores “Amina” differently: one has her name as a single string, another splits it into parts, a third identifies her by a national ID number. One lab calls a test “HbA1c”, another “Glycated haemoglobin”, a third uses an internal code `LAB-0042`.

When the hospital doctor wants her recent lab results, someone has to translate between all these formats. Usually that means custom code for every pair of systems, or a fax, or Amina carrying paper. This is the **interoperability problem**: getting systems to exchange data *and* understand it the same way.

<figure class="guide-figure">
<svg viewBox="0 0 720 300" role="img" aria-label="Five systems need ten point-to-point links without a standard, and five connections with FHIR">
<text class="g-ink g-strong" x="180" y="26" text-anchor="middle">Without a shared standard</text>
<text class="g-ink g-strong" x="540" y="26" text-anchor="middle">With FHIR</text>
<line class="g-link" x1="180.0" y1="65.0" x2="270.4" y2="130.6"/>
<line class="g-link" x1="180.0" y1="65.0" x2="235.8" y2="236.9"/>
<line class="g-link" x1="180.0" y1="65.0" x2="124.2" y2="236.9"/>
<line class="g-link" x1="180.0" y1="65.0" x2="89.6" y2="130.6"/>
<line class="g-link" x1="270.4" y1="130.6" x2="235.8" y2="236.9"/>
<line class="g-link" x1="270.4" y1="130.6" x2="124.2" y2="236.9"/>
<line class="g-link" x1="270.4" y1="130.6" x2="89.6" y2="130.6"/>
<line class="g-link" x1="235.8" y1="236.9" x2="124.2" y2="236.9"/>
<line class="g-link" x1="235.8" y1="236.9" x2="89.6" y2="130.6"/>
<line class="g-link" x1="124.2" y1="236.9" x2="89.6" y2="130.6"/>
<line class="g-link-accent" x1="540" y1="160" x2="540.0" y2="65.0"/>
<line class="g-link-accent" x1="540" y1="160" x2="630.4" y2="130.6"/>
<line class="g-link-accent" x1="540" y1="160" x2="595.8" y2="236.9"/>
<line class="g-link-accent" x1="540" y1="160" x2="484.2" y2="236.9"/>
<line class="g-link-accent" x1="540" y1="160" x2="449.6" y2="130.6"/>
<rect class="g-node" x="136.0" y="51.0" width="88" height="28" rx="6"/>
<text class="g-ink" x="180.0" y="69.5" text-anchor="middle">Clinic</text>
<rect class="g-node" x="226.4" y="116.6" width="88" height="28" rx="6"/>
<text class="g-ink" x="270.4" y="135.1" text-anchor="middle">Lab</text>
<rect class="g-node" x="191.8" y="222.9" width="88" height="28" rx="6"/>
<text class="g-ink" x="235.8" y="241.4" text-anchor="middle">Pharmacy</text>
<rect class="g-node" x="80.2" y="222.9" width="88" height="28" rx="6"/>
<text class="g-ink" x="124.2" y="241.4" text-anchor="middle">Hospital</text>
<rect class="g-node" x="45.6" y="116.6" width="88" height="28" rx="6"/>
<text class="g-ink" x="89.6" y="135.1" text-anchor="middle">Phone app</text>
<rect class="g-node" x="496.0" y="51.0" width="88" height="28" rx="6"/>
<text class="g-ink" x="540.0" y="69.5" text-anchor="middle">Clinic</text>
<rect class="g-node" x="586.4" y="116.6" width="88" height="28" rx="6"/>
<text class="g-ink" x="630.4" y="135.1" text-anchor="middle">Lab</text>
<rect class="g-node" x="551.8" y="222.9" width="88" height="28" rx="6"/>
<text class="g-ink" x="595.8" y="241.4" text-anchor="middle">Pharmacy</text>
<rect class="g-node" x="440.2" y="222.9" width="88" height="28" rx="6"/>
<text class="g-ink" x="484.2" y="241.4" text-anchor="middle">Hospital</text>
<rect class="g-node" x="405.6" y="116.6" width="88" height="28" rx="6"/>
<text class="g-ink" x="449.6" y="135.1" text-anchor="middle">Phone app</text>
<circle class="g-hub" cx="540" cy="160" r="30"/>
<text class="g-ink g-strong" x="540" y="165" text-anchor="middle">FHIR</text>
<text class="g-quiet" x="180" y="290" text-anchor="middle">10 custom links to build and maintain</text>
<text class="g-quiet" x="540" y="290" text-anchor="middle">5 connections, one shared API</text>
</svg>
<figcaption>Every new system adds a link to each existing one. With a shared standard, each system connects once.</figcaption>
</figure>

## A short history: HL7 v2, v3 and CDA

**HL7 International** is a non-profit standards body that has worked on this problem since 1987. “HL7” stands for Health Level Seven. The name refers to layer 7, the application layer, of the OSI networking model.

Its standards before FHIR, in brief:

- **HL7 version 2 (v2).** A pipe-delimited message format from the late 1980s. It looks like `PID|1||12345^^^HOSP||Rahman^Amina`. It is everywhere in hospitals and still carries a huge share of daily traffic. It is flexible, so every installation uses it a little differently. Connecting two v2 systems is usually a custom project.
- **HL7 version 3 (v3).** A rigorous, model-driven XML standard from the 2000s. It was thorough but very hard to implement, and adoption was limited.
- **CDA (Clinical Document Architecture).** A v3-based XML format for clinical documents such as discharge summaries. It is widely used, especially in the United States, but documents are coarse. You get a whole document when you only wanted one lab value.

By around 2011, the web had changed how software talks. Developers expected REST APIs, JSON and small, focused pieces of data. Healthcare standards felt heavy by comparison.

## Enter FHIR

**FHIR** (pronounced “fire”) stands for **Fast Healthcare Interoperability Resources**. Grahame Grieve proposed it in 2011, and HL7 adopted it soon after. The core ideas are simple:

- Break health data into small, reusable building blocks called **resources**: a Patient, an Observation, a Medication, an Appointment.
- Give every resource a standard structure, in JSON or XML.
- Exchange resources using ordinary web technology: HTTP, REST, JSON and OAuth.
- Keep the base standard lean and let communities **profile** it for their own needs.

A famous guiding rule is the **80/20 rule**. A resource includes an element only if roughly 80% of systems would use it. Anything more specialised goes into an **extension**, a structured way to add data without breaking the standard. You will meet extensions in [Part 10](../profiles-and-igs/).

## What FHIR is, and what it is not

FHIR is a **specification for exchanging health data**. It defines data structures, an API, a terminology framework and a way to customise all of these.

FHIR is **not**:

- **A product or a database.** You cannot “install FHIR”. You install software that *implements* FHIR, such as a FHIR server.
- **A complete electronic health record.** An electronic health record system (EHR, a term you will meet throughout) is the software a hospital or clinic keeps its records in. FHIR describes how data moves and looks. It does not tell you how to run a clinic.
- **Automatic interoperability.** Two systems that both “support FHIR” can still disagree. They may use different versions, different profiles or different codes. [Part 10](../profiles-and-igs/) explains how profiles close this gap.
- **Only for hospitals or rich countries.** FHIR runs in national programmes, mobile apps for community health workers, research platforms and insurance systems around the world.

### FHIR and openEHR

You will hear of **openEHR**, especially in Europe, and may wonder whether it competes with FHIR. Mostly it does a different job. openEHR is an open specification for *storing* a lifelong record: a reference model, clinical models called **archetypes** that clinicians design and review together, and a query language, AQL. Several national and regional records run on openEHR platforms (Slovenia and Catalonia are examples). FHIR is mostly about *exchanging* data between systems. The two are often used together: openEHR keeps the record, and FHIR profiles, sometimes derived from archetypes, carry it between systems. Mappings between the two are an active area of work. The [openEHR Foundation](https://openehr.org/) publishes the specifications.

## Who uses FHIR

FHIR is now the default choice for new health data exchange. Some examples:

- **Regulation.** US regulations require certified health IT to provide FHIR APIs. The EU’s European Health Data Space work builds on FHIR. India’s ABDM programme uses FHIR for its health records.
- **Big tech and cloud.** Google Cloud, Microsoft Azure and AWS each offer managed FHIR servers. Apple Health can import records over FHIR.
- **Global health.** WHO’s SMART Guidelines encode clinical guidance as FHIR artefacts ([WHO SMART Guidelines guide](../../smart/)). Many open-source platforms for low-resource settings are built on FHIR.
- **Research.** Researchers use FHIR to pull data from clinical systems for studies and analytics ([analytics and privacy guide](../../analytics/)).

The practical upshot: FHIR knowledge transfers. Learn it once and you can read health APIs in many countries and products.

## Sources

- HL7 FHIR R4, *Introduction*, *Overview* and *Summary* ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)), and HL7 International's history of HL7 v2, v3 and CDA ([hl7.org](https://www.hl7.org/)).
- openEHR International, the openEHR specifications and the community's list of national deployments ([openehr.org](https://openehr.org/), [discourse.openehr.org](https://discourse.openehr.org/t/openehr-and-clinical-modelling-in-different-countries/7004)), checked 24 December 2026.

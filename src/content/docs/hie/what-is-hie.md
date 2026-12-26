---
title: "What a health information exchange is"
description: "The problem an HIE solves, what it does (identity, registries, shared records, workflows, security), the ways to build one, and what this guide builds."
sidebar:
  order: 1
  label: "1. What an HIE is"
---

On a Thursday night in November, Nasrin Akter arrives at Northbrook District Hospital with a blood pressure of 190 over 120. The doctor on duty needs to know what medicines she already takes, whether her kidneys were fine last month, and whether she has any allergies. Riverside Clinic knows all of that: it has treated her blood pressure for two years. But the clinic's records are in the clinic's system, the hospital's are in the hospital's, and nothing connects them. The doctor asks Nasrin, who is frightened and remembers some of it.

Two weeks later Nasrin is back at Riverside Clinic. The clinic does not know she was admitted, that her creatinine was raised (creatinine is a waste product that healthy kidneys filter out of the blood, so a blood test of it shows how well they work), or that the hospital doubled her amlodipine (a medicine for high blood pressure). Its next prescription may undo the hospital's change.

Every health system has this problem. Each facility chose its own software, at a different time, for its own needs, and each gives patients its own numbers. A **health information exchange (HIE)** is the shared infrastructure that lets those systems share information without replacing them.

## What an exchange does

An HIE is not one feature. It is a small set of jobs that every facility needs and none can do alone:

| Job | The question it answers | In this guide |
|---|---|---|
| **Identity** | Are Riverside's CN-000512 and the hospital's DH-80431 the same person? | Parts [6](../patient-identity/) to [9](../the-client-registry/) |
| **Registries** | Which facilities exist, what services they offer, which health workers work where? | Part [10](../the-facility-registry/) |
| **A shared record** | What is known about this patient, from every facility? | Parts [11](../the-shared-health-record/) and [12](../documents/) |
| **Workflows** | How does a laboratory order reach the laboratory, and the result come back? How does a referral reach the hospital? | Parts [13](../notifications/) and [14](../orders-and-referrals/) |
| **Trust** | Who is asking, may they see this, and is there a record that they looked? | Parts [4](../the-interoperability-layer/), [15](../security/) and [16](../consent/) |

A sixth job often joins them: sending counts to the health ministry's reporting system, such as DHIS2. OpenHIE describes aggregate reporting workflows with ADX and its FHIR form, mADX. The [DHIS2 guide](../../dhis2/) covers that side: its [FHIR part](../../dhis2/dhis2-and-fhir/#aggregate-data-measurereport-madx-and-adx) explains mADX and ADX, and its [Part 13](../../dhis2/designing-an-integration/) designs exactly such a feed.

## Point to point, or through a hub

The first way facilities connect is directly: the hospital's system calls the laboratory's, the clinic's calls the hospital's. Each connection is a small project with its own format, security and failure modes. With 4 systems there are up to 6 connections; with 20 there are up to 190. Each new system has to connect to every system it needs to talk to, and nobody can see the whole picture: who sent what to whom, and whether it arrived.

An exchange replaces that web with a hub. Each system connects once, to the exchange, in one agreed way. The exchange routes each request to where it should go, checks who sent it, records it, and translates where it must. Twenty systems need twenty connections, and the hub's log shows everything that crossed it.

```mermaid
flowchart LR
    subgraph p2p [Point to point]
        A1[Clinic] --- B1[Hospital]
        A1 --- C1[Laboratory]
        B1 --- C1
        A1 --- D1[Registry]
        B1 --- D1
        C1 --- D1
    end
    subgraph hub [Through an exchange]
        A2[Clinic] --- H((Exchange))
        B2[Hospital] --- H
        C2[Laboratory] --- H
        D2[Registry] --- H
    end
```

## Where the data lives

Exchanges differ most in where the clinical data is kept.

- **Centralised.** Facilities send copies of key records to a **shared health record** (SHR) that the exchange runs. Reading a patient's history is one query. The exchange holds a lot of sensitive data and must protect it.
- **Federated.** Records stay where they were made. The exchange keeps only an index of which facility has records about whom, and fetches them on request. Less data in one place, but every facility must be online and answer quickly.
- **Hybrid.** Most real exchanges mix the two: central registries (patients, facilities, health workers), a shared record for the things everyone needs (problems, medicines, allergies, results), and documents that stay at their source or sit in a document repository.

There are also three ways information moves:

- **Directed**: send this to that recipient. A referral to the hospital, a result back to the clinic.
- **Query-based**: find what exists about this patient. The hospital's doctor at 11 pm.
- **Subscription**: tell me when something happens. The clinic wants to know when its patients get results anywhere.

This guide builds a hybrid exchange that does all three.

## What an exchange is not

An HIE does not replace the facilities' systems: the clinic keeps its software, and so does the hospital. It is not a single national electronic health record that everyone types into. And it is not an analytics warehouse, although it can feed one; the [analytics guide](../../analytics/) covers turning records into tables you can trust.

## Standards it uses

An exchange is mostly standards, chosen so that each facility's software has to learn one way to talk:

- **FHIR** for most messages: patients, observations, documents, orders. The [FHIR guide](../../fhir/) teaches it from the start; this guide explains what it needs as it goes.
- **IHE profiles**, which say exactly how to use FHIR (and older standards) for common exchange jobs: PIXm and PDQm for patient identity, mCSD for facilities and health workers, MHD for documents, and others. IHE (Integrating the Healthcare Enterprise) is an international organisation of users and vendors that writes these profiles and tests them at events called Connectathons.
- **HL7 version 2** inside many hospitals, translated at the edge: [FHIR Part 28](../../fhir/hl7-v2/) does that translation. HL7 (Health Level Seven International) is the standards organisation behind FHIR and version 2.
- **Terminologies**, code systems shared by everyone: LOINC for laboratory tests and observations, SNOMED CT for clinical findings and diagnoses, so that a creatinine result means the same thing everywhere. The [terminologies guide](../../terminology/) covers them.

## What you will build

By the capstone, the Northbrook exchange has all of these, each running in the workbench:

```mermaid
flowchart LR
    RC[Riverside Clinic] --> IOL
    DH[Northbrook District Hospital] --> IOL
    SG[Southfield General Hospital] --> IOL
    LAB[District laboratory] --> IOL
    IOL[OpenHIM: front door, security, log] --> MED[Mediator: identity, consent]
    MED --> CR[(Client registry: HAPI FHIR with MDM)]
    MED --> SHR[(Shared health record: HAPI FHIR)]
    IOL --> FR[(Facility registry)]
    SHR -. notifications .-> IOL
```

[Part 2](../the-openhie-architecture/) explains each box, and the reference architecture they come from.

## Things to try

1. In your own words, which of the five jobs in the table would fail first if the exchange had no client registry, and why?

   <details><summary>What you should see</summary>

   The shared record, and everything built on it. Without one identity per person, Riverside's CN-000512 and the hospital's DH-80431 stay two patients, so neither facility sees the other's records, and notifications and consent rules that name a patient catch only one of her records. Registries of facilities and the front door still work; what fails is everything that needs "the same person".

   </details>

2. A country has 12 hospital systems, 40 clinic systems and one laboratory system, all of which need to share with each other. How many connections does point to point need at most, and how many through an exchange?

   <details><summary>What you should see</summary>

   53 systems: up to 53 × 52 / 2 = 1,378 point-to-point connections, against 53 through an exchange, one each. The real number of point-to-point links is smaller, since not every pair talks, but each one is its own project, which is the argument for a hub.

   </details>

3. For each of these, is it directed, query-based or a subscription? A referral letter to the hospital; a clinic told when its patient is admitted anywhere; a doctor at night looking up a patient's allergies.

   <details><summary>What you should see</summary>

   The referral is **directed** (sent to a named recipient). Being told about an admission is a **subscription** (the clinic asked once, in advance). The night-time lookup is **query-based** (the doctor asks what exists). The Northbrook exchange does all three, in Parts [14](../orders-and-referrals/), [13](../notifications/) and [11](../the-shared-health-record/).

   </details>

## Sources

- OpenHIE, [Architecture Specification](https://guides.ohie.org/arch-spec/), version 5.2 (August 2024), for the components and workflows, checked 24 December 2026.
- IHE International, [profiles.ihe.net](https://profiles.ihe.net/) and [Connectathon](https://www.ihe.net/participate/connectathon/), checked 24 December 2026.
- HL7, [FHIR R4](https://hl7.org/fhir/R4/), checked 24 December 2026.
- MedlinePlus (US National Library of Medicine), [Creatinine test](https://medlineplus.gov/lab-tests/creatinine-test/) and [Amlodipine](https://medlineplus.gov/druginfo/meds/a692044.html), for the clinical words, checked 25 December 2026.

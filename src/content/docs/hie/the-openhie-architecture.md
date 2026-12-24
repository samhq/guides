---
title: "The OpenHIE architecture"
description: "The reference architecture most national exchanges start from: point-of-service systems, the interoperability layer, registries and the shared health record. Which IHE profiles each piece speaks, and which software implements it."
sidebar:
  order: 2
  label: "2. The OpenHIE architecture"
---

Building an exchange starts with a map: which pieces there are, what each is responsible for, and how they talk. **OpenHIE** is a global community of practice that keeps such a map, the **OpenHIE Architecture Specification**. It was written for health systems in low- and middle-income countries, and many countries use it as their starting point. OpenHIE does not make software. It describes components and the workflows between them, and points at standards for each; different teams then implement them with different products.

This guide follows the map, because its names are the ones you will meet in national plans and job descriptions. Other architectures use other names for the same things: an "enterprise master patient index" is a client registry, a "health information service provider" does part of an interoperability layer's work.

## Three layers

```mermaid
flowchart TB
    subgraph pos [Point of service]
        EMR[Clinic and hospital systems]
        LIS[Laboratory system]
        APP[Community health worker app]
    end
    subgraph iol [Interoperability layer]
        IOL[Routing, security, translation, audit]
    end
    subgraph reg [Registry services]
        CR[Client registry]
        FR[Facility registry]
        HWR[Health worker registry]
        TS[Terminology service]
        PC[Product catalogue]
    end
    subgraph dom [Business domain services]
        SHR[Shared health record]
        HMIS[Health management information system]
        LMIS[Logistics system]
        FIS[Finance and insurance]
    end
    pos --> iol
    iol --> reg
    iol --> dom
```

**Point-of-service systems** are where care happens: a clinic's electronic medical record, a hospital information system, a laboratory information system, a community health worker's phone app. They are not part of the exchange; they connect to it.

The **interoperability layer** (IOL) is the exchange's single front door. Every request from a point-of-service system goes through it. It checks who is calling, routes the request to the right service, translates and orchestrates where needed, and keeps an audit log of everything. Systems behind it never talk to point-of-service systems directly.

**Registry services** hold the shared reference lists everyone must agree on:

| Component | Holds | Answers |
|---|---|---|
| **Client registry** (CR) | every patient's identities across facilities, linked to one person | "who is this patient, and what are their numbers elsewhere?" |
| **Facility registry** (FR) | the master list of facilities and the services they offer | "which facilities offer laboratory tests near here?" |
| **Health worker registry** (HWR) | health workers, their qualifications and where they work | "is this nurse registered, and at which clinic?" |
| **Terminology service** (TS) | code systems, value sets and maps | "what does LOINC 2160-0 mean, and is it a creatinine test?" |
| **Product catalogue** | medicines and supplies | "which products are these?" |

**Business domain services** hold or use the data itself: the **shared health record** (SHR) with each patient's clinical record, the **health management information system** (HMIS, often DHIS2) for aggregate reporting, a logistics system, and finance and insurance.

## Workflows

The specification also describes **workflows**: the exchanges between components, step by step. The ones this guide builds:

| Workflow | What happens | Part |
|---|---|---|
| Create and update a patient | a facility registers a patient; the client registry links the record to a person | [5](../mediators/), [9](../the-client-registry/) |
| Query patients by identifier or demographics | "who is CN-000512?", "find Nasreen, born 12 March 1994" | [9](../the-client-registry/) |
| Query facilities and health workers | "which laboratories are there?" | [10](../the-facility-registry/) |
| Save and query the shared record | a facility sends a visit; another reads the patient's history | [11](../the-shared-health-record/) |
| Share and find documents | a discharge letter, published and found | [12](../documents/) |
| Alerts and notifications | "tell me when my patient has a result" | [13](../notifications/) |
| Lab orders and results, referrals | an order reaches the laboratory and the result comes back | [14](../orders-and-referrals/) |

## The standards for each piece

OpenHIE points at **IHE profiles** for most exchanges. A profile names **actors** (the roles systems play) and **transactions** (the exchanges between them), each with a number such as ITI-83, and says exactly which FHIR resources, searches and rules to use. "ITI" is IHE's IT Infrastructure domain. Profiles that end in "m" ("mobile") are the FHIR ones.

| Piece | Profile | Transactions | Version used here |
|---|---|---|---|
| Client registry | **PIXm**, Patient Identifier Cross-referencing for Mobile | ITI-83 Query, ITI-104 Patient Identity Feed | 3.1.0 |
| Client registry | **PDQm**, Patient Demographics Query for Mobile | ITI-78 Query, ITI-119 Match | 3.2.0 |
| Client registry | **PMIR**, Patient Master Identity Registry | ITI-93 Feed, ITI-94 Subscribe | 1.6.0 (discussed, not built) |
| Facility and health worker registries | **mCSD**, Mobile Care Services Discovery | ITI-90 Find Matching Care Services, ITI-91 Request Care Services Updates | 4.0.0 |
| Documents | **MHD**, Mobile access to Health Documents | ITI-65 Provide Document Bundle, ITI-67 Find Document References, ITI-68 Retrieve Document, and others | 4.2.5 |
| Shared record content | **IPS**, the International Patient Summary (HL7) | `$summary` on Patient | 2.0.1 |
| Audit | **ATNA** and **BALP**, audit trails and basic audit log patterns | AuditEvent | BALP 1.1.4 |

The versions are the ones published when this guide was checked, in December 2026. IHE profiles are free to read and use. Most are labelled "Trial Implementation": stable enough to build on, still open to change after testing.

## Software for each piece

Because OpenHIE describes components rather than products, each has several implementations. Some open-source ones you will meet:

| Component | Examples |
|---|---|
| Interoperability layer | **OpenHIM**, which this guide uses |
| Client registry | **OpenCR** (IntraHealth; built on HAPI FHIR), **SanteMPI** (SanteSuite), **HAPI FHIR's MDM module**, which this guide uses |
| Facility registry | **GOFR** (IntraHealth), or any FHIR server holding mCSD resources, as here |
| Health worker registry | **iHRIS** |
| Terminology service | **Open Concept Lab** (OCL), or any FHIR terminology server; the [terminologies guide](../../terminology/terminology-server-operations/) runs one |
| Shared health record | any FHIR server; here HAPI FHIR |
| HMIS | **DHIS2**, with [its own guide](../../dhis2/) |

This guide uses HAPI FHIR for the client registry because it is a plain FHIR server you may already know from the FHIR guide, and its matching rules are small enough to read in full. [Part 18](../in-production/) compares the client registries on the things that matter when choosing one.

## The Northbrook exchange, mapped

| OpenHIE component | In this guide | Address in the workbench |
|---|---|---|
| Point-of-service systems | Python scripts acting as Riverside Clinic, the two hospitals and the laboratory | |
| Interoperability layer | OpenHIM 8.5.0, plus the guide's own mediator | `http://localhost:5001` (front door), `http://localhost:9010` (console) |
| Client registry | HAPI FHIR 9.0.0 with MDM, behind the mediator | `http://localhost:8084/fhir` |
| Facility and health worker registry | mCSD resources on the shared record's FHIR server | `http://localhost:8080/fhir` |
| Shared health record | HAPI FHIR 9.0.0 | `http://localhost:8080/fhir` |

The facility registry shares a server with the shared record to keep the workbench small. In production they would be separate services, run by different people: the facility list belongs to whoever is responsible for it in the ministry, not to the team that runs clinical data. Facilities still reach each through its own channel, so moving one to its own server later changes nothing for them.

In [Part 3](../your-exchange/) you start it all.

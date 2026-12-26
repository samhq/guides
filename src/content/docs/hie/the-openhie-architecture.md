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

**Point-of-service systems** are where care happens: a clinic's electronic medical record, a hospital information system, a laboratory information system, a community health worker's phone app. They are not part of the exchange; they connect to it. In low- and middle-income countries many are open source: **OpenMRS** and **Bahmni** (built on OpenMRS) for clinics and hospitals, **OpenSRP** and **CommCare** for community health workers' phones. Each speaks FHIR to some degree, and each is where the data in every guide on this site starts. The SMART Guidelines guide shows how such apps carry WHO's recommendations ([its software part](../../smart/implementing-l3-in-software/)).

The **interoperability layer** (IOL) is the exchange's single front door. Every request from a point-of-service system goes through it. It checks who is calling, routes the request to the right service, translates and orchestrates where needed, and keeps an audit log of everything. Systems behind it never talk to point-of-service systems directly.

**Registry services** hold the shared reference lists everyone must agree on:

| Component | Holds | Answers |
|---|---|---|
| **Client registry** (CR) | every patient's identities across facilities, linked to one person | "who is this patient, and what are their numbers elsewhere?" |
| **Facility registry** (FR) | the master list of facilities and the services they offer | "which facilities offer laboratory tests near here?" |
| **Health worker registry** (HWR) | health workers, their qualifications and where they work | "is this nurse registered, and at which clinic?" |
| **Terminology service** (TS) | code systems, value sets and maps | "what does LOINC 2160-0 mean, and is it a creatinine test?" |
| **Product catalogue** | medicines and supplies | "which products are these?" |

**Business domain services** hold or use the data itself: the **shared health record** (SHR) with each patient's clinical record, the **health management information system** (HMIS, often DHIS2) for aggregate reporting, a logistics system, and finance and insurance. Medical images are the exception to "everything through one record": they are too large, so each hospital's imaging archive (a **PACS**) keeps them, and the exchange shares only a report and a pointer to the study. The DICOM guide explains [imaging and FHIR](../../dicom/dicom-and-fhir/) and how images are [shared between organisations](../../dicom/in-production/).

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

OpenHIE points at **IHE profiles** for most exchanges. A profile names **actors** (the roles systems play) and **transactions** (the exchanges between them), each with a number such as ITI-83, and says exactly which FHIR resources, searches and rules to use. "ITI" is IHE's IT Infrastructure domain. An IHE transaction is one exchange between two actors; it is not a FHIR transaction Bundle, and not an OpenHIM transaction (one logged request). [Words that change meaning](../../words/) lists the three. A small "m" at the end of a name, as in PIXm and PDQm, marks the FHIR version of an older IHE profile (PIX, PDQ); the profiles written for FHIR from the start, such as mCSD, MHD, PMIR and BALP, are FHIR too.

| Piece | Profile | Transactions | Version described |
|---|---|---|---|
| Client registry | **PIXm**, Patient Identifier Cross-referencing for Mobile | ITI-83 Query; ITI-104 Patient Identity Feed, which is how the facilities here register patients. Its actors include the **Patient Identity Source** (a facility's system) and the **Patient Identifier Cross-reference Manager** (the client registry) | 3.1.0 |
| Client registry | **PDQm**, Patient Demographics Query for Mobile | ITI-78 Query, ITI-119 Match | 3.2.0 |
| Client registry | **PMIR**, Patient Master Identity Registry | ITI-93 Feed, ITI-94 Subscribe | 1.6.0 (discussed, not built) |
| Facility and health worker registries | **mCSD**, Mobile Care Services Discovery | ITI-90 Find Matching Care Services, ITI-91 Request Care Services Updates, ITI-130 Care Services Feed | 4.0.0 |
| Documents | **MHD**, Mobile access to Health Documents | ITI-65 Provide Document Bundle, ITI-67 Find Document References, ITI-68 Retrieve Document, and others | 4.2.5 |
| Shared record content | **IPS**, the International Patient Summary (HL7) | `$summary` on Patient | 2.0.1 |
| Audit | **ATNA** and **BALP**, audit trails and basic audit log patterns | AuditEvent | BALP 1.1.4 |

The versions are the ones published when this guide was checked, in December 2026. IHE profiles are free to read and use. Most are labelled "Trial Implementation": stable enough to build on, still open to change after testing.

### What the labs were tested against

The table names the version each part **describes**. The labs follow those profiles' requests and answers, but nothing in them is validated against the IHE profiles' own definitions: the shared health record loads only the IPS package, and no IHE package. These are the places where the labs knowingly depart from a profile:

- **ITI-68 Retrieve Document** should return the document's own bytes (a PDF, here). The labs read the Binary as a FHIR resource and decode it, because the mediator answers in FHIR JSON only, so that consent can be checked ([Part 12](../documents/)).
- **ITI-78 PDQm Query**: the mediator accepts a short list of search parameters and does not page its answers ([Part 9](../the-client-registry/)).
- **ITI-104 Patient Identity Feed**: the labs create and update patients; they do not merge (a `link` of type `replaced-by`) or delete through the feed ([Part 9](../the-client-registry/)).
- **ITI-91 Request Care Services Updates** is described in [Part 10](../the-facility-registry/), not run.
- **BALP**: the emergency-access AuditEvent in [Part 16](../consent/) is valid FHIR R4 but does not follow a BALP pattern exactly (its type is DICOM's `110110` "Patient Record", with no subtype).

A real exchange would load each profile's package into its FHIR servers and validate against it, and would test at an IHE Connectathon or with IHE's Gazelle test tools.

### What IHE calls what you build

IHE also has profiles that put several of these together. You will meet their names in tenders and national specifications:

| Profile | What it describes | In this guide |
|---|---|---|
| **MHDS**, Mobile Health Document Sharing (2.3.1) | a whole document-sharing exchange: MHD for documents, a patient registry (PMIR or PIXm and PDQm), mCSD, IUA for authorisation, BALP for audit, and a consent check | Parts [9](../the-client-registry/) to [16](../consent/), taken together |
| **PCF**, Privacy Consent on FHIR (1.1.0) | recording consents as FHIR Consent resources and enforcing them where data is shared | [Part 16](../consent/) |
| **QEDm**, Query for Existing Data for Mobile (3.0.0, from IHE's Patient Care Coordination domain) | searching a clinical data repository for problems, medicines, allergies, results | [Part 11](../the-shared-health-record/) |
| **mXDE**, Mobile Cross-Enterprise Document Data Element Extraction | pulling data elements out of shared documents, and linking each element back to its document | not built; [Part 12](../documents/) shares documents and data separately |
| **SVCM**, Sharing Valuesets, Codes, and Maps (1.5.1) | a terminology service's FHIR operations | not built; the [terminologies guide](../../terminology/terminology-server-operations/) runs one |
| **IUA**, Internet User Authorization (Revision 2.5) | OAuth 2.0 tokens (OAuth 2.0 is the usual way for a system to get a token to call an API; [Part 15](../security/#authorisation-in-three-places) explains it) that say which user is asking, in what role, for what purpose | [Part 16](../consent/), in a simplified form |

## Software for each piece

Because OpenHIE describes components rather than products, each has several implementations. Some open-source ones you will meet:

| Component | Examples |
|---|---|
| Interoperability layer | **OpenHIM**, which this guide uses |
| Client registry | **OpenCR** (IntraHealth; built on HAPI FHIR), **SanteMPI** (SanteSuite), **JeMPI** (Jembi, the makers of OpenHIM), **HAPI FHIR's MDM module**, which this guide uses |
| Facility registry | **GOFR** (IntraHealth), or any FHIR server holding mCSD resources, as here |
| Health worker registry | **iHRIS**; this guide keeps only a few practitioners in the facility registry ([Part 10](../the-facility-registry/)) and does not check qualifications or licences |
| Terminology service | **Open Concept Lab** (OCL), or any FHIR terminology server; the [terminologies guide](../../terminology/terminology-server-operations/) runs one |
| Shared health record | any FHIR server; here HAPI FHIR |
| HMIS | **DHIS2**, with [its own guide](../../dhis2/) |

This guide uses HAPI FHIR for the client registry because it is a plain FHIR server you may already know from the FHIR guide, and its matching rules are small enough to read in full. [Part 18](../in-production/) compares the client registries on the things that matter when choosing one, including how actively each is still maintained.

## The Northbrook exchange, mapped

| OpenHIE component | In this guide | Address in the workbench |
|---|---|---|
| Point-of-service systems | Python scripts acting as Riverside Clinic, the two hospitals and the laboratory | |
| Interoperability layer | OpenHIM 8.5.0, plus the guide's own mediator | `http://localhost:5001` (front door), `http://localhost:9010` (console) |
| Client registry | HAPI FHIR 9.0.0 with MDM, behind the mediator | `http://localhost:8084/fhir` |
| Facility and health worker registry | mCSD resources on the shared record's FHIR server | `http://localhost:8080/fhir` |
| Shared health record | HAPI FHIR 9.0.0 | `http://localhost:8080/fhir` |

The facility registry shares a server with the shared record to keep the workbench small. In production they would be separate services, run by different people: the facility list belongs to whoever is responsible for it in the ministry, not to the team that runs clinical data. Facilities still reach each through its own channel, so moving one to its own server later changes nothing for them. Sharing a server has a cost, though: a FHIR search can follow references from one resource to another, so a channel that went straight to the registry could also reach clinical records. The registry's reads go through the mediator, which passes only searches that stay inside the registry ([Part 4](../the-interoperability-layer/#the-northbrook-channels)).

In [Part 3](../your-exchange/) you start it all.

## Things to try

1. A hospital's system sends a patient's new address to the client registry. Which IHE transaction is that, and which actor sends it?

   <details><summary>What you should see</summary>

   ITI-104, Patient Identity Feed, from PIXm. The hospital's system is the **Patient Identity Source** actor and the client registry the **Patient Identifier Cross-reference Manager**. In FHIR it is a **conditional update**, `PUT [base]/Patient?identifier=<system>|<value>`: update the record that has that identifier, or create one if none does. It is the same request that registered the patient. [Part 5](../mediators/) sends one.

   </details>

2. Draw the Northbrook exchange as a table of who calls whom: for each of the four point-of-service systems, which OpenHIE components it reaches, and through what.

   <details><summary>What you should see</summary>

   Every one of them reaches everything through OpenHIM, and nothing else: the client registry, the shared health record and reads of the facility registry behind the mediator, and changes to the facility registry (the steward's alone) through a channel of their own. Riverside Clinic, the two hospitals and the laboratory never call a registry or the shared record themselves. That single front door is what lets [Part 4](../the-interoperability-layer/) log and check every request.

   </details>

3. Find the version change log of the OpenHIE Architecture Specification, and the date of its latest version.

   <details><summary>What you should see</summary>

   Version 5.2, August 2024, at the specification's GitBook site (linked under Sources). The log also shows that version 4.0 (September 2021) added a section of vaccine workflows, and moved the specification from PDF to GitBook: older releases, up to 3.0, were PDF documents. Cite the version you used, as a national plan should.

   </details>

## Sources

- OpenHIE, [Architecture Specification](https://guides.ohie.org/arch-spec/), version 5.2 (August 2024), and its [change log](https://guides.ohie.org/arch-spec/readme/change-log-and-versioning), checked 24 December 2026.
- IHE ITI, [PIXm 3.1.0](https://profiles.ihe.net/ITI/PIXm/), [PDQm 3.2.0](https://profiles.ihe.net/ITI/PDQm/), [PMIR 1.6.0](https://profiles.ihe.net/ITI/PMIR/), [mCSD 4.0.0](https://profiles.ihe.net/ITI/mCSD/), [MHD 4.2.5](https://profiles.ihe.net/ITI/MHD/), [BALP 1.1.4](https://profiles.ihe.net/ITI/BALP/), [MHDS 2.3.1](https://profiles.ihe.net/ITI/MHDS/), [PCF 1.1.0](https://profiles.ihe.net/ITI/PCF/), [SVCM 1.5.1](https://profiles.ihe.net/ITI/SVCM/), checked 24 December 2026; [IUA Revision 2.5](https://profiles.ihe.net/ITI/IUA/) (Trial Implementation, 18 June 2026), checked 25 December 2026.
- IHE PCC, [QEDm 3.0.0](https://profiles.ihe.net/PCC/QEDm/), checked 25 December 2026.
- Jembi, [JeMPI](https://github.com/jembi/JeMPI) (MPL-2.0), checked 25 December 2026.

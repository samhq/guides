---
title: "Sources"
description: "The architecture, profiles, specifications, codes, tools, papers and test runs this guide was written and checked against, in December 2026, with their versions and licences."
sidebar:
  order: 22
  label: "Sources"
---

Checked in December 2026. Every output in the guide comes from running the examples in `examples/hie` against the versions below, on 25 December 2026. Every person and record is synthetic, made by `data/generate.py`; no real patient's data appears anywhere in the guide.

## Versions used

| What | Version |
|---|---|
| OpenHIM core | Docker image `jembi/openhim-core:v8.5.0` (8.5.0, the latest release on GitHub; the `v8.5.1` image on Docker Hub is for Intel processors only) |
| OpenHIM console | Docker image `jembi/openhim-console:v1.18.2` |
| MongoDB | Docker image `mongo:7.0` (OpenHIM's own example setup uses 4.0) |
| HAPI FHIR | Docker image `hapiproject/hapi:v9.0.0-1`, twice: the shared health record, and the client registry with MDM |
| FHIR | R4 (4.0.1) |
| Python | 3.12 in the workbench (3.13 also tested), with requests 2.34.2, cryptography 51.0.1, DuckDB 2.0.1, Splink 5.0.0 (with pyarrow 27.0.0 and sqlglot 30.41.0) |

## Architecture

- OpenHIE, *OpenHIE Architecture Specification*, version 5.2 (August 2024), online at [guides.ohie.org/arch-spec](https://guides.ohie.org/arch-spec/), with its [change log](https://guides.ohie.org/arch-spec/readme/change-log-and-versioning): the layers, the component specifications (client registry, facility registry, health worker registry, terminology service, shared health record, interoperability layer) and the workflows (Parts 1, 2). Older releases were PDFs, such as Release 3.0 ([2020](https://ohie.org/wp-content/uploads/2020/12/OpenHIE-Specification-Release-3.0.pdf)). OpenHIE describes itself as producing an architecture and a community of practice, not software.

## IHE profiles

All published by IHE International at [profiles.ihe.net](https://profiles.ihe.net/ITI/), free to read and use, as "Trial Implementation" unless stated:

- **PIXm** 3.1.0, Patient Identifier Cross-referencing for Mobile: ITI-83 Mobile Patient Identifier Cross-reference Query, ITI-104 Patient Identity Feed FHIR ([profiles.ihe.net/ITI/PIXm](https://profiles.ihe.net/ITI/PIXm/)) (Parts 2, 9).
- **PDQm** 3.2.0, Patient Demographics Query for Mobile: ITI-78 Mobile Patient Demographics Query, ITI-119 Patient Demographics Match ([profiles.ihe.net/ITI/PDQm](https://profiles.ihe.net/ITI/PDQm/)) (Parts 2, 9).
- **PMIR** 1.6.0, Patient Master Identity Registry: ITI-93 Mobile Patient Identity Feed, ITI-94 Subscribe to Patient Updates ([profiles.ihe.net/ITI/PMIR](https://profiles.ihe.net/ITI/PMIR/)) (Parts 2, 9).
- **mCSD** 4.0.0, Mobile Care Services Discovery: ITI-90 Find Matching Care Services, ITI-91 Request Care Services Updates, ITI-130 Care Services Feed; the facility and jurisdiction Organization and Location profiles, HealthcareService, Practitioner, PractitionerRole and Endpoint; the Location Distance Option ([profiles.ihe.net/ITI/mCSD](https://profiles.ihe.net/ITI/mCSD/)) (Part 10).
- **MHD** 4.2.5, Mobile access to Health Documents: ITI-65 Provide Document Bundle, ITI-66, ITI-67 Find Document References, ITI-68 Retrieve Document, ITI-105, ITI-106; the Minimal ProvideBundle, SubmissionSet and DocumentReference profiles ([profiles.ihe.net/ITI/MHD](https://profiles.ihe.net/ITI/MHD/)) (Part 12).
- **BALP** 1.1.4, Basic Audit Log Patterns ([profiles.ihe.net/ITI/BALP](https://profiles.ihe.net/ITI/BALP/)); **ATNA**, Audit Trail and Node Authentication, in the IHE IT Infrastructure Technical Framework; **IUA** Revision 2.5 (18 June 2026), Internet User Authorization, including its JWT extension claims `subject_name`, `subject_organization_id`, `subject_role` and `purpose_of_use` ([profiles.ihe.net/ITI/IUA](https://profiles.ihe.net/ITI/IUA/)) (Parts 15, 16).
- **MHDS** 2.3.1, Mobile Health Document Sharing ([profiles.ihe.net/ITI/MHDS](https://profiles.ihe.net/ITI/MHDS/)); **PCF** 1.1.0, Privacy Consent on FHIR ([profiles.ihe.net/ITI/PCF](https://profiles.ihe.net/ITI/PCF/)); **SVCM** 1.5.1, Sharing Valuesets, Codes, and Maps ([profiles.ihe.net/ITI/SVCM](https://profiles.ihe.net/ITI/SVCM/)); **mXDE**, Mobile Cross-Enterprise Document Data Element Extraction (ITI); and **QEDm** 3.0.0, Query for Existing Data for Mobile, from IHE Patient Care Coordination ([profiles.ihe.net/PCC/QEDm](https://profiles.ihe.net/PCC/QEDm/)) (Part 2). **360X**, Closed Loop Referral, IHE PCC (Part 14).
- IHE, *Health Information Exchange: Enabling Document Sharing Using IHE Profiles* (white paper), for XDS and XCA (Part 12).

## FHIR and HL7

- HL7, FHIR R4 (4.0.1): [Subscription](https://hl7.org/fhir/R4/subscription.html) (Part 13); [Task](https://hl7.org/fhir/R4/task.html), [ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html), [workflow](https://hl7.org/fhir/R4/workflow.html) and [workflow management](https://hl7.org/fhir/R4/workflow-management.html) (Part 14); [Consent](https://hl7.org/fhir/R4/consent.html) and [security labels](https://hl7.org/fhir/R4/security-labels.html) (Part 16); [DocumentReference](https://hl7.org/fhir/R4/documentreference.html), [Binary](https://hl7.org/fhir/R4/binary.html) and [List](https://hl7.org/fhir/R4/list.html) (Part 12); [AuditEvent](https://hl7.org/fhir/R4/auditevent.html) (Parts 15, 16); conditional create and update, transactions and `_include` (throughout).
- HL7, *Subscriptions R5 Backport* implementation guide ([hl7.org/fhir/uv/subscriptions-backport](https://hl7.org/fhir/uv/subscriptions-backport/)) (Part 13), and HAPI FHIR's [SubscriptionTopicDispatcher](https://hapifhir.io/hapi-fhir/apidocs/hapi-fhir-jpaserver-subscription/ca/uhn/fhir/jpa/topic/SubscriptionTopicDispatcher.html) documentation on its partial R4 support.
- IETF, RFC 7519 (JSON Web Token) and RFC 7518 (JSON Web Algorithms, ES256) (Part 16).
- HL7, *International Patient Summary* implementation guide 2.0.1 ([hl7.org/fhir/uv/ips](https://hl7.org/fhir/uv/ips/)) (Part 11), with FHIR [Part 29](../../fhir/patient-summaries/) for the details.
- HL7 Terminology (THO): v3 ActCode (`PSY`, `HIV`, `ETH`, `SUD`, `OPTIN`, `AMB`, `IMP`), v3 ActReason (`ETREAT`), v3 ParticipationType (`IRCP`), v3 RoleCode (`HOSP`, `PC`, `COMM`, `MBL`), location-physical-type (`bu`, `jdn`), service-type (`117`, `124`, `141`, `159`), consentscope, observation-category, condition-clinical, v2-0074. Displays checked with tx.fhir.org on 23 December 2026.

## Software

- OpenHIM: [openhim.org](https://openhim.org/) and its documentation (about, [mediators](https://openhim.org/docs/configuration/mediators), [channels](https://openhim.org/docs/configuration/channels), [the API](https://openhim.org/docs/api/introduction/welcome)); [openhim-core-js](https://github.com/jembi/openhim-core-js) and [openhim-console](https://github.com/jembi/openhim-console), MPL-2.0. Behaviour described from running it: basic and mutual-TLS client authentication, `X-OpenHIM-ClientID` and `X-OpenHIM-TransactionID` headers on routed requests, 401 for clients not allowed on a channel, the keystore API accepting RSA keys only, and `POST /restart` (Parts 4, 5, 15).
- HAPI FHIR: [hapifhir.io](https://hapifhir.io/), Apache-2.0; the [MDM documentation](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm.html), [rules](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_rules.html) and [operations](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_operations.html); the JPA server starter's `application.yaml` and default `mdm-rules.json` in the 9.0.0 image. Behaviour described from running it: asynchronous linking; `$mdm-query-links` returning at most 100 links a page; candidate searches on `address` matching every record; search paging stopping after 2,000 results (reproduced directly on the server's own port); `$mdm-match` scoring a Patient with the MDM rules; merged golden records keeping their EUID and the survivor receiving it as a second EUID; `fhirPath` match fields; search results reused for up to a minute unless `Cache-Control: no-cache`; `urn:uuid` placeholders in `Attachment.url` resolved in transactions; rest-hook notifications sent as `PUT <endpoint>/<type>/<id>` (Parts 9, 11, 12, 13, 16).
- Splink: [documentation](https://moj-analytical-services.github.io/splink/) and the 5.0.0 package from PyPI, MIT, UK Ministry of Justice (Part 8). DuckDB: [duckdb.org](https://duckdb.org/), MIT.
- MongoDB Community Server: SSPL ([mongodb.com](https://www.mongodb.com/legal/licensing/community-edition)).
- OpenCR: [documentation](https://intrahealth.github.io/client-registry/), IntraHealth International; SanteMPI: [SanteSuite](https://help.santesuite.org/santempi/), Apache-2.0; JeMPI: [github.com/jembi/JeMPI](https://github.com/jembi/JeMPI), MPL-2.0 (Parts 2, 18).
- The national exchanges in Part 18: the OpenHIE wiki, Regenstrief Institute, OpenHIE and SAVICS pages on Rwanda's RHEA and RHIES; ThoughtWorks' 2016 account of Bangladesh's shared health record pilot. Each is linked from [Part 18](../in-production/#sources).

## Record linkage

- Ivan P. Fellegi and Alan B. Sunter, "A Theory for Record Linkage", *Journal of the American Statistical Association* 64, no. 328 (1969): 1183–1210 (Part 7).
- William E. Winkler, "String Comparator Metrics and Enhanced Decision Rules in the Fellegi-Sunter Model of Record Linkage", *Proceedings of the Section on Survey Research Methods*, American Statistical Association (1990), for the Jaro-Winkler comparator (Part 7).
- Lawrence Philips, "The Double Metaphone Search Algorithm", *C/C++ Users Journal* 18, no. 6 (2000) (Part 9).
- Peter Christen, *Data Matching* (Springer, 2012); Thomas N. Herzog, Fritz J. Scheuren and William E. Winkler, *Data Quality and Record Linkage Techniques* (Springer, 2007), for blocking, clustering, evaluation and clerical review (Parts 6, 7).

## Codes

| Code system | Codes used | Terms |
|---|---|---|
| LOINC | 85354-9, 8480-6, 8462-4, 2160-0, 4548-4, 18842-5, 59284-0 | Free, including commercial use, under the LOINC licence, with its copyright notice ([loinc.org/license](https://loinc.org/license/)). See the [terminologies guide](../../terminology/loinc/#licence) |
| SNOMED CT | 59621000, 38341003, 35489007, 108252007, 3457005 | Concept identifiers and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0; other uses need an Affiliate Licence, free in member countries. See the [terminologies guide](../../terminology/snomed-ct-in-practice/#licensing) |
| ATC (WHO Collaborating Centre for Drug Statistics Methodology, Oslo) | C08CA01 | Copyright of the Centre; a reference to the Centre is required; ask before building the index into a product. See the [terminologies guide](../../terminology/other-code-systems/#atc-medicines-by-class) |

## Clinical words

- MedlinePlus (US National Library of Medicine): [Creatinine test](https://medlineplus.gov/lab-tests/creatinine-test/), [Amlodipine](https://medlineplus.gov/druginfo/meds/a692044.html) and [Hemoglobin A1C (HbA1c) test](https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/) (Parts 1, 13), checked 25 December 2026.
- MSD Manual Professional Version, [Hypertensive emergencies](https://www.msdmanuals.com/professional/cardiovascular-disorders/hypertension/hypertensive-emergencies), reviewed February 2025, for hypertensive urgency (Part 12), checked 25 December 2026.

## The test runs

Every lab was run in order, from empty servers, in the workbench image on amd64, on 25 December 2026, and again on 26 December 2026 after the last changes; the outputs in the guide are from those runs. `run.py` then ran every lab again against the same servers, with all checks passing: 63 checks, including 78 attempts to get around consent, the client and facility registries' channels, the subscription, registration and write rules and the break-the-glass rules, the consent evaluator's 35 cases, and a check that the mediator's heartbeats reach OpenHIM and that it reads OpenHIM's answers. CI runs `run.py` twice on every change, on fresh servers, then compares every output block marked on the pages with a new run, including the answers to "Things to try" that have code and an output (`exercises.py`). The other exercises were run by hand against the same servers, and their answers come from those runs.

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| OpenHIE Architecture Specification | Creative Commons Attribution 4.0 (as stated in its releases) | Reuse and adapt it with attribution |
| IHE profiles (PIXm, PDQm, PMIR, mCSD, MHD, MHDS, BALP, IUA, PCF, SVCM, QEDm, 360X) | Copyright IHE International; free to read and to implement | Build products and exchanges on them without fees; testing at Connectathons has its own terms |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| HL7 Terminology (THO) | CC0 for content HL7 developed; third-party code systems listed there keep their own terms | Free to use; check each external code system separately |
| International Patient Summary (HL7) | Published by HL7, free to read and implement | The code systems inside a summary keep their own terms (rows below) |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets needs an Affiliate Licence. See the [terminologies guide](../../terminology/snomed-ct-in-practice/#licensing) |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide](../../terminology/loinc/#licence) |
| ATC classification (WHO Collaborating Centre, Oslo) | Copyright of the Centre; a reference to the Centre is required; no commercial copying or distribution of the index, and no changes to it, without permission | Ask the Centre before building the index into a product |
| OpenHIM core and console (Jembi) | MPL-2.0 | Free to run and change; changes to its own files must be shared under the same licence if you distribute them |
| MongoDB Community Server | Server Side Public License (SSPL), not an OSI-approved open-source licence | Free as OpenHIM's internal database; offering MongoDB itself as a service to others would oblige you to publish the source of your whole service |
| HAPI FHIR | Apache-2.0 | Free to use and change, including commercially |
| Splink (UK Ministry of Justice), DuckDB | MIT | Free to use and change |
| pyca/cryptography, requests | Apache-2.0 or BSD (cryptography); Apache-2.0 (requests) | Free to use |
| OpenCR, SanteMPI, JeMPI | Mentioned only: OpenCR's licence on its repository; SanteMPI Apache-2.0; JeMPI MPL-2.0 | Check each before choosing it |

Where these terms come from:

- OpenHIE, *Specification Release 3.0* licence statement ([ohie.org](https://ohie.org/wp-content/uploads/2020/12/OpenHIE-Specification-Release-3.0.pdf)).
- IHE International, [profiles.ihe.net](https://profiles.ihe.net/) (copyright and legal statements on each profile).
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)); HL7, *THO License* ([terminology.hl7.org](https://terminology.hl7.org/license.html)).
- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)) and *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- WHO Collaborating Centre for Drug Statistics Methodology, *Copyright/Disclaimer* ([atcddd.fhi.no](https://atcddd.fhi.no/atc/)).
- MongoDB, *Community Edition licensing* ([mongodb.com](https://www.mongodb.com/legal/licensing/community-edition)); the projects' own repositories for OpenHIM, HAPI FHIR, Splink, DuckDB, cryptography and requests.

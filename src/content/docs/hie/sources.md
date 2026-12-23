---
title: "Sources"
description: "The architecture, profiles, specifications, codes, tools, papers and test runs this guide was written and checked against, in December 2026, with their versions and licences."
sidebar:
  order: 22
  label: "Sources"
---

Checked in December 2026. Every output in the guide comes from running the examples in `examples/hie` against the versions below, on 23 December 2026. Every person and record is synthetic, made by `data/generate.py`; no real patient's data appears anywhere in the guide.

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

- OpenHIE, *OpenHIE Architecture Specification*: the online edition ([guides.ohie.org/arch-spec](https://guides.ohie.org/arch-spec/)) and Release 3.0 ([PDF, 2020](https://ohie.org/wp-content/uploads/2020/12/OpenHIE-Specification-Release-3.0.pdf)): the layers, the component specifications (client registry, facility registry, health worker registry, terminology service, shared health record, interoperability layer) and the workflows (Parts 1, 2). OpenHIE describes itself as producing an architecture and a community of practice, not software.

## IHE profiles

All published by IHE International at [profiles.ihe.net](https://profiles.ihe.net/ITI/), free to read and use, as "Trial Implementation" unless stated:

- **PIXm** 3.1.0, Patient Identifier Cross-referencing for Mobile: ITI-83 Mobile Patient Identifier Cross-reference Query, ITI-104 Patient Identity Feed FHIR ([profiles.ihe.net/ITI/PIXm](https://profiles.ihe.net/ITI/PIXm/)) (Parts 2, 9).
- **PDQm** 3.2.0, Patient Demographics Query for Mobile: ITI-78 Mobile Patient Demographics Query, ITI-119 Patient Demographics Match ([profiles.ihe.net/ITI/PDQm](https://profiles.ihe.net/ITI/PDQm/)) (Parts 2, 9).
- **PMIR** 1.6.0, Patient Master Identity Registry: ITI-93 Mobile Patient Identity Feed, ITI-94 Subscribe to Patient Updates ([profiles.ihe.net/ITI/PMIR](https://profiles.ihe.net/ITI/PMIR/)) (Parts 2, 9).
- **mCSD** 4.0.0, Mobile Care Services Discovery: ITI-90 Find Matching Care Services, ITI-91 Request Care Services Updates; the facility and jurisdiction Organization and Location profiles, HealthcareService, Practitioner, PractitionerRole and Endpoint; the Location Distance Option ([profiles.ihe.net/ITI/mCSD](https://profiles.ihe.net/ITI/mCSD/)) (Part 10).
- **MHD** 4.2.5, Mobile access to Health Documents: ITI-65 Provide Document Bundle, ITI-66, ITI-67 Find Document References, ITI-68 Retrieve Document, ITI-105, ITI-106; the Minimal ProvideBundle, SubmissionSet and DocumentReference profiles ([profiles.ihe.net/ITI/MHD](https://profiles.ihe.net/ITI/MHD/)) (Part 12).
- **BALP** 1.1.4, Basic Audit Log Patterns ([profiles.ihe.net/ITI/BALP](https://profiles.ihe.net/ITI/BALP/)); **ATNA**, Audit Trail and Node Authentication, in the IHE IT Infrastructure Technical Framework; **IUA**, Internet User Authorization ([profiles.ihe.net/ITI/IUA](https://profiles.ihe.net/ITI/IUA/)) (Part 15).
- IHE, *Health Information Exchange: Enabling Document Sharing Using IHE Profiles* (white paper), for XDS and XCA (Part 12).

## FHIR and HL7

- HL7, FHIR R4 (4.0.1): [Subscription](https://hl7.org/fhir/R4/subscription.html) (Part 13); [Task](https://hl7.org/fhir/R4/task.html), [ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html), [workflow](https://hl7.org/fhir/R4/workflow.html) and [workflow management](https://hl7.org/fhir/R4/workflow-management.html) (Part 14); [Consent](https://hl7.org/fhir/R4/consent.html) and [security labels](https://hl7.org/fhir/R4/security-labels.html) (Part 16); [DocumentReference](https://hl7.org/fhir/R4/documentreference.html), [Binary](https://hl7.org/fhir/R4/binary.html) and [List](https://hl7.org/fhir/R4/list.html) (Part 12); [AuditEvent](https://hl7.org/fhir/R4/auditevent.html) (Parts 15, 16); conditional create and update, transactions and `_include` (throughout).
- HL7, *Subscriptions R5 Backport* implementation guide ([hl7.org/fhir/uv/subscriptions-backport](https://hl7.org/fhir/uv/subscriptions-backport/)) (Part 13).
- HL7, *International Patient Summary* implementation guide 2.0.1 ([hl7.org/fhir/uv/ips](https://hl7.org/fhir/uv/ips/)) (Part 11), with FHIR [Part 26](../../fhir/patient-summaries/) for the details.
- HL7 Terminology (THO): v3 ActCode (`PSY`, `HIV`, `ETH`, `SUD`, `OPTIN`, `AMB`, `IMP`), v3 ActReason (`ETREAT`), v3 ParticipationType (`IRCP`), v3 RoleCode (`HOSP`, `PC`, `COMM`, `MBL`), location-physical-type (`bu`, `jdn`), service-type (`117`, `124`, `141`, `159`), consentscope, observation-category, condition-clinical, v2-0074. Displays checked with tx.fhir.org on 23 December 2026.

## Software

- OpenHIM: [openhim.org](https://openhim.org/) and its documentation (about, [mediators](https://openhim.org/docs/configuration/mediators), [channels](https://openhim.org/docs/configuration/channels), [the API](https://openhim.org/docs/api/introduction/welcome)); [openhim-core-js](https://github.com/jembi/openhim-core-js) and [openhim-console](https://github.com/jembi/openhim-console), MPL-2.0. Behaviour described from running it: basic and mutual-TLS client authentication, `X-OpenHIM-ClientID` and `X-OpenHIM-TransactionID` headers on routed requests, 401 for clients not allowed on a channel, the keystore API accepting RSA keys only, and `POST /restart` (Parts 4, 5, 15).
- HAPI FHIR: [hapifhir.io](https://hapifhir.io/), Apache-2.0; the [MDM documentation](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm.html), [rules](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_rules.html) and [operations](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_operations.html); the JPA server starter's `application.yaml` and default `mdm-rules.json` in the 9.0.0 image. Behaviour described from running it: asynchronous linking; `$mdm-query-links` returning at most 100 links a page; candidate searches on `address` matching every record; search paging stopping after 2,000 results; search results reused for up to a minute unless `Cache-Control: no-cache`; `urn:uuid` placeholders in `Attachment.url` resolved in transactions; the masterIdentifier search by value only; rest-hook notifications sent as `PUT <endpoint>/<type>/<id>` (Parts 9, 11, 12, 13, 16).
- Splink: [documentation](https://moj-analytical-services.github.io/splink/) and the 5.0.0 package from PyPI, MIT, UK Ministry of Justice (Part 8). DuckDB: [duckdb.org](https://duckdb.org/), MIT.
- MongoDB Community Server: SSPL ([mongodb.com](https://www.mongodb.com/legal/licensing/community-edition)).
- OpenCR: [documentation](https://intrahealth.github.io/client-registry/), IntraHealth International; SanteMPI: [SanteSuite](https://help.santesuite.org/santempi/), Apache-2.0 (Parts 2, 18).

## Record linkage

- Ivan P. Fellegi and Alan B. Sunter, "A Theory for Record Linkage", *Journal of the American Statistical Association* 64, no. 328 (1969): 1183–1210 (Part 7).
- William E. Winkler, "String Comparator Metrics and Enhanced Decision Rules in the Fellegi-Sunter Model of Record Linkage", *Proceedings of the Section on Survey Research Methods*, American Statistical Association (1990), for the Jaro-Winkler comparator (Part 7).
- Lawrence Philips, "The Double Metaphone Search Algorithm", *C/C++ Users Journal* 18, no. 6 (2000) (Part 9).
- Peter Christen, *Data Matching* (Springer, 2012); Thomas N. Herzog, Fritz J. Scheuren and William E. Winkler, *Data Quality and Record Linkage Techniques* (Springer, 2007), for blocking, clustering, evaluation and clerical review (Parts 6, 7).

## Codes

| Code system | Codes used | Terms |
|---|---|---|
| LOINC | 85354-9, 8480-6, 8462-4, 2160-0, 4548-4, 18842-5, 11488-4, 59284-0 | Free, including commercial use, under the LOINC licence, with its copyright notice ([loinc.org/license](https://loinc.org/license/)). See the [terminologies guide](../../terminology/loinc/#licence) |
| SNOMED CT | 59621000, 38341003, 35489007, 108252007, 3457005 | Concept identifiers and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0; other uses need an Affiliate Licence, free in member countries. See the [terminologies guide](../../terminology/snomed-ct-in-practice/#licensing) |
| ATC (WHO Collaborating Centre for Drug Statistics Methodology, Oslo) | C08CA01 | Copyright of the Centre; a reference to the Centre is required; ask before building the index into a product. See the [terminologies guide](../../terminology/other-code-systems/#atc-medicines-by-class) |

## The test runs

Every lab was run in order, from empty servers, in the workbench image on amd64, on 23 December 2026, and the outputs in the guide are from that run. `run.py` then ran every lab twice more against the same servers, with all checks passing both times. CI runs `run.py` twice on every change, on fresh servers.

---
title: "Glossary"
description: "Glossary for the HIE guide: exchange architecture, OpenHIM, patient identity and record linkage, the client registry, IHE profiles, documents, workflow, security and consent."
sidebar:
  order: 20
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| anchor pairs | Pairs of records that are almost certainly the same person for a reason independent of the fields being measured, such as a shared national ID; used to estimate m without labels ([Part 7](../record-linkage-by-hand/#4-the-model-m-and-u)) |
| ATNA | Audit Trail and Node Authentication: the IHE profile for mutual TLS between systems and audit messages sent to an audit repository ([Part 15](../security/#audit)) |
| AuditEvent | The FHIR resource for an audit record: who did what to which data, when, why and with what result |
| BALP | Basic Audit Log Patterns: an IHE profile saying how to fill AuditEvent for common operations |
| blocking | Comparing only pairs of records that share something (a phone, a birth date), so that linkage does not compare every pair ([Part 7](../record-linkage-by-hand/#3-block)) |
| break the glass | Emergency access to records a patient's consent would otherwise withhold, always recorded ([Part 16](../consent/#run-it)) |
| candidate search | HAPI MDM's blocking: FHIR searches with a new record's values, whose results are the only records it is compared with ([Part 9](../the-client-registry/#the-matching-rules)) |
| channel | In OpenHIM, a rule saying which requests (path, methods) from which roles go to which routes ([Part 4](../the-interoperability-layer/#channels-and-routes)) |
| client | In OpenHIM, a system that calls the exchange, with an ID, credentials and roles ([Part 4](../the-interoperability-layer/#clients-and-roles)) |
| client registry (CR) | The component that links each person's records across facilities and gives each person an enterprise ID; also called a master patient index ([Part 9](../the-client-registry/)) |
| clustering | Joining accepted pairs into groups of records that are one person; A–B and B–C make A, B and C one cluster ([Part 7](../record-linkage-by-hand/#7-clusters)) |
| comparison level | How closely a field agrees between two records: same, close, different, or missing ([Part 7](../record-linkage-by-hand/#2-compare-with-levels)) |
| conditional update | `PUT /Patient?identifier=...`: create if nothing matches, update if one record does; makes retries safe |
| Consent | The FHIR resource recording a patient's choices about who may see what; FHIR stores it, something else must enforce it ([Part 16](../consent/)) |
| data steward | The person or team who looks after a registry's quality: reviews possible matches, merges and splits people, handles complaints ([Part 9](../the-client-registry/#the-data-steward)) |
| DocumentReference | The FHIR resource describing a document: type, patient, author, date, format, size, hash and where it is ([Part 12](../documents/)) |
| Double Metaphone | A phonetic code for names: Nasrin and Nasreen both become `NSRN` ([Part 9](../the-client-registry/#the-matching-rules)) |
| enterprise ID (EUID) | The lasting identifier a client registry gives a person; in this exchange, the person is `Patient/<EUID>` |
| expectation maximisation (EM) | A way to estimate m and u from unlabelled pairs by alternating between scoring and re-estimating ([Part 8](../record-linkage-with-splink/#training)) |
| facility registry (FR) | The agreed list of facilities and the services they offer; also called a master facility list ([Part 10](../the-facility-registry/)) |
| false match | Two different people's records joined; the more dangerous mistake ([Part 6](../patient-identity/#two-kinds-of-mistake)) |
| Fellegi-Sunter | The probabilistic record-linkage model of Fellegi and Sunter (1969): weights log₂(m/u) summed per pair, with thresholds ([Part 7](../record-linkage-by-hand/)) |
| golden record | In HAPI MDM, the Patient that stands for a person, created and kept up to date from its linked source records ([Part 9](../the-client-registry/#source-records-golden-records-links)) |
| health information exchange (HIE) | Shared infrastructure that lets separate health systems share information without replacing them ([Part 1](../what-is-hie/)) |
| health worker registry (HWR) | The agreed list of health workers, their qualifications and where they work |
| IHE | Integrating the Healthcare Enterprise: an international organisation that writes profiles saying exactly how to use standards for common jobs, and tests them at Connectathons |
| interoperability layer (IOL) | The exchange's single front door: authentication, routing, translation, orchestration and audit ([Part 4](../the-interoperability-layer/)) |
| International Patient Summary (IPS) | An HL7 standard for a short patient summary as a FHIR document; HAPI generates one with `$summary` ([Part 11](../the-shared-health-record/#the-patient-summary)) |
| Jaro-Winkler | A string similarity for names, from 0 to 1, that favours strings starting the same way ([Part 7](../record-linkage-by-hand/#2-compare-with-levels)) |
| m probability | How often a comparison level occurs between two records of the same person |
| mCSD | Mobile Care Services Discovery: the IHE profile for facilities, organisations, services and health workers in FHIR ([Part 10](../the-facility-registry/#mcsd)) |
| MDM | Master data management: here, HAPI FHIR's module that matches records and keeps golden records ([Part 9](../the-client-registry/)) |
| mediator | A service registered with OpenHIM that handles a channel's requests, calls other systems on their behalf, and reports what it did ([Part 5](../mediators/)) |
| MHD | Mobile access to Health Documents: the IHE profile for sharing documents in FHIR ([Part 12](../documents/)) |
| missed match | One person's records left apart: a fragmented record ([Part 6](../patient-identity/#two-kinds-of-mistake)) |
| mutual TLS | TLS in which the client also presents a certificate; OpenHIM identifies the client by its fingerprint ([Part 15](../security/#clients-with-certificates)) |
| OpenHIE | A global community of practice that maintains a reference architecture for health information exchanges ([Part 2](../the-openhie-architecture/)) |
| OpenHIM | Open Health Information Mediator: an open-source interoperability layer ([Part 4](../the-interoperability-layer/)) |
| orchestration | A call a mediator made for a request, recorded in OpenHIM's transaction log with its own request and response ([Part 5](../mediators/#answering-openhim)) |
| PDQm | Patient Demographics Query for Mobile: the IHE profile for finding patients by demographics (ITI-78) ([Part 9](../the-client-registry/#pdqm-find-a-patient)) |
| PIXm | Patient Identifier Cross-referencing for Mobile: the IHE profile for a patient's identifiers in other systems (ITI-83) ([Part 9](../the-client-registry/#pixm-identifiers-elsewhere)) |
| PMIR | Patient Master Identity Registry: the IHE profile for an identity feed with merges, and subscriptions to identity changes |
| possible match | A pair a registry is not sure about, left for a person to decide |
| precision | Of the pairs a method joined, the share that are really the same person ([Part 6](../patient-identity/#measuring-a-match)) |
| prior | How likely two random records are to match before looking at them; turns a score into a probability ([Part 7](../record-linkage-by-hand/#5-the-prior-and-the-threshold)) |
| recall | Of the pairs that are really the same person, the share a method joined ([Part 6](../patient-identity/#measuring-a-match)) |
| record linkage | Finding records that belong to the same person (or thing) across or within datasets; also called entity resolution or data matching |
| route | In OpenHIM, where a channel sends a request: host, port, and optionally a path transform |
| security label | A code in `meta.security` saying how sensitive a resource is, such as `PSY` for psychiatry disorder information ([Part 16](../consent/#the-exchanges-default-policy)) |
| shared health record (SHR) | The repository of clinical records that several facilities need, kept by person ([Part 11](../the-shared-health-record/)) |
| source record | In HAPI MDM, a facility's registration as sent; linked to a golden record |
| Splink | An open-source record-linkage library implementing Fellegi-Sunter with EM, on DuckDB, Spark and other backends ([Part 8](../record-linkage-with-splink/)) |
| standardisation | Putting records into one form before comparing them: case, punctuation, honorifics, romanisation ([Part 7](../record-linkage-by-hand/#1-standardise)) |
| store and forward | A facility system that keeps working offline and sends its records when connected again ([Part 18](../in-production/#facilities-that-go-offline)) |
| Subscription | The FHIR resource asking a server to notify an endpoint when matching resources are created or updated ([Part 13](../notifications/)) |
| Task | The FHIR resource for a piece of work and its progress: owner, status, output ([Part 14](../orders-and-referrals/)) |
| terminology service (TS) | The component that serves code systems, value sets and maps |
| transaction (OpenHIM) | OpenHIM's record of one request through the front door: client, channel, request, response, status, orchestrations ([Part 4](../the-interoperability-layer/#the-transaction-log)) |
| u probability | How often a comparison level occurs between two records of different people |
| veto | A rule that stops a pair being joined whatever its score, such as birth dates years apart ([Part 7](../record-linkage-by-hand/#6-vetoes)) |
| XDS, XCA | IHE's SOAP-based profiles for document sharing within and between communities; MHD is their FHIR face ([Part 12](../documents/#where-mhd-sits)) |

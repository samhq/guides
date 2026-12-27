---
title: "Glossary"
description: "Glossary for the HIE guide: exchange architecture, OpenHIM, patient identity and record linkage, the client registry, IHE profiles, documents, workflow, security and consent."
sidebar:
  order: 20
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| 360X | IHE's profile for closed-loop referrals: the referral, its acceptance, the appointment and the report back ([Part 14](../orders-and-referrals/#other-ways-to-do-it)) |
| ADX, mADX | Formats for aggregate data (counts per facility and period) sent to a health management information system; mADX is the FHIR form ([Part 18](../in-production/#governance)) |
| amlodipine | A medicine for high blood pressure; Nasrin's dose is one of the facts her clinic and the hospital must agree on ([Part 1](../what-is-hie/)) |
| anchor pairs | Pairs of records that are almost certainly the same person for a reason independent of the fields being measured, such as a shared national ID; used to estimate m without labels ([Part 7](../record-linkage-by-hand/#4-the-model-m-and-u)) |
| ATNA | Audit Trail and Node Authentication: the IHE profile for mutual TLS between systems and audit messages sent to an audit repository ([Part 15](../security/#audit)) |
| AuditEvent | The FHIR resource for an audit record: who did what to which data, when, why and with what result |
| BALP | Basic Audit Log Patterns: an IHE profile saying how to fill AuditEvent for common operations |
| Binary | The FHIR resource for raw content with a content type, such as a document's PDF ([Part 12](../documents/#three-resources-per-document)) |
| blocking | Comparing only pairs of records that share something (a phone, a birth date), so that linkage does not compare every pair ([Part 7](../record-linkage-by-hand/#3-block)) |
| break the glass | Emergency access to one patient's records that their consent would otherwise withhold; here it needs a doctor's signed user token, and is always recorded ([Part 16](../consent/#breaking-the-glass)) |
| Bundle | A FHIR resource that holds other resources: a search result (`searchset`), a transaction, a batch, a document or a message ([FHIR primer](../../fhir-primer/#bundles-and-transactions)) |
| candidate search | HAPI MDM's blocking: FHIR searches with a new record's values, whose results are the only records it is compared with ([Part 9](../the-client-registry/#the-matching-rules)) |
| CDA | Clinical Document Architecture: HL7's XML standard for clinical documents, from before FHIR; what most XDS networks carry ([Part 12](../documents/#where-mhd-sits)) |
| certificate authority (CA) | Whoever signs certificates; a client trusts a certificate if it trusts the CA that signed it. The exchange runs its own test CA ([Part 15](../security/#tls-with-the-exchanges-own-certificate)) |
| chained search | A FHIR search through a reference, such as `location.partof=...` on HealthcareService ([Part 10](../the-facility-registry/#things-to-try)) |
| chaining | In record linkage, clustering that joins people through a wrong pair: A–B is wrong, B–C is right, and A, B and C become one cluster ([Part 7](../record-linkage-by-hand/#7-clusters)) |
| channel | In OpenHIM, a rule saying which requests (path, methods) from which roles go to which routes ([Part 4](../the-interoperability-layer/#channels-and-routes)) |
| clerical review | People reviewing samples of joined pairs and near misses, to measure a linkage without a truth file and to tune it ([Part 6](../patient-identity/#measuring-a-match)) |
| client | In OpenHIM, a system that calls the exchange, with an ID, credentials and roles ([Part 4](../the-interoperability-layer/#clients-and-roles)) |
| client registry (CR) | The component that links each person's records across facilities and gives each person an enterprise ID; also called a master patient index ([Part 9](../the-client-registry/)) |
| clustering | Joining accepted pairs into groups of records that are one person; A–B and B–C make A, B and C one cluster ([Part 7](../record-linkage-by-hand/#7-clusters)) |
| comparison level | How closely a field agrees between two records: same, close, different, or missing ([Part 7](../record-linkage-by-hand/#2-compare-with-levels)) |
| Composition | The first entry of a FHIR document, such as a patient summary: it lists the entries in each section and has a readable narrative for each ([Part 11](../the-shared-health-record/#the-patient-summary)) |
| conditional update | `PUT /Patient?identifier=...`: create if nothing matches, update if one record does; makes retries safe |
| Consent | The FHIR resource recording a patient's choices about who may see what; FHIR stores it, something else must enforce it ([Part 16](../consent/)) |
| creatinine | A waste product that healthy kidneys filter out of the blood; a blood test of it shows how well the kidneys work ([Part 1](../what-is-hie/)) |
| CRL, OCSP | A certificate revocation list, and the Online Certificate Status Protocol: two ways to check whether a certificate was revoked; OpenHIM uses neither ([Part 15](../security/#clients-with-certificates)) |
| data steward | The person or team who looks after a registry's quality: reviews possible matches, merges and splits people, handles complaints ([Part 9](../the-client-registry/#the-data-steward)) |
| deterministic matching | Linkage by rules, such as "the same national ID"; easy to explain, and misses everything written differently ([Part 6](../patient-identity/#two-ways-to-match)) |
| DocumentReference | The FHIR resource describing a document: type, patient, author, date, format, size, hash and where it is ([Part 12](../documents/)) |
| Double Metaphone | A phonetic code for names: Nasrin and Nasreen both become `NSRN` ([Part 9](../the-client-registry/#the-matching-rules)) |
| EMR (electronic medical record) | A clinic's or hospital's system for recording patients' care; the same thing as an EHR (electronic health record) |
| enterprise ID (EUID) | The lasting identifier a client registry gives a person; in this exchange, the person is `Patient/<EUID>` |
| expectation maximisation (EM) | A way to estimate m and u from unlabelled pairs by alternating between scoring and re-estimating ([Part 8](../record-linkage-with-splink/#training)) |
| facility registry (FR) | The agreed list of facilities and the services they offer; also called a master facility list ([Part 10](../the-facility-registry/)) |
| false match | Two different people's records joined; the more dangerous mistake ([Part 6](../patient-identity/#two-kinds-of-mistake)) |
| Fellegi-Sunter | The probabilistic record-linkage model of Fellegi and Sunter (1969): weights log₂(m/u) summed per pair, with thresholds ([Part 7](../record-linkage-by-hand/)) |
| FHIR | Fast Healthcare Interoperability Resources: HL7's standard for health data as resources with a REST API; the exchange's messages are FHIR ([FHIR primer](../../fhir-primer/)) |
| FHIRPath | HL7's path language for selecting elements of a FHIR resource, such as `name.given`; HAPI's matching rules can use it ([Part 9](../the-client-registry/#the-matching-rules)) |
| fingerprint | A short hash of a certificate; OpenHIM finds a client by its certificate's fingerprint ([Part 15](../security/#clients-with-certificates)) |
| golden record | In HAPI MDM, the Patient that stands for a person, created and kept up to date from its linked source records ([Part 9](../the-client-registry/#source-records-golden-records-links)) |
| HbA1c | A blood test of the average blood sugar over the past two to three months; 5.7% to 6.4% is the prediabetes range ([Part 13](../notifications/)) |
| health information exchange (HIE) | Shared infrastructure that lets separate health systems share information without replacing them ([Part 1](../what-is-hie/)) |
| health worker registry (HWR) | The agreed list of health workers, their qualifications and where they work |
| heartbeat | A mediator's regular message to OpenHIM saying it is alive; OpenHIM's answer carries the mediator's settings when they change ([Part 5](../mediators/#heartbeats-and-settings)) |
| HL7 | Health Level Seven International, the organisation that publishes FHIR, CDA and HL7 version 2 |
| HMIS (health management information system) | A national or district system for aggregate health reporting, such as monthly counts from each facility; DHIS2 is the most widely used |
| hypertensive urgency | Very high blood pressure, such as a systolic pressure above 180, without signs of damage to the brain, heart and blood vessels, or kidneys ([Part 12](../documents/#run-it)) |
| idempotent | Safe to repeat: a request sent twice has the same effect as once, as conditional creates and updates are ([Part 5](../mediators/#good-habits-for-mediators)) |
| identifier | A business number for a resource, written `system\|value`: the system says whose numbering it is (Riverside's, the national ID), the value is the number. Not the same as a resource's server id ([FHIR primer](../../fhir-primer/#identifiers-are-not-ids)) |
| identity provider | The service that signs users in and issues tokens saying who they are; `userauth.py` plays one ([Part 16](../consent/#who-is-asking-signed-user-tokens)) |
| IHE | Integrating the Healthcare Enterprise: an international organisation that writes profiles saying exactly how to use standards for common jobs, and tests them at Connectathons |
| International Patient Summary (IPS) | An HL7 standard for a short patient summary as a FHIR document; HAPI generates one with `$summary` ([Part 11](../the-shared-health-record/#the-patient-summary)) |
| interoperability layer (IOL) | The exchange's single front door: authentication, routing, translation, orchestration and audit ([Part 4](../the-interoperability-layer/)) |
| ITI-104 | PIXm's Patient Identity Feed: a facility registers or updates a patient with `PUT /Patient?identifier=<system>\|<value>` ([Part 5](../mediators/#a-first-job-patient-registrations)) |
| ITI-119 | PDQm's Patient Demographics Match: `POST /Patient/$match`, answered with people ranked by score and match grade ([Part 9](../the-client-registry/#pdqm-match-before-creating-a-record)) |
| IUA | Internet User Authorization: the IHE profile for OAuth 2.0 tokens that carry the user, role, organisation and purpose of use ([Part 16](../consent/#who-is-asking-signed-user-tokens)) |
| Jaro-Winkler | A string similarity for names, from 0 to 1, that favours strings starting the same way ([Part 7](../record-linkage-by-hand/#2-compare-with-levels)) |
| JeMPI | Jembi's open-source client registry ([Part 18](../in-production/#how-alive-is-it)) |
| JSON Web Token (JWT) | A signed set of claims, base64-encoded in three parts (header, claims, signature); the labs' user tokens are JWTs signed with ES256 ([Part 16](../consent/#who-is-asking-signed-user-tokens)) |
| jurisdiction | In mCSD, an administrative area such as a district or upazila, as an Organization and Location pair that facilities point at with `partOf` ([Part 10](../the-facility-registry/#mcsd)) |
| JWKS | JSON Web Key Set: a published list of an identity provider's public keys, from which an exchange checks token signatures ([Part 16](../consent/#what-enforcement-at-the-exchange-cannot-do)) |
| LOINC | The code system for laboratory tests and clinical observations, such as `2160-0` for creatinine ([terminologies guide](../../terminology/loinc/)) |
| m probability | How often a comparison level occurs between two records of the same person |
| master patient index (MPI) | Another name for a client registry ([Part 9](../the-client-registry/)) |
| match grade | PDQm's rating of a candidate: `certain`, `probable`, `possible` or `certainly-not` ([Part 9](../the-client-registry/#pdqm-match-before-creating-a-record)) |
| mCSD | Mobile Care Services Discovery: the IHE profile for facilities, organisations, services and health workers in FHIR ([Part 10](../the-facility-registry/#mcsd)) |
| MDM | Master data management: here, HAPI FHIR's module that matches records and keeps golden records ([Part 9](../the-client-registry/)) |
| mediator | A service registered with OpenHIM that handles a channel's requests, calls other systems on their behalf, and reports what it did ([Part 5](../mediators/)) |
| message queue | A system (such as Kafka or RabbitMQ) that stores requests and delivers them when the receiver is ready, so senders need not wait for it ([Part 18](../in-production/#facilities-that-go-offline)) |
| MHD | Mobile access to Health Documents: the IHE profile for sharing documents in FHIR ([Part 12](../documents/)) |
| MHDS | Mobile Health Document Sharing: the IHE profile that assembles MHD, a patient registry, mCSD, IUA, BALP and consent into one document-sharing exchange ([Part 2](../the-openhie-architecture/#what-ihe-calls-what-you-build)) |
| missed match | One person's records left apart: a fragmented record ([Part 6](../patient-identity/#two-kinds-of-mistake)) |
| MLLP | Minimal Lower Layer Protocol: how HL7 version 2 messages are framed over TCP ([Part 4](../the-interoperability-layer/#what-else-openhim-can-do)) |
| mutual TLS | TLS in which the client also presents a certificate; OpenHIM identifies the client by its fingerprint ([Part 15](../security/#clients-with-certificates)) |
| mXDE | Mobile Cross-Enterprise Document Data Element Extraction: the IHE profile for pulling data elements out of shared documents ([Part 2](../the-openhie-architecture/#what-ihe-calls-what-you-build)) |
| name prefix | A part that comes before a name, such as "Md." or "Mst."; kept as sent, and moved to `prefix` in the copy of the name used for matching ([Part 5](../mediators/#a-first-job-patient-registrations)) |
| OAuth 2.0 | The standard way for a system to get a token that lets it call an API on someone's behalf; IUA and SMART App Launch build on it ([Part 15](../security/#authorisation-in-three-places)) |
| Observation | The FHIR resource for a measurement or finding: a blood pressure, a creatinine result |
| OID | Object identifier: a dotted number such as `2.25.3024...` that names something uniquely; MHD uses one as a document's `masterIdentifier` ([Part 12](../documents/#the-discharge-letter)) |
| OpenHIE | A global community of practice that maintains a reference architecture for health information exchanges ([Part 2](../the-openhie-architecture/)) |
| OpenHIM | Open Health Information Mediator: an open-source interoperability layer ([Part 4](../the-interoperability-layer/)) |
| OperationOutcome | The FHIR resource that explains an error or warning, with a severity, a code and a message |
| opt-in, opt-out | Two consent policies: share nothing until the patient agrees, or share by default until the patient says no ([Part 16](../consent/#the-exchanges-default-policy)) |
| orchestration | A call a mediator made for a request, recorded in OpenHIM's transaction log with its own request and response ([Part 5](../mediators/#answering-openhim)) |
| PACS | Picture archiving and communication system: a hospital's imaging archive ([Part 2](../the-openhie-architecture/#three-layers)) |
| Patient | The FHIR resource for a person receiving care; in this exchange a facility's registration (source) or the person (golden record) |
| payload | In a FHIR subscription, the resource sent with a notification; this exchange drops it, so notifications carry no data ([Part 13](../notifications/)) |
| PCF | Privacy Consent on FHIR: the IHE profile for recording and enforcing consent ([Part 2](../the-openhie-architecture/#what-ihe-calls-what-you-build)) |
| PDQm | Patient Demographics Query for Mobile: the IHE profile for finding patients by demographics (ITI-78) ([Part 9](../the-client-registry/#pdqm-find-a-patient)) |
| PIXm | Patient Identifier Cross-referencing for Mobile: the IHE profile for a patient's identifiers in other systems (ITI-83) ([Part 9](../the-client-registry/#pixm-identifiers-elsewhere)) |
| PMIR | Patient Master Identity Registry: the IHE profile for an identity feed with merges, and subscriptions to identity changes |
| possible match | A pair a registry is not sure about, left for a person to decide |
| PractitionerRole | The FHIR resource saying what a practitioner does, for which organisation and where ([Part 10](../the-facility-registry/#mcsd)) |
| precision | Of the pairs a method joined, the share that are really the same person ([Part 6](../patient-identity/#measuring-a-match)) |
| prior | How likely two random records are to match before looking at them; turns a score into a probability ([Part 7](../record-linkage-by-hand/#5-the-prior-and-the-threshold)) |
| probabilistic matching | Linkage that weighs the evidence of each field and adds it up, as Fellegi-Sunter does ([Part 6](../patient-identity/#two-ways-to-match)) |
| Profile | FHIR and IHE both have profiles. A FHIR profile constrains a resource ([FHIR guide](../../fhir/profiles-and-igs/)); an IHE profile describes how several systems work together for one use case, such as PIXm or MHD ([Part 2](../the-openhie-architecture/)) |
| Provenance | The FHIR resource recording who created or changed a resource, when and how ([Part 11](../the-shared-health-record/#who-sent-it)) |
| purpose of use | Why data is asked for, such as treatment (`TREAT`) or emergency treatment (`ETREAT`), from HL7's ActReason codes; here it counts only inside a signed user token ([Part 16](../consent/#who-is-asking-signed-user-tokens)) |
| QEDm | Query for Existing Data for Mobile: the IHE profile for searching a clinical repository's problems, medicines, allergies and results ([Part 11](../the-shared-health-record/#searches-by-any-name)) |
| re-run | OpenHIM sending a logged request again, as a new transaction pointing at the original ([Part 4](../the-interoperability-layer/#things-to-try)) |
| recall | Of the pairs that are really the same person, the share a method joined ([Part 6](../patient-identity/#measuring-a-match)) |
| record linkage | Finding records that belong to the same person (or thing) across or within datasets; also called entity resolution or data matching |
| REDIRECT | In HAPI MDM, the link from a golden record merged away to the one that survived; the old EUID is copied to the survivor ([Part 9](../the-client-registry/#after-a-merge)) |
| reference | How one FHIR resource points at another: `Patient/<id>`, a conditional `Patient?identifier=...`, or an `identifier` alone ([Part 11](../the-shared-health-record/#one-patient-many-names)) |
| resource | FHIR's unit of data, such as a Patient or an Observation, with a type, an id and elements ([FHIR primer](../../fhir-primer/#resources)) |
| rest-hook | A subscription channel in which the server notifies by sending an HTTP request to an endpoint ([Part 13](../notifications/#fhir-subscriptions)) |
| reverse chaining (`_has`) | A FHIR search for resources that others point at, such as the Organizations that own a Task for one patient; refused on the facility registry's channel ([Part 16](../consent/#trying-to-get-around-it)) |
| reverse include (`_revinclude`) | A FHIR search parameter that adds the resources pointing at each match, such as every Task whose owner is a matching Organization; refused on the facility registry's channel ([Part 4](../the-interoperability-layer/#the-northbrook-channels)) |
| route | In OpenHIM, where a channel sends a request: host, port, and optionally a path transform |
| security label | A code in `meta.security` saying how sensitive a resource is, such as `PSY` for psychiatry disorder information ([Part 16](../consent/#the-exchanges-default-policy)) |
| ServiceRequest | The FHIR resource for a request for a service, such as a laboratory test or a referral: what is wanted, for whom, by whom and why ([Part 14](../orders-and-referrals/#request-and-task)) |
| shared health record (SHR) | The repository of clinical records that several facilities need, kept by person ([Part 11](../the-shared-health-record/)) |
| SNOMED CT | The large clinical terminology for findings, disorders and procedures ([terminologies guide](../../terminology/snomed-ct-in-practice/)) |
| SOAP | An older XML-based way for web services to call each other; XDS and XCA use it |
| source record | In HAPI MDM, a facility's registration as sent; linked to a golden record |
| Splink | An open-source record-linkage library implementing Fellegi-Sunter with EM, on DuckDB, Spark and other backends ([Part 8](../record-linkage-with-splink/)) |
| standardisation | Putting records into one form before comparing them: case, punctuation, name prefixes, romanisation ([Part 7](../record-linkage-by-hand/#1-standardise)) |
| store and forward | A facility system that keeps working offline and sends its records when connected again ([Part 18](../in-production/#facilities-that-go-offline)) |
| submission set | In MHD, one act of submitting documents, recorded as a List with the code `submissionset` ([Part 12](../documents/#three-resources-per-document)) |
| Subscription | The FHIR resource asking a server to notify an endpoint when matching resources are created or updated ([Part 13](../notifications/)) |
| SVCM | Sharing Valuesets, Codes, and Maps: the IHE profile for a terminology service's FHIR operations ([Part 2](../the-openhie-architecture/#what-ihe-calls-what-you-build)) |
| syslog | The standard way programs send log lines to a log server; ATNA audit messages travel over it ([Part 15](../security/#audit)) |
| Task | The FHIR resource for a piece of work and its progress: owner, status, output ([Part 14](../orders-and-referrals/)) |
| term frequency adjustment | Weighting agreement on a value by how common it is, so that a rare name counts for more than a common one ([Part 8](../record-linkage-with-splink/#what-splink-adds-beyond-this)) |
| terminology service (TS) | The component that serves code systems, value sets and maps |
| TLS | Transport Layer Security: encryption and server identity on a connection (the "S" in HTTPS) ([Part 15](../security/)) |
| transaction (OpenHIM) | OpenHIM's record of one request through the front door: client, channel, request, response, status, orchestrations ([Part 4](../the-interoperability-layer/#the-transaction-log)) |
| u probability | How often a comparison level occurs between two records of different people |
| union-find | A data structure that joins items into groups as pairs are added; used to turn accepted pairs into clusters ([Part 7](../record-linkage-by-hand/#7-clusters)) |
| unmerge | Separating two people a registry wrongly merged; HAPI MDM has no operation for it ([Part 18](../in-production/#unmerging-step-by-step)) |
| upazila | A sub-district in Bangladesh; Northbrook district has two, Riverside and Southfield ([Part 10](../the-facility-registry/#the-northbrook-registry)) |
| veto | A rule that stops a pair being joined whatever its score, such as birth dates years apart ([Part 7](../record-linkage-by-hand/#6-vetoes)) |
| waterfall | A breakdown of a pair's score field by field, showing where the evidence came from ([Part 7](../record-linkage-by-hand/#nasrins-pair)) |
| XDS, XCA | IHE's SOAP-based profiles for document sharing within and between communities; MHD is their FHIR face ([Part 12](../documents/#where-mhd-sits)) |
| XDS-I.b | IHE's profile for sharing imaging through an XDS document registry: a manifest is registered, images are retrieved with DICOM or DICOMweb ([Part 12](../documents/#where-mhd-sits)) |

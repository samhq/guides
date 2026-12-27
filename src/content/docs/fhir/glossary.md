---
title: "Glossary"
description: "Glossary for the FHIR guide."
sidebar:
  order: 32
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| ACK | An HL7 v2 acknowledgement message; MSA-1 says whether the message was accepted (AA), had an error (AE) or was rejected (AR) ([Part 28](../hl7-v2/)) |
| Audience | Who a token is meant for (`aud`): for an access token, the FHIR server's base URL; for an ID token, the app. A server or app refuses a token meant for someone else ([Part 23](../securing-a-server/#what-a-resource-server-must-check)) |
| AuditEvent | The resource that records who did what to which data, when and why; read by people who review access ([Part 30](../consent-and-provenance/#break-the-glass)) |
| BackboneElement | An element that only holds other elements, such as `Patient.contact` ([Part 13](../designing-an-ig/#describe-the-data-before-fhir-a-logical-model), [Part 25](../building-apps-and-libraries/)) |
| Ballot | HL7's formal vote on a draft standard or IG. "In ballot" means members are still commenting on it; it is not yet published ([Part 2](../the-big-picture/)) |
| Binding | The link between a coded element and a value set, with a strength |
| Break the glass | Emergency access to a record that consent or policy would normally refuse: permitted for authorised roles, always audited ([Part 30](../consent-and-provenance/#break-the-glass)) |
| Bulk Data | HL7's IG for exporting many resources at once: kick off `$export`, poll, download NDJSON files ([Part 20](../subscriptions-and-bulk-data/)) |
| Bundle | A container of resources: search results, transactions, documents, messages |
| Canonical URL | A stable, global name for a conformance resource such as a profile or value set |
| CapabilityStatement | A server’s description of what it supports, at `[base]/metadata`; in an IG, with `kind` = requirements, what any conforming server must support ([Part 13](../designing-an-ig/#state-what-the-server-must-support)) |
| Cardinality | How many times an element may appear, such as `0..1` or `1..*` |
| Catchment | The area a health worker or clinic serves, and the households and patients in it ([Part 31](../offline-first-apps/#a-local-store-and-an-outbox)) |
| CDA | Clinical Document Architecture: HL7's XML format for clinical documents, such as discharge summaries, built on HL7 v3 ([Part 1](../why-fhir-exists/#a-short-history-hl7-v2-v3-and-cda)) |
| Client credentials | The OAuth flow in which a backend service proves who it is with credentials of its own, with no user logging in ([Part 14](../security/#backend-services)) |
| Client registry | The name public health programmes often give a master patient index ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| CodeableConcept | A concept expressed as one or more Codings plus text |
| CodeableReference | An R5 data type that holds either a code or a reference, as `MedicationStatement.medication` does ([Part 26](../versions-in-practice/#run-it-one-resource-two-versions)) |
| CodeSystem | A resource that defines codes |
| Coding | One code from one code system: `system` + `code` + `display` |
| Compartment | The set of resources linked to one patient, practitioner or other subject |
| Composition | The first resource in a document: its type, subject, author and sections, each pointing at the resources it holds ([Part 29](../patient-summaries/)) |
| Conditional create | A create that happens only if no resource matches given search criteria (`If-None-Exist`, or `ifNoneExist` in a transaction); otherwise the server points to the one that exists ([Part 7](../the-rest-api/#conditional-interactions)) |
| Conditional interaction | A create, update or delete that targets resources by search criteria |
| Confidential client | An app that can keep a secret, such as a server-side web app; it authenticates to the token endpoint ([Part 14](../security/#public-and-confidential-clients)) |
| Conformance resource | A resource that describes rules rather than data: StructureDefinition, ValueSet, CodeSystem, CapabilityStatement, SearchParameter and others ([Part 10](../profiles-and-igs/)) |
| Connectathon | An HL7 testing event where implementers test their systems against each other ([Part 19](../your-own-server/#testing-tools)) |
| Consent | The resource that records what a person agreed to, as provisions that permit or deny actions ([Part 30](../consent-and-provenance/)) |
| Contained resource | A resource embedded inside another, without its own server identity |
| Creatinine | A blood test of how well the kidneys work, reported in mg/dL or µmol/L ([Part 4](../data-types/)) |
| Diastolic, systolic | The two numbers of a blood pressure: the pressure in the arteries while the heart rests between beats, and while it beats ([Part 3](../anatomy-of-a-resource/)) |
| Discriminator | In slicing, the rule a validator uses to decide which slice an item belongs to, such as the value of `system` ([Part 10](../profiles-and-igs/#slicing-in-plain-words)) |
| Document | A Bundle of type `document`: a Composition and the resources it refers to, kept and sent as a whole ([Part 29](../patient-summaries/)) |
| DomainResource | The base for most resources; adds narrative and extensions |
| EHR | Electronic health record system: the software a hospital or clinic keeps its patients' records in, such as Epic, OpenMRS or Cerner ([Part 1](../why-fhir-exists/)) |
| `emptyReason` | In a document's section, why it has no entries, such as `unavailable` ([Part 29](../patient-summaries/#what-an-ips-holds)) |
| ETag | The HTTP header that carries a resource's version, such as `W/"2"`; send it back in `If-Match` to update safely ([Part 7](../the-rest-api/#versioning-and-safe-concurrent-updates)) |
| Exponential back-off | Retrying a failed request after waits that grow each time (1 s, 2 s, 4 s...), so a struggling server or network is not flooded ([Part 31](../offline-first-apps/#what-to-watch-for)) |
| $expunge | HAPI's operation that removes deleted resources and old versions from the database for good ([Part 19](../your-own-server/#erasing-for-good)) |
| Extension | Extra data not in the base spec, identified by a URL |
| Extraction | Turning the answers in a QuestionnaireResponse into other resources, such as Observations ([Part 27](../forms/)) |
| FHIR Mapping Language (FML) | A language for StructureMaps: rules that turn one structure into another, such as form answers into Observations ([Part 27](../forms/)) |
| FHIRPath | The expression language for navigating FHIR data |
| FMM | FHIR Maturity Model: 0 (draft) to 5 (proven), then Normative |
| FSH / SUSHI | FHIR Shorthand, a language for writing profiles and other IG content, and its compiler ([Part 12](../writing-an-ig/)) |
| Gateway | A server in front of a FHIR server that checks each request (token, scopes, patient) before passing it on ([Part 23](../securing-a-server/)) |
| Global Patient Set | SNOMED International's free subset of SNOMED CT: concept identifiers, fully specified names and preferred terms, under CC BY-ND 4.0, without the hierarchy ([Part 6](../terminology/)) |
| Golden record | A registry's single best record of a person, made from the records that it matched to them ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| HL7 v2 | HL7 Version 2, the pipe-delimited message format most hospital systems still use ([Part 28](../hl7-v2/)) |
| HMIS (health management information system) | A national or district system for aggregate health reporting, such as monthly counts from each facility; DHIS2 is the most widely used |
| Hypertension | High blood pressure, the condition followed in the clinic's IG and app ([Part 13](../designing-an-ig/)) |
| ID token | An OpenID Connect JWT, returned beside the access token, that says who logged in; check its signature before trusting it |
| Idempotent | Having the same effect whether sent once or several times. Uploads from an offline device must be, because an answer can be lost ([Part 31](../offline-first-apps/#uploads-that-can-be-repeated)) |
| Identifier | A business identifier from the real world, with a `system` and `value` |
| IG (Implementation Guide) | A published, versioned set of profiles, extensions, terminology and guidance |
| IG Publisher | HL7's tool that builds an IG's website, package and QA report ([Part 12](../writing-an-ig/#build-the-ig)) |
| IHE | Integrating the Healthcare Enterprise, a body that writes *profiles*: how to combine standards such as FHIR, HL7 v2 and DICOM for one job, such as finding a patient (PDQm) or sharing documents (MHD). The [HIE guide](../../hie/) uses several |
| Integration engine | Software that receives messages in many formats, routes, transforms and retries them, and logs every one ([Part 28](../hl7-v2/#in-production-integration-engines)) |
| Invariant | A FHIRPath rule in a profile that every conforming resource must satisfy ([Part 12](../writing-an-ig/#a-profile-built-on-another-profile)) |
| IPS | International Patient Summary: a document with the essentials about a patient, for care anywhere ([Part 29](../patient-summaries/)) |
| iss | In a SMART launch, the FHIR server's base URL; apps should launch only against servers they know |
| JWT (JSON Web Token) | A signed set of claims in three base64-encoded parts (header, claims, signature). SMART uses them for ID tokens and for backend services' authentication |
| Launch context | What a SMART token response says the app is working on, such as `patient` and `encounter` |
| Logical id | A resource’s id on one server |
| Logical model | A StructureDefinition that describes data in the terms of the people who use it, independent of FHIR resources, usually mapped to profiles ([Part 13](../designing-an-ig/#describe-the-data-before-fhir-a-logical-model)) |
| LOINC | The code system for lab tests and clinical measurements, such as 4548-4 for HbA1c; free to use under its licence ([Part 6](../terminology/)) |
| Master patient index (MPI) | A server that knows each person once, across many systems, and says which records belong to the same person; such servers offer `$match` ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| `$match` | FHIR's operation for "who is this?": send what you know about a patient, and get back candidates, each with a score and a match grade ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| Match grade | How sure a matching server is that a candidate is the patient you asked about: certain, probable, possible or certainly-not ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| MDM | Master data management; in HAPI FHIR, the module that links records of the same person to one golden record ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| MedicationRequest, MedicationDispense, MedicationAdministration, MedicationStatement | An order; a supply handed out; a dose given; what someone says the patient takes ([Part 3](../anatomy-of-a-resource/#medicines-four-resources-not-one)) |
| MLLP | Minimal Lower Layer Protocol: how HL7 v2 messages are framed on a TCP connection ([Part 28](../hl7-v2/)) |
| Modifier element | An element that changes the meaning of the resource; flagged ?! |
| Must Support | A profile flag; the IG defines what systems must do with the element |
| NamingSystem | A resource that describes an identifier system or code system, so readers and tools can look it up ([Part 12](../writing-an-ig/)) |
| Narrative | The human-readable XHTML summary in `text` |
| NDJSON | Newline-delimited JSON, one resource per line; used by Bulk Data |
| Normative | Content locked against breaking changes |
| Offline-first | An app design in which the copy on the device is what the user works with, and sync runs in the background when a connection allows ([Part 31](../offline-first-apps/#what-offline-first-means)) |
| OID | Object identifier: a dotted string of numbers from a registered tree, which older HL7 standards use to name code systems and identifier systems ([Part 12](../writing-an-ig/#what-the-first-full-build-found)) |
| Operation | A named action beyond CRUD, starting with `$` |
| OperationOutcome | A resource describing errors, warnings or information |
| Optimistic locking | Updating only if nobody changed the resource since you read it, by sending its version in `If-Match` ([Part 7](../the-rest-api/#versioning-and-safe-concurrent-updates)) |
| Outbox | The list of changes made on a device and not yet sent to the server, kept in the order they were made ([Part 31](../offline-first-apps/#a-local-store-and-an-outbox)) |
| Package | The npm-style distribution format for IGs and the core spec; registries collect packages from package feeds ([Part 12](../writing-an-ig/#publish-and-version)) |
| Package id | The name of a package, such as `hl7.fhir.uv.ips`; set by an IG's `id` and used to depend on it |
| Patient compartment (in security) | The rule that a patient-level token may only reach that patient's resources ([Part 23](../securing-a-server/)) |
| PKCE | Proof Key for Code Exchange: the app sends a hash of a secret when asking for a code, and the secret itself when exchanging it |
| Population | Filling in a form's answers from the record before anyone types ([Part 27](../forms/)) |
| Profile | A StructureDefinition that constrains a resource or data type |
| Provenance | The resource that records who created or changed a resource, when, how and from what ([Part 30](../consent-and-provenance/)) |
| Public client | An app that cannot keep a secret, such as a browser or mobile app; it relies on PKCE and its registered redirect URI ([Part 14](../security/#public-and-confidential-clients)) |
| Questionnaire | A form: its items, their types, and the rules between them ([Part 27](../forms/)) |
| QuestionnaireResponse | One filled-in copy of a Questionnaire ([Part 27](../forms/)) |
| Reference | A link from one resource to another |
| Refresh token | A long-lived token that gets a new access token without a new login; SMART issues one for `offline_access` |
| Reindex | Rebuilding a server's search indexes, needed after adding or changing a SearchParameter ([Part 19](../your-own-server/#running-hapi-for-real)) |
| Resource | A unit of health data with a defined structure |
| Resource server | The server that holds the data and must check the token on every request; for FHIR, the FHIR server or a gateway in front of it ([Part 23](../securing-a-server/)) |
| Scope (SMART) | What a token allows, such as `patient/Observation.rs`: read and search the Observations of the patient in context ([Part 14](../security/#smart-scopes)) |
| SDC | Structured Data Capture: the IG that adds pre-filling, calculation and extraction to forms ([Part 27](../forms/)) |
| SearchParameter | The definition of a search parameter, including its FHIRPath expression; servers use only active ones ([Part 13](../designing-an-ig/#a-search-parameter-of-your-own)) |
| Security label | A code in `meta.security` that marks how sensitive a resource is, such as PSY for psychiatric information ([Part 30](../consent-and-provenance/)) |
| Slicing | Splitting a repeating element into named parts with their own rules |
| SMART on FHIR | The OAuth 2.0-based standard for authorising apps against FHIR servers |
| SNOMED CT | The largest clinical terminology: diagnoses, findings, procedures and more, with a hierarchy; its identifiers, fully specified names and preferred terms (international English) are free worldwide in the Global Patient Set; the full terminology needs an Affiliate Licence, free in member countries ([Part 6](../terminology/)) |
| Soft index | In FSH, `[+]` and `[=]`: the next item of a list, and the current one, so array positions need not be counted by hand ([Part 13](../designing-an-ig/#state-what-the-server-must-support)) |
| StructureDefinition | The resource that defines resources, data types, profiles and extensions |
| StructureMap | A resource that holds a map written in the FHIR Mapping Language ([Part 27](../forms/)) |
| Subscription | A standing search: the server notifies an endpoint when a resource it would find is created or changed ([Part 20](../subscriptions-and-bulk-data/)) |
| Sync marker | The server time of a device's last complete download; the next download asks for changes after it ([Part 31](../offline-first-apps/#what-changed-while-the-device-was-away)) |
| Terminology server | A FHIR server that answers questions about codes and value sets |
| Three-way merge | Combining two edits of one record by comparing each with the version both started from: changes to different elements are kept, the same element changed differently is a conflict for a person ([Part 31](../offline-first-apps/#two-people-changed-the-same-record)) |
| TLS (Transport Layer Security) | The encryption behind HTTPS. It protects data on the network and, with certificates, proves who the server (and, with mutual TLS, the client) is |
| Token introspection | Asking the authorization server whether a token is active and what it allows (RFC 7662) ([Part 23](../securing-a-server/)) |
| Transaction | A Bundle of changes applied all-or-nothing |
| UCUM | The code system for units of measure |
| Upsert | An update that creates the resource if no resource with that id exists (update as create), where the server allows it ([Part 7](../the-rest-api/#update)) |
| ValueSet | A resource that selects codes for a purpose |

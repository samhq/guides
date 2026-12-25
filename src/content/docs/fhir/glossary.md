---
title: "Glossary"
description: "Glossary for the FHIR guide."
sidebar:
  order: 32
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| Exponential back-off | Retrying a failed request after waits that grow each time (1 s, 2 s, 4 s...), so a struggling server or network is not flooded ([Part 31](../offline-first-apps/#what-this-example-does-not-do)) |
| $expunge | HAPI's operation that removes deleted resources and old versions from the database for good ([Part 19](../your-own-server/#erasing-for-good)) |
| ACK | An HL7 v2 acknowledgement message; MSA-1 says whether the message was accepted (AA), had an error (AE) or was rejected (AR) ([Part 28](../hl7-v2/)) |
| AuditEvent | The resource that records who did what to which data, when and why; read by people who review access ([Part 30](../consent-and-provenance/#break-the-glass)) |
| Ballot | HL7's formal vote on a draft standard or IG. "In ballot" means members are still commenting on it; it is not yet published ([Part 2](../the-big-picture/)) |
| Binding | The link between a coded element and a value set, with a strength |
| Break the glass | Emergency access to a record that consent or policy would normally refuse: permitted for authorised roles, always audited ([Part 30](../consent-and-provenance/#break-the-glass)) |
| Bulk Data | HL7's IG for exporting many resources at once: kick off `$export`, poll, download NDJSON files ([Part 20](../subscriptions-and-bulk-data/)) |
| Bundle | A container of resources: search results, transactions, documents, messages |
| Canonical URL | A stable, global name for a conformance resource such as a profile or value set |
| CapabilityStatement | A server’s description of what it supports, at `[base]/metadata`; in an IG, with `kind` = requirements, what any conforming server must support ([Part 13](../designing-an-ig/#state-what-the-server-must-support)) |
| Cardinality | How many times an element may appear, such as `0..1` or `1..*` |
| CodeableConcept | A concept expressed as one or more Codings plus text |
| CodeableReference | An R5 data type that holds either a code or a reference, as `MedicationStatement.medication` does ([Part 26](../versions-in-practice/#try-it-one-resource-two-versions)) |
| CodeSystem | A resource that defines codes |
| Coding | One code from one code system: `system` + `code` + `display` |
| Compartment | The set of resources linked to one patient, practitioner or other subject |
| Composition | The first resource in a document: its type, subject, author and sections, each pointing at the resources it holds ([Part 29](../patient-summaries/)) |
| Conditional interaction | A create, update or delete that targets resources by search criteria |
| Conformance resource | A resource that describes rules rather than data: StructureDefinition, ValueSet, CodeSystem, CapabilityStatement, SearchParameter and others ([Part 10](../profiles-and-igs/)) |
| Consent | The resource that records what a person agreed to, as provisions that permit or deny actions ([Part 30](../consent-and-provenance/)) |
| Contained resource | A resource embedded inside another, without its own server identity |
| Document | A Bundle of type `document`: a Composition and the resources it refers to, kept and sent as a whole ([Part 29](../patient-summaries/)) |
| DomainResource | The base for most resources; adds narrative and extensions |
| EHR | Electronic health record system: the software a hospital or clinic keeps its patients' records in, such as Epic, OpenMRS or Cerner ([Part 1](../why-fhir-exists/)) |
| Extension | Extra data not in the base spec, identified by a URL |
| Extraction | Turning the answers in a QuestionnaireResponse into other resources, such as Observations ([Part 27](../forms/)) |
| FHIR Mapping Language (FML) | A language for StructureMaps: rules that turn one structure into another, such as form answers into Observations ([Part 27](../forms/)) |
| FHIRPath | The expression language for navigating FHIR data |
| FMM | FHIR Maturity Model: 0 (draft) to 5 (proven), then Normative |
| FSH / SUSHI | FHIR Shorthand, a language for writing profiles and other IG content, and its compiler ([Part 12](../writing-an-ig/)) |
| Gateway | A server in front of a FHIR server that checks each request (token, scopes, patient) before passing it on ([Part 23](../securing-a-server/)) |
| Golden record | A registry's single best record of a person, made from the records that it matched to them ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| HL7 v2 | HL7 Version 2, the pipe-delimited message format most hospital systems still use ([Part 28](../hl7-v2/)) |
| HMIS (health management information system) | A national or district system for aggregate health reporting, such as monthly counts from each facility; DHIS2 is the most widely used |
| ID token | An OpenID Connect JWT, returned beside the access token, that says who logged in; check its signature before trusting it |
| Idempotent | Having the same effect whether sent once or several times. Uploads from an offline device must be, because an answer can be lost ([Part 31](../offline-first-apps/#3-uploads-that-can-be-repeated)) |
| Identifier | A business identifier from the real world, with a `system` and `value` |
| IG (Implementation Guide) | A published, versioned set of profiles, extensions, terminology and guidance |
| IG Publisher | HL7's tool that builds an IG's website, package and QA report ([Part 12](../writing-an-ig/#build-the-ig)) |
| IHE | Integrating the Healthcare Enterprise, a body that writes *profiles*: how to combine standards such as FHIR, HL7 v2 and DICOM for one job, such as finding a patient (PDQm) or sharing documents (MHD). The [HIE guide](../../hie/) uses several |
| Invariant | A FHIRPath rule in a profile that every conforming resource must satisfy ([Part 12](../writing-an-ig/#a-profile-built-on-another-profile)) |
| IPS | International Patient Summary: a document with the essentials about a patient, for care anywhere ([Part 29](../patient-summaries/)) |
| iss | In a SMART launch, the FHIR server's base URL; apps should launch only against servers they know |
| JWT (JSON Web Token) | A signed set of claims in three base64-encoded parts (header, claims, signature). SMART uses them for ID tokens and for backend services' authentication |
| Launch context | What a SMART token response says the app is working on, such as `patient` and `encounter` |
| Logical id | A resource’s id on one server |
| Logical model | A StructureDefinition that describes data in the terms of the people who use it, independent of FHIR resources, usually mapped to profiles ([Part 13](../designing-an-ig/#describe-the-data-before-fhir-a-logical-model)) |
| LOINC | The code system for lab tests and clinical measurements, such as 4548-4 for HbA1c; free to use under its licence ([Part 6](../terminology/)) |
| Match grade | How sure a matching server is that a candidate is the patient you asked about: certain, probable, possible or certainly-not ([Part 15](../beyond-basic-rest/#patient-matching-match)) |
| MedicationRequest, MedicationDispense, MedicationAdministration, MedicationStatement | An order; a supply handed out; a dose given; what someone says the patient takes ([Part 3](../anatomy-of-a-resource/#medicines-four-resources-not-one)) |
| MLLP | Minimal Lower Layer Protocol: how HL7 v2 messages are framed on a TCP connection ([Part 28](../hl7-v2/)) |
| Modifier element | An element that changes the meaning of the resource; flagged ?! |
| Must Support | A profile flag; the IG defines what systems must do with the element |
| Narrative | The human-readable XHTML summary in `text` |
| NDJSON | Newline-delimited JSON, one resource per line; used by Bulk Data |
| Normative | Content locked against breaking changes |
| Offline-first | An app design in which the copy on the device is what the user works with, and sync runs in the background when a connection allows ([Part 31](../offline-first-apps/#what-offline-first-means)) |
| Operation | A named action beyond CRUD, starting with `$` |
| OperationOutcome | A resource describing errors, warnings or information |
| Outbox | The list of changes made on a device and not yet sent to the server, kept in the order they were made ([Part 31](../offline-first-apps/#2-working-without-a-connection)) |
| Package | The npm-style distribution format for IGs and the core spec; registries collect packages from package feeds ([Part 12](../writing-an-ig/#publish-and-version)) |
| Package id | The name of a package, such as `hl7.fhir.uv.ips`; set by an IG's `id` and used to depend on it |
| Patient compartment (in security) | The rule that a patient-level token may only reach that patient's resources ([Part 23](../securing-a-server/)) |
| PKCE | Proof Key for Code Exchange: the app sends a hash of a secret when asking for a code, and the secret itself when exchanging it |
| Population | Filling in a form's answers from the record before anyone types ([Part 27](../forms/)) |
| Profile | A StructureDefinition that constrains a resource or data type |
| Provenance | The resource that records who created or changed a resource, when, how and from what ([Part 30](../consent-and-provenance/)) |
| Questionnaire | A form: its items, their types, and the rules between them ([Part 27](../forms/)) |
| QuestionnaireResponse | One filled-in copy of a Questionnaire ([Part 27](../forms/)) |
| Reference | A link from one resource to another |
| Refresh token | A long-lived token that gets a new access token without a new login; SMART issues one for `offline_access` |
| Reindex | Rebuilding a server's search indexes, needed after adding or changing a SearchParameter ([Part 19](../your-own-server/#running-hapi-for-real)) |
| Resource | A unit of health data with a defined structure |
| SDC | Structured Data Capture: the IG that adds pre-filling, calculation and extraction to forms ([Part 27](../forms/)) |
| SearchParameter | The definition of a search parameter, including its FHIRPath expression; servers use only active ones ([Part 13](../designing-an-ig/#a-search-parameter-of-your-own)) |
| Security label | A code in `meta.security` that marks how sensitive a resource is, such as PSY for psychiatric information ([Part 30](../consent-and-provenance/)) |
| Slicing | Splitting a repeating element into named parts with their own rules |
| SMART on FHIR | The OAuth 2.0-based standard for authorising apps against FHIR servers |
| SNOMED CT | The largest clinical terminology: diagnoses, findings, procedures and more, with a hierarchy; its identifiers and terms are free worldwide, the full terminology needs a licence outside member countries ([Part 6](../terminology/)) |
| StructureDefinition | The resource that defines resources, data types, profiles and extensions |
| StructureMap | A resource that holds a map written in the FHIR Mapping Language ([Part 27](../forms/)) |
| Subscription | A standing search: the server notifies an endpoint when a resource it would find is created or changed ([Part 20](../subscriptions-and-bulk-data/)) |
| Terminology server | A FHIR server that answers questions about codes and value sets |
| Sync marker | The server time of a device's last complete download; the next download asks for changes after it ([Part 31](../offline-first-apps/#1-the-first-sync)) |
| Three-way merge | Combining two edits of one record by comparing each with the version both started from: changes to different elements are kept, the same element changed differently is a conflict for a person ([Part 31](../offline-first-apps/#4-two-people-changed-the-same-record)) |
| TLS (Transport Layer Security) | The encryption behind HTTPS. It protects data on the network and, with certificates, proves who the server (and, with mutual TLS, the client) is |
| Token introspection | Asking the authorization server whether a token is active and what it allows (RFC 7662) ([Part 23](../securing-a-server/)) |
| Transaction | A Bundle of changes applied all-or-nothing |
| UCUM | The code system for units of measure |
| ValueSet | A resource that selects codes for a purpose |

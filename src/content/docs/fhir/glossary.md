---
title: "Glossary"
description: "Glossary for the FHIR guide."
sidebar:
  order: 24
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| ACK | An HL7 v2 acknowledgement message; MSA-1 says whether the message was accepted (AA), had an error (AE) or was rejected (AR) ([Part 25](../hl7-v2/)) |
| Binding | The link between a coded element and a value set, with a strength |
| Bundle | A container of resources: search results, transactions, documents, messages |
| Canonical URL | A stable, global name for a conformance resource such as a profile or value set |
| CapabilityStatement | A server’s description of what it supports, at `[base]/metadata`; in an IG, with `kind` = requirements, what any conforming server must support ([Part 13](../designing-an-ig/#state-what-the-server-must-support)) |
| Cardinality | How many times an element may appear, such as `0..1` or `1..*` |
| CodeableConcept | A concept expressed as one or more Codings plus text |
| CodeSystem | A resource that defines codes |
| Coding | One code from one code system: `system` + `code` + `display` |
| Compartment | The set of resources linked to one patient, practitioner or other subject |
| Conditional interaction | A create, update or delete that targets resources by search criteria |
| Consent | The resource that records what a person agreed to, as provisions that permit or deny actions ([Part 27](../consent-and-provenance/)) |
| Contained resource | A resource embedded inside another, without its own server identity |
| Document | A Bundle of type `document`: a Composition and the resources it refers to, kept and sent as a whole ([Part 26](../patient-summaries/)) |
| DomainResource | The base for most resources; adds narrative and extensions |
| Extension | Extra data not in the base spec, identified by a URL |
| Extraction | Turning the answers in a QuestionnaireResponse into other resources, such as Observations ([Part 24](../forms/)) |
| FHIRPath | The expression language for navigating FHIR data |
| FMM | FHIR Maturity Model: 0 (draft) to 5 (proven), then Normative |
| FSH / SUSHI | FHIR Shorthand, a language for writing profiles and other IG content, and its compiler ([Part 12](../writing-an-ig/)) |
| HL7 v2 | HL7 Version 2, the pipe-delimited message format most hospital systems still use ([Part 25](../hl7-v2/)) |
| ID token | An OpenID Connect JWT, returned beside the access token, that says who logged in; check its signature before trusting it |
| Identifier | A business identifier from the real world, with a `system` and `value` |
| IG (Implementation Guide) | A published, versioned set of profiles, extensions, terminology and guidance |
| IG Publisher | HL7's tool that builds an IG's website, package and QA report ([Part 12](../writing-an-ig/#build-the-ig)) |
| Invariant | A FHIRPath rule in a profile that every conforming resource must satisfy ([Part 12](../writing-an-ig/#a-profile-built-on-another-profile)) |
| IPS | International Patient Summary: a document with the essentials about a patient, for care anywhere ([Part 26](../patient-summaries/)) |
| iss | In a SMART launch, the FHIR server's base URL; apps should launch only against servers they know |
| Launch context | What a SMART token response says the app is working on, such as `patient` and `encounter` |
| Logical id | A resource’s id on one server |
| Logical model | A StructureDefinition that describes data in the terms of the people who use it, independent of FHIR resources, usually mapped to profiles ([Part 13](../designing-an-ig/#describe-the-data-before-fhir-a-logical-model)) |
| MLLP | Minimal Lower Layer Protocol: how HL7 v2 messages are framed on a TCP connection ([Part 25](../hl7-v2/)) |
| Modifier element | An element that changes the meaning of the resource; flagged ?! |
| Must Support | A profile flag; the IG defines what systems must do with the element |
| Narrative | The human-readable XHTML summary in `text` |
| NDJSON | Newline-delimited JSON, one resource per line; used by Bulk Data |
| Normative | Content locked against breaking changes |
| Operation | A named action beyond CRUD, starting with `$` |
| OperationOutcome | A resource describing errors, warnings or information |
| Package | The npm-style distribution format for IGs and the core spec; registries collect packages from package feeds ([Part 12](../writing-an-ig/#publish-and-version)) |
| Package id | The name of a package, such as `hl7.fhir.uv.ips`; set by an IG's `id` and used to depend on it |
| PKCE | Proof Key for Code Exchange: the app sends a hash of a secret when asking for a code, and the secret itself when exchanging it |
| Population | Filling in a form's answers from the record before anyone types ([Part 24](../forms/)) |
| Profile | A StructureDefinition that constrains a resource or data type |
| Provenance | The resource that records who created or changed a resource, when, how and from what ([Part 27](../consent-and-provenance/)) |
| Questionnaire | A form: its items, their types, and the rules between them ([Part 24](../forms/)) |
| QuestionnaireResponse | One filled-in copy of a Questionnaire ([Part 24](../forms/)) |
| Reference | A link from one resource to another |
| Refresh token | A long-lived token that gets a new access token without a new login; SMART issues one for `offline_access` |
| Resource | A unit of health data with a defined structure |
| SDC | Structured Data Capture: the IG that adds pre-filling, calculation and extraction to forms ([Part 24](../forms/)) |
| SearchParameter | The definition of a search parameter, including its FHIRPath expression; servers use only active ones ([Part 13](../designing-an-ig/#a-search-parameter-of-your-own)) |
| Security label | A code in `meta.security` that marks how sensitive a resource is, such as PSY for psychiatric information ([Part 27](../consent-and-provenance/)) |
| Slicing | Splitting a repeating element into named parts with their own rules |
| SMART on FHIR | The OAuth 2.0-based standard for authorising apps against FHIR servers |
| StructureDefinition | The resource that defines resources, data types, profiles and extensions |
| Terminology server | A FHIR server that answers questions about codes and value sets |
| Transaction | A Bundle of changes applied all-or-nothing |
| UCUM | The code system for units of measure |
| ValueSet | A resource that selects codes for a purpose |

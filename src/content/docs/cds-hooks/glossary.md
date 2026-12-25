---
title: "Glossary"
description: "Glossary for the CDS Hooks guide: the protocol's terms, the security terms, and the few FHIR and CQL terms the guide uses."
sidebar:
  order: 19
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| action | One change in a suggestion or a system action: `create`, `update` or `delete` a FHIR resource ([Part 8](../suggestions-actions-and-links/#actions)) |
| alert fatigue | Clinicians dismissing alerts without reading them, because too many were useless ([Part 11](../designing-safe-cards/)) |
| `appContext` | A string a `smart` link passes to the app it launches |
| `$apply` | The FHIR operation that runs a `PlanDefinition` for a subject and returns the actions that apply: in R4, a `CarePlan` holding a `RequestGroup` ([Part 15](../plandefinition-and-apply/)) |
| audience (`aud`) | The JWT claim naming who the token is for: in CDS Hooks, the exact URL called |
| ballot | HL7's formal round of review and voting on a draft standard ([Part 1](../what-is-cds-hooks/)) |
| canonical URL | The permanent web address that identifies a piece of FHIR content, such as a Library, often followed by a bar and its version ([Part 15](../plandefinition-and-apply/)) |
| card | What a service returns for the clinician to see: a summary, an indicator, a source, and optionally detail, suggestions, links and override reasons ([Part 7](../cards/)) |
| CDS | Clinical decision support: software that helps a clinician make a decision about a patient |
| CDS client | The system that calls services and shows their cards, usually an EHR |
| CDS Hooks Library | The HL7 document that defines the hooks, separately from the specification ([Part 5](../hooks-and-context/)) |
| CDS service | A web service that receives hook calls and answers with cards |
| CodeableConcept | FHIR's data type for a coded value: one or more `Coding`s (code system and code) plus optional text |
| context | The facts about the moment a hook fires, such as the user, the patient and the draft orders; each hook defines its own fields |
| CORS | Cross-Origin Resource Sharing: how a browser asks a server whether a page from another address may call it |
| CPG | HL7 Clinical Practice Guidelines: an implementation guide for writing computable guidelines with PlanDefinitions and CQL |
| CQL | Clinical Quality Language: HL7's language for clinical logic ([CQL guide](../../cql/)) |
| CRD | Da Vinci Coverage Requirements Discovery: payers' rules shown through CDS Hooks while a clinician orders ([Part 17](../in-production/#where-it-is-used)) |
| Da Vinci | An HL7 project of US payers and providers that writes FHIR specifications for payer–provider exchange, such as CRD |
| `DetectedIssue` | A FHIR resource for a clinical problem found with an action, such as a contraindication |
| discovery | `GET /cds-services`: how a client learns which services a server offers ([Part 4](../discovery/)) |
| draft order | An order the clinician is still writing, with status `draft`, held by the EHR and sent in `draftOrders` |
| `draftOrders` | The `order-select` and `order-sign` context field: a Bundle of the draft orders |
| eGFR | Estimated glomerular filtration rate: a measure of kidney function, in mL/min/1.73 m² |
| EHR | Electronic health record system |
| ELM | Expression Logical Model: the compiled, JSON form of CQL that engines run; the translator turns CQL into ELM ([Part 12](../building-the-service/#running-cql-inside-the-service)) |
| ES384 | ECDSA signatures with the P-384 curve and SHA-384; one of the two algorithms CDS Hooks recommends |
| feedback | What the client reports about each card: accepted, with which suggestions, or overridden, and why ([Part 9](../feedback-and-override-reasons/)) |
| `fhirAuthorization` | An access token the client passes so the service can read its FHIR server ([Part 10](../security/#the-fhir-access-token)) |
| FHIRPath | A path language for FHIR data, such as `Observation.component.value`; CDS Hooks 3.0 allows a subset in prefetch tokens |
| `fhirServer` | The base URL of the client's FHIR server, in the request |
| HL7 | HL7 International, the standards body that publishes FHIR, CQL and CDS Hooks |
| hook | A named moment in the clinician's work at which services are called, such as `patient-view` or `order-sign` |
| hook maturity | A level from 0 (draft) to 5 (mature) that says how proven a hook definition is |
| `hookInstance` | A UUID identifying one hook call; whether the services called for one event share it is up to the client |
| HTI-4 | A US ONC rule (effective 1 October 2025) whose EHR certification criteria name CDS Hooks 2.0.1 ([Part 17](../in-production/#where-it-is-used)) |
| indicator | A card's urgency: `info`, `warning` or `critical` |
| intent | A FHIR request's purpose: `order`, `plan`, `proposal` and others; it decides whether a `MedicationRequest` counts as treatment ([Part 6](../prefetch/#medicines-in-real-records)) |
| `isRecommended` | Marks the suggestion a service recommends among several |
| `jku` | A JWT header naming the URL of the signer's JWK Set |
| `jti` | A JWT claim with a unique id, used to refuse a token sent twice |
| JWK, JWK Set | JSON Web Key: a key as JSON. A JWK Set is a document listing several, each with a `kid` |
| JWT | JSON Web Token: signed JSON claims, sent with every CDS Hooks request ([Part 10](../security/#the-jwt)) |
| `kid` | Key id: which key signed a JWT |
| knowledge server | A FHIR server that holds rules as content (PlanDefinitions, Libraries, ValueSets) and runs them |
| `Library` | A FHIR resource holding logic, such as CQL, as an attachment |
| link | A card's pointer to a web page (`absolute`) or a SMART app (`smart`) |
| Local Network Access | Chrome's rule that a public web page must ask the user before calling a service on the local network or `localhost` ([Part 10](../security/#cors)) |
| LOINC | A code system for laboratory tests and clinical measurements, such as blood pressure and eGFR |
| `medicationReference` | The form of `medication[x]` that points at a `Medication` resource instead of carrying the code ([Part 6](../prefetch/#medicines-in-real-records)) |
| normative | The parts of a standard that will no longer change in ways that break implementations |
| `OperationOutcome` | A FHIR resource describing errors and warnings |
| override reason | A reason a clinician picks when dismissing a card |
| payer | An organisation that pays for care: an insurer or a public programme |
| `PlanDefinition` | A FHIR resource describing what to do when; an `eca-rule` PlanDefinition is a decision support rule |
| prefetch | Data a service asks for in discovery, which the client sends with each call ([Part 6](../prefetch/)) |
| prefetch template | A FHIR read or search URL with tokens such as `{{context.patientId}}` |
| prior authorisation | A payer's approval, needed before some care, to agree to pay for it |
| `RequestGroup` | The R4 resource `$apply` returns its actions in; called `RequestOrchestration` in R5 |
| RS384 | RSA signatures with SHA-384; the other algorithm CDS Hooks recommends |
| RxNorm | The US National Library of Medicine's code system for medicines |
| sandbox | The CDS Hooks project's web app that plays an EHR, for trying services ([Part 16](../capstone/#optional-the-cds-hooks-sandbox)) |
| `selectionBehavior` | How many of a card's suggestions may be accepted: `at-most-one` or `any` |
| SMART App Launch | The standard for launching an app from an EHR with the patient in context and an access token ([FHIR Part 22](../../fhir/smart-app-launch/)) |
| SNOMED CT | A clinical terminology for findings, procedures and more; licensed by SNOMED International |
| source | Who a card comes from: a `label`, and optionally `url`, `icon` and `topic` |
| STU | Standard for Trial Use: an HL7 standard ready for real use that may still change after feedback |
| suggestion | A labelled set of actions the clinician can accept in one click |
| summary | A card's one-sentence message, under 140 characters |
| system action | An action in the response that the client may apply without showing it ([Part 8](../suggestions-actions-and-links/#system-actions)) |
| `tenant` | An optional JWT claim naming the organisation, when one client serves several |
| thumbprint | A hash of a public key's fields (RFC 7638), used here as the key's `kid` |
| TLS (Transport Layer Security) | The encryption behind HTTPS. It protects data on the network and, with certificates, proves who the server (and, with mutual TLS, the client) is |
| `topic` | A code in a card's source saying what the card is about |
| `usageRequirements` | Plain-words conditions for using a service, in discovery |
| value set | A named list of codes, such as "blood pressure medicines" ([terminologies guide](../../terminology/)) |

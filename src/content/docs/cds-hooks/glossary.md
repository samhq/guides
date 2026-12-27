---
title: "Glossary"
description: "Glossary for the CDS Hooks guide: the protocol's terms, the security terms, and the few FHIR and CQL terms the guide uses."
sidebar:
  order: 19
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| ACE inhibitor | One of a group of blood pressure medicines, such as lisinopril, that can raise the level of potassium in the blood ([Part 12](../building-the-service/#add-a-service-of-your-own)) |
| action | One change in a suggestion or a system action: `create`, `update` or `delete` a FHIR resource ([Part 8](../suggestions-actions-and-links/#actions)) |
| alert fatigue | Clinicians dismissing alerts without reading them, because too many were useless ([Part 11](../designing-safe-cards/)) |
| `appContext` | A string a `smart` link passes to the app it launches |
| `$apply` | The FHIR operation that runs a `PlanDefinition` for a subject and returns the actions that apply: in R4, a `CarePlan` holding a `RequestGroup` ([Part 15](../plandefinition-and-apply/)) |
| audience (`aud`) | The JWT claim naming who the token is for: in CDS Hooks, the exact URL called |
| ballot | HL7's formal round of review and voting on a draft standard ([Part 1](../what-is-cds-hooks/)) |
| Base64url | Base64 with `-` and `_` in place of `+` and `/`, and no padding, so that the text is safe in a URL; a JWT's parts are written in it ([Part 10](../security/#the-jwt)) |
| `Bundle` | A FHIR resource holding a list of resources: search results, or a set of draft orders ([Part 2](../just-enough-fhir-and-cql/)) |
| business associate agreement | Under HIPAA, the written contract between a covered entity, such as a hospital, and a business that handles its patients' data for it ([Part 17](../in-production/#data-protection)) |
| canonical URL | The permanent web address that identifies a piece of FHIR content, such as a Library, often followed by a bar and its version ([Part 15](../plandefinition-and-apply/)) |
| card | What a service returns for the clinician to see: a summary, an indicator, a source, and optionally detail, suggestions, links and override reasons ([Part 7](../cards/)) |
| `CarePlan` | A FHIR resource for a plan of care; in R4, `$apply` returns one, with a `RequestGroup` contained in it ([Part 15](../plandefinition-and-apply/)) |
| CDS | Clinical decision support: software that helps a clinician make a decision about a patient |
| CDS client | The system that calls services and shows their cards, usually an EHR |
| CDS Hooks Library | The HL7 document that defines the hooks, separately from the specification ([Part 5](../hooks-and-context/)) |
| CDS service | A web service that receives hook calls and answers with cards |
| CMS | The US Centers for Medicare & Medicaid Services, whose CMS-0057-F rule requires payers' prior authorisation APIs ([Part 17](../in-production/#where-it-is-used)) |
| CodeableConcept | FHIR's data type for a coded value: one or more `Coding`s (code system and code) plus optional text |
| `Coding` | One code with its code system, and usually a display; a `CodeableConcept` holds one or more ([Part 2](../just-enough-fhir-and-cql/)) |
| connectathon | An HL7 testing event where implementers try their software against each other's ([Part 5](../hooks-and-context/)) |
| contained | A FHIR resource carried inside another, with no id of its own on the server; the outer resource refers to it as `#id` ([Part 15](../plandefinition-and-apply/)) |
| context | The facts about the moment a hook fires, such as the user, the patient and the draft orders; each hook defines its own fields |
| contraindication | A reason not to give a treatment to a particular patient, such as low kidney function for an NSAID |
| CORS | Cross-Origin Resource Sharing: how a browser asks a server whether a page from another address may call it |
| CPG | HL7 Clinical Practice Guidelines: an implementation guide for writing computable guidelines with PlanDefinitions and CQL |
| CQL | Clinical Quality Language: HL7's language for clinical logic ([CQL guide](../../cql/)) |
| CRD | Da Vinci Coverage Requirements Discovery: payers' rules shown through CDS Hooks while a clinician orders ([Part 17](../in-production/#where-it-is-used)) |
| Da Vinci | An HL7 project of US payers and providers that writes FHIR specifications for payer–provider exchange, such as CRD |
| DER | A standard binary format that wraps each value with its type and length; most crypto libraries write ECDSA signatures in it, and a JWT does not ([Part 10](../security/#how-the-service-checks-a-token)) |
| `DetectedIssue` | A FHIR resource for a clinical problem found with an action, such as a contraindication |
| diastolic | The blood pressure between heartbeats: the second number in 148/91 ([Part 2](../just-enough-fhir-and-cql/)) |
| discovery | `GET /cds-services`: how a client learns which services a server offers ([Part 4](../discovery/)) |
| `doNotPerform` | A FHIR request element: `true` means the request is not to do the thing, so the guide's rules leave such a request out ([Part 6](../prefetch/#medicines-in-real-records)) |
| draft order | An order the clinician is still writing, with status `draft`, held by the EHR and sent in `draftOrders` |
| `draftOrders` | The `order-select` and `order-sign` context field: a Bundle of the draft orders |
| DTR | Da Vinci Documentation Templates and Rules, named with CRD in the HTI-4 criteria ([Part 17](../in-production/#where-it-is-used)) |
| eGFR | Estimated glomerular filtration rate: a measure of kidney function, in mL/min/1.73 m² |
| EHR | Electronic health record system |
| ELM | Expression Logical Model: the compiled, JSON form of CQL that engines run; the translator turns CQL into ELM ([Part 12](../building-the-service/#running-cql-inside-the-service)) |
| ES384 | ECDSA signatures with the P-384 curve and SHA-384; one of the two algorithms CDS Hooks recommends |
| extension | Data that a FHIR resource has no element for, with a `url` saying what it means and a value ([Part 15](../plandefinition-and-apply/)) |
| feedback | What the client reports about each card: accepted, with which suggestions, or overridden, and why ([Part 9](../feedback-and-override-reasons/)) |
| `fhirAuthorization` | An access token the client passes so the service can read its FHIR server ([Part 10](../security/#the-fhir-access-token)) |
| FHIRPath | A path language for FHIR data, such as `Observation.component.value`; the CDS Hooks 3.0 ballot allows a subset in prefetch tokens |
| `fhirServer` | The base URL of the client's FHIR server, in the request |
| formulary | The list of medicines a hospital stocks and recommends ([Part 11](../designing-safe-cards/#governance)) |
| HIPAA | The US law whose Privacy and Security Rules protect patients' health information ([Part 17](../in-production/#data-protection)) |
| HL7 | HL7 International, the standards body that publishes FHIR, CQL and CDS Hooks |
| HMAC | A hash keyed with a shared secret; HS256 is HMAC with SHA-256. Forbidden for CDS Hooks tokens, because anyone who can check such a token can also make one ([Part 10](../security/#the-jwt)) |
| hook | A named moment in the clinician's work at which services are called, such as `patient-view` or `order-sign` |
| hook maturity | A level from 0 (draft) to 6 (normative) that says how proven a hook definition is ([Part 5](../hooks-and-context/#hooks-are-defined-separately-from-the-specification)) |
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
| mutual TLS | TLS in which the client also presents a certificate, so that each side proves who it is ([Part 10](../security/#tls)) |
| normative | The parts of a standard that will no longer change in ways that break implementations |
| NSAID | Non-steroidal anti-inflammatory drug: a painkiller such as naproxen, which can make kidney function worse |
| OAuth client | Software registered with an authorisation server, to which access tokens are issued; for `fhirAuthorization`, the CDS service ([Part 10](../security/#the-fhir-access-token)) |
| ONC | The US Office of the National Coordinator for Health Information Technology, whose HTI-4 rule names CDS Hooks 2.0.1 ([Part 17](../in-production/#where-it-is-used)) |
| operation | A named action on a FHIR server, called at a URL with `$` in it, such as `PlanDefinition/bp-follow-up/$apply` ([Part 15](../plandefinition-and-apply/)) |
| `OperationOutcome` | A FHIR resource describing errors and warnings |
| order set | A ready-made group of orders for one situation ([Part 11](../designing-safe-cards/#the-five-rights)) |
| override reason | A reason a clinician picks when dismissing a card |
| OWASP | A non-profit foundation that publishes open guidance on software security, such as its cheat sheets ([Part 13](../building-the-client/#showing-cards)) |
| `Parameters` | The FHIR resource that carries an operation's inputs and results ([Part 15](../plandefinition-and-apply/)) |
| PAS | Da Vinci Prior Authorization Support, named with CRD in the HTI-4 criteria ([Part 17](../in-production/#where-it-is-used)) |
| payer | An organisation that pays for care: an insurer or a public programme |
| `PlanDefinition` | A FHIR resource describing what to do when; an `eca-rule` PlanDefinition is a decision support rule |
| prefetch | Data a service asks for in discovery, which the client sends with each call ([Part 6](../prefetch/)) |
| prefetch template | A FHIR read or search URL with tokens such as `{{context.patientId}}` |
| prior authorisation | A payer's approval, needed before some care, to agree to pay for it |
| `Quantity` | A FHIR number with a unit, such as 148 mmHg, the unit coded in UCUM ([Part 2](../just-enough-fhir-and-cql/)) |
| `RequestGroup` | The R4 resource `$apply` returns its actions in; called `RequestOrchestration` in R5 |
| retrieve | A CQL expression in square brackets, such as `[Observation: "Blood pressure panel"]`, that asks the data for resources of one type, filtered by a code or value set ([Part 2](../just-enough-fhir-and-cql/#cql-in-one-page)) |
| RS384 | RSA signatures with SHA-384; the other algorithm CDS Hooks recommends |
| RxNorm | The US National Library of Medicine's code system for medicines |
| sandbox | The CDS Hooks project's web app that plays an EHR, for trying services ([Part 16](../capstone/#optional-the-cds-hooks-sandbox)) |
| `selectionBehavior` | How many of a card's suggestions may be accepted: `at-most-one` or `any` |
| `selections` | The `order-select` context field: references to the orders just selected among the draft orders ([Part 5](../hooks-and-context/#order-sign)) |
| server-side request forgery | Making a server send requests where an attacker chooses, such as to an internal system, by giving it a URL to fetch ([Part 10](../security/#the-fhir-access-token)) |
| SMART App Launch | The standard for launching an app from an EHR with the patient in context and an access token ([FHIR Part 22](../../fhir/smart-app-launch/)) |
| SMART Backend Services | The SMART profile for software with no user to get its own access token, by exchanging a signed JWT for it ([Part 10](../security/#the-fhir-access-token)) |
| SNOMED CT | A clinical terminology for findings, procedures and more; licensed by SNOMED International |
| source | Who a card comes from: a `label`, and optionally `url`, `icon` and `topic` |
| STU | Standard for Trial Use: an HL7 standard ready for real use that may still change after feedback |
| suggestion | A labelled set of actions the clinician can accept in one click |
| summary | A card's one-sentence message, under 140 characters |
| system action | An action in the response that the client may apply without showing it ([Part 8](../suggestions-actions-and-links/#system-actions)) |
| systolic | The blood pressure as the heart beats: the first number in 148/91 ([Part 2](../just-enough-fhir-and-cql/)) |
| `tenant` | An optional JWT claim naming the organisation, when one client serves several |
| thumbprint | A hash of a public key's fields (RFC 7638), used here as the key's `kid` |
| TLS (Transport Layer Security) | The encryption behind HTTPS. It protects data on the network and, with certificates, proves who the server (and, with mutual TLS, the client) is |
| `topic` | A code in a card's source saying what the card is about |
| UCUM | The Unified Code for Units of Measure: the code system for units, such as `mm[Hg]` ([Part 2](../just-enough-fhir-and-cql/)) |
| US Core | The US baseline set of FHIR profiles ([Part 6](../prefetch/#medicines-in-real-records)) |
| `usageRequirements` | Plain-words conditions for using a service, in discovery |
| value set | A named list of codes, such as "blood pressure medicines" ([terminologies guide](../../terminology/)) |

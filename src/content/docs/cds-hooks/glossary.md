---
title: "Glossary"
description: "Glossary for the CDS Hooks guide: the protocol's terms, the security terms, and the few FHIR and CQL terms the guide uses."
sidebar:
  order: 19
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| `$apply` | The FHIR operation that runs a `PlanDefinition` for a subject and returns the actions that apply: in R4, a `CarePlan` holding a `RequestGroup` ([Part 15](../plandefinition-and-apply/)) |
| action | One change in a suggestion or a system action: `create`, `update` or `delete` a FHIR resource ([Part 8](../suggestions-actions-and-links/#actions)) |
| alert fatigue | Clinicians dismissing alerts without reading them, because too many were useless ([Part 11](../designing-safe-cards/)) |
| `appContext` | A string a `smart` link passes to the app it launches |
| audience (`aud`) | The JWT claim naming who the token is for: in CDS Hooks, the exact URL called |
| card | What a service returns for the clinician to see: a summary, an indicator, a source, and optionally detail, suggestions, links and override reasons ([Part 7](../cards/)) |
| CDS | Clinical decision support: software that helps a clinician make a decision about a patient |
| CDS client | The system that calls services and shows their cards, usually an EHR |
| CDS Hooks Library | The HL7 document that defines the hooks, separately from the specification ([Part 5](../hooks-and-context/)) |
| CDS service | A web service that receives hook calls and answers with cards |
| context | The facts about the moment a hook fires, such as the user, the patient and the draft orders; each hook defines its own fields |
| CORS | Cross-Origin Resource Sharing: how a browser asks a server whether a page from another address may call it |
| CPG | HL7 Clinical Practice Guidelines: an implementation guide for writing computable guidelines with PlanDefinitions and CQL |
| CQL | Clinical Quality Language: HL7's language for clinical logic ([CQL guide](../../cql/)) |
| `DetectedIssue` | A FHIR resource for a clinical problem found with an action, such as a contraindication |
| discovery | `GET /cds-services`: how a client learns which services a server offers ([Part 4](../discovery/)) |
| draft order | An order the clinician is still writing, with status `draft`, held by the EHR and sent in `draftOrders` |
| `draftOrders` | The `order-select` and `order-sign` context field: a Bundle of the draft orders |
| EHR | Electronic health record system |
| eGFR | Estimated glomerular filtration rate: a measure of kidney function, in mL/min/1.73 m² |
| ES384 | ECDSA signatures with the P-384 curve and SHA-384; one of the two algorithms CDS Hooks recommends |
| feedback | What the client reports about each card: accepted, with which suggestions, or overridden, and why ([Part 9](../feedback-and-override-reasons/)) |
| `fhirAuthorization` | An access token the client passes so the service can read its FHIR server ([Part 10](../security/#the-fhir-access-token)) |
| `fhirServer` | The base URL of the client's FHIR server, in the request |
| hook | A named moment in the clinician's work at which services are called, such as `patient-view` or `order-sign` |
| `hookInstance` | A UUID identifying one firing of a hook, shared by all the services called for it |
| hook maturity | A level from 0 (draft) to 5 (mature) that says how proven a hook definition is |
| indicator | A card's urgency: `info`, `warning` or `critical` |
| `isRecommended` | Marks the suggestion a service recommends among several |
| JWK, JWK Set | JSON Web Key: a key as JSON. A JWK Set is a document listing several, each with a `kid` |
| JWT | JSON Web Token: signed JSON claims, sent with every CDS Hooks request ([Part 10](../security/#the-jwt)) |
| `jku` | A JWT header naming the URL of the signer's JWK Set |
| `jti` | A JWT claim with a unique id, used to refuse a token sent twice |
| `kid` | Key id: which key signed a JWT |
| knowledge server | A FHIR server that holds rules as content (PlanDefinitions, Libraries, ValueSets) and runs them |
| `Library` | A FHIR resource holding logic, such as CQL, as an attachment |
| link | A card's pointer to a web page (`absolute`) or a SMART app (`smart`) |
| `OperationOutcome` | A FHIR resource describing errors and warnings |
| override reason | A reason a clinician picks when dismissing a card |
| `PlanDefinition` | A FHIR resource describing what to do when; an `eca-rule` PlanDefinition is a decision support rule |
| prefetch | Data a service asks for in discovery, which the client sends with each call ([Part 6](../prefetch/)) |
| prefetch template | A FHIR read or search URL with tokens such as `{{context.patientId}}` |
| `RequestGroup` | The R4 resource `$apply` returns its actions in; called `RequestOrchestration` in R5 |
| RS384 | RSA signatures with SHA-384; the other algorithm CDS Hooks recommends |
| sandbox | The CDS Hooks project's web app that plays an EHR, for trying services ([Part 16](../capstone/#optional-the-cds-hooks-sandbox)) |
| `selectionBehavior` | How many of a card's suggestions may be accepted: `at-most-one` or `any` |
| SMART App Launch | The standard for launching an app from an EHR with the patient in context and an access token ([FHIR Part 22](../../fhir/smart-app-launch/)) |
| source | Who a card comes from: a `label`, and optionally `url`, `icon` and `topic` |
| suggestion | A labelled set of actions the clinician can accept in one click |
| summary | A card's one-sentence message, under 140 characters |
| system action | An action in the response that the client may apply without showing it ([Part 8](../suggestions-actions-and-links/#system-actions)) |
| `tenant` | An optional JWT claim naming the organisation, when one client serves several |
| thumbprint | A hash of a public key's fields (RFC 7638), used here as the key's `kid` |
| `topic` | A code in a card's source saying what the card is about |
| `usageRequirements` | Plain-words conditions for using a service, in discovery |
| value set | A named list of codes, such as "blood pressure medicines" ([terminologies guide](../../terminology/)) |

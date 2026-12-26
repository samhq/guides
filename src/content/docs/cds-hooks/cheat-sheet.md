---
title: "Cheat sheet"
description: "Cheat sheet for the CDS Hooks guide: endpoints, request and response fields, cards, suggestions, links, feedback, prefetch tokens, the JWT, status codes, and the example's commands."
sidebar:
  order: 18
  label: "Cheat sheet"
---

Checked against CDS Hooks **2.0.1** and the CDS Hooks Library 1.0.1, in December 2026.

## Endpoints

| Request | What it does |
|---|---|
| `GET {base}/cds-services` | discovery: `{ "services": [...] }` |
| `POST {base}/cds-services/{id}` | call a service: `{ "cards": [...], "systemActions": [...] }` |
| `POST {base}/cds-services/{id}/feedback` | report what happened to cards: `{ "feedback": [...] }` |

## Discovery: each service

| Field | |
|---|---|
| `hook` | required |
| `id` | required; the last part of the service's URL |
| `description` | required |
| `title` | recommended |
| `prefetch` | optional; `{ key: "FHIR query template" }` |
| `usageRequirements` | optional; plain words |

## The request

| Field | |
|---|---|
| `hook` | required |
| `hookInstance` | required; a UUID for the hook call (sharing it across services is up to the client) |
| `context` | required; the hook's fields |
| `fhirServer` | required with `fhirAuthorization` |
| `fhirAuthorization` | optional; `access_token`, `token_type`, `expires_in`, `scope`, `subject`, `patient` |
| `prefetch` | optional; `{ key: resource, Bundle, or null }` |

## Context of the main hooks

| Hook | Required | Optional |
|---|---|---|
| `patient-view` | `userId`, `patientId` | `encounterId` |
| `order-select` | `userId`, `patientId`, `selections`, `draftOrders` | `encounterId` |
| `order-sign` | `userId`, `patientId`, `draftOrders` | `encounterId` |

## Prefetch

| Token | |
|---|---|
| `{{context.<field>}}` | a single-value context field marked as a prefetch token |
| `{{userPractitionerId}}`, `{{userPractitionerRoleId}}`, `{{userPatientId}}`, `{{userRelatedPersonId}}` | the id part of `userId`, by its type |

| The client sends | Meaning | The service |
|---|---|---|
| the resource or Bundle | data | uses it |
| `null`, or an empty search Bundle | there is no data | does not look again |
| no key | not filled | fetches it, or answers 412 |
| an `OperationOutcome` | the query failed | fetches it, or answers 412 |

## A card

| Field | |
|---|---|
| `summary` | required; under 140 characters |
| `indicator` | required; `info`, `warning`, `critical` |
| `source` | required; `label`, and optional `url`, `icon`, `topic` |
| `uuid` | optional, but give one; it comes back in feedback |
| `detail` | optional; GitHub Flavored Markdown |
| `suggestions` | optional |
| `selectionBehavior` | required with suggestions; `at-most-one` or `any` |
| `overrideReasons` | optional; `Coding`s, each with a `display` |
| `links` | optional |

## Suggestions, actions, links

| Object | Fields |
|---|---|
| suggestion | `label` (required), `uuid`, `isRecommended`, `actions` |
| action | `type` (`create`, `update`, `delete`), `description` (required), `resource` (create, update), `resourceId` (delete) |
| link | `label`, `url`, `type` (`absolute` or `smart`), all required; `appContext` (smart only), `autolaunchable` |
| `systemActions` | actions in the response, beside `cards`, applied without showing them |

## Feedback

| Field | |
|---|---|
| `card` | required; the card's `uuid` |
| `outcome` | required; `accepted` or `overridden` |
| `acceptedSuggestions` | required when accepted; `[{ "id": "<suggestion uuid>" }]` |
| `overrideReason` | optional; `reason` (a `Coding`), `userComment` |
| `outcomeTimestamp` | required; an ISO 8601 date and time in UTC |

## The JWT

| Part | Field | |
|---|---|---|
| header | `alg` | ES384 or RS384 recommended; never `none` or HMAC |
| header | `typ` | `JWT` |
| header | `kid` | the key's id |
| header | `jku` | optional; the client's JWK Set URL |
| claims | `iss` | the client |
| claims | `aud` | the exact URL being called |
| claims | `exp`, `iat` | seconds since 1970 |
| claims | `jti` | unique; refuse repeats |
| claims | `tenant` | optional |

Sent as `Authorization: Bearer <jwt>`. The service trusts keys from its own list of issuers and key set URLs, never from a URL the token alone names.

## Status codes

| Code | When |
|---|---|
| 200 | success, including `{ "cards": [] }` |
| 400 | a bad request (the guide's service) |
| 401 | no token, or a bad one (the guide's service) |
| 404 | no such service |
| 412 | the service cannot get the data it needs |
| 500 | the service failed |

Only 200 and 412 are defined by the specification; any other 4xx or 5xx is allowed.

## The example

From the root of the repository:

```bash
docker compose -f examples/cds/docker-compose.yml up -d     # the FHIR server (workbench: --profile cds)
cd examples/cds/client && python3 seed.py                   # the patients and the PlanDefinition
cd ../service && node server.mjs                            # the service, on port 3300
cd ../client && python3 ehr.py view cds-asha               # patient-view
python3 ehr.py order cds-chen naproxen --accept 1 --sign    # order-sign, accept, sign
cd ../service && npm test                                   # the service's tests
cd ../client && python3 run.py                              # end to end (stop your service first)
```

| Patient | Data | Cards |
|---|---|---|
| `cds-asha` | 152/94 and 148/91, no treatment | blood pressure warning |
| `cds-ben` | raised, on amlodipine | none |
| `cds-chen` | eGFR 24 | NSAID critical, and a system action |
| `cds-dara` | eGFR 45 | NSAID warning |
| `cds-eli` | one raised reading, eGFR 85 | none |
| `cds-fay` | 150/95 and 144/92, on lisinopril recorded by reference to a `Medication` | none |

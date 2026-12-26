---
title: "Hooks and context"
description: "What a hook is, the hooks you can use and how mature each is, what each sends as context, and the request every call carries. Then two real calls: patient-view and order-sign."
sidebar:
  order: 5
  label: "5. Hooks and context"
---

A **hook** is a named moment in a clinician's work at which a client calls services. The name says when it fires, and the hook's definition says what **context** comes with it: the facts about that moment that a service needs.

## Hooks are defined separately from the specification

The CDS Hooks specification defines how calls work. The hooks themselves are defined in a separate document, the **CDS Hooks Library**, so that new hooks can be added without a new release of the specification. Each hook definition gives:

- its name, such as `order-sign`, and when it fires;
- its context fields: name, whether required, type, and whether it can be used in prefetch;
- its version (`hookVersion`) and the minimum specification version it needs;
- its **maturity**, from 0 to 6.

The maturity level tells you how much to trust a hook:

| Level | Name | Meaning |
|---|---|---|
| 0 | Draft | Written in the hook definition format |
| 1 | Submitted | Proposed, with community feedback asked for |
| 2 | Tested | Tested by at least one client and two independent services |
| 3 | Considered | Comments from three organisations, tested at two connectathons (HL7's testing events, where implementers try their software against each other) |
| 4 | Documented | Stable; breaking changes need implementers' agreement |
| 5 | Mature | In production in two clients and three independent services, and passed an HL7 STU ballot |
| 6 | Normative | The responsible HL7 work groups agree it is ready to lock down, and it passed an HL7 normative ballot |

Once a hook is published, its definition may grow (a new optional field) but may not break (a field removed, renamed or made required). A change that would break it needs a new hook name.

## The hooks you can use

The CDS Hooks Library 1.0.1 lists these:

| Hook | Fires when | Maturity |
|---|---|---|
| `patient-view` | a user opens a patient's record | 5 |
| `order-sign` | a clinician is ready to sign one or more orders | 5 |
| `order-select` | a clinician selects an order to add to the draft list | 4 |
| `appointment-book` | an appointment is being booked | 1 |
| `encounter-start` | a user starts an encounter (a visit, an admission) | 1 |
| `encounter-discharge` | a patient is being discharged | 1 |
| `medication-refill` | a refill of a medicine is being processed | 1 |
| `allergyintolerance-create` | an allergy is being recorded | 1 |
| `problem-list-item-create` | a problem is being added to the problem list | 1 |
| `order-dispatch` | a signed order is being sent to whoever will fulfil it | 0 |

Two older hooks, `medication-prescribe` and `order-review`, are deprecated: `order-select` and `order-sign` replaced them.

In practice, `patient-view` and `order-sign` are the most widely supported hooks, with `order-select` close behind, which is why this guide uses the first two. Many EHRs support no hooks at all. Before you build for a hook, check that the EHRs you need support it.

## Choosing the hook

The hook decides when the clinician sees your card, and so whether it helps:

- **`patient-view`** is for things worth knowing when a chart opens: care gaps, overdue screening, a risk score. The clinician has not decided anything yet, so the card should not interrupt. It fires once at the start of the interaction.
- **`order-select`** fires while the clinician is still choosing, after each order is picked. It is the moment for "consider a different dose" or "this needs prior authorisation", while changing course is cheap.
- **`order-sign`** fires at the last moment before the orders take effect. It is the moment for "do not do this": a dangerous dose, a contraindication, a duplicate. It fires on every signing, so a card here must earn its place.

The NSAID rule could use `order-select` or `order-sign`. The guide uses `order-sign`, because a contraindication is exactly the kind of thing to stop before it happens, and because more EHRs support it.

## The request

Whatever the hook, a call is `POST {baseUrl}/cds-services/{id}` with this body:

| Field | Required | What it is |
|---|---|---|
| `hook` | yes | The hook's name. |
| `hookInstance` | yes | A UUID for this hook call. The specification does not say whether the services called for one event share it; the guide's client gives them the same one, but a service must not depend on that. |
| `context` | yes | The hook's context fields. |
| `fhirServer` | conditional | The base URL of the client's FHIR server, so the service can read more data. Required if `fhirAuthorization` is sent. |
| `fhirAuthorization` | optional | An access token for that FHIR server. [Part 10](../security/#the-fhir-access-token). |
| `prefetch` | optional | The data the service asked for in discovery. [Part 6](../prefetch/). |

## patient-view

`patient-view` has three context fields:

| Field | Required | Prefetch token | What it is |
|---|---|---|---|
| `userId` | yes | yes | Who is looking: `Practitioner/123`, `PractitionerRole/123`, or `Patient/123` or `RelatedPerson/123` when a patient or their proxy is viewing their own record |
| `patientId` | yes | yes | The patient's FHIR id |
| `encounterId` | no | yes | The current encounter's FHIR id, if there is one |

Call the blood pressure service for Asha. The request is in `asha.json`:

```json
{
  "hook": "patient-view",
  "hookInstance": "d1577c69-dfbe-44ad-ba6d-3e05e953b2ea",
  "fhirServer": "http://localhost:8080/fhir",
  "context": {
    "userId": "Practitioner/cds-dr-lee",
    "patientId": "cds-asha"
  }
}
```

Save it as `/tmp/cds/asha.json` (make the folder first, with `mkdir -p /tmp/cds`; keeping these files outside the repository means git does not see them, and the full path works from any folder). Then send it:

```bash
curl -s -X POST http://localhost:3300/cds-services/bp-follow-up \
  -H "Content-Type: application/json" -d @/tmp/cds/asha.json | python3 -m json.tool | head -8
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s -X POST http://localhost:3300/cds-services/bp-follow-up -H "Content-Type: application/json" -d @/tmp/cds/asha.json | python3 -m json.tool | head -8' mask="[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" mask="\d{4}-\d{2}-\d{2}" -->
```json
{
    "cards": [
        {
            "uuid": "2a88d2cc-343e-4cee-8988-f5bd105a2281",
            "summary": "Blood pressure at or above 140/90 at the last two readings, with no treatment",
            "indicator": "warning",
            "detail": "The last two readings were **148/91** on 2026-12-15 and **152/94** on 2026-11-15. There is no active order for a blood pressure medicine.",
            "source": {
```

The card's `uuid` is new on every call, and the dates are relative to the day you ran `seed.py`. This request has no prefetch, so the service read Asha's data from the FHIR server named in `fhirServer`. Its log says so (the time at the end varies):

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s -X POST http://localhost:3300/cds-services/bp-follow-up -H "Content-Type: application/json" -d @/tmp/cds/asha.json > /dev/null; sleep 0.3; tail -n 1 "$CDS_LOG"' mask="\d+ms" -->
```text
bp-follow-up hookInstance=d1577c69-dfbe-44ad-ba6d-3e05e953b2ea cards=1 fetched=[patient,bloodPressure,medications] 620ms
```

Now ask about Ben instead. Rather than edit the saved file, which later parts send again, change the patient on the way to `curl` with `sed` (`-d @-` makes `curl` read the body from its input):

```bash
sed 's/cds-asha/cds-ben/' /tmp/cds/asha.json | curl -s -X POST http://localhost:3300/cds-services/bp-follow-up \
  -H "Content-Type: application/json" -d @-
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; sed "s/cds-asha/cds-ben/" /tmp/cds/asha.json | curl -s -X POST http://localhost:3300/cds-services/bp-follow-up -H "Content-Type: application/json" -d @-' -->
```json
{"cards":[]}
```

Ben's readings are high too, but he has an active order for amlodipine, so there is nothing to say.

## order-sign

`order-sign` adds the orders being signed:

| Field | Required | Prefetch token | What it is |
|---|---|---|---|
| `userId` | yes | yes | The clinician signing: a `Practitioner` or `PractitionerRole` |
| `patientId` | yes | yes | The patient's FHIR id |
| `encounterId` | no | yes | The current encounter's FHIR id |
| `draftOrders` | yes | no | A `Bundle` of the orders about to be signed, each with status `draft` |

The draft orders are not on the FHIR server yet. They exist only in the EHR, so they travel in the context. Each has an id the EHR made up, so a service can refer to it. Save this as `/tmp/cds/chen.json`:

```json
{
  "hook": "order-sign",
  "hookInstance": "6c2b54a0-7f2c-4a43-9d0e-1f3d1f0c2a77",
  "fhirServer": "http://localhost:8080/fhir",
  "context": {
    "userId": "Practitioner/cds-dr-lee",
    "patientId": "cds-chen",
    "draftOrders": {
      "resourceType": "Bundle",
      "type": "collection",
      "entry": [
        {
          "resource": {
            "resourceType": "MedicationRequest",
            "id": "draft-1",
            "status": "draft",
            "intent": "order",
            "medicationCodeableConcept": {
              "coding": [{ "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                           "code": "198014", "display": "naproxen 500 MG Oral Tablet" }]
            },
            "subject": { "reference": "Patient/cds-chen" },
            "dosageInstruction": [{ "text": "500 mg by mouth twice a day with food" }]
          }
        }
      ]
    }
  }
}
```

```bash
curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney \
  -H "Content-Type: application/json" -d @/tmp/cds/chen.json | python3 -m json.tool | grep -E '"(summary|indicator)"'
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney -H "Content-Type: application/json" -d @/tmp/cds/chen.json | python3 -m json.tool | grep -E "\"(summary|indicator)\""' -->
```json
            "summary": "Avoid naproxen 500 MG Oral Tablet: latest eGFR is 24, below 30",
            "indicator": "critical",
```

Chen's latest eGFR is 24, so the card is critical. For Dara (eGFR 45) it becomes a warning. The patient's id appears twice in the file, in the context and in the order's `subject`, so `sed` needs its `g`:

```bash
sed 's/cds-chen/cds-dara/g' /tmp/cds/chen.json | curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney \
  -H "Content-Type: application/json" -d @- | python3 -m json.tool | grep -E '"(summary|indicator)"'
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; sed "s/cds-chen/cds-dara/g" /tmp/cds/chen.json | curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney -H "Content-Type: application/json" -d @- | python3 -m json.tool | grep -E "\"(summary|indicator)\""' -->
```json
            "summary": "Caution with naproxen 500 MG Oral Tablet: latest eGFR is 45, below 60",
            "indicator": "warning",
```

For `cds-eli` (eGFR 85) there is no card: the answer is `{"cards":[]}`.

`order-select` has the same fields plus `selections`: relative references, such as `MedicationRequest/draft-1`, to the order or orders just selected among the draft orders. A service for `order-select` should usually comment only on the new selection, not on every draft again. A request looks like `order-sign`'s with one more field:

```json
"context": {
  "userId": "Practitioner/cds-dr-lee",
  "patientId": "cds-chen",
  "selections": ["MedicationRequest/draft-1"],
  "draftOrders": { "resourceType": "Bundle", "type": "collection", "entry": ["..."] }
}
```

If the same rule runs on both hooks, the clinician sees its card twice: once when choosing naproxen, and again when signing. The specification does not say how to avoid that. One way is for the service to remember, for a short time and without patient data, which draft ids it has already commented on in this ordering session. The guide's capstone leaves this as a project.

## Requests the service refuses

A service should check the request before acting on it, and say clearly what is wrong. Send Asha's `patient-view` request to the `order-sign` service:

```bash
curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney \
  -H "Content-Type: application/json" -d @/tmp/cds/asha.json
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney -H "Content-Type: application/json" -d @/tmp/cds/asha.json' -->
```json
{"resourceType":"OperationOutcome","issue":[{"severity":"error","code":"invalid","diagnostics":"This service answers order-sign, not patient-view"}]}
```

The status is 400. The specification defines only two status codes, 200 and 412 (data missing, next part), and allows any other 4xx or 5xx code. The guide's service sends a FHIR `OperationOutcome` (FHIR's resource for errors and warnings) as the error body, which is what the CDS Hooks 3.0 ballot recommends.

## Things to try

1. Remove `draftOrders` from `/tmp/cds/chen.json` (work on a copy) and send it.

   <details><summary>What you should see</summary>

   Status 400, with `"diagnostics":"context.draftOrders is required for order-sign"` in an `OperationOutcome`. The service checks the context fields each hook requires before it does anything else.

   </details>

2. Add a second draft order to the copy, for amlodipine (`197361`, id `draft-2`), and send it. Does the card change?

   <details><summary>What you should see</summary>

   No. The summary still names only naproxen, and both suggestions act only on `MedicationRequest/draft-1`. The rule looks for NSAIDs among the drafts; amlodipine is not one, so the card ignores it.

   </details>

3. Read `REQUIRED_CONTEXT` in `server.mjs`. Which fields would you list for `order-select`?

   <details><summary>What you should see</summary>

   `userId`, `patientId`, `selections` and `draftOrders`, all required by the hook definition (`encounterId` is optional, so it is not listed). [order-sign](#order-sign) above shows an `order-select` request.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- HL7, [CDS Hooks 3.0.0-ballot](https://cds-hooks.hl7.org/2026Jan/en/changes.html) ("R3 Normative Ballot", generated 15 December 2025), its change log, checked 26 December 2026.
- HL7, [CDS Hooks Library 1.0.1](https://cds-hooks.hl7.org/hooks/STU1/): [patient-view](https://cds-hooks.hl7.org/hooks/STU1/patient-view.html), [order-select](https://cds-hooks.hl7.org/hooks/STU1/order-select.html), [order-sign](https://cds-hooks.hl7.org/hooks/STU1/order-sign.html), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

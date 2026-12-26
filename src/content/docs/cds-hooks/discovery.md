---
title: "Discovery"
description: "How a client finds out what a CDS service offers: the discovery endpoint, each field of a service description, and how EHRs use it in practice."
sidebar:
  order: 4
  label: "4. Discovery"
---

Before a client can call a service, it needs to know what the service offers: which hooks it answers, what each service is called, and what data it wants. **Discovery** is how it finds out.

## The discovery endpoint

Every CDS server answers `GET {baseUrl}/cds-services`. The base URL is wherever the server lives: here, `http://localhost:3300`. With the real service running (as at the end of [Part 3](../your-first-service/#start-the-real-service)):

```bash
curl -s http://localhost:3300/cds-services | python3 -m json.tool
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s http://localhost:3300/cds-services | python3 -m json.tool' -->
```json
{
    "services": [
        {
            "hook": "patient-view",
            "id": "bp-follow-up",
            "title": "Blood pressure follow-up",
            "description": "Flags a patient whose last two blood pressure readings were at or above 140/90 and who has no active order for a blood pressure medicine.",
            "prefetch": {
                "patient": "Patient/{{context.patientId}}",
                "bloodPressure": "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|85354-9&status=final,amended,corrected&_sort=-date&_count=10",
                "medications": "MedicationRequest?subject=Patient/{{context.patientId}}&status=active&_include=MedicationRequest:medication"
            },
            "usageRequirements": "Send the prefetch, or a FHIR server the service can read with the token you send."
        },
        {
            "hook": "order-sign",
            "id": "nsaid-kidney",
            "title": "NSAIDs and kidney function",
            "description": "Warns when an NSAID order is being signed for a patient whose latest eGFR is below 60, and strongly when it is below 30.",
            "prefetch": {
                "patient": "Patient/{{context.patientId}}",
                "egfr": "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|98979-8,http://loinc.org|62238-1&status=final,amended,corrected&_sort=-date&_count=5"
            },
            "usageRequirements": "Send the prefetch, or a FHIR server the service can read with the token you send."
        }
    ]
}
```

One server can offer many services. Each is a separate endpoint, at `{baseUrl}/cds-services/{id}`.

## The fields

| Field | Required | What it is |
|---|---|---|
| `hook` | yes | The hook this service answers, such as `patient-view`. One service, one hook. |
| `id` | yes | The service's id, which is the last part of its URL. |
| `description` | yes | What the service does, for the people who decide whether to use it. |
| `title` | recommended | A short name to show people. |
| `prefetch` | optional | The data the service would like sent with each call, as FHIR queries with placeholders. [Part 6](../prefetch/) covers it. |
| `usageRequirements` | optional | Anything else a client should know before using the service, in plain words: data it needs, set-up, conditions. |

The specification allows `extension` too, an object for fields that are not in the standard. Any client that does not understand an extension must ignore it.

To answer two hooks, a server lists two services. The guide's server would list a third, the PlanDefinition version of the blood pressure rule, if started with `PLANDEFINITION=on` ([Part 15](../plandefinition-and-apply/)).

## How EHRs use discovery

The specification defines the endpoint, not what a client does with the answer. In practice, EHRs do not call discovery and start calling every service they find. Someone at the hospital decides to use a service, registers it in the EHR's administration screens, and the EHR reads its discovery response then: to know the hook, the URL and the prefetch. Some EHRs read discovery again from time to time, to see changes. Calling a service is a clinical decision as much as a technical one, and [Part 11](../designing-safe-cards/) explains why.

That has two consequences for a service's author:

- **Write the description for a person**, the one deciding whether to switch your service on. Say what it flags and what it suggests.
- **Treat a published service as a contract.** Changing what a service does under the same id changes the behaviour of every EHR that uses it. Add a new id for a new behaviour, and retire the old one with notice. [Part 17](../in-production/#versions) has more.

## Should discovery need a token?

The specification lets a server require a signed token for discovery, just as for service calls. This guide's service does not: its service list reveals nothing about any patient. A server whose list itself is confidential, or which shows different services to different clients, should require one. [Part 10](../security/) shows the token.

## Things to try

1. Find the line in `examples/cds/service/server.mjs` that answers discovery.

   <details><summary>What you should see</summary>

   The branch for `GET /cds-services`, which sends `{ services: SERVICES.map((s) => s.definition) }`. Discovery is just the list of each service module's `definition`, so a new module appears in it as soon as it is added to `SERVICES`.

   </details>

2. Change the `title` in `services/bp-follow-up.mjs`, restart the service, and run discovery again. Afterwards, in `examples/cds/service`, undo the change with `git checkout services/bp-follow-up.mjs` and restart the service.

   <details><summary>What you should see</summary>

   The new title appears in the discovery response. Nothing else changes: the `id` is what EHRs call, so a title can change freely, while a changed `id` would break every EHR registered with it ([How EHRs use discovery](#how-ehrs-use-discovery)).

   </details>

3. Stop the service, start it again in `examples/cds/service` with `PLANDEFINITION=on REQUIRE_AUTH=false node server.mjs`, and count the services.

   <details><summary>What you should see</summary>

   Three: `bp-follow-up`, `nsaid-kidney` and `bp-follow-up-plandefinition` ([Part 15](../plandefinition-and-apply/)). Two of them answer `patient-view`, so an EHR that opens a chart calls both. Then stop it and start it again as at the end of [Part 3](../your-first-service/#start-the-real-service), with `REQUIRE_AUTH=false node server.mjs`: the parts that follow expect one blood pressure service.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

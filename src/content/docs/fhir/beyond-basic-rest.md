---
title: "Beyond basic REST"
description: "CRUD and search cover most work, but FHIR has more tools for bigger jobs."
sidebar:
  order: 15
  label: "15. Beyond basic REST"
---

CRUD and search cover most work, but FHIR has more tools for bigger jobs. **Operations** add custom actions, **Bulk Data** moves whole populations, **Subscriptions** push changes to you, and **documents** and **messages** support other exchange styles. Around FHIR sit companion standards: **CDS Hooks** for decision support and **SQL on FHIR** for analytics.

## Operations

An **operation** is a named action that goes beyond CRUD. Its name starts with `$`, and it can run at three levels:

| Level | Example | Meaning |
| --- | --- | --- |
| System | `[base]/$export` | Applies to the whole server |
| Type | `[base]/ValueSet/$expand` | Applies to a resource type |
| Instance | `[base]/Patient/1234/$everything` | Applies to one resource |

Operations take input and return output as a **Parameters** resource, or as plain URL parameters when all inputs are simple:

```
POST [base]/ValueSet/$expand
Content-Type: application/fhir+json

{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "url", "valueUri": "http://example.org/fhir/ValueSet/hba1c-tests" },
    { "name": "filter", "valueString": "HPLC" }
  ]
}
```

Useful built-in operations:

- `Patient/[id]/$everything`: the patient’s whole record, as a Bundle.
- `$validate`: check a resource ([Part 11](../validation-and-fhirpath/)).
- `$expand`, `$lookup`, `$validate-code`, `$translate`: terminology ([Part 6](../terminology/)).
- `$meta`, `$meta-add`, `$meta-delete`: work with tags and profiles.
- `$document`: generate a document Bundle from a Composition.

Each operation is defined by an **OperationDefinition** resource. Servers and IGs can define their own, for example `$evaluate-measure` for quality measures. The CapabilityStatement lists which operations a server supports.

## Bulk Data: exporting populations

Paging through millions of resources with search is slow and fragile. The [Bulk Data Access](https://hl7.org/fhir/uv/bulkdata/) IG, also called Flat FHIR, defines an asynchronous `$export`:

```mermaid
sequenceDiagram
  participant C as Client
  participant S as FHIR server
  participant St as File storage
  C->>S: GET /Patient/$export (Prefer: respond-async)
  S-->>C: 202 Accepted, Content-Location: status URL
  loop until complete
    C->>S: GET status URL
    S-->>C: 202 (X-Progress, Retry-After)
  end
  C->>S: GET status URL
  S-->>C: 200, manifest listing output files
  C->>St: Download Patient.ndjson, Observation.ndjson, ...
```

1. **Kick off** the export:

   ```
   GET [base]/Patient/$export?_type=Patient,Observation,Condition&_since=2026-01-01T00:00:00Z
   Accept: application/fhir+json
   Prefer: respond-async
   ```

   The server replies **202 Accepted** with a `Content-Location` header: the status URL.
2. **Poll** the status URL. While the job runs you get 202, often with an `X-Progress` header. Respect any `Retry-After` header.
3. **When done** you get 200 and a JSON manifest listing output files, one or more per resource type.
4. **Download** each file. Files are **NDJSON** (newline-delimited JSON): one resource per line, easy to stream into a database or data lake.

Export levels: `[base]/$export` exports everything, `[base]/Patient/$export` exports all patients’ data, and `[base]/Group/[id]/$export` exports one cohort. Bulk Data is usually authorised with SMART Backend Services ([Part 14](../security/)). It is the standard way to feed analytics platforms, registries and research; the [analytics guide](../../analytics/from-records-to-tables/) loads bulk exports incrementally.

## Subscriptions: getting notified of changes

Instead of polling, a client can ask the server to **notify** it when data changes.

- **R4 Subscriptions** use a search string as the criterion, for example `Observation?code=http://loinc.org|4548-4`. They also give a channel, usually `rest-hook`, which POSTs to your URL.
- **R5 Subscriptions** were redesigned around **SubscriptionTopic**: the server publishes named topics such as “new lab result,” and clients subscribe to them with filters. Notifications are Bundles with clear status information.
- The **Subscriptions R5 Backport IG** brings the topic-based model to R4 servers. New R4 work should prefer it.

Support varies widely between servers, so confirm what yours offers. Always design for missed notifications: periodically reconcile with a `_lastUpdated` search.

## Documents

A FHIR **document** is a Bundle of type `document`. Its first entry is a **Composition**, which acts as a table of contents with sections. Every resource it references follows in the same Bundle. A document is a snapshot: it is attested, stays the same once issued and can be signed.

Use documents when you need a complete, self-contained record of a moment, such as a discharge summary, a referral or a patient summary. The International Patient Summary (IPS) is a document.

## Messaging

FHIR **messaging** sends a Bundle of type `message`, with a **MessageHeader** first that names the event, such as “admit patient.” It suits event-driven systems similar to HL7 v2, and is sometimes used where systems are not always online. Messages are POSTed to `[base]/$process-message`. REST is much more common for new work.

## CDS Hooks: decision support inside the workflow

[CDS Hooks](https://cds-hooks.hl7.org/) is a companion HL7 standard. An EHR calls a decision support service at defined moments, called **hooks**, such as `patient-view` or `order-sign`. The service answers with **cards**: short advice, suggested actions or links to a SMART app. The EHR can send FHIR data with the request through **prefetch**, or the service can query the FHIR API.

CDS Hooks is how guidelines turn into timely prompts for clinicians. The logic behind the cards is often written in CQL, which has its own guide. The [CDS Hooks guide](../../cds-hooks/) covers the whole protocol, and builds a service and a client.

## SQL on FHIR: analytics on FHIR data

FHIR’s nested JSON is awkward for spreadsheets, dashboards and SQL. The [SQL on FHIR](https://sql-on-fhir.org) specification defines a **ViewDefinition** resource. It uses FHIRPath to flatten one resource type into a table:

```json
{
  "resourceType": "ViewDefinition",
  "name": "patient_demographics",
  "status": "active",
  "resource": "Patient",
  "select": [
    {
      "column": [
        { "name": "id", "path": "getResourceKey()" },
        { "name": "gender", "path": "gender" },
        { "name": "birth_date", "path": "birthDate" }
      ]
    },
    {
      "forEach": "name.where(use = 'official').first()",
      "column": [{ "name": "family", "path": "family" }]
    }
  ]
}
```

A runner applies the view to FHIR data, often NDJSON from a Bulk export. It produces rows you can query with ordinary SQL in DuckDB, Spark, BigQuery or a relational database. Views are portable: one definition works on any compliant runner. This is quickly becoming the standard bridge between FHIR and analytics. The [analytics guide](../../analytics/sql-on-fhir/) builds and tests views step by step, then models indicators from them.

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

## Patient matching: `$match`

Searching finds patients whose data *equals* what you ask for. Real registrations are messier: a clerk types *Halimah Khatoon* for the woman registered as *Halima Khatun*. FHIR defines an operation for "who is this?": **`Patient/$match`**. You send a Patient resource with whatever you know, and the server answers with a Bundle of candidates, each with a `search.score` between 0 and 1 and a **match grade** extension: `certain`, `probable`, `possible` or `certainly-not`. Two inputs shape the answer: `onlyCertainMatches` and `count`.

```
POST [base]/Patient/$match
Content-Type: application/fhir+json

{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "resource", "resource": { "resourceType": "Patient",
        "name": [{ "family": "Khatoon", "given": ["Halimah"] }], "gender": "female", "birthDate": "1932-01-15" } },
    { "name": "onlyCertainMatches", "valueBoolean": false }
  ]
}
```

The specification leaves the *how* to the server: which fields count, how spelling differences are handled and what makes a match certain are the server's matching rules, and they need tuning on real data. A **master patient index** (MPI), or **client registry** as public health programmes often call it, is a server whose job is to know every person once, across many systems, and to say which records belong to the same person; these are the servers that offer `$match`, and ordinary FHIR servers usually do not.

The lab's HAPI server does not offer it. HAPI's matching module, MDM (master data management: keeping one golden record for each person from the records that match), offers its own operation with the same idea and the same answer shape, `$mdm-match`, and the [HIE guide's client registry](../../hie/the-client-registry/) runs it. To try it, start that one server from the workbench folder, then, from `examples/fhir`, run the call:

```bash
docker compose --profile hie up -d --no-deps client-registry     # in workbench/; ready in about a minute
sh try/match.sh                                                   # in examples/fhir
```

The script registers two patients, Halima and Habib Khatun, born the same day, then asks who *Halimah Khatoon* is:

```text
Halima Khatun  score 0.57  certain  source record
Halima Khatun  score 0.57  certain  golden record
ok   Halima, and not Habib, is a certain match
```

Habib is not offered: his gender differs, and the registry's rules need given name, family name, birth date and gender to agree (with names compared by how they sound) before they call a match certain. The score is the share of the rules' seven fields that agreed. The answer includes both the registered record and the **golden record** the registry made from it, its single best record of that person; the [HIE guide](../../hie/patient-identity/) explains golden records, and how linkage is tuned and checked. Stop the registry with `docker compose --profile hie stop client-registry` when you are done.

## Bulk Data: exporting populations

Paging through millions of resources with search is slow and fragile. The [Bulk Data Access](https://hl7.org/fhir/uv/bulkdata/) IG, also called Flat FHIR, defines an asynchronous `$export`. This section follows its kick-off, poll and download flow, which Bulk Data 4.0.0 (the version this guide checked) keeps; that version also has options beyond it, such as organising output by patient:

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

   The server replies **202 Accepted** with a `Content-Location` header: the status URL. `_type` limits the resource types and `_since` the time; `_typeFilter` adds a search for a type, such as `_typeFilter=Observation?code=http://loinc.org|4548-4` for HbA1c results only.
2. **Poll** the status URL. While the job runs you get 202, often with an `X-Progress` header. Respect any `Retry-After` header.
3. **When done** you get 200 and a JSON manifest listing output files, one or more per resource type.
4. **Download** each file. Files are **NDJSON** (newline-delimited JSON): one resource per line, easy to stream into a database or data lake.

Export levels: `[base]/$export` exports everything, `[base]/Patient/$export` exports all patients’ data, and `[base]/Group/[id]/$export` exports one cohort. Bulk Data is usually authorised with SMART Backend Services ([Part 14](../security/)). It is the standard way to feed analytics platforms, registries and research; the [analytics guide](../../analytics/from-records-to-tables/) loads bulk exports incrementally.

## Subscriptions: getting notified of changes

Instead of polling, a client can ask the server to **notify** it when data changes.

- **R4 Subscriptions** use a search string as the criterion, for example `Observation?code=http://loinc.org|4548-4`. They also give a channel, usually `rest-hook`, which makes an HTTP request to your URL: with the resource as payload, HAPI sends a `PUT` to the URL followed by the resource's type and id ([Part 20](../subscriptions-and-bulk-data/) shows one).
- **R5 Subscriptions** were redesigned around **SubscriptionTopic**: the server publishes named topics such as “new lab result,” and clients subscribe to them with filters. Notifications are Bundles with clear status information.
- The **Subscriptions R5 Backport IG** (version 1.1.0, checked December 2026) brings the topic-based model to R4 servers. New R4 work should prefer it where the server supports it. HAPI FHIR 9's R4 server supports it only in part: it does not evaluate SubscriptionTopic resources itself, which is why the HIE guide's exchange uses a criteria subscription ([HIE Part 13](../../hie/notifications/)).

Support varies widely between servers, so confirm what yours offers. HAPI FHIR 9.0.0 supports R4 criteria subscriptions out of the box; [Part 20](../subscriptions-and-bulk-data/) runs one, and the [HIE guide](../../hie/notifications/) builds its notifications on one. Always design for missed notifications: periodically reconcile with a `_lastUpdated` search.

## Documents

A FHIR **document** is a Bundle of type `document`. Its first entry is a **Composition**, which acts as a table of contents with sections. Every resource it references follows in the same Bundle. A document is a snapshot: it is attested, stays the same once issued and can be signed.

Use documents when you need a complete, self-contained record of a moment, such as a discharge summary, a referral or a patient summary. The International Patient Summary (IPS) is a document; [Part 29](../patient-summaries/) builds one. Sharing documents between organisations, including PDFs and CDA documents, is IHE MHD's job, which the HIE guide runs ([HIE Part 12](../../hie/documents/)).

## Messaging

FHIR **messaging** sends a Bundle of type `message`, with a **MessageHeader** first that names the event, such as “admit patient.” It suits event-driven systems similar to HL7 v2 ([Part 28](../hl7-v2/) translates v2 itself), and is sometimes used where systems are not always online. Messages are POSTed to `[base]/$process-message`. REST is much more common for new work.

## CDS Hooks: decision support inside the workflow

[CDS Hooks](https://cds-hooks.hl7.org/) is a companion HL7 standard. An EHR calls a decision support service at defined moments, called **hooks**, such as `patient-view` or `order-sign`. The service answers with **cards**: short advice, suggested actions or links to a SMART app. The EHR can send FHIR data with the request through **prefetch**, or the service can query the FHIR API.

CDS Hooks is how guidelines turn into timely prompts for clinicians. The logic behind the cards is often written in CQL, which has [its own guide](../../cql/). The [CDS Hooks guide](../../cds-hooks/) covers the whole protocol, and builds a service and a client.

## SQL on FHIR: analytics on FHIR data

FHIR’s nested JSON is awkward for spreadsheets, dashboards and SQL. The [SQL on FHIR](https://sql-on-fhir.org) specification (release 2.0.0) defines a **ViewDefinition**. It uses FHIRPath to flatten one resource type into a table:

```json
{
  "resourceType": "https://sql-on-fhir.org/ig/StructureDefinition/ViewDefinition",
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

A runner applies the view to FHIR data, often NDJSON from a Bulk export. It produces rows you can query with ordinary SQL in DuckDB, Spark, BigQuery or a relational database. Views are portable: one definition works on any compliant runner. In 2.0.0 a view's `resourceType` is the canonical URL of its logical model, as above; version 3, in ballot in late 2026, changes it to plain `ViewDefinition` (the analytics guide lists the [other changes](../../analytics/sql-on-fhir/#whats-changing-in-version-3)). This is quickly becoming the standard bridge between FHIR and analytics. The [analytics guide](../../analytics/sql-on-fhir/) builds and tests views step by step, then models indicators from them.

## Things to try

1. Your analytics team wants every patient's HbA1c results each night. Search with paging, or Bulk Data? Why?

   <details><summary>What you should see</summary>

   Bulk Data (`$export` with `_type=Observation&_typeFilter=Observation?code=http://loinc.org|4548-4` and `_since` the last run): it runs as a background job, produces files, and does not hold a search open for hours. [Part 20](../subscriptions-and-bulk-data/) runs an export.

   </details>

2. `try/match.sh` found Halima as a `certain` match. In a copy of the script (`cp try/match.sh try/my_match.sh`), change the request's gender to `male` and run the copy. What changes?

   <details><summary>What you should see</summary>

   No certain match: the registry's rules need gender to agree, so Halima is not offered (the script's check prints `FAIL`, as it should). Matching rules are a policy choice; a registry tuned to tolerate a wrong gender would find her, and would also link more people who are not the same.

   </details>

## Sources

- HL7 FHIR R4, *Operations*, *Subscription*, *Documents* and *Messaging* ([hl7.org/fhir/R4/operations.html](https://hl7.org/fhir/R4/operations.html)); and the Patient `$match` operation ([patient-operation-match.html](https://hl7.org/fhir/R4/patient-operation-match.html)).
- HL7, *Bulk Data Access* 4.0.0 and *Subscriptions R5 Backport* 1.1.0, the latest releases in the package registry on 24 December 2026 ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/), [hl7.org/fhir/uv/subscriptions-backport](https://hl7.org/fhir/uv/subscriptions-backport/)).
- HL7, *CDS Hooks* 2.0 ([cds-hooks.hl7.org](https://cds-hooks.hl7.org/)); *SQL on FHIR* 2.0.0 ([sql-on-fhir.org](https://sql-on-fhir.org/)).

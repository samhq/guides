---
title: "Bundles, transactions and batches"
description: "A Bundle is a container for many resources. You have already seen one as a search result."
sidebar:
  order: 9
  label: "9. Bundles and transactions"
---

A **Bundle** is a container for many resources. You have already seen one as a search result. Bundles also let you send many changes in a single request: a **transaction** succeeds or fails as a whole, while a **batch** runs each change independently.

## Bundle types

| `Bundle.type` | Used for |
| --- | --- |
| `searchset` | Search results |
| `history` | History results |
| `transaction` / `transaction-response` | A set of changes applied all-or-nothing, and its reply |
| `batch` / `batch-response` | A set of independent requests, and its reply |
| `document` | A clinical document: a Composition first, then everything it references |
| `message` | A message: a MessageHeader first, then its content |
| `collection` | Just a set of resources, with no processing rules |

## Anatomy of an entry

Each item in `Bundle.entry` can have:

- `fullUrl`: the resource’s full address, or a temporary `urn:uuid:` name.
- `resource`: the resource itself.
- `request`: for transactions and batches, what to do: `method`, `url`, and optional `ifNoneExist`, `ifMatch` and similar.
- `response`: in a reply, what happened: `status`, `location`, `etag`.
- `search`: in a search result, whether the entry was a `match` or an `include`.

## A transaction: create a patient and her observation together

Suppose a mobile app collected a new patient and her blood pressure while offline. It wants to upload both at once. The Observation must reference the Patient, but the Patient has no server id yet. The answer is a temporary **`urn:uuid`** reference:

```json
{
  "resourceType": "Bundle",
  "type": "transaction",
  "entry": [
    {
      "fullUrl": "urn:uuid:4f8e2c1a-1b6d-4c55-9a3e-2d0f1c7b9e01",
      "resource": {
        "resourceType": "Patient",
        "identifier": [{ "system": "http://example.org/national-id", "value": "1988123456789" }],
        "name": [{ "family": "Rahman", "given": ["Amina"] }],
        "gender": "female",
        "birthDate": "1988-04-12"
      },
      "request": {
        "method": "POST",
        "url": "Patient",
        "ifNoneExist": "identifier=http://example.org/national-id|1988123456789"
      }
    },
    {
      "fullUrl": "urn:uuid:a1c9d3e7-0f2b-4b8a-8c6d-5e4f3a2b1c00",
      "resource": {
        "resourceType": "Observation",
        "status": "final",
        "code": { "coding": [{ "system": "http://loinc.org", "code": "85354-9" }] },
        "subject": { "reference": "urn:uuid:4f8e2c1a-1b6d-4c55-9a3e-2d0f1c7b9e01" },
        "effectiveDateTime": "2026-11-03T09:30:00+06:00"
      },
      "request": { "method": "POST", "url": "Observation" }
    }
  ]
}
```

Send it to the server’s base URL:

```
POST [base]
Content-Type: application/fhir+json
```

```mermaid
flowchart TD
  In["Transaction Bundle<br/>Patient: urn:uuid:4f8e...<br/>Observation → urn:uuid:4f8e..."] --> D[1. DELETEs]
  D --> Po["2. POSTs<br/>Patient created as Patient/1234"]
  Po --> Pu[3. PUTs and PATCHes]
  Pu --> G[4. GETs]
  G --> Rw["Rewrite references<br/>urn:uuid:4f8e... → Patient/1234"]
  Rw --> OK{"All entries<br/>succeeded?"}
  OK -- yes --> C["Commit<br/>transaction-response"]
  OK -- no --> RB["Roll back everything<br/>OperationOutcome"]
```

The server:

1. Creates the Patient, or finds the existing one through `ifNoneExist`, so a retry never makes a duplicate.
2. Creates the Observation.
3. **Rewrites** every reference to `urn:uuid:4f8e...` into the real id, such as `Patient/1234`.
4. Commits everything, or nothing if any entry fails.

The reply is a `transaction-response` Bundle with one entry per request, in the same order:

```json
{
  "resourceType": "Bundle",
  "type": "transaction-response",
  "entry": [
    { "response": { "status": "201 Created", "location": "Patient/1234/_history/1", "etag": "W/\"1\"" } },
    { "response": { "status": "201 Created", "location": "Observation/5678/_history/1", "etag": "W/\"1\"" } }
  ]
}
```

## Transaction rules worth knowing

- **All or nothing.** If any entry fails, the server rolls everything back and returns an error, usually a 400 or 422 with an OperationOutcome.
- **Processing order is fixed**, not the order you wrote: DELETEs first, then POSTs, then PUTs and PATCHes, then GETs. Do not rely on entry order for logic.
- **References can also be conditional** in some servers: `"reference": "Patient?identifier=http://example.org/national-id|1988123456789"` resolves to the single matching patient. This is a useful way to link to existing data without knowing its id. Support varies.
- **GET entries** let you read data in the same request, for example to fetch a record after updating it.

## Batches

A batch looks the same, with `"type": "batch"`, but each entry is handled on its own. Some can succeed while others fail, and the response shows a status for each.

Use a batch when the entries are unrelated, for example to read 30 resources in one round trip. Entries in a batch **must not** reference each other through `urn:uuid`, because there is no shared unit of work.

## Choosing between them

| Situation | Use |
| --- | --- |
| Resources depend on each other (patient + encounter + observations) | Transaction |
| Data must stay consistent if something fails | Transaction |
| Many unrelated reads or writes; partial success is fine | Batch |
| Moving millions of resources | Neither; use Bulk Data ([Part 13](../13-beyond-basic-rest/)) |

Keep transactions to a reasonable size, typically a few hundred entries. Very large transactions hold database locks for a long time, and many servers impose limits.

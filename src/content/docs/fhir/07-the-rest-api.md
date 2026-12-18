---
title: "The REST API"
description: "The FHIR REST API is a set of standard interactions (create, read, update, delete, search, history and a few more) performed with ordinary HTTP."
sidebar:
  order: 7
  label: "7. The REST API"
---

The FHIR REST API is a set of standard **interactions** (create, read, update, delete, search, history and a few more) performed with ordinary HTTP. Every FHIR server offers the same URL patterns, so a client written for one server mostly works with another.

## First, ask the server what it can do

Every FHIR server publishes a **CapabilityStatement** at `[base]/metadata`:

```
GET [base]/metadata
Accept: application/fhir+json
```

It tells you the FHIR version, the resource types supported, which interactions and search parameters work for each, the security in use and the operations offered. Servers differ a lot. Check this first instead of guessing.

## Formats and headers

| Header | Value | Purpose |
| --- | --- | --- |
| `Accept` | `application/fhir+json` | Ask for JSON (or `application/fhir+xml` for XML) |
| `Content-Type` | `application/fhir+json` | Say what you are sending |
| `If-Match` | `W/"3"` | Only update if the current version is 3 (see versioning) |
| `If-None-Exist` | `identifier=http://example.org/national-id\|1988123456789` | Conditional create (see below) |
| `Prefer` | `return=representation` | Ask the server to send back the full resource after a write |
| `Authorization` | `Bearer eyJ...` | An OAuth access token ([Part 12](../12-security/)) |

If you cannot set headers, for example in a browser link, add `?_format=json` to the URL.

## The interactions

| Interaction | HTTP | URL | Success |
| --- | --- | --- | --- |
| read | GET | `[base]/Patient/amina-01` | 200 OK |
| vread (read one version) | GET | `[base]/Patient/amina-01/_history/2` | 200 OK |
| create | POST | `[base]/Patient` | 201 Created |
| update | PUT | `[base]/Patient/amina-01` | 200 OK (or 201 if it created it) |
| patch | PATCH | `[base]/Patient/amina-01` | 200 OK |
| delete | DELETE | `[base]/Patient/amina-01` | 200 OK or 204 No Content |
| search | GET or POST | `[base]/Patient?name=amina` or `[base]/Patient/_search` | 200 OK, returns a Bundle |
| history | GET | `[base]/Patient/amina-01/_history` | 200 OK, returns a Bundle |
| capabilities | GET | `[base]/metadata` | 200 OK |
| batch / transaction | POST | `[base]` with a Bundle | 200 OK, returns a Bundle |

## Create

POST the resource to its type’s URL, without an `id`. The server assigns one:

```
POST [base]/Patient
Content-Type: application/fhir+json

{ "resourceType": "Patient", "name": [{ "family": "Rahman", "given": ["Amina"] }] }
```

The response:

```
HTTP/1.1 201 Created
Location: [base]/Patient/1234/_history/1
ETag: W/"1"
Last-Modified: Tue, 03 Nov 2026 04:15:00 GMT
```

The body may contain the created resource, nothing, or an OperationOutcome. Use `Prefer: return=representation` if you need the resource back, and read the `Location` header for the new id.

## Read

```
GET [base]/Patient/1234
```

You get 200 with the resource, 404 if it never existed, or 410 Gone if it was deleted.

## Update

PUT the *whole* resource, with its `id` in the body matching the URL:

```
PUT [base]/Patient/1234
Content-Type: application/fhir+json

{ "resourceType": "Patient", "id": "1234", "active": true, "name": [{ "family": "Rahman", "given": ["Amina"] }] }
```

Update **replaces** the resource. Any element you leave out is gone. To change one field, read the resource, modify it and PUT it back, or use PATCH.

Some servers let you PUT to an id that does not exist yet, creating it with the id you chose. This is called **update as create**, or upsert. The CapabilityStatement says whether it is allowed (`updateCreate`).

## Versioning and safe concurrent updates

Every change creates a new version, and the server keeps the old ones. The version shows in `meta.versionId` and in the `ETag` header.

If two apps edit the same patient at once, one could silently overwrite the other. Prevent this with **optimistic locking**:

```mermaid
sequenceDiagram
  participant A as App A
  participant S as FHIR server
  participant B as App B
  A->>S: GET Patient/1234
  S-->>A: 200, ETag W/"3"
  B->>S: GET Patient/1234
  S-->>B: 200, ETag W/"3"
  A->>S: PUT Patient/1234, If-Match W/"3"
  S-->>A: 200, ETag W/"4"
  B->>S: PUT Patient/1234, If-Match W/"3"
  S-->>B: 412 Precondition Failed (HAPI: 409 Conflict)
  B->>S: GET Patient/1234 (re-read version 4)
  B->>S: PUT Patient/1234, If-Match W/"4"
  S-->>B: 200, ETag W/"5"
```

1. Read the resource and note its ETag, say `W/"3"`.
2. Send your update with `If-Match: W/"3"`.
3. If someone else updated it in the meantime, the server refuses with **412 Precondition Failed**. Some servers, HAPI included, answer 409 Conflict instead. Either way, re-read, re-apply your change and try again.

Use this in any app where two people might edit the same record.

## Patch

PATCH changes part of a resource. FHIR servers may support **JSON Patch** (`Content-Type: application/json-patch+json`):

```
PATCH [base]/Patient/1234
Content-Type: application/json-patch+json

[ { "op": "replace", "path": "/active", "value": false } ]
```

There is also **FHIRPath Patch**, sent as a Parameters resource, and XML Patch. Support varies by server, so check before relying on it.

## Delete

```
DELETE [base]/Patient/1234
```

After a delete, reads return 410 Gone, but history usually still holds the old versions. Delete is often restricted in clinical systems. Data is more commonly marked inactive or `entered-in-error` than truly removed.

## History

```
GET [base]/Patient/1234/_history      (one resource)
GET [base]/Patient/_history           (all patients)
GET [base]/_history                   (everything)
GET [base]/Patient/_history?_since=2026-11-01T00:00:00Z
```

History returns a Bundle of versions, newest first. `_since` makes it a simple change feed, useful for syncing data.

## Conditional interactions

Conditional interactions use search criteria instead of an id. They are essential when you sync data from another system and need to avoid duplicates:

- **Conditional create.** Create only if no match exists:

  ```
  POST [base]/Patient
  If-None-Exist: identifier=http://example.org/national-id|1988123456789
  ```

  No match: the resource is created. One match: nothing is created and you get 200 OK. Some servers, HAPI included, also return the existing resource; others return no body, so you may need a search to get its id. Several matches: 412 error.
- **Conditional update.** Update whichever resource matches, or create it if none does:

  ```
  PUT [base]/Patient?identifier=http://example.org/national-id|1988123456789
  ```
- **Conditional delete.** `DELETE [base]/Patient?identifier=...`
- **Conditional read.** `If-None-Match` and `If-Modified-Since` headers let you skip downloading unchanged resources.

Conditional create and update keyed on identifiers are the backbone of most integration jobs.

## Status codes and OperationOutcome

| Code | Meaning in FHIR |
| --- | --- |
| 200 OK | Success with a body |
| 201 Created | A resource was created; see `Location` |
| 204 No Content | Success, nothing to return |
| 400 Bad Request | The request could not be parsed, or a search parameter is wrong |
| 401 / 403 | Not authenticated / not allowed |
| 404 Not Found | No such resource or type |
| 405 Method Not Allowed | The interaction is not supported here |
| 409 Conflict / 412 Precondition Failed | A version clash or a conditional match problem |
| 410 Gone | The resource was deleted |
| 422 Unprocessable Entity | The resource parsed, but breaks the rules: a profile, an invariant or a business rule |
| 500 | The server failed |

When something goes wrong, servers return an **OperationOutcome** describing the problem:

```json
{
  "resourceType": "OperationOutcome",
  "issue": [{
    "severity": "error",
    "code": "required",
    "diagnostics": "Observation.status: minimum required = 1, but only found 0",
    "expression": ["Observation.status"]
  }]
}
```

Always log OperationOutcomes in full. The `diagnostics` and `expression` fields usually tell you exactly which element is wrong. OperationOutcomes can also appear with a success status, carrying warnings or information.

## Paths you will also see

- **Operations** start with `$`: `[base]/Patient/1234/$everything`, `[base]/$export`. [Part 13](../13-beyond-basic-rest/) covers them.
- **Compartment searches**: `[base]/Patient/1234/Observation` is equivalent to searching Observations for that patient, where the server supports it.

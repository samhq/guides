---
title: FHIR for the other guides
description: The FHIR ideas the CQL, CDS Hooks, HIE, DICOM, DHIS2, SMART Guidelines and analytics guides rely on, on one page, each with a real example and a link to the part of the FHIR guide that teaches it fully.
template: splash
---

Several guides on this site use **FHIR**, the HL7 standard for health records and the API that moves them, without being about it. Each explains what it needs in place. This page puts the ideas they share in one place, so that you can look one up when a guide uses it, and follow the link to the [FHIR guide](../fhir/) when you want the whole story. Every example below was run against the HAPI FHIR server in the workbench (`hapiproject/hapi:v9.0.0-1`, FHIR R4) in December 2026, and [`examples/fhir/primer`](https://github.com/samhq/guides/tree/main/examples/fhir/primer) runs them again on every change to the site.

## Resources

FHIR data comes in **resources**: a Patient, an Observation (a measurement or test result), a Condition (a diagnosis), an Immunization, an Encounter (a visit), and about 140 more. Each is a JSON document with a `resourceType` and a set of named elements ([FHIR Part 3](../fhir/anatomy-of-a-resource/)).

```json
{
  "resourceType": "Patient",
  "identifier": [{ "system": "http://example.org/riverside/mrn", "value": "P-0001" }],
  "name": [{ "family": "Rahman", "given": ["Amina"] }],
  "gender": "female",
  "birthDate": "1988-04-12"
}
```

A resource stored on a server gets an **id** (`1001`), chosen by that server, and lives at `[base]/Patient/1001`, where `[base]` is the server's address, such as `http://localhost:8080/fhir`. The server also adds **`meta`**: the version (`versionId`), when it last changed (`lastUpdated`), and any profiles or security labels.

## Identifiers are not ids

An id is local to one server. An **identifier** is the business number that means something outside it: a medical record number, a national id. It has a **system**, a URI naming who issues the numbers, and a **value**. Guides write the pair as `system|value`: `http://example.org/riverside/mrn|P-0001`. Match records between systems on identifiers, never on ids ([FHIR Part 3](../fhir/anatomy-of-a-resource/#logical-ids-versus-identifiers)).

## References

Resources point to each other with **references**: an Observation's `subject` is `{"reference": "Patient/1001"}`. A reference can be relative (`Patient/1001`), absolute (a full URL), or, inside a Bundle that has not been saved yet, a temporary `urn:uuid:` that the server replaces with the real id ([FHIR Part 5](../fhir/references/)).

## Codes: CodeableConcept and coding

Meaning is carried by codes from code systems such as LOINC, SNOMED CT or ICD. A **CodeableConcept** holds one or more **codings**, each with a `system`, a `code` and a `display`:

```json
"code": { "coding": [{ "system": "http://loinc.org", "code": "4548-4", "display": "Hemoglobin A1c/Hemoglobin.total in Blood" }] }
```

Software compares the system and the code; the display is for people. A **value set** is a named list of allowed codes, and a **binding** ties an element to one ([FHIR Part 6](../fhir/terminology/); the [terminologies guide](../terminology/) has the full story).

## The REST API

A FHIR server answers plain HTTP: `POST [base]/Patient` creates, `GET [base]/Patient/1001` reads, `PUT` replaces, `DELETE` removes. Send and accept `application/fhir+json` ([FHIR Part 7](../fhir/the-rest-api/)).

When something goes wrong, the server answers with an HTTP error and an **OperationOutcome** saying why. Sending a date in the wrong format:

```json
HTTP 400
{
  "resourceType": "OperationOutcome",
  "issue": [ {
    "severity": "error",
    "code": "processing",
    "diagnostics": "HAPI-0450: Failed to parse request body as JSON resource. Error was: HAPI-1821: [element=\"birthDate\"] Invalid attribute value \"12/04/1988\": Invalid date/time format: \"12/04/1988\""
  } ]
}
```

FHIR dates are written `1988-04-12`. Always read the OperationOutcome: it usually names the element at fault.

## Search

`GET [base]/Observation?...` searches, with **search parameters** defined for each resource type. A token parameter takes `system|code`; a dot follows a reference. Amina's HbA1c results, found by her identifier:

```bash
curl -G http://localhost:8080/fhir/Observation \
  --data-urlencode "subject.identifier=http://example.org/riverside/mrn|P-0001" \
  --data-urlencode "code=http://loinc.org|4548-4"
```

The answer is a **Bundle** of type `searchset`, with a `total` and one `entry` per match, each with its `fullUrl` and `"search": {"mode": "match"}`. Large results come in pages, with a `next` link ([FHIR Part 8](../fhir/search/)).

## Bundles and transactions

A **Bundle** is a resource that holds other resources. Its `type` says what it is for: `searchset` (search results), `transaction` (several changes, all or nothing), `batch` (several independent changes), `document`, `message` and others ([FHIR Part 9](../fhir/bundles-and-transactions/)).

A transaction lets a client create a patient and her result together, linked by a temporary `urn:uuid:`. Each entry has a `request` saying what to do:

```json
{
  "resourceType": "Bundle",
  "type": "transaction",
  "entry": [
    {
      "fullUrl": "urn:uuid:7f4b2c1e-0000-4000-8000-000000000001",
      "resource": { "resourceType": "Patient", "identifier": [{ "system": "http://example.org/riverside/mrn", "value": "P-0001" }], "...": "..." },
      "request": { "method": "POST", "url": "Patient", "ifNoneExist": "identifier=http://example.org/riverside/mrn|P-0001" }
    },
    {
      "resource": { "resourceType": "Observation", "subject": { "reference": "urn:uuid:7f4b2c1e-0000-4000-8000-000000000001" }, "...": "..." },
      "request": { "method": "POST", "url": "Observation" }
    }
  ]
}
```

`POST` it to `[base]` itself, not to a resource type. The response is a Bundle of type `transaction-response`, with one `response` per entry: `"status": "201 Created"` and `"location": "Patient/1001/_history/1"`.

## Conditional create and update

`ifNoneExist` above makes the create **conditional**: the server creates the patient only if no Patient already has that identifier. Posting the same Bundle a second time gave:

```text
Patient:     200 OK       (Patient/1001 already existed; nothing was created)
Observation: 201 Created  (a second, duplicate Observation/1002)
```

The patient was not duplicated, but the observation was, because its entry had no condition. Systems that retry (and every system on an unreliable network does) give every resource an identifier and make every create conditional. The same idea works for updates: `PUT [base]/Patient?identifier=system|value` updates the matching patient, or creates it if there is none ([FHIR Part 7](../fhir/the-rest-api/#conditional-interactions)). Ids such as `1001` will differ on your server.

## Operations

Things that are not plain create, read, update or delete are **operations**, named with a `$`: `$validate`, `$expand` (a value set's codes), `$everything` (all of one patient's data), `$evaluate-measure`, `$apply`. They are called on the server, a resource type or one resource: `GET [base]/Patient/1001/$everything` returned a `searchset` Bundle with the patient and both observations. Operations take and return a **Parameters** resource when their inputs or outputs are not a single resource ([FHIR Part 15](../fhir/beyond-basic-rest/#operations)).

## Contained resources and extensions

A resource can carry another inside it, in `contained`, when the inner one has no life of its own (a medication described only for this order); it is referenced as `#id`. When a resource needs data the base specification has no element for, it uses an **extension**, identified by a URL ([FHIR Part 4](../fhir/data-types/), [FHIR Part 10](../fhir/profiles-and-igs/#extensions)).

## Profiles and implementation guides

A **profile** narrows a resource for one use: this element is required, that code must come from this value set, this extension is allowed. Profiles, value sets and examples are published together as an **implementation guide** (IG), such as the International Patient Summary or a WHO SMART Guidelines IG. A resource can claim a profile in `meta.profile`, and a validator checks it ([FHIR Parts 10 to 13](../fhir/profiles-and-igs/)).

## Where to go next

The [FHIR guide](../fhir/) starts from zero and covers all of this properly, with labs. If you came here from another guide, its own "just enough" part may be all you need: [CQL Part 2](../cql/just-enough-fhir/), [SMART Guidelines Part 3](../smart/just-enough-fhir-cql-and-fsh/), [CDS Hooks Part 2](../cds-hooks/just-enough-fhir-and-cql/). Words that mean something else in other standards, such as "transaction" and "profile", are on [Words that change meaning](../words/).

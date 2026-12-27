---
title: "Building FHIR applications and libraries"
description: "Good FHIR software agrees on version and profiles first, treats incoming data generously and outgoing data strictly, and never loses data it does not understand."
sidebar:
  order: 25
  label: "25. Building apps and libraries"
---

Good FHIR software agrees on version and profiles first, treats incoming data generously and outgoing data strictly, and never loses data it does not understand. This part collects the design choices and pitfalls that experienced implementers wish they had known at the start. The second half explains what goes into a FHIR library, for readers who want to build one.

## Decide these before writing code

1. **The FHIR version.** Usually R4, unless a regulation or partner requires something else.
2. **The IG and its version.** The IG defines your real data model. If no IG exists for your use case, write a small one in FSH. It forces the team to agree on the data.
3. **The terminology.** Which code systems and value sets, and which terminology server will answer questions about them.
4. **The security model.** SMART App Launch, Backend Services, or something local.
5. **The role FHIR plays in your architecture**, below.

## Three ways to put FHIR into a system

| Approach | What it means | Good for | Watch out for |
| --- | --- | --- | --- |
| **FHIR-native store** | A FHIR server is your main database | New systems, mobile back ends, registries | Search performance at scale; reporting needs a separate analytics layer |
| **FHIR facade** | Your existing database stays; a layer translates FHIR requests to it | Adding a FHIR API to a legacy system | Mapping effort; supporting search parameters is harder than it looks |
| **FHIR at the edge** | FHIR is only the exchange format; data is converted on the way in and out | Integration engines, data pipelines, analytics | Keeping mappings correct as profiles change |

Many real systems mix them. A common pattern: a FHIR-native operational store, Bulk Data export into a data lake, and SQL on FHIR views for reporting.

```mermaid
flowchart TD
  Apps["Clinical apps,<br/>mobile data collection"]
  Apps -- "REST, SMART" --> Store["FHIR-native<br/>operational store"]
  Apps -- "REST" --> Facade["FHIR facade"] --> Legacy["Legacy system"]
  Store -- "Bulk Data $export<br/>(NDJSON)" --> Lake["Data lake"]
  Lake -- "SQL on FHIR<br/>ViewDefinitions" --> Tables["Flat tables"]
  Tables --> BI["Dashboards,<br/>research, reporting"]
```

*A common mixed architecture: a FHIR-native store for daily work, a facade over a legacy system, and an analytics layer fed by Bulk Data.*

## Rules that prevent most bugs

- **Match on identifiers, never on ids.** Ids are local to one server. Use conditional create and update keyed on identifiers for anything you sync.
- **Check the modifiers.** Always read `status`, `verificationStatus`, `active` and similar elements before using data. Filter out `entered-in-error` everywhere.
- **Handle partial dates and time zones honestly.** Store the original string. Never invent a missing day or time zone. Convert to the user’s time zone only for display.
- **Keep decimals exact.** Use exact decimal types end to end, and keep trailing zeros.
- **Be liberal in what you accept.** Expect unknown extensions, extra codings and optional elements to be missing. Your code should not crash on a valid resource it did not expect.
- **Be strict in what you send.** Validate outgoing data against your profiles, ideally in CI.
- **Preserve what you do not understand.** If you read a resource, change one field and write it back, any extension you did not model must survive. Libraries that map FHIR into narrow internal classes often drop data silently.
- **Always page.** Never assume a search returned everything. Follow `next` links until there are none.
- **Ask the server.** Use the CapabilityStatement to decide which features to use. Do not assume a feature because the spec defines it.
- **Cache terminology lookups and reference resolution.** Value set expansions and Practitioner names rarely change. Fetching them on every screen is slow and hammers the server.
- **Keep patient data out of logs and URLs.** Log resource ids and OperationOutcomes, not full patient resources.
- **Use optimistic locking** (`If-Match`) wherever two users or devices can edit the same record.
- **Keep big files out of resources.** Store large documents and images as `Binary` resources or external URLs. Reference them from `DocumentReference` or `Attachment.url` instead of embedding megabytes of base64.

## Offline-first and mobile apps

Apps for community health workers often collect data with no network for hours or days. Patterns that work, in brief; [Part 31](../offline-first-apps/) explains them in more depth:

```mermaid
sequenceDiagram
  participant D as Device (offline)
  participant S as FHIR server
  Note over D: Visit recorded offline:<br/>new resources get device-generated UUIDs
  D->>S: POST transaction Bundle (conditional creates on identifiers)
  alt connection drops, app retries
    D->>S: POST the same Bundle again
    S-->>D: 200, existing resources matched, no duplicates
  else success
    S-->>D: 200 transaction-response
  end
  D->>S: GET changes since last sync (_lastUpdated)
  S-->>D: Updated resources for this worker's area
  D->>S: PUT with If-Match on an edited record
  S-->>D: 412/409 if someone else changed it: show both versions
```

- **Generate ids on the device.** UUIDs for new resources, used as `urn:uuid` references in a transaction or as client-assigned ids with update-as-create where the server allows.
- **Upload in transactions**, so a visit’s patient, encounter and observations arrive together or not at all.
- **Make uploads idempotent** with conditional creates. A retried upload after a dropped connection must not create duplicates.
- **Sync down with `_lastUpdated`** since the last successful sync, filtered to the worker’s area or patient list, and find deletes by asking about the records the device holds; type-level history returns every patient on the server and is for a trusted backend ([Part 31](../offline-first-apps/#what-changed-while-the-device-was-away)).
- **Detect conflicts with versions.** When `If-Match` fails, show the user both versions or apply a clear merge rule. Never silently overwrite.

Two other guides look at offline work from other sides: the SMART Guidelines guide on running decision logic on the device ([its Part 12](../../smart/implementing-l3-in-software/#offline-or-on-a-server), with the Android FHIR SDK), and the HIE guide on facilities that lose their connection to a national exchange ([In production](../../hie/in-production/#facilities-that-go-offline)).

## What a FHIR library is made of

A complete FHIR library, like HAPI FHIR or the Firely SDK, contains several parts. You may only need some of them.

| Component | Job | Hard parts |
| --- | --- | --- |
| Model classes | Typed classes for every resource and data type | Choice types, primitive extensions, recursive types, naming of nested elements |
| Parser and serialiser | JSON (and XML) to model and back | Exact decimals, `_element` arrays with nulls, round-trip fidelity, streaming NDJSON |
| Validator | Structure, cardinality, types, invariants, terminology, profiles | Slicing, snapshot generation, FHIRPath, terminology calls |
| FHIRPath engine | Evaluate expressions | Collection semantics, type system, dates with precision |
| REST client | Interactions, search builder, paging, auth | Conditional headers, error handling, retries, SMART |
| Terminology client | `$expand`, `$validate-code` and friends | Caching, large code systems |
| Server framework (optional) | Expose FHIR endpoints over your own storage | Search parameter support, transactions, history |

## Generate models from the spec, never by hand

FHIR defines itself in FHIR. Every resource and data type is a **StructureDefinition**, and every element is an **ElementDefinition** in its `snapshot`. One element of Patient looks like this:

```json
{
  "id": "Patient.birthDate",
  "path": "Patient.birthDate",
  "short": "The date of birth for the individual",
  "min": 0,
  "max": "1",
  "type": [{ "code": "date" }],
  "isModifier": false,
  "isSummary": true
}
```

The definitions come in machine-readable form:

- The **npm package** `hl7.fhir.r4.core#4.0.1` from [packages.fhir.org](https://packages.fhir.org) holds every StructureDefinition, ValueSet, CodeSystem and SearchParameter as JSON.
- The spec’s [downloads page](https://hl7.org/fhir/R4/downloads.html) offers the same definitions as zip files, plus all the spec’s examples (`examples-json.zip`) and a JSON Schema.

The FHIR specification is published under a CC0 public-domain licence, so you may use these files freely.

A code generator walks each snapshot and emits one class per resource and per **BackboneElement**, the nested structures such as `Patient.contact` (HAPI calls it `Patient.ContactComponent`). Things to handle carefully:

- **Choice types.** `value[x]` with its list of allowed types. Decide between one polymorphic field or one field per type.
- **`contentReference`.** Some elements reuse another element’s structure, for example `Questionnaire.item.item` refers back to `Questionnaire.item`. This creates recursive types.
- **Primitive types as objects.** Every primitive can carry an `id` and extensions. Most libraries model `birthDate` as a `DateType` object with a value, not as a raw date. Otherwise the extensions have nowhere to live.
- **Reserved words.** Element names such as `class`, `for` and `import` clash with keywords in most languages.
- **Bindings.** Required bindings to small code lists usually become enums. Everything else stays a string or Coding.
- **Several versions.** Either generate separate packages per version, as HAPI and `fhir.resources` do, or build a dynamic model driven by StructureDefinitions at runtime. The second is more flexible and easier for profiles, but loses compile-time types.

## Parsing correctly

A parser must get these right, and home-made ones usually miss at least one:

- `resourceType` decides which class to create, including for contained resources and Bundle entries.
- The `_name` sibling properties, with their null-padded arrays for repeating primitives.
- Decimals read as exact decimals, keeping their written form, such as `1.50`.
- Empty strings, empty arrays and `null` rejected outside the `_` arrays.
- Unknown properties reported, or kept, depending on a strict or lenient mode.
- XML, if you support it: element order matters, values sit in `value` attributes and the narrative `div` is embedded XHTML.

## Test against the official material

- **Round-trip every example** from `examples-json.zip`: parse, serialise and compare. It catches most parser bugs.
- **Use HL7’s [fhir-test-cases](https://github.com/FHIR/fhir-test-cases) repository.** It contains the validator’s test suite and the official FHIRPath tests.
- **Compare your validator’s output with the HL7 validator’s** on the same inputs.
- **Run against several servers.** HAPI, a cloud service and one more. Differences show up quickly.

## Before you build, look around

Mature libraries exist for most languages: HAPI FHIR (Java, Kotlin), Firely SDK (.NET), `fhir.resources` and `fhirpy` (Python), `fhir-kit-client` and `@medplum/fhirtypes` (JavaScript and TypeScript), and others for Go, Rust, Swift and more. Building a new one makes sense for a new language or platform, for special performance needs, or when existing licences or maturity do not fit. If you do build one, focus on correct parsing, profile support and test coverage first. Those are what users judge a FHIR library by.

## Things to try

1. An offline app records a visit with a new patient, then syncs twice because the first upload's answer was lost. What keeps the server from having two patients?

   <details><summary>What you should see</summary>

   An identifier on the patient created on the device, and a conditional create (`ifNoneExist`) on it in the upload's transaction. The second upload finds the patient and creates nothing ([Part 9](../bundles-and-transactions/#things-to-try) shows it).

   </details>

2. Your library parses `{"birthDate": "1988-04", "_birthDate": {"extension": [...]}}`. What must it keep, and why?

   <details><summary>What you should see</summary>

   Both: the partial date as written (not 1 April 1988) and the extension on the primitive, under `_birthDate`. Libraries that drop either change the record when they write it back.

   </details>

## Sources

- HL7 FHIR R4, *JSON representation* (decimals, `_element` arrays, round-trip rules) and *RESTful API* (conditional interactions and versioning) ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)).
- The FHIR specification's machine-readable definitions, from which the libraries named here generate their models ([hl7.org/fhir/R4/downloads.html](https://hl7.org/fhir/R4/downloads.html)).

---
title: "Your first CQL library and the tools to run it"
description: "A CQL library is a text file of named expressions. You can run your first one in a browser in under a minute, then move to VS Code or a FHIR server for real work."
sidebar:
  order: 3
  label: "3. Your first library"
---

A CQL **library** is a text file of named expressions. You can run your first one in a browser in under a minute, then move to VS Code or a FHIR server for real work.

## Hello, CQL

```cql
library Hello version '1.0.0'

define "Greeting": 'Hello, CQL!'
define "Two Plus Two": 2 + 2
define "Is Adult Age": 34 >= 18
```

Results:

```
Greeting      → 'Hello, CQL!'
Two Plus Two  → 4
Is Adult Age  → true
```

Line by line:

- `library Hello version '1.0.0'` names the library and gives it a version. Other libraries can include it by this name.
- Each `define` creates a named **expression definition**. The name can be a plain identifier (`Greeting`) or a quoted one with spaces (`"Two Plus Two"`). Quoted names with spaces are the norm in clinical CQL because they read like the measure’s own words.
- Strings use **single quotes**: `'Hello, CQL!'`. **Double quotes** are only for identifiers. Mixing them up is the most common first error.

## A first library about a patient

```cql
library FirstPatient version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

context Patient

define "Birth Date":
  Patient.birthDate

define "Age On 18 Dec 2026":
  AgeInYearsAt(@2026-12-18)

define "Is Female":
  Patient.gender = 'female'

define "Observation Count":
  Count([Observation])
```

New pieces:

- `using FHIR version '4.0.1'` tells the compiler to load the FHIR R4 data model.
- `include FHIRHelpers ...` brings in the standard helper library that converts FHIR types to CQL types. Include it in every FHIR-based library.
- `context Patient` means each expression below is evaluated **once per patient**, and data access is limited to that patient.
- `Patient` is a built-in expression that returns the current patient’s Patient resource.
- `[Observation]` is a **retrieve**: “all of this patient’s Observations.”

Run against Amina’s data, the results are:

```
Birth Date          → 1988-04-12   (a FHIR.date)
Age On 18 Dec 2026  → 38
Is Female           → true
Observation Count   → 4
```

The count is 4, not 3, because the entered-in-error test is still an Observation. Filtering it out is your job, as later parts show.

## Tools for running CQL

| Tool | What it is | Best for |
| --- | --- | --- |
| [CQL Playground](https://www.cqframework.org/clinical_quality_language/playground/) | A browser page with the reference compiler and engine, built from the official repository | Trying expressions instantly, with no install |
| VS Code + CQL extension | The `cqframework.cql` extension: syntax highlighting, live errors, ELM output and running libraries against local test data | Day-to-day authoring |
| CQL Runner | A web tool for running CQL against a FHIR server, listed on the [eCQI CQL tools page](https://ecqi.healthit.gov/cql/tools-resources) | Quick tests against server data |
| HAPI FHIR server with clinical reasoning | A FHIR server that runs CQL through FHIR operations such as `$cql`, `Library/$evaluate` and `Measure/$evaluate-measure` | Running CQL the way production systems do |
| Libraries in code | The reference translator and engine for the JVM and JavaScript, plus others | Building your own applications ([Part 18](../existing-tooling/)) |

**Start with the Playground.** Paste `Hello` in, run it, then change things and see what breaks. When you move to real data, install VS Code with the CQL extension. The extension needs a Java runtime, because it runs the reference Java tooling behind the scenes.

## Running CQL on a local FHIR server

The HAPI FHIR server can run CQL once its clinical reasoning module is switched on:

```bash
docker run -d --name fhir-cr -p 127.0.0.1:8080:8080 -e HAPI_FHIR_CR_ENABLED=true hapiproject/hapi:latest
```

:::note[In the workbench]
The `cql` profile runs a HAPI FHIR server with clinical reasoning at `localhost:8080/fhir` (version 9.0.0); skip this command. See [running the examples](../../run-the-examples/).
:::

The environment variable sets the server’s `hapi.fhir.cr.enabled` setting. Load some patient data ([FHIR guide, Part 19](../../fhir/your-own-server/), shows how to generate it with Synthea), then evaluate a single expression with the `$cql` operation:

```
POST http://localhost:8080/fhir/$cql
Content-Type: application/fhir+json

{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "subject", "valueString": "Patient/amina-01" },
    { "name": "expression", "valueString": "AgeInYears()" }
  ]
}
```

The response is a Parameters resource holding the result. [Part 14](../cql-in-the-fhir-ecosystem/) shows how to store whole libraries and measures on the server and evaluate them. The server-side commands in this guide follow the HAPI documentation but were not run as part of preparing it, so check your server version’s documentation if something differs.

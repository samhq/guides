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
Observation Count   → 5
```

The count is 5: Amina's record has four HbA1c results, one of them entered in error, and one blood pressure reading ([Part 2](../just-enough-fhir/#aminas-record) lists them). `[Observation]` returns all of them, the mistaken test included. Choosing the right ones is your job, as later parts show.

## Run it in the workbench

Every library in this guide is a file in `examples/cql/libraries/`, and `run.mjs` compiles one with the reference translator and runs it with the reference JavaScript engine. In the workbench, from `examples/cql`:

```bash
npm ci                                   # once: the translator and the engine
node run.mjs Hello
node run.mjs FirstPatient amina.json
```

```text
Greeting → "Hello, CQL!"
Two Plus Two → 4
Is Adult Age → true
...
Patient amina-01
  Birth Date → "1988-04-12"
  Age On 18 Dec 2026 → 38
  Is Female → true
  Observation Count → 5
```

The second argument names test data in `data/` (several files, comma-separated); a third names value sets, as later parts use. `run.mjs` prints each result as JSON, so strings get double quotes, dates appear as text, and `9.0` prints as `9`. Today's date is fixed at 18 December 2026, so results do not change with the day you run them.

To write your own, put a library anywhere and give `run.mjs` its path:

```bash
mkdir -p ~/my-cql && cat > ~/my-cql/Scratch.cql <<'END'
library Scratch version '1.0.0'
define "Hello": 'hi'
define "Broken": hello + 1
END
node run.mjs ~/my-cql/Scratch.cql
```

```text
Scratch 3:18: Could not resolve identifier hello. Consider whether the identifier Hello (differing only in case) was intended.
```

Errors come with the line and column (`3:18`). Fix the name and run it again. `node elm.mjs <library> [define]` prints the compiled ELM, which [Part 17](../under-the-hood/) explains. Each part from here on says which library file holds its examples.

## Other tools for running CQL

| Tool | What it is | Best for |
| --- | --- | --- |
| [CQL Playground](https://www.cqframework.org/clinical_quality_language/playground/) | A browser page with the reference compiler and engine, built from the official repository | Trying expressions instantly, with no install |
| VS Code + CQL extension | The `cqframework.cql` extension: syntax highlighting, live errors, ELM output and running libraries against local test data | Day-to-day authoring |
| CQL Runner | A web tool for running CQL against a FHIR server, listed on the [eCQI CQL tools page](https://ecqi.healthit.gov/cql/tools-resources) | Quick tests against server data |
| HAPI FHIR server with clinical reasoning | An open-source Java FHIR server that runs CQL through FHIR operations such as `$cql`, `Library/$evaluate` and `Measure/$evaluate-measure` | Running CQL the way production systems do |
| Libraries in code | The reference translator and engine for the JVM and JavaScript, plus others | Building your own applications ([Part 18](../existing-tooling/)) |

**Start with the Playground.** Paste `Hello` in, run it, then change things and see what breaks. When you move to real data, install VS Code with the CQL extension. The extension needs a Java runtime, because it runs the reference Java tooling behind the scenes.

## Running CQL on a local FHIR server

So far a JavaScript engine has run your CQL on files. Production systems more often run it inside a FHIR server, over the records it holds. The HAPI FHIR server can do that once its clinical reasoning module is switched on:

```bash
docker run -d --name fhir-cr -p 127.0.0.1:8080:8080 \
  -e HAPI_FHIR_CR_ENABLED=true \
  -e SPRING_APPLICATION_JSON='{"hapi":{"fhir":{"cr":{"cql":{"compiler":{"enable_date_range_optimization":false}}}}}}' \
  hapiproject/hapi:v9.0.0-1
```

`HAPI_FHIR_CR_ENABLED` sets the server's `hapi.fhir.cr.enabled` setting. The second setting works around a bug in this version that stops measures from running against the server's own data ([Part 15](../worked-example/#known-limits-of-hapi-900) explains); you do not need it for this part, but keep it so the same server works for Part 15.

This server has no authentication, and `$cql` runs whatever expression it is sent, against every record on the server. Keep it on your own computer (the command publishes it on `127.0.0.1` only), and never put real data on it.

:::note[In the workbench]
The `cql` profile runs this server, with both settings, at `localhost:8080/fhir`; skip the `docker run` command. See [running the examples](../../run-the-examples/).
:::

The server starts empty. Load Amina's record: `server/build.py` turns each test patient's file in `data/` into a **transaction Bundle**, a list of resources the server saves all at once ([FHIR guide, Part 9](../../fhir/bundles-and-transactions/)). From `examples/cql`:

```bash
python3 server/build.py
curl -s -X POST http://localhost:8080/fhir -H "Content-Type: application/fhir+json" \
  --data @server/out/amina-transaction.json -o /dev/null -w "%{http_code}\n"
```

It prints `200`. Now evaluate a single expression for Amina with the **`$cql`** operation. Its input is a FHIR **Parameters** resource, a list of named values:

```bash
curl -s -X POST "http://localhost:8080/fhir/\$cql" -H "Content-Type: application/fhir+json" -d '{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "subject", "valueString": "Patient/amina-01" },
    { "name": "expression", "valueString": "AgeInYears()" }
  ]
}'
```

The answer is a Parameters resource too:

```json
{
  "resourceType": "Parameters",
  "parameter": [ {
    "name": "return",
    "valueInteger": 38
  } ]
}
```

Amina was born on 12 April 1988, so the number depends on the day you run it: 38 in December 2026. If the server does not have the patient you name, the answer is not an error but an empty result marked `unknown`, so if you see that, check that the load printed `200`. `server/run.py` runs this step and the server part of [Part 15](../worked-example/) with checks, and CI runs it on every change. [Part 14](../cql-in-the-fhir-ecosystem/) shows how to store whole libraries and measures on the server and evaluate them.

## Things to try

1. Add a definition to a copy of `FirstPatient.cql` that counts Amina's Encounters, and run it. What is the count?

   <details><summary>What you should see</summary>

   2: the check-ups on 14 March and 20 July 2026.

   ```cql
   define "P3 Encounter Count": Count([Encounter])
   ```

   `Exercises.cql` holds this definition.

   </details>

2. Run `node run.mjs FirstPatient karim.json` and compare `"Observation Count"` with Amina's 5. Why is it different?

   <details><summary>What you should see</summary>

   Karim's record (`data/karim.json`) has one Observation, a single HbA1c result, so the count is 1. A retrieve returns whatever the current patient's record holds; nothing in the library is specific to Amina.

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html).
- HAPI FHIR, [hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter) configuration, for clinical reasoning and `$cql`.
- npm packages `@cqframework/cql` 5.9.0, `cql-execution` 3.3.2 and `cql-exec-fhir` 2.2.0. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 24 December 2026.

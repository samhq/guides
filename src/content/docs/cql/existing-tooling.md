---
title: "Building with existing tooling"
description: "You can add CQL to an application in three ways: embed the reference translator and engine on the JVM, use a JavaScript engine in Node or the browser, or call a FHIR server that runs CQL for you."
sidebar:
  order: 18
  label: "18. Existing tooling"
---

You can add CQL to an application in three ways: embed the reference translator and engine on the JVM, use a JavaScript engine in Node or the browser, or call a FHIR server that runs CQL for you. Python has no mature engine yet, so Python applications usually take the server route.

## The landscape

| Tool | Language | What it does | Maturity |
| --- | --- | --- | --- |
| [clinical\_quality\_language](https://github.com/cqframework/clinical_quality_language) (`org.cqframework:*`) | Kotlin Multiplatform (JVM, JS) | The reference translator and engine | The reference implementation; widely used in production on the JVM |
| `@cqframework/cql` (npm) | JavaScript build of the same code | Translator and engine | Beta; the API may change |
| [cql-execution](https://github.com/cqframework/cql-execution) + `cql-exec-fhir` (npm) | JavaScript / TypeScript | Executes ELM JSON against FHIR data | Mature; does not translate CQL, and does not support some features, such as cross-context references |
| [clinical-reasoning](https://github.com/cqframework/clinical-reasoning) (`cqf-fhir-cr`) | Java | Measure, Library, PlanDefinition and Questionnaire operations on top of the engine | Used inside HAPI FHIR |
| HAPI FHIR server, clinical reasoning module | Java | `$cql`, `Library/$evaluate`, `Measure/$evaluate-measure`, `PlanDefinition/$apply` and more | Production use |
| Firely CQL SDK | .NET | Compiles ELM to .NET code | Production use in the Firely ecosystem |
| google/cql | Go | An experimental engine with Beam support for large populations | Experimental; no ELM import or export |
| cqlpy, ms-cql-sdk | Python | Python CQL implementations | Early-stage |
| Android FHIR SDK (Workflow library), OpenSRP | Kotlin, on Android | Runs the same CQL, PlanDefinitions and Measures on the phone, offline | Used in WHO SMART Guidelines implementations; the [SMART Guidelines guide](../../smart/implementing-l3-in-software/) covers them |

## On the JVM: Kotlin and Java

The reference tooling is published to Maven Central under the group `org.cqframework`. The 5.x line (this guide uses 5.9.0, checked on 24 December 2026) is written in Kotlin Multiplatform and works from both Kotlin and Java. Its APIs changed substantially between 4.x and 5.x, so check the migration guides in the repository’s `docs/migration-guides` folder when you read older examples.

Dependencies (Gradle Kotlin DSL):

```kotlin
dependencies {
    val cql = "5.9.0"
    implementation("org.cqframework:cql-to-elm:$cql")   // translator
    implementation("org.cqframework:quick:$cql")        // FHIR model info and FHIRHelpers
    implementation("org.cqframework:engine:$cql")       // ELM engine
    implementation("org.cqframework:engine-fhir:$cql")  // FHIR data and terminology providers (uses HAPI FHIR)
}
```

The repository's `engine/evaluation-api.md` documents the evaluation DSL with complete examples: translating a library, evaluating it for a patient with parameters and an evaluation date, and tracing. This guide does not repeat them, because it does not compile Kotlin or Java examples in CI, and the 5.x APIs are still changing between releases. If you want Measure or PlanDefinition processing rather than raw expressions, use the `clinical-reasoning` libraries instead of rebuilding that logic; HAPI's clinical reasoning module, used in [Part 15](../worked-example/), is built on them.

## In JavaScript

Two routes exist.

**Route 1: the reference tooling built for JavaScript** (`npm install @cqframework/cql`). It provides the same translator and engine as the JVM build, as ES modules for Node and browsers. The browser-based [CQL Playground](https://www.cqframework.org/clinical_quality_language/playground/) is built on it. It is labelled beta.

**Route 2: translate with the reference translator, execute with `cql-execution`.** This is the combination used to test every example in this guide (`examples/cql/cql.mjs` is the full version). Two small scripts in `examples/cql/tooling` show the essentials; CI runs both. First, translation, with version 5.9.0:

```js
// Part 18, Route 2, step 1: translate CQL to ELM with the reference translator in Node.
// From examples/cql:  node tooling/translate.mjs DiabetesCare      (writes tooling/elm/DiabetesCare.json,
// and the ELM of every library it includes)
import { createRequire } from "node:module";
globalThis.require = createRequire(import.meta.url);      // works around a kotlinx-io issue in Node
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import ucum from "@lhncbc/ucum-lhc";

const { NamespaceManager } = await import("@cqframework/cql/cql");
const {
  createModelInfoProvider, createLibrarySourceProvider, createUcumService, stringAsSource,
  ModelManager, LibraryManager, CqlTranslator, CqlCompilerOptions,
} = await import("@cqframework/cql/cql-to-elm");

// The FHIR model: where the translator finds the model info files.
const modelManager = new ModelManager(new NamespaceManager());
modelManager.modelInfoLoader.registerModelInfoProvider(
  createModelInfoProvider((id, system, version) => {
    const f = id === "System" ? "models/system-modelinfo.xml" : `models/${id.toLowerCase()}-modelinfo-${version}.xml`;
    return existsSync(f) ? stringAsSource(readFileSync(f, "utf8")) : null;
  }),
);
// UCUM: needed to check units such as 9 '%'. Without it the ELM holds a hidden error.
const utils = ucum.UcumLhcUtils.getInstance();
const unsupported = () => { throw new Error("not supported"); };
const ucumService = createUcumService(
  unsupported, (unit) => { const r = utils.validateUnitString(unit); return r.status === "valid" ? null : r.msg[0]; },
  unsupported, unsupported,
);
// Where included libraries are found.
const libraryManager = new LibraryManager(modelManager, CqlCompilerOptions.defaultOptions(), null, ucumService);
libraryManager.librarySourceLoader.registerProvider(
  createLibrarySourceProvider((id, system, version) => {
    for (const f of [`libraries/${id}-${version}.cql`, `libraries/${id}.cql`]) if (existsSync(f)) return stringAsSource(readFileSync(f, "utf8"));
    return null;
  }),
);

mkdirSync("tooling/elm", { recursive: true });
const done = new Set();
function translate(name) {
  if (done.has(name)) return;
  done.add(name);
  const file = existsSync(`libraries/${name}.cql`) ? `libraries/${name}.cql` : `libraries/${name}-4.0.1.cql`;
  const translator = CqlTranslator.fromText(readFileSync(file, "utf8"), libraryManager);
  const errors = Array.from(translator.errors.asJsReadonlyArrayView());
  if (errors.length) {                                        // always look at the errors
    console.error(errors.map((e) => `${name}: ${e.message}`).join("\n"));
    process.exit(1);
  }
  const elm = JSON.parse(translator.toJson());
  writeFileSync(`tooling/elm/${name}.json`, JSON.stringify(elm));   // a file, not stdout: the translator logs there
  console.error(`wrote tooling/elm/${name}.json`);
  for (const inc of elm.library.includes?.def ?? []) translate(inc.path);
}
translate(process.argv[2] || "DiabetesCare");
```

Three details cost hours if you miss them: the UCUM service (without it, `9 '%'` compiles to ELM that silently carries the error *No default UCUM service available*, and the result is `null`); printing `translator.errors`, because translation "succeeds" either way; and writing the ELM to a file, because the translator logs a line to standard output (the `kotlin-logging` line in the output below). The models and FHIRHelpers come from the reference repository; `examples/cql/models` and `libraries/FHIRHelpers-4.0.1.cql` are copies. The packaged `DefaultModelInfoProvider` file loader did not find the model files in Node during testing, which is why the script uses callback providers.

Then run the ELM with `cql-execution`:

```js
// Part 18, Route 2, step 2: run the ELM with cql-execution on Amina's record.
// From examples/cql, after translate.mjs:  node tooling/execute.mjs
import { readFileSync } from "node:fs";
import cql from "cql-execution";
import cqlfhir from "cql-exec-fhir";

const elm = (name) => JSON.parse(readFileSync(`tooling/elm/${name}.json`, "utf8"));
const library = new cql.Library(elm("DiabetesCare"), new cql.Repository({ FHIRHelpers: elm("FHIRHelpers") }));

const codeService = new cql.CodeService({
  "http://example.org/fhir/ValueSet/diabetes": { "": [{ code: "44054006", system: "http://snomed.info/sct" }] },
});
const executor = new cql.Executor(library, codeService);
const patients = cqlfhir.PatientSource.FHIRv401();
patients.loadBundles([JSON.parse(readFileSync("data/amina.json", "utf8"))]);

const results = await executor.exec(patients, cql.DateTime.parse("2026-12-18T00:00:00.0+06:00"));
const amina = results.patientResults["amina-01"];
console.log("Has Diabetes:", amina["Has Diabetes"]);
console.log("Poor Control:", amina["Poor Control"]);
```

From `examples/cql`:

```bash
node tooling/translate.mjs DiabetesCare
node tooling/execute.mjs
```

<!-- check-output dir=examples/cql run="node tooling/translate.mjs DiabetesCare && node tooling/execute.mjs" -->
```text
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
wrote tooling/elm/DiabetesCare.json
wrote tooling/elm/FHIRHelpers.json
Has Diabetes: true
Poor Control: true
```

`CodeService` holds value set expansions keyed by URL and version; a library that declares no version gets the highest version key, while a pinned version needs an exactly matching key. The empty-string key above therefore only serves unversioned declarations. For real value sets, `cql-exec-vsac` can download expansions from VSAC.

## In Python

No Python CQL engine is mature enough to recommend in late 2026. Projects such as `cqlpy` and `ms-cql-sdk` exist but describe themselves as in development. The practical options:

1. **Call a FHIR server that runs CQL**, such as HAPI with clinical reasoning enabled. This is the simplest and most robust option.
2. **Run a JVM or Node engine as a small service** next to your Python application.
3. **Use the CQL translation service**, a small REST service from the CQF project, if you only need CQL turned into ELM.

Option 1 with `requests`, as `examples/cql/tooling/evaluate.py` (run `python3 server/run.py` first, so the server has the libraries, the Measure and the patients):

```python
"""Part 18, option 1 in Python: ask a FHIR server to run CQL, and read its answers carefully.

    python3 tooling/evaluate.py [FHIR base, default http://localhost:8080/fhir]

Run python3 server/run.py first, so the libraries, the Measure and the patients are on the server.
A server answers 200 even when evaluation failed: the failure is a parameter named
"evaluation error", or an OperationOutcome contained in a MeasureReport. Check for both.
"""
import sys

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
FHIR = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"}

params = {"resourceType": "Parameters", "parameter": [
    {"name": "subject", "valueString": "Patient/amina-01"},
    {"name": "expression", "valueString": "Poor Control"},
    {"name": "expression", "valueString": "Average HbA1c"},
]}
r = requests.post(f"{BASE}/Library/DiabetesCare/$evaluate", json=params, headers=FHIR, timeout=120)
r.raise_for_status()
for p in r.json().get("parameter", []):
    if p["name"] == "evaluation error":
        sys.exit(f"the server could not evaluate the library: {p}")
    value = next((v for k, v in p.items() if k.startswith("value")), p.get("resource"))
    print(p["name"], value)

report = requests.get(f"{BASE}/Measure/diabetes-hba1c-poor-control/$evaluate-measure", headers=FHIR, timeout=300,
                      params={"periodStart": "2026-01-01", "periodEnd": "2026-12-31", "reportType": "population"}).json()
problems = [i.get("diagnostics") for c in report.get("contained", []) if c["resourceType"] == "OperationOutcome"
            for i in c.get("issue", [])]
if problems:
    sys.exit(f"the measure did not evaluate cleanly: {problems[0]}")
counts = {p["code"]["coding"][0]["code"]: p["count"] for p in report["group"][0]["population"]}
print("counts", counts)
print("score as reported", report["group"][0].get("measureScore", {}).get("value"))
eligible = counts["denominator"] - counts.get("denominator-exclusion", 0)
print("score from the counts", round(counts["numerator"] / eligible, 3))
```

<!-- check-output dir=examples/cql run="python3 tooling/evaluate.py" -->
```text
Average HbA1c 8.75
Poor Control True
counts {'initial-population': 4, 'denominator': 4, 'denominator-exclusion': 1, 'numerator': 2}
score as reported 0.33333333333333337
score from the counts 0.667
```

The checks matter more than the calls. A server answers `200` even when evaluation failed: on HAPI's default settings, this script stops at the first check with the error [Part 15](../worked-example/#known-limits-of-hapi-900) records. And the reported score is HAPI's inverted one; the script computes the proportion from the counts.

The operations are standard, so the same Python code works against any server that implements them.

## Choosing an approach

| Situation | Recommended |
| --- | --- |
| Running measures or decision support over data already on a FHIR server | Server-side operations (HAPI clinical reasoning or similar) |
| JVM application that must evaluate CQL itself | Reference engine plus `clinical-reasoning` |
| Browser, mobile web or Node, with data in hand | `cql-execution` with pre-translated ELM, or `@cqframework/cql` |
| Python data or analytics stack | Call a server, or run an engine as a sidecar service |
| Very large populations in a data platform | A server’s population reports, or an engine built for scale. Plan for this early; it is the hardest case. |

## Things to try

1. Run `python3 tooling/evaluate.py` with the `cql` profile up. It prints two scores. Which one is right?

   <details><summary>What you should see</summary>

   `score from the counts 0.667`. The other line, `score as reported 0.33333333333333337`, is HAPI 9.0.0's inverted score for a measure whose improvement notation is *decrease* ([Part 15](../worked-example/#known-limits-of-hapi-900)).

   </details>

2. You need CQL inside an Android app that works offline. Which route from this part fits, and what does it cost you?

   <details><summary>What you should see</summary>

   The Android FHIR SDK, which runs CQL on the device with the Java engine. You give up a server doing the work: value sets and libraries must be on the phone, and updates ship with the app or a sync. OpenSRP builds on it.

   </details>

## Sources

- cqframework, [clinical\_quality\_language](https://github.com/cqframework/clinical_quality_language), [cql-execution](https://github.com/cqframework/cql-execution) and [clinical-reasoning](https://github.com/cqframework/clinical-reasoning).
- Google, [Android FHIR SDK](https://github.com/google/android-fhir), workflow library.
- eCQI Resource Center, [CQL tools](https://ecqi.healthit.gov/cql/tools-resources).
- `examples/cql/tooling/`. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

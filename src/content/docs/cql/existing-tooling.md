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

## On the JVM: Kotlin and Java

The reference tooling is published to Maven Central under the group `org.cqframework`. The 5.x line, current in late 2026 (5.9.0), is written in Kotlin Multiplatform and works from both Kotlin and Java. Its APIs changed substantially between 4.x and 5.x, so check the migration guides in the repository’s `docs/migration-guides` folder when you read older examples.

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

**Translating CQL to ELM:**

```kotlin
import kotlinx.io.files.Path
import org.cqframework.cql.cql2elm.*
import org.cqframework.cql.cql2elm.quick.FhirLibrarySourceProvider

val modelManager = ModelManager()
val libraryManager = LibraryManager(modelManager, CqlCompilerOptions.defaultOptions())
libraryManager.librarySourceLoader.registerProvider(FhirLibrarySourceProvider())          // FHIRHelpers
libraryManager.librarySourceLoader.registerProvider(DefaultLibrarySourceProvider(Path("cql")))  // your .cql files

val translator = CqlTranslator.fromFile("cql/DiabetesCare.cql", libraryManager)
for (e in translator.errors) {
    println("${e.locator?.startLine}:${e.locator?.startChar} ${e.message}")
}
val elmJson: String = translator.toJson()
```

**Evaluating against a FHIR server:**

```kotlin
import ca.uhn.fhir.context.FhirContext
import org.opencds.cqf.cql.engine.data.CompositeDataProvider
import org.opencds.cqf.cql.engine.execution.CqlEngine
import org.opencds.cqf.cql.engine.execution.Environment
import org.opencds.cqf.cql.engine.fhir.model.R4FhirModelResolver
import org.opencds.cqf.cql.engine.fhir.retrieve.RestFhirRetrieveProvider
import org.opencds.cqf.cql.engine.fhir.searchparam.SearchParameterResolver
import org.opencds.cqf.cql.engine.fhir.terminology.R4FhirTerminologyProvider

val fhirContext = FhirContext.forR4Cached()
val client = fhirContext.newRestfulGenericClient("http://localhost:8080/fhir")

val terminology = R4FhirTerminologyProvider(client)
val modelResolver = R4FhirModelResolver(fhirContext)
val retrieve = RestFhirRetrieveProvider(SearchParameterResolver(fhirContext), modelResolver, client)
retrieve.terminologyProvider = terminology

val environment = Environment(
    libraryManager,
    mutableMapOf("http://hl7.org/fhir" to CompositeDataProvider(modelResolver, retrieve)),
    terminology,
)
val engine = CqlEngine(environment)

val result = engine.evaluate {
    library("DiabetesCare") { expressions("Poor Control", "Average HbA1c") }
    contextParameter = "Patient" to "amina-01"
}.onlyResultOrThrow

println(result["Poor Control"]?.value)
```

These snippets follow the 5.x source code and its own tests, but were not compiled while preparing this guide. Treat them as a map of the API. The repository’s `engine/evaluation-api.md` documents the evaluation DSL, including parameters, evaluation date and tracing. If you want Measure or PlanDefinition processing rather than raw expressions, use the `clinical-reasoning` libraries instead of rebuilding that logic.

## In JavaScript

Two routes exist.

**Route 1: the reference tooling built for JavaScript** (`npm install @cqframework/cql`). It provides the same translator and engine as the JVM build, as ES modules for Node and browsers. The browser-based [CQL Playground](https://www.cqframework.org/clinical_quality_language/playground/) is built on it. It is labelled beta.

**Route 2: translate with the reference translator, execute with `cql-execution`.** This is the combination used to test every example in this guide. The translator setup in Node, with version 5.9.0:

```js
import { readFileSync, existsSync } from "node:fs";
import { NamespaceManager } from "@cqframework/cql/cql";
import {
  createModelInfoProvider, createLibrarySourceProvider, stringAsSource,
  ModelManager, LibraryManager, CqlTranslator, CqlCompilerOptions,
} from "@cqframework/cql/cql-to-elm";

const modelManager = new ModelManager(new NamespaceManager());
modelManager.modelInfoLoader.registerModelInfoProvider(
  createModelInfoProvider((id, system, version) => {
    const f = id === "System" ? "models/system-modelinfo.xml" : `models/${id.toLowerCase()}-modelinfo-${version}.xml`;
    return existsSync(f) ? stringAsSource(readFileSync(f, "utf8")) : null;
  }),
);
const libraryManager = new LibraryManager(modelManager, CqlCompilerOptions.defaultOptions());
libraryManager.librarySourceLoader.registerProvider(
  createLibrarySourceProvider((id, system, version) => {
    const f = `libraries/${id}-${version}.cql`;
    return existsSync(f) ? stringAsSource(readFileSync(f, "utf8")) : null;
  }),
);

const translator = CqlTranslator.fromText(readFileSync("libraries/DiabetesCare-1.0.0.cql", "utf8"), libraryManager);
console.log(translator.toJson());
```

Copy `system-modelinfo.xml`, `fhir-modelinfo-4.0.1.xml` and `FHIRHelpers-4.0.1.cql` from the reference repository into `models/` and `libraries/`. Literal units such as `9 '%'` also need a UCUM service. The repository’s playground shows how to create one with `createUcumService` and the `@lhncbc/ucum-lhc` package. The packaged `DefaultModelInfoProvider` file loader did not find the model files in Node during testing, which is why the example uses callback providers.

Then run the ELM with `cql-execution`:

```js
import cql from "cql-execution";
import cqlfhir from "cql-exec-fhir";

const elm = (name) => JSON.parse(readFileSync(`elm/${name}.json`, "utf8"));
const library = new cql.Library(elm("DiabetesCare"), new cql.Repository({ FHIRHelpers: elm("FHIRHelpers-4.0.1") }));

const codeService = new cql.CodeService({
  "http://example.org/fhir/ValueSet/diabetes": {
    "": [{ code: "44054006", system: "http://snomed.info/sct" }],
  },
});

const executor = new cql.Executor(library, codeService);
const patients = cqlfhir.PatientSource.FHIRv401();
patients.loadBundles([JSON.parse(readFileSync("amina.json", "utf8"))]);

const results = await executor.exec(patients);
console.log(results.patientResults["amina-01"]["Poor Control"]); // true
```

`CodeService` holds value set expansions keyed by URL and version; a library that declares no version gets the highest version key, while a pinned version needs an exactly matching key. The empty-string key above therefore only serves unversioned declarations. For real value sets, `cql-exec-vsac` can download expansions from VSAC.

## In Python

No Python CQL engine is mature enough to recommend in late 2026. Projects such as `cqlpy` and `ms-cql-sdk` exist but describe themselves as in development. The practical options:

1. **Call a FHIR server that runs CQL**, such as HAPI with clinical reasoning enabled. This is the simplest and most robust option.
2. **Run a JVM or Node engine as a small service** next to your Python application.
3. **Use the CQL translation service**, a small REST service from the CQF project, if you only need CQL turned into ELM.

Option 1 with `requests`:

```python
import requests

BASE = "http://localhost:8080/fhir"
params = {
    "resourceType": "Parameters",
    "parameter": [
        {"name": "subject", "valueString": "Patient/amina-01"},
        {"name": "expression", "valueString": "Poor Control"},
        {"name": "expression", "valueString": "Average HbA1c"},
    ],
}
r = requests.post(
    f"{BASE}/Library/DiabetesCare/$evaluate",
    json=params,
    headers={"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"},
    timeout=60,
)
r.raise_for_status()
for p in r.json().get("parameter", []):
    value = next((v for k, v in p.items() if k.startswith("value")), p.get("resource"))
    print(p["name"], value)

# A measure for everyone on the server
report = requests.get(
    f"{BASE}/Measure/diabetes-hba1c-poor-control/$evaluate-measure",
    params={"periodStart": "2026-01-01", "periodEnd": "2026-12-31", "reportType": "population"},
    headers={"Accept": "application/fhir+json"},
    timeout=300,
).json()
print(report["group"][0].get("measureScore"))
```

The operations are standard, so the same Python code works against any server that implements them.

## Choosing an approach

| Situation | Recommended |
| --- | --- |
| Running measures or decision support over data already on a FHIR server | Server-side operations (HAPI clinical reasoning or similar) |
| JVM application that must evaluate CQL itself | Reference engine plus `clinical-reasoning` |
| Browser, mobile web or Node, with data in hand | `cql-execution` with pre-translated ELM, or `@cqframework/cql` |
| Python data or analytics stack | Call a server, or run an engine as a sidecar service |
| Very large populations in a data platform | A server’s population reports, or an engine built for scale. Plan for this early; it is the hardest case. |

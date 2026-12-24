---
title: "Under the hood: from CQL text to results"
description: "CQL runs in two stages. A translator turns CQL text into ELM, a typed expression tree, checking and resolving everything it can ahead of time."
sidebar:
  order: 17
  label: "17. Under the hood"
---

```mermaid
flowchart TD
  CQL["CQL text (.cql files)"] --> T
  MI["FHIR model info<br/>types, code paths, contexts"] --> T
  IL["Included libraries<br/>e.g. FHIRHelpers"] --> T
  T["Translator<br/>parse, resolve names and types,<br/>pick overloads, insert conversions"] --> ELM[["ELM tree (JSON or XML)<br/>the portable artefact"]]
  ELM --> E
  DP["Data provider<br/>FHIR server, Bundle or DB"] --> E
  TP["Terminology provider<br/>value set expansion"] --> E
  PC["Parameters and context<br/>period, patient id, now"] --> E
  E["Engine<br/>walks the ELM per patient,<br/>applies null and date rules,<br/>caches each definition"] --> Res["Results per definition"]
```

*Translation happens once, when the logic is published. Evaluation happens every time it runs.*

CQL runs in two stages. A **translator** turns CQL text into ELM, a typed expression tree, checking and resolving everything it can ahead of time. An **engine** then walks that tree for each patient, calling out to a data provider for retrieves and a terminology provider for value sets. Knowing this pipeline helps you debug CQL, and it is essential if you want to build tooling.


The ELM in the middle is the portable artefact: publish it once, and any conforming engine can run it with its own providers.

## Stage 1: translation (CQL to ELM)

**1. Parsing.** The translator parses the text with an ANTLR4 grammar. The official grammar files, `cql.g4` and `fhirpath.g4`, are published with the specification. The result is a parse tree. Syntax errors, such as a missing quote or a keyword used as a name, are reported here.

**2. Loading models and libraries.** For each `using`, the translator loads a **model info** file: an XML description of the model’s types, their elements, which types can be retrieved, their primary code paths, the available contexts and the implicit conversions. For each `include`, it loads and translates the referenced library through a **library source provider**.

A fragment of the FHIR R4 model info looks like this:

```xml
<modelInfo name="FHIR" version="4.0.1" url="http://hl7.org/fhir"
           patientClassName="FHIR.Patient" patientBirthDatePropertyName="birthDate.value">
  <typeInfo xsi:type="ClassInfo" namespace="FHIR" name="Observation"
            baseType="FHIR.DomainResource" retrievable="true" primaryCodePath="code">
    ...
  </typeInfo>
  <contextInfo name="Patient" keyElement="id" birthDateElement="birthDate.value"/>
  ...
</modelInfo>
```

**3. Semantic analysis.** This is the heart of the translator. It:

- resolves every identifier: local definitions, aliases, included library members, parameters and model types
- works out the type of every expression
- chooses the right **operator overload**, such as `GreaterOrEqual(Integer, Integer)`
- inserts **implicit conversions**, such as the FHIRHelpers calls in [Part 11](../working-with-fhir-data/), Integer to Decimal promotion, and list promotion and demotion where options allow
- expands choice types where needed, as in the `O.effective during ...` example in [Part 11](../working-with-fhir-data/)
- reports type errors with the line and column where they occur

**4. ELM generation.** The result is an ELM tree, serialised as JSON or XML. The translator can attach the original CQL text as annotations, source positions as locators, and computed result types. Engines use none of these to compute results, but debuggers, coverage reports and authoring tools rely on them.

### Translator options

The translator takes options that change what it accepts and what it writes. The ones you meet most:

| Option | Effect |
| --- | --- |
| `EnableAnnotations`, `EnableLocators`, `EnableResultTypes` | Write the CQL text, the source positions and the computed types into the ELM |
| `DisableListDemotion`, `DisableListPromotion` | Refuse to turn a one-item list into a value, or a value into a list, where an operator expects the other; you get an error instead of a silent conversion |
| `DisableListTraversal` | Refuse `list.element` paths over lists |
| `EnableDateRangeOptimization` | Turn date filters into retrieve parameters, so servers can filter by date (the cause of the HAPI failure in [Part 15](../worked-example/#known-limits-of-hapi-900)) |
| `DisableMethodInvocation` | Refuse FHIRPath-style method calls such as `X.exists()` |
| Signature level, compatibility level | Record operator signatures in the ELM; translate for an older CQL version |

The JavaScript translator in the workbench uses its defaults, `EnableAnnotations`, `EnableLocators`, `DisableListDemotion` and `DisableListPromotion`, so `Abs({ -1 })` fails with `Could not resolve call to operator Abs with signature (list<System.Integer>)`. That is the behaviour you want while writing logic. Published libraries record the options they were translated with, in the ELM’s `CqlToElmInfo` annotation, so another tool can reproduce the same ELM; the Java translator, the VS Code extension and HAPI each set options in their own configuration.

## What ELM looks like

To see the ELM for any library in the workbench, run `node elm.mjs DiabetesCare` from `examples/cql`, or `node elm.mjs DiabetesCare "Is Adult"` for one definition (it also takes a path to a `.cql` file). Here is that definition, `"Is Adult": "Age at Start" >= 18` from the diabetes library, with annotations removed:

```json
{
  "name": "Is Adult",
  "context": "Patient",
  "accessLevel": "Public",
  "expression": {
    "type": "GreaterOrEqual",
    "operand": [
      { "type": "ExpressionRef", "name": "Age at Start" },
      { "type": "Literal", "valueType": "{urn:hl7-org:elm-types:r1}Integer", "value": "18" }
    ]
  }
}
```

And the retrieve in `"Active Diabetes"`:

```json
{
  "type": "Retrieve",
  "dataType": "{http://hl7.org/fhir}Condition",
  "templateId": "http://hl7.org/fhir/StructureDefinition/Condition",
  "codeProperty": "code",
  "codeComparator": "in",
  "codes": { "type": "ValueSetRef", "name": "Diabetes", "preserve": true }
}
```

Every node has a `type` naming an ELM operation. There are well over 200 of them, all defined in the ELM schema and in the specification’s logical specification chapter. Types are written as qualified names, such as `{http://hl7.org/fhir}Condition`. Nothing is left to guess: the translator has already chosen overloads, inserted conversions and resolved names.

## Stage 2: evaluation (ELM to results)

An engine evaluates ELM with the help of an **environment**:

- **Library loader.** Finds the main library and everything it includes.
- **Data provider(s).** One per model, keyed by the model’s URL, such as `http://hl7.org/fhir`. Each has two halves:
  - a **model resolver**, which reads properties from data objects (`O.status`) and answers type questions (`is dateTime`)
  - a **retrieve provider**, which answers retrieves
- **Terminology provider.** Answers “is this code in this value set?” and expands value sets.
- **Parameters.** Values for library parameters, such as the measurement period.
- **Context value.** The id of the current patient, for Patient-context evaluation.
- **Evaluation date and time.** The fixed “now” used by `Now()`, `Today()` and age calculations, so runs are reproducible.

The core evaluator is usually a recursive tree walker: to evaluate a node, evaluate its operands, then apply the operation’s rules. Those rules include null propagation, uncertainty for mixed precision and interval boundary handling. The engine caches each definition’s result within one evaluation context, so a definition referenced many times is computed once.

## The retrieve provider interface

This is the boundary between CQL and your data. In the reference engine (Kotlin, version 5.x), the interface is:

```kotlin
interface RetrieveProvider {
    fun retrieve(
        context: String?,        // e.g. "Patient"
        contextPath: String?,    // e.g. "subject" — how resources link to the context
        contextValue: String?,   // e.g. "amina-01"
        dataType: String,        // e.g. "Observation"
        templateId: String?,     // profile URL, if any
        codePath: String?,       // e.g. "code"
        codes: Iterable<Code>?,  // explicit codes to match, or
        valueSet: String?,       // a value set URL to match
        datePath: String?,       // optional date filter derived from the query
        dateLowPath: String?,
        dateHighPath: String?,
        dateRange: Interval?,
    ): Iterable<Value?>?
}
```

Every engine has an equivalent, whatever its language. Implement it over a FHIR server, a database, a Bundle in memory or a data lake, and the same CQL runs on all of them.

## Debugging CQL

When a definition gives the wrong answer, work from the outside in:

1. **Read the translator’s errors and warnings in full.** `node run.mjs` prints each as `Library line:column: message`. A warning about an implicit conversion or a choice type often explains a wrong answer that is not an error.
2. **Split the expression into smaller definitions** and run them. The runner prints every definition, so `"HbA1c Tests"`, then `"Most Recent HbA1c"`, then its value, shows where the result goes wrong. Keep the helpers in a scratch library if you do not want them in the real one.
3. **Look at the ELM** with `node elm.mjs` for that one definition. It shows what the translator actually did: which overload it chose, where it inserted a FHIRHelpers conversion such as `ToDateTime`, and how it read a choice element such as `effective`.
4. **Trace values with `Message`** ([Part 13](../writing-good-cql/#raising-a-warning-or-an-error)), which returns its first argument unchanged, so you can wrap any expression without changing the result.
5. **Run the same ELM on a second engine**, such as the HAPI server in [Part 15](../worked-example/). If the engines disagree, one of them has a bug, and the [`cql-tests`](../building-your-own/) suite helps show which.

The most common causes, in order: a `null` that a `where` silently dropped, a status not filtered, a choice element read without `as`, and date precision. [Part 13](../writing-good-cql/#the-mistakes-that-catch-almost-everyone) lists them with their symptoms.

## Why ELM matters in practice

- **Ship ELM with your CQL.** Engines that only execute ELM, such as the JavaScript `cql-execution`, then work without a translator. Translation also happens once, at publishing time, not on every run.
- **ELM is the portable artefact.** Two engines that give different results on the same ELM have a bug. Two translators that produce different ELM from the same CQL point to a translator difference. Comparing ELM is a powerful debugging tool.
- **ELM can be analysed.** Tools walk ELM to compute data requirements (which resources, codes and date ranges a library needs), dependencies and test coverage.

## Things to try

1. Run `node elm.mjs DiabetesCare "Poor Control"`. What does the translator put around `"Most Recent HbA1c Value"`, and why?

   <details><summary>What you should see</summary>

   A `FunctionRef` to `ToQuantity` in `FHIRHelpers`, inside a `Greater` whose signature is two `System.Quantity` values. The definition holds a FHIR Quantity, the literal `9 '%'` is a CQL Quantity, and `>` is defined only for CQL types, so the translator inserts the conversion.

   </details>

2. Find the translator options recorded in `tooling/elm/DiabetesCare.json` after `node tooling/translate.mjs DiabetesCare`.

   <details><summary>What you should see</summary>

   The library's `CqlToElmInfo` annotation: `translatorVersion` 5.9.0, `translatorOptions` `EnableAnnotations,EnableLocators,DisableListDemotion,DisableListPromotion`, `signatureLevel` `Overloads`.

   </details>

## Sources

- HL7, CQL specification, [Logical specification (ELM)](https://cql.hl7.org/04-logicalspecification.html).
- HL7, CQL specification, [Developer's Guide](https://cql.hl7.org/03-developersguide.html).
- cqframework, [clinical\_quality\_language](https://github.com/cqframework/clinical_quality_language), release 5.9.0, for translator options.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 24 December 2026.

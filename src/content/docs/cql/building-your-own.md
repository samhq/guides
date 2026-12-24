---
title: "Building your own CQL tooling"
description: "If you need CQL in a language or platform the existing tools do not cover, start with an ELM engine and reuse the reference translator to produce ELM."
sidebar:
  order: 19
  label: "19. Building your own tooling"
---

:::note[Who this part is for]
This part is for people who will build a CQL engine or translator. If you write CQL and run it with existing tools, you can skip it; nothing later depends on it. It has no hands-on lab.
:::

If you need CQL in a language or platform the existing tools do not cover, start with an **ELM engine** and reuse the reference translator to produce ELM. Writing a full translator is a much larger job, because almost all of CQL’s type checking and overload resolution lives there. Whichever you build, the official conformance tests tell you how close you are.

## Pick your scope

| Scope | What you build | Effort and risk |
| --- | --- | --- |
| ELM engine only | Load ELM JSON, evaluate it against data | The most common choice. Large but well bounded. |
| ELM engine plus FHIR integration | Above, plus a FHIR model resolver, retrieve provider and terminology provider | What most real deployments need |
| Translator | Parse CQL, resolve types, emit ELM | The hardest part. Only worth it if you cannot run the reference translator at build time. |
| Alternative backends | Compile ELM to SQL, Spark or similar for population analytics | Attractive for scale, but CQL’s null, precision and interval semantics are hard to preserve exactly |

In practice, the reference translator runs on the JVM and in JavaScript. You can translate at publish time and ship ELM, then execute that ELM anywhere. That is how `cql-execution` (JavaScript) and the Firely SDK (.NET) work.

## The specification chapters you will live in

| Chapter | Contents | Most useful for |
| --- | --- | --- |
| 3. Developer’s Guide | How the language is processed, overall | Everyone building tools |
| 4. Logical Specification | Every ELM node and its exact semantics | Engine authors |
| 5. Language Semantics | Type system, conversions, promotion and demotion rules | Translator authors |
| 6. Translation Semantics | How each CQL construct maps to ELM | Translator authors |
| Appendix A: CQL Syntax | The grammar | Translator authors |
| Appendix B: CQL Reference | Every operator with examples | Everyone |

## Inside an ELM engine

```mermaid
flowchart LR
  Load["Library loader<br/>ELM JSON + includes"] --> Ev["Evaluator<br/>one handler per ELM node type"]
  Ev --> VM["Value model<br/>Decimal, partial dates, Quantity + UCUM,<br/>Interval, Tuple, Code / Concept"]
  Ev --> Ctx["Evaluation context<br/>parameters, patient, now,<br/>per-definition cache"]
  Ev --> MR["Model resolver<br/>property access, type tests"]
  Ev --> RP["Retrieve provider"]
  Ev --> TP["Terminology provider"]
  Ev --> Diag["Diagnostics<br/>tracing, locators, coverage"]
```

**1. A value model that matches the spec, not your platform.** This is where most engine bugs start:

- **Decimal:** 28 digits of precision and 8 decimal places in CQL 1.5. Never use binary floating point.
- **Integer and Long:** 32-bit and 64-bit, with overflow giving `null`.
- **Date, DateTime and Time:** carry their **precision**. `@2026` and `@2026-01-01` are different values, and comparing them can be uncertain. Your date type must know which components are present.
- **Quantity:** a decimal plus a UCUM unit, with unit conversion for arithmetic and comparison. You need a UCUM library.
- **Interval:** low, high, low-closed and high-closed flags, with the null-boundary rules from [Part 8](../dates-times-and-intervals/).
- **Tuple, List and Code/Concept:** each with its own equality and equivalence rules.
- **Uncertainty:** some date operations return ranges of possible values. For example, `months between @2026 and @2026-06-15` is uncertain. The spec defines how such results flow into comparisons.

**2. One evaluator per ELM node type.** There are well over 200 node types. Each one specifies how it handles null operands, which may be different for each argument. Use a table-driven or visitor design, and test each node on its own.

**3. Three-valued logic and null propagation everywhere.** Write these as shared helpers, so every operator follows the same rules.

**4. Calendar arithmetic.** Adding months clamps to the end of the month. Durations and differences use different rules ([Part 8](../dates-times-and-intervals/)). Time zones normalise before comparing. These rules are subtle. Port them from the spec carefully, and test them heavily.

**5. Library and context management.** Resolve includes, keep per-library parameters, maintain an expression cache per context value, and handle `Unfiltered` references if you support them.

**6. The provider interfaces.** Data access, type resolution and terminology go behind interfaces like those in [Part 17](../under-the-hood/). Keep FHIR out of the core engine: FHIR support is a plug-in model, not a special case.

**7. FHIRHelpers.** Most of FHIRHelpers is ordinary CQL. Your engine can evaluate its ELM like any other library, as long as it implements the few external functions it declares or reports clearly that it does not.

**8. Diagnostics.** Good engines offer tracing (which definitions produced which values), clear runtime errors with source locations from ELM locators, and code coverage. Authors depend on these to debug logic.

## Inside a translator

- **Parsing.** The ANTLR4 grammars (`cql.g4`, which imports `fhirpath.g4`) are published. Generate a parser for your language, or port them.
- **Model info loading.** Parse model info XML into a type system: classes, elements, generic list and interval types, choice types, subtyping, contexts and conversion declarations.
- **Symbol resolution.** Scopes for libraries, definitions, functions, parameters, query aliases, `let` bindings and sort-clause context.
- **Type inference and overload resolution.** For each operator call, find candidate signatures and score them: exact match, then subtype, then compatible via `null`, then implicit conversion. Choose the best or report ambiguity. For example, the reference translator rejects `null = null`, because an untyped null fits every overload of `Equal`.
- **Implicit conversions, promotion and demotion.** Insert FHIRHelpers calls from model info conversions, promote Integer to Decimal, and follow the list and interval promotion and demotion rules, which are controlled by options.
- **Desugaring.** Timing phrases such as `3 days or less before start of` turn into combinations of ELM operators. Chapter 6 gives the mappings.
- **Output.** ELM JSON or XML that validates against the ELM schema, with optional annotations, locators and result types.

Compare your output with the reference translator’s ELM for the same input. Differences are bugs, or at least decisions you must be able to justify.

## Conformance testing

The [cql-tests](https://github.com/cqframework/cql-tests) repository holds the official test suite: 2,242 tests in 16 XML files (counted on 24 December 2026), organised by operator area. Areas include arithmetic, comparison, date/time, intervals, lists, nulls, strings, types and queries. Each test is a CQL expression and its expected output:

```xml
<test name="AbsNeg1" version="1.0">
  <expression>Abs(-1)</expression>
  <output>1</output>
</test>
```

Tests are tagged with **capabilities**, such as `ucum-unit-conversion-support`, so an engine can declare what it supports. The [cql-tests-runner](https://github.com/cqframework/cql-tests-runner) runs the suite against an engine exposed through the `$cql` operation and reports the results. The reference implementation publishes its pass rate.

Beyond the unit tests:

- **Run published measures** with their test patients and compare results with the reference engine.
- **Fuzz dates and nulls.** Generate random partial dates and nulls, and compare your engine with the reference engine. Disagreements find real bugs quickly.

## Performance at scale

Patient-context logic is naturally parallel: evaluate each patient independently, then add up the results. The cost is usually in data access, not evaluation:

- **Use data requirements.** Analyse the ELM to learn which resource types, codes and date ranges the logic needs. Then fetch exactly that, ideally in bulk, before evaluating.
- **Batch retrieves** across patients when your data store allows it.
- **Cache terminology expansions** across the whole run.

Compiling CQL to SQL or Spark is tempting for very large populations. It works for a well-understood subset, but exact CQL semantics are hard to keep: three-valued logic, uncertain dates, interval boundaries and duplicate handling in `return`. If you go this way, run the conformance tests against the compiled output too.

## An honest effort estimate

The reference translator and engine are the work of many contributors over about a decade. As a rough guide from what these components involve:

- An ELM engine that runs the operators found in typical measures and decision rules is a project of months for an experienced engineer.
- Passing nearly all of the conformance suite takes considerably longer. The long tail is dates, uncertainty, intervals and quantities.
- A translator that matches the reference translator’s type resolution is a larger project again.

Contributing to the existing open-source tooling, licensed Apache 2.0, is often the better path. A new engine is worth building when you have a real platform gap, such as a language with no JVM or JavaScript runtime, a mobile or embedded target, or a very large-scale analytics engine.

## Things to try

1. What should an engine return for `1 / 0`? Check it in the workbench.

   <details><summary>What you should see</summary>

   `null`. CQL defines division by zero as null, not an error. `P19 Divide By Zero` in `Exercises.cql` returns `null`. Behaviour like this is what the conformance tests pin down.

   </details>

2. Your new engine passes every arithmetic test but fails most date tests. What is the most likely cause?

   <details><summary>What you should see</summary>

   Precision and uncertainty: comparing values of different precision, `between` on partial dates, and time zone offsets. These rules are unlike most languages' date libraries, and need to be built in from the start ([Part 8](../dates-times-and-intervals/#uncertainty-comparing-dates-of-different-precision)).

   </details>

## Sources

- HL7, CQL specification, [Logical specification (ELM)](https://cql.hl7.org/04-logicalspecification.html).
- cqframework, [cql-tests](https://github.com/cqframework/cql-tests) (counted 24 December 2026) and [cql-tests-runner](https://github.com/cqframework/cql-tests-runner).
- HL7, CQL specification, [Appendix B, CQL reference](https://cql.hl7.org/09-b-cqlreference.html), on arithmetic.

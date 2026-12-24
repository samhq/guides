---
title: "What’s new in CQL 2.0"
description: "CQL 2.0, published in July 2026 as trial use, adds features without breaking existing 1.5 libraries. CQL 1.5.3 remains the normative standard, and is what tools support today."
sidebar:
  order: 20
  label: "20. What’s new in CQL 2.0"
---

CQL 2.0, published on 29 July 2026 as trial use, adds features without breaking existing 1.5 libraries. CQL 1.5.3 remains the normative standard; HL7 announced its reaffirmation as an ANSI standard in December 2025. For now, write production logic in 1.5 unless your tools and partners have adopted 2.0, and use 2.0 features where the tooling supports them.

You can skip this part on a first read: everything earlier is CQL 1.5, which is what you will write today.

The examples on this page come from the specification. None of them runs in the tooling this guide uses: `node cql2.mjs` in `examples/cql` tries each one in translator 5.9.0, and CI runs it so the table below changes when a newer translator accepts them.

| Feature | Translator 5.9.0 |
| --- | --- |
| Directives (`#DefaultComparisonPrecision`) | not yet: syntax error |
| `define type` | not yet: syntax error |
| Parameter binding (`bind`) | not yet: syntax error |
| `~in`, `~contains` | not yet: syntax error |
| `Round` on a quantity, `MatchesFull`, `Slice` | not yet: no such operator |

Translator 5.10.0, released on 23 December 2026, may accept some of these; check its release notes before you rely on any.

## Directives

Directives set translator options from inside the library. The first is a default comparison precision:

```cql
#DefaultComparisonPrecision: minutes
```

All date and time comparisons without an explicit precision are then done to the minute. This reduces surprises from data recorded with seconds or milliseconds. Adding `default included libraries` applies it to included libraries that do not set their own.

## Model enhancements

- **Qualified models and aliases:** `using hl7.fhir.us.core.USCore version '7.0.0' called USC`.
- **Models defined in CQL itself,** with new statements:
  - `define type` declares a structured type, with fields and a base type.
  - `define context` declares a context: `define context Patient of type FHIR.Patient with key { id }`.
  - `define conversion` declares an implicit or explicit conversion:

    ```cql
    define implicit conversion
      from FHIR.Period to Interval<System.DateTime>
      using FHIRHelpers.ToInterval
    ```

These let a model be described in CQL rather than only in a separate model info file. The reference tooling is also moving towards generating model info directly from FHIR StructureDefinitions.

## Parameter enhancements

- **Parameter constraints:** expressions that must be true before a library can be used, such as “the measurement period must be one year.”
- **Parameter binding:** pass a value into an included library’s parameter when you include it:

  ```cql
  include ColorectalCancerElements called CCE
    bind { AsOf: end of "Measurement Period" }
  ```

  This makes the link explicit, instead of relying on matching names ([Part 12](../functions-libraries-and-reuse/)), and lets you pass a computed value such as a date derived from your own parameters.

## Terminology enhancements

- **`~in` and `~contains`:** membership using equivalence rather than equality. `'a' ~in { 'A', 'B', 'C' }` is `true`. For value sets and code systems, they make the terminology meaning explicit: `"Some Code" ~in "Inpatient Encounter"`.
- **`~contains` in retrieves:** supports “not done” patterns with direct reference codes, a long-standing gap in quality measures.

## New functions

- `Round` on quantities: `Round(2.54 'cm')` gives `3 'cm'`.
- `MatchesFull`: a regular expression match that must cover the whole string. `Matches` follows FHIRPath’s partial matching.
- `Slice`: a general form of `Skip`, `Take` and `Tail`. `Slice({ 1, 2, 3, 4, 5 }, 1, 3)` gives `{ 2, 3 }`.
- Others added during reconciliation include `Comparable`, `repeatAll` and an order-preserving combine.

## Alignment and messages

- **FHIRPath alignment:** CQL 2.0 adds mappings for capabilities that FHIRPath R3 adopted from CQL, keeping the two languages consistent.
- **Message codes:** a standard catalogue of information, warning and error messages, so tools report problems consistently.

## Should you use 2.0 now?

| If you are... | Advice |
| --- | --- |
| Writing measures for a reporting programme | Use the CQL version the programme mandates, usually 1.5 |
| Building internal decision support | 1.5 is safest; adopt 2.0 features once your engine supports them |
| Building an engine or translator | Target 1.5 conformance first; design your type system so 2.0’s model definitions and parameter binding fit later |

The [CQL specification](https://cql.hl7.org) marks every 2.0 addition as trial use and keeps a full change log.

## Things to try

1. Run `node cql2.mjs`. Some features fail with a syntax error and some with “Could not resolve call to operator”. What does the difference tell you?

   <details><summary>What you should see</summary>

   Directives, `define type`, `bind`, `~in` and `~contains` are new *syntax*, which translator 5.9.0 cannot parse. `Round` on a quantity, `MatchesFull` and `Slice` parse fine but have no operator definitions yet: new *functions*. A translator can add functions without a grammar change, so expect those first.

   </details>

2. A partner says “we use CQL 2.0”. What do you check before sharing a library with them?

   <details><summary>What you should see</summary>

   Which translator and engine versions they run, and which 2.0 features those accept. A 1.5 library is valid 2.0, so sharing in that direction is safe; the risk is receiving 2.0 features your tools cannot translate.

   </details>

## Sources

- HL7, [CQL 2.0.0](https://cql.hl7.org/) and its [change log](https://cql.hl7.org/v2.0-changelog.html).
- `examples/cql/cql2.mjs`, run with translator 5.9.0 on 24 December 2026.

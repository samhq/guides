---
title: "Terminology in CQL"
description: "CQL treats codes and value sets as part of the language. You declare them at the top of a library, then match data against them with in (membership in a value set) and ~ (equivalence with a code)."
sidebar:
  order: 10
  label: "10. Terminology in CQL"
---

CQL treats codes and value sets as part of the language. You declare them at the top of a library, then match data against them with `in` (membership in a value set) and `~` (equivalence with a code). An engine asks a **terminology provider** to expand value sets at run time.

The examples in this part are in `examples/cql/libraries/Terms.cql`; run one with `node run.mjs Terms amina.json valuesets.json` from `examples/cql` ([Part 3](../first-library/#run-it-in-the-workbench) explains the runner).

## Declaring terminology

```cql
codesystem "SNOMEDCT": 'http://snomed.info/sct'
codesystem "ICD10": 'http://hl7.org/fhir/sid/icd-10'

valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'

code "Type 2 diabetes": '44054006' from "SNOMEDCT" display 'Type 2 diabetes mellitus'
code "E11": 'E11' from "ICD10"

concept "T2DM": { "Type 2 diabetes", "E11" } display 'Type 2 diabetes'
```

- A **code system** declaration gives a short name to a code system URI. Use the official URIs ([FHIR guide, Part 6](../../fhir/terminology/)).
- A **value set** declaration names a value set by its canonical URL. The codes themselves live elsewhere: on a terminology server, in a FHIR package or in a local file.
- A **code** declaration names one specific code, called a **direct reference code**. Use it when exactly one code is meant, such as LOINC `4548-4` for HbA1c.
- A **concept** groups codes from different systems that mean the same thing.

The terminologies guide's [Part 12](../../terminology/terminology-in-practice/#decision-support-value-sets-in-cql) uses a value set in a CQL decision the same way, and its capstone runs one. In US measures, value sets often come from the Value Set Authority Center (VSAC) and are identified by OID-based URLs, such as `'http://cts.nlm.nih.gov/fhir/ValueSet/2.16.840.1.113883.3.464.1003.103.12.1001'`. Downloading or expanding them needs a free UMLS licence from the US National Library of Medicine. Elsewhere, value sets are usually published in an IG with readable canonical URLs. The [clinical terminologies guide](../../terminology/value-set-design/) covers how to design, version and test them.

## Matching data against terminology

| Expression | Result for Amina | What it does |
| --- | --- | --- |
| `"Type 2 diabetes" in "Diabetes"` | `true` | Is this code in the value set? |
| `"T2DM" in "Diabetes"` | `true` | Is any code of the concept in the value set? |
| `exists ([Condition] C where C.code in "Diabetes")` | `true` | Is any coding of a FHIR CodeableConcept in the value set? |
| `exists ([Condition] C where C.code ~ "Type 2 diabetes")` | `true` | Is the code equivalent to this one? |
| `Code '44054006' from "SNOMEDCT" ~ "Type 2 diabetes"` | `true` | Equivalence ignores display and version |

The FHIR examples work because FHIRHelpers converts a FHIR `CodeableConcept` into a CQL `Concept` automatically. A Concept is `in` a value set if **any** of its codes is in it. It is equivalent to a code if **any** of its codes matches. That is exactly right for FHIR data, where one CodeableConcept often carries the same idea in several code systems.

## Equivalence or equality for codes?

Use `~` for codes, almost always. Equality (`=`) also compares display text and version, so `Code '4548-4' from "LOINC" display 'A' = Code '4548-4' from "LOINC" display 'B'` is `false`, while `~` gives `true`. Display text is for humans and varies between systems. It should never decide a clinical match.

## Status values are not terminology

Many FHIR status fields are simple codes with a fixed list of values, such as `Observation.status` or `Encounter.status`. In CQL you compare them as strings:

```cql
where O.status in { 'final', 'amended', 'corrected' }
where E.status = 'finished'
```

FHIRHelpers turns the FHIR code into a String for you. Fields typed as CodeableConcept, such as `Condition.clinicalStatus`, are different. Compare those with a declared code and `~`:

```cql
codesystem "ConditionClinicalStatus": 'http://terminology.hl7.org/CodeSystem/condition-clinical'
code "Active": 'active' from "ConditionClinicalStatus"

define "Clinically Active Diabetes":
  [Condition: "Diabetes"] C
    where C.clinicalStatus ~ "Active"
```

This shows only how to compare a coded status. It is not yet a safe rule for “has diabetes”: the `"Active Diabetes"` of [Part 15](../worked-example/#step-2-a-reusable-clinical-library) also accepts the statuses `recurrence` and `relapse` and leaves out diagnoses whose verification status is `refuted` or `entered-in-error`, as [Part 11](../working-with-fhir-data/#always-respect-status) says a rule must, and [Part 16](../testing-your-cql/#2-recurrences-missing-refuted-diagnoses-counted) shows the tests that catch the difference.

## How value sets get expanded

When the engine meets `in "Diabetes"`, it asks its terminology provider: “is this code in the value set with this URL?” The provider might:

- call a FHIR terminology server’s `ValueSet/$validate-code` or `$expand` operations ([FHIR guide, Part 6](../../fhir/terminology/))
- look in pre-expanded value sets shipped with the logic, which is common in packaged measures
- use a local list, as in testing

Two consequences follow. First, **results depend on the expansion**. A value set updated next month may contain new codes. Pin versions when results must be reproducible: `valueset "Diabetes": '...' version '20260101'`, or use an expansion manifest in your FHIR packaging. Second, **expansion can be slow**. Engines cache expansions, and good retrieve providers push value set filters down to the data source (`code:in=...`) instead of fetching everything.

## Good terminology habits

- **Prefer value sets to single codes** when there is any chance of several valid codes. Diagnoses almost always need a value set.
- **Use direct reference codes** for things that really are one code, such as a specific LOINC test.
- **Never match on display text** or free text when a code exists.
- **Name value sets after their meaning**, such as `"Diabetes"` or `"Office Visit"`, not after the code system or an internal id.

## Things to try

1. Declare the ICD-10 code E11 and test whether it is in the guide's `"Diabetes"` value set.

   <details><summary>What you should see</summary>

   ```cql
   codesystem "ICD10": 'http://hl7.org/fhir/sid/icd-10'
   code "E11": 'E11' from "ICD10"

   define "P10 ICD10 E11 In Diabetes": "E11" in "Diabetes"
   ```

   `false` with `data/valuesets.json`, which lists only SNOMED CT 44054006 for that value set. The server value set of [Part 15](../worked-example/#step-5-terminology-resources) (`data/valuesets-diabetes.json`) adds E11. Membership depends on the expansion you load, not on what the codes mean.

   </details>

2. Why does a retrieve by value set need the engine to have that value set, while a retrieve by a single code does not?

   <details><summary>What you should see</summary>

   A code is in the library itself. A value set is only a URL there; the engine must look up its expansion, from a file, a FHIR server or a terminology service, before it can test membership ([How value sets get expanded](#how-value-sets-get-expanded)).

   </details>

## Sources

- HL7, CQL specification, [Author's Guide](https://cql.hl7.org/02-authorsguide.html), on terminology.
- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG, on terminology and value set expansion.
- Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

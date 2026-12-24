---
title: "Core ideas"
description: "The ideas every later part uses: code systems, codes and displays, hierarchies and subsumption, pre- and post-coordination, versions, value sets (intensional and extensional), expansions, mappings, and the difference between a terminology and a classification."
sidebar:
  order: 2
  label: "2. Core ideas"
---

This part introduces the ideas that every later part builds on. They apply to every code system, so each idea is shown with real codes from more than one.

## Code systems and codes

A **code system** is a managed list of meanings, each with an identifier. The meaning is called a **concept**; its identifier is a **code**. SNOMED CT, LOINC, ICD-11 and a clinic's list of vaccine abbreviations are all code systems.

A code is only meaningful inside its code system. `03` is *MMR* in CVX, and something else entirely in many other lists. So a coded value always travels as a pair: the code system's identifier and the code. In FHIR the code system is identified by a URI in `Coding.system`:

```json
{ "system": "http://snomed.info/sct", "code": "398254007", "display": "Pre-eclampsia" }
```

The URIs of the common code systems are fixed by their owners and by HL7, and you must use them exactly. The [FHIR guide](../../fhir/terminology/#the-code-systems-you-will-meet) lists them; later parts repeat each one where it is introduced.

## Displays and designations

The **display** is the human-readable name of a code. It helps people, but it carries no authority: the code is the data. Many concepts have several names. SNOMED CT calls each name a **description**; FHIR calls the extra names **designations**. Pre-eclampsia, for example, has a fully specified name, *Pre-eclampsia (disorder)*, a preferred term, *Pre-eclampsia*, and a dozen synonyms: spelling variants, abbreviations and older names. The synonyms are not in SNOMED CT's free Global Patient Set, so this guide does not list them ([Part 4](../snomed-ct-in-practice/#licensing)).

Two rules follow:

- **Never match on text.** Compare codes, not displays. Displays change between versions, differ by language, and contain typos.
- **Send a display that the code system actually uses.** A display that contradicts the code makes a reader wonder which one is right, and terminology servers report it as an error ([Part 10](../terminology-server-operations/#validate-code-is-this-code-valid-here)).

## Hierarchies and subsumption

Most clinical code systems arrange concepts in a **hierarchy**, from general to specific. In SNOMED CT the links are *is a* relationships, and a concept can have more than one parent:

```mermaid
flowchart BT
  PE["398254007<br/>Pre-eclampsia"] -- "is a" --> PIH["48194001<br/>Pregnancy-induced hypertension"]
  MILD["41114007<br/>Mild pre-eclampsia"] -- "is a" --> PE
  SEV["46764007<br/>Severe pre-eclampsia"] -- "is a" --> PE
  ECL["15938005<br/>Eclampsia"]
```

A concept with more than one parent is common: a condition can be both a kind of pregnancy complication and a kind of blood disorder, for example, and sits in both branches. The diagram shows only a few links, on purpose: SNOMED CT's relationships are not in the free Global Patient Set, so this guide states a handful of them to explain the idea and gives you the commands to see the rest ([Part 3](../snomed-ct-the-model/#the-concept-model-defining-meaning)).

**Subsumption** is the question “is B a kind of A?” If it is, A *subsumes* B. Everything below *Pre-eclampsia* is subsumed by it, so a rule or a count written for *Pre-eclampsia* can include all of them automatically. *Eclampsia* sits in a different branch: in SNOMED CT it is not a kind of pre-eclampsia, even though clinically it often follows it. Whether a pre-eclampsia value set should include it is a design decision, which [Part 8](../value-set-design/) comes back to.

A terminology server answers subsumption questions with the `$subsumes` operation:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/CodeSystem/\$subsumes?system=http://snomed.info/sct&codeA=398254007&codeB=46764007" \
  | python3 -m json.tool
```

```json
{
    "resourceType": "Parameters",
    "parameter": [
        {
            "name": "outcome",
            "valueCode": "subsumes"
        }
    ]
}
```

*Pre-eclampsia* subsumes *Severe pre-eclampsia*. The other possible answers are `equivalent`, `subsumed-by` and `not-subsumed`.

## Pre-coordination and post-coordination

A concept that packs several ideas into one code is **pre-coordinated**: *Severe pre-eclampsia* is a single code, `46764007`, although it combines a disorder and a severity. No code system can pre-coordinate every combination clinicians need, so some allow **post-coordination**: building a meaning by combining codes at the time of recording.

In SNOMED CT, a post-coordinated **expression** refines a concept with attribute-value pairs, written in SNOMED's compositional grammar. The SNOMED CT Starter Guide uses this example, an appendectomy that was an emergency:

```text
80146002 |Appendectomy| : 260870009 |Priority| = 25876001 |Emergency|
```

In ICD-11, a post-coordinated **cluster** joins a stem code to extension codes with `&`. *Fracture of neck of femur* is `NC72.2`; the extension code for *Left* is `XK8G`:

```text
NC72.2&XK8G     Fracture of neck of femur [Left]
```

Post-coordination is powerful and hard. Every system that receives an expression has to understand the grammar and, to compare expressions, reason over them. Most real systems use pre-coordinated codes only, and this guide treats post-coordination as something to recognise rather than something to start with ([Part 3](../snomed-ct-the-model/#post-coordinated-expressions), [Part 6](../icd-10-and-icd-11/#post-coordination-stem-codes-extension-codes-and-clusters)).

## Versions

Code systems are released again and again, and each release is a **version**. Concepts are added, retired (made **inactive**) and occasionally corrected. Every code system writes its version differently:

| Code system | Version as a terminology server reports it | Release cycle |
|---|---|---|
| SNOMED CT International | `http://snomed.info/sct/900000000000207008/version/20260701` | Monthly |
| LOINC | `2.83` | Twice a year |
| ICD-11 MMS | `2026-01` | Yearly |
| ICD-10 (WHO) | `2019` (tx.fhir.org: `2019-covid-expanded`) | No longer updated |
| ATC | `2026` | Yearly |

A code is usually valid in many versions, so most data carries no version. But anything that **defines** a set of codes, such as a value set, a rule or an indicator, gives different answers in different versions, and must say which version it was built and tested with. [Part 8](../value-set-design/#versioning-and-pinning) shows how.

## Value sets

A **value set** is a chosen set of codes, drawn from one or more code systems, for a purpose: the codes allowed in a form field, the codes a rule looks for, the codes an indicator counts. A code system defines meanings; a value set selects them.

A value set can be defined in two ways:

- **Extensional** (enumerated): you list the codes. The value set *Observations for pre-eclampsia screening* in the capstone lists seven LOINC codes, one by one.
- **Intensional** (rule-based): you give a rule. *All SNOMED CT concepts that are pre-eclampsia or a kind of it* is a rule: `<< 398254007 |Pre-eclampsia|` in SNOMED's Expression Constraint Language.

The list of codes that a definition produces, at a given moment against given versions, is its **expansion**. The same intensional value set can expand differently next year, because the code system grew. That is usually what you want, and occasionally a disaster. [Part 8](../value-set-design/) is about choosing well.

In FHIR, a value set is a `ValueSet` resource: its `compose` holds the definition, and its `expansion` the computed list. The [FHIR guide](../../fhir/terminology/#codesystem-valueset-and-conceptmap) shows the structure, and the **binding** that attaches a value set to an element, with its strength (`required`, `extensible`, `preferred`, `example`).

## Mappings

A **mapping** links a code in one system to a code in another: a clinic's `MR` to SNOMED CT's measles-rubella vaccine, or SNOMED CT's pre-eclampsia to ICD-10's `O14.9`. Mappings are rarely one-to-one. The target may be broader, narrower, or only roughly related, and some codes have no match at all. A mapping must therefore say *how* the two codes relate, not just that they do. In FHIR R4, a `ConceptMap` records that as an **equivalence**, such as `equivalent`, `wider`, `narrower`, `inexact` or `unmatched`. [Part 9](../mapping/) covers mapping in depth.

## Terminologies and classifications

The code systems in this guide fall into two families, and mixing them up causes real errors:

- A **terminology** (or **clinical terminology**) aims to name every clinical meaning in enough detail to record care. SNOMED CT is the main example. Its concepts can overlap and a concept can have many parents, because clinical meaning is like that.
- A **classification** sorts cases into a fixed set of **mutually exclusive** categories, so that each case is counted exactly once. ICD-10 and ICD-11 MMS are classifications, built for mortality and morbidity statistics. Residual categories such as *other* and *unspecified* make sure every case has somewhere to go.

Record care in a terminology; report statistics in a classification; map from the first to the second. [Part 6](../icd-10-and-icd-11/#classification-versus-terminology) explains this in detail.

## Things to try

1. Is eclampsia a kind of pre-eclampsia in SNOMED CT? Ask with `$subsumes`, as above, with `codeA=398254007` and `codeB=15938005`.

   <details><summary>What you should see</summary>

   `outcome` is `not-subsumed`. Clinically eclampsia often follows pre-eclampsia, but in the hierarchy it sits in another branch, so a rule written as “pre-eclampsia and every kind of it” does not include it. Whether it should is a design decision ([Part 8](../value-set-design/#document-the-value-set)).

   </details>

2. Look up `8480-6` (`curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://loinc.org&code=8480-6"`). Which version of LOINC answered, and why would you store it?

   <details><summary>What you should see</summary>

   The `version` parameter is `2.83`. Store it with any answer you keep, because a later release can change what a code means, its display, or whether it is active ([Versions](#versions)).

   </details>

## Sources

- SNOMED International, *SNOMED CT Starter Guide*: logical model, expressions and compositional grammar ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-starter-guide)).
- SNOMED CT International Edition, July 2026: the pre-eclampsia and eclampsia concepts and their parents, read through tx.fhir.org.
- ICD-11 MMS 2026-01: `NC72.2`, `NC72.2&XK8G`, validated on tx.fhir.org.
- HL7 FHIR R4: `CodeSystem/$subsumes`, `ValueSet`, `ConceptMap` and the concept map equivalence codes ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/terminology-module.html)).
- HL7 FHIR Terminology Ecosystem IG, ICD-11 page, for ICD-11 cluster syntax ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/en/icd-11.html)).

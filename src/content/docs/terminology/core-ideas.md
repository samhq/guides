---
title: "Core ideas"
description: "The ideas every later part uses: codes and displays, hierarchies and subsumption, pre- and post-coordination, versions, value sets, expansions, mappings, terminologies and classifications."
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

The **display** is the human-readable name of a code. It helps people, but it carries no authority: the code is the data. Many concepts have several names. SNOMED CT calls each name a **description**; FHIR calls the extra names **designations**. Pre-eclampsia, for example, has a fully specified name, *Pre-eclampsia (disorder)*, a preferred term, *Pre-eclampsia*, and a dozen synonyms: spelling variants, abbreviations and older names. The synonyms are not in SNOMED CT's free **Global Patient Set**, which holds each concept's identifier, fully specified name and preferred term and which anyone may use, so this guide does not list them ([Part 4](../snomed-ct-in-practice/#licensing)).

Two rules follow:

- **Never match on text.** Compare codes, not displays. Displays change between versions, differ by language, and contain typos.
- **Send a display that the code system actually uses.** A display that contradicts the code makes a reader wonder which one is right, and terminology servers report it as an error ([Part 10](../terminology-server-operations/#validate-code-is-this-code-valid-here)).

## Hierarchies and subsumption

Most clinical code systems arrange concepts in a **hierarchy**, from general to specific. The links are *is a* relationships: a more specific concept *is a* kind of a more general one. In a clinical terminology such as SNOMED CT a concept can have more than one parent, so the hierarchy is a **polyhierarchy**, not a tree.

SNOMED CT's hierarchy is not in the Global Patient Set either ([Part 4](../snomed-ct-in-practice/#licensing)). So this guide shows hierarchies with its own **teaching codes**: invented codes with made-up names such as *Example disorder A*, which are not SNOMED CT and say nothing about real medicine ([How to use this guide](../#the-teaching-codes)). Here is part of their hierarchy:

```mermaid
flowchart BT
  F["T-1210<br/>Example family F"] -- "is a" --> P["T-1100<br/>Example group P"]
  F -- "is a" --> Q["T-1200<br/>Example group Q"]
  A["T-1211<br/>Example disorder A"] -- "is a" --> F
  MILD["T-1212<br/>Mild form of example disorder A"] -- "is a" --> A
  SEV["T-1213<br/>Severe form of example disorder A"] -- "is a" --> A
  S["T-1214<br/>Example syndrome S"] -- "is a" --> SEV
  B["T-1230<br/>Example disorder B"] -- "is a" --> F
```

*Example family F* has two parents: it is a kind of *Example group P* and a kind of *Example group Q*, and sits in both branches.

**Subsumption** is the question “is B a kind of A?” If it is, A *subsumes* B. Everything below *Example disorder A* is subsumed by it, so a rule or a count written for it can include all of them automatically, even *Example syndrome S*, whose name does not mention A. *Example disorder B* sits beside A, not under it, so “A and every kind of A” leaves B out. Real code systems make choices like this, and they do not always match what a user means: whether a value set for a condition should include a neighbouring condition is a design decision, which [Part 8](../value-set-design/) comes back to.

A terminology server answers subsumption questions with the `$subsumes` operation. Ask the workbench's HAPI FHIR server, which holds the teaching codes once you have loaded them:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-1213" \
  | python3 -m json.tool
```

<!-- check-output dir=examples/terminology run='curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-1213" | python3 -m json.tool' -->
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

*Example disorder A* subsumes *Severe form of example disorder A*. The other possible answers are `equivalent`, `subsumed-by` and `not-subsumed`. (HAPI FHIR 9.0.0 answers `not-subsumed`, not `equivalent`, when both codes are the same, December 2026.) The same operation works on SNOMED CT on a server that holds it, under SNOMED CT's licence ([Part 4](../snomed-ct-in-practice/#licensing)).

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

1. Is *Example disorder B* a kind of *Example disorder A*? Ask with `$subsumes`, as above, with `codeA=T-1211` and `codeB=T-1230`.

   <details><summary>What you should see</summary>

   `outcome` is `not-subsumed`. B sits beside A, so a rule written as “A and every kind of A” does not include it. Whether a value set should include such a neighbour is a design decision ([Part 8](../value-set-design/#document-the-value-set)).

   </details>

2. Look up `8480-6` (`curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://loinc.org&code=8480-6"`). Which version of LOINC answered, and why would you store it?

   <details><summary>What you should see</summary>

   The `version` parameter is `2.83`. Store it with any answer you keep, because a later release can change what a code means, its display, or whether it is active ([Versions](#versions)).

   </details>

## Sources

- SNOMED International, *SNOMED CT Starter Guide*: logical model, expressions and compositional grammar ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-starter-guide)).
- The guide's invented teaching codes (`examples/terminology/teaching-codes.tsv`), loaded into HAPI FHIR v9.0.0, December 2026.
- ICD-11 MMS 2026-01: `NC72.2`, `NC72.2&XK8G`, validated on tx.fhir.org.
- HL7 FHIR R4: `CodeSystem/$subsumes`, `ValueSet`, `ConceptMap` and the concept map equivalence codes ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/terminology-module.html)).
- HL7 FHIR Terminology Ecosystem IG, ICD-11 page, for ICD-11 cluster syntax ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/en/icd-11.html)).

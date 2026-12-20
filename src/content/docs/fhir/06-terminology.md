---
title: "Terminology: making data mean something"
description: "Terminology is how FHIR makes sure that “what was measured” or “what is the diagnosis” means the same thing to every system."
sidebar:
  order: 6
  label: "6. Terminology"
---

Terminology is how FHIR makes sure that “what was measured” or “what is the diagnosis” means the same thing to every system. It works through three pieces: **code systems** define codes, **value sets** pick which codes are allowed in a field, and **bindings** attach a value set to an element.

## Why codes and not words

Consider the diagnosis “type 2 diabetes.” Clinicians write “T2DM”, “DM type II”, “NIDDM” or “adult-onset diabetes.” A computer cannot reliably match these. A code, such as SNOMED CT `44054006`, removes the guesswork. With codes you can count every diabetic patient, trigger a reminder, or check a drug for interactions.

## The code systems you will meet

Every code system has a **system URI** that you put in `Coding.system`. Use exactly these strings; a typo makes the code meaningless to other systems.

| Code system | What it covers | System URI |
| --- | --- | --- |
| LOINC | Lab tests, vital signs, survey questions, document types | `http://loinc.org` |
| SNOMED CT | Clinical terms: diagnoses, findings, procedures, body sites | `http://snomed.info/sct` |
| ICD-10 | Diagnoses for statistics and billing (WHO) | `http://hl7.org/fhir/sid/icd-10` |
| ICD-11 | WHO’s current classification | `http://id.who.int/icd/release/11/mms` |
| UCUM | Units of measure | `http://unitsofmeasure.org` |
| ATC | Medicine classes (WHO) | `http://www.whocc.no/atc` |
| RxNorm | Medicines (United States) | `http://www.nlm.nih.gov/research/umls/rxnorm` |
| CVX | Vaccines (United States, used more widely) | `http://hl7.org/fhir/sid/cvx` |
| HL7 code systems | Small lists defined by HL7, such as observation categories | `http://terminology.hl7.org/CodeSystem/...` |
| FHIR code systems | Lists built into the spec, such as gender | `http://hl7.org/fhir/...` (e.g. `http://hl7.org/fhir/administrative-gender`) |

Two cautions. **Licensing:** SNOMED CT is free in member countries and needs a licence elsewhere; LOINC and UCUM are free to use under their own terms. Check before you ship; the [clinical terminologies guide](../../terminology/) covers each system, its licence and how to use it in depth. **Local codes:** if you must use your own codes, give them your own system URI, such as `http://myclinic.example.org/codes/lab`. Never put local codes under a standard system’s URI.

## CodeSystem, ValueSet and ConceptMap

```mermaid
flowchart TD
  CS1["CodeSystem<br/>LOINC"] --> VS["ValueSet<br/>HbA1c tests<br/>(include / exclude rules)"]
  CS2["CodeSystem<br/>local lab codes"] -. "ConceptMap<br/>(local → LOINC)" .-> CS1
  VS -- "binding<br/>(required / extensible /<br/>preferred / example)" --> El["Element<br/>Observation.code"]
  TX["Terminology server"] -. "$expand, $validate-code,<br/>$lookup, $translate" .-> VS
```

*Code systems define codes, value sets pick the allowed ones, and a binding ties a value set to an element.*

FHIR describes terminology with three resources:

- **CodeSystem** defines codes and their meanings. Big external systems like SNOMED CT are usually *not* loaded as one CodeSystem resource. A terminology server handles them natively.
- **ValueSet** selects codes, possibly from several code systems, for a particular purpose. Example: “the codes allowed for blood pressure measurement method.” A ValueSet has a **definition** (`compose`: include these codes, exclude those) and can produce an **expansion** (the flat list of matching codes right now).
- **ConceptMap** maps codes from one system to another. Example: local lab codes to LOINC, or SNOMED CT to ICD-10.

A small ValueSet:

```json
{
  "resourceType": "ValueSet",
  "url": "http://example.org/fhir/ValueSet/hba1c-tests",
  "version": "1.0.0",
  "name": "HbA1cTests",
  "status": "active",
  "compose": {
    "include": [{
      "system": "http://loinc.org",
      "concept": [
        { "code": "4548-4", "display": "Hemoglobin A1c/Hemoglobin.total in Blood" },
        { "code": "17856-6", "display": "Hemoglobin A1c/Hemoglobin.total in Blood by HPLC" }
      ]
    }]
  }
}
```

Value sets can also include codes by rule. For example, “every SNOMED CT concept that is a kind of diabetes mellitus” uses a filter on the `is-a` hierarchy.

## Bindings: tying an element to a value set

In the spec, coded elements have a **binding** to a value set, with one of four **strengths**:

| Strength | Meaning | Example |
| --- | --- | --- |
| **required** | You must use a code from the value set. Nothing else is valid. | `Patient.gender`: male, female, other, unknown |
| **extensible** | Use a code from the set if one fits. If none fits, you may use another code. | Many profile bindings, such as US Core condition codes |
| **preferred** | Encouraged but not enforced | `Patient.communication.language (common languages`) |
| **example** | Just an illustration of the kind of code expected | `Observation.code` (LOINC is shown as an example) |

The data type follows the binding. A `code` element always has a required binding to a small fixed list. `Coding` and `CodeableConcept` elements can carry codes from anywhere the binding allows.

A common surprise: `Observation.code` in base FHIR has only an *example* binding. Base FHIR therefore does not force LOINC. Profiles, such as the vital signs profile, add the tighter rules.

## Using codes correctly in your code

- **Compare `system` and `code` together, never `display`.** Display text can vary by language and version. `{system, code}` is the identity of a concept.
- **Accept several codings.** A CodeableConcept might carry your code second, after another system’s. Look through all of them.
- **Keep `text`.** It records what the user saw. It is your fallback when no coding matches.
- **Do not hard-code big lists.** Ask a terminology server, or load a published ValueSet, instead of pasting 400 codes into your source.

## Terminology services

A **terminology server** is a FHIR server that understands code systems. It answers questions through standard **operations**:

| Operation | Question it answers | Example |
| --- | --- | --- |
| `CodeSystem/$lookup` | What does this code mean? | `GET [tx]/CodeSystem/$lookup?system=http://loinc.org&code=4548-4` |
| `ValueSet/$validate-code` | Is this code in this value set? | `GET [tx]/ValueSet/$validate-code?url=...&system=...&code=...` |
| `ValueSet/$expand` | Which codes are in this value set? Can I filter them as I type? | `GET [tx]/ValueSet/$expand?url=...&filter=diab` |
| `CodeSystem/$subsumes` | Is code A a kind of code B? | Useful for “all kinds of diabetes” logic |
| `ConceptMap/$translate` | What is this code in another system? | Local code to LOINC |

Useful servers to know: HL7’s public **tx.fhir.org** (used by the official validator), CSIRO’s **Ontoserver**, and SNOMED International’s open-source **Snowstorm**. Many national programmes run their own. Their terms differ: tx.fhir.org is for learning and testing, not production; Ontoserver needs a commercial licence outside Australia; Snowstorm is open source, but the SNOMED CT content you load into it needs a licence. The terminologies guide shows how to [run one yourself](../../terminology/11-running-a-terminology-server/).

The `$expand` operation with `filter` is the standard way to build a type-ahead search box for diagnoses or tests. You will use it in almost every data-entry app.

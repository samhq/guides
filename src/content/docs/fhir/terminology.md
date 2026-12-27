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

Two cautions. **Licensing:** the identifiers of SNOMED CT's International Edition, with their fully specified names and preferred terms in international English, are free worldwide through its Global Patient Set (CC BY-ND 4.0); its other descriptions, such as synonyms, are not in it. Using the full terminology, with its hierarchy and relationships, needs an Affiliate Licence: free in member countries and in low-income countries, with annual fees in many others; LOINC and UCUM are free to use under their own terms. Check before you ship; the [clinical terminologies guide](../../terminology/) covers each system, its licence and how to use it in depth. **Local codes:** if you must use your own codes, give them your own system URI, such as `http://myclinic.example.org/codes/lab`. Never put local codes under a standard system’s URI.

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
| **preferred** | Encouraged but not enforced | `Patient.communication.language` (common languages) |
| **example** | Just an illustration of the kind of code expected | `Observation.code` (LOINC is shown as an example) |

The data type follows the binding. A `code` element almost always has a required binding to a small fixed list (a few, such as `Resource.language`, have a weaker one: its binding is `preferred`). `Coding` and `CodeableConcept` elements can carry codes from anywhere the binding allows.

A common surprise: `Observation.code` in base FHIR has only an *example* binding. Base FHIR therefore does not force LOINC. Profiles, such as the vital signs profile, add the tighter rules.

## Using codes correctly in your code

- **Compare `system` and `code` together, never `display`.** Display text can vary by language and version. `{system, code}` is the identity of a concept.
- **Fill `display` with the code system's own term for the code**, not your own words, so a person or a validator reading the record can check that the code says what was meant. Words of your own, such as the clinician's, go in `CodeableConcept.text`.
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

Useful servers to know: HL7’s public **tx.fhir.org** (used by the official validator), CSIRO’s **Ontoserver**, and SNOMED International’s open-source **Snowstorm**. Many national programmes run their own. Their terms differ: tx.fhir.org is for learning and testing, not production; Ontoserver needs a commercial licence outside Australia; Snowstorm is open source, but the SNOMED CT content you load into it needs a licence. The terminologies guide shows how to [run one yourself](../../terminology/running-a-terminology-server/).

The `$expand` operation with `filter` is the standard way to build a type-ahead search box for diagnoses or tests. You will use it in almost every data-entry app.

## Finding the right code

Knowing that LOINC and SNOMED CT exist is not the same as knowing which code to put in a record. Here is the routine, for three things the clinic records: an HbA1c result, a diagnosis of type 2 diabetes, and a body weight. The commands ask tx.fhir.org, which is fine for looking things up while you learn (read-only, and never in production). From `examples/fhir`, in the workbench or anywhere with `curl` and `jq`:

```bash
TX=https://tx.fhir.org/r4
A='Accept: application/fhir+json'
curl -s "$TX/ValueSet/\$expand?url=http://loinc.org/vs&filter=hemoglobin%20a1c&count=6" -H "$A" \
  | jq -r '.expansion.contains[] | "\(.code)  \(.display)"'
```

`http://loinc.org/vs` stands for "all of LOINC", and `filter` searches the names:

```text
LP16413-4  Hemoglobin A1c
LP286151-8  Hemoglobin A1c/Hemoglobin.total
LP264997-0  Hemoglobin A1C/Hemoglobin.total goal
4548-4  Hemoglobin A1c/Hemoglobin.total in Blood
96595-4  Hemoglobin A1c/Hemoglobin.total in DBS
41995-2  Hemoglobin A1c [Mass/volume] in Blood
```

Three lessons in six lines:

- **Codes starting `LP` are LOINC parts**, the building blocks LOINC uses to describe its terms. They are not codes you record a result with. A test code has digits, a dash and a check digit.
- **Several real tests have similar names.** 4548-4 is HbA1c as a percentage of all haemoglobin, in blood, the result most labs report. 41995-2 is the same substance as a mass concentration; 96595-4 is measured in a dried blood spot. Pick the one that matches what the lab actually measures, and ask the lab if you are not sure.
- **Look at the one you pick before you use it:**

```bash
curl -s "$TX/CodeSystem/\$lookup?system=http://loinc.org&code=4548-4" -H "$A" | jq '.parameter[] | select(.name=="display")'
```

The full answer lists its parts and properties; among them, `EXAMPLE_UCUM_UNITS` is `%` and `STATUS` is `ACTIVE`. The unit belongs in `valueQuantity.code`, with system `http://unitsofmeasure.org`.

For the diagnosis, search SNOMED CT by name in the same way (`url=http://snomed.info/sct?fhir_vs`, all of SNOMED CT):

```bash
curl -s "$TX/ValueSet/\$expand?url=http://snomed.info/sct?fhir_vs&filter=type%202%20diabetes&count=6" -H "$A" \
  | jq -r '.expansion.contains[] | "\(.code)  \(.display)"'
```

```text
44054006  Type 2 diabetes mellitus
81531005  Type 2 diabetes mellitus in obese
359642000  Type 2 diabetes mellitus in nonobese
443694000  Uncontrolled type 2 diabetes mellitus
703138006  Type 2 diabetes mellitus in remission
190389009  Type 2 diabetes mellitus with ulcer
```

Choose the concept that says what the clinician means, at the detail they mean it: 44054006 for a plain diagnosis of type 2 diabetes. The others are real choices when the record should say more; a rule that looks for "any type 2 diabetes" then needs SNOMED CT's hierarchy to find every code that counts ([CQL](../../cql/) and the terminology guide show how). Looking a code up for its fully specified name or preferred term uses only what the Global Patient Set makes free worldwide (a search by name on a terminology server also matches synonyms, which are not in it); using its hierarchy is covered by the [terminology guide's licence note](../../terminology/snomed-ct-in-practice/#following-this-guides-labs).

The body weight is LOINC again: search `body weight`, skip the `LP` parts, and take **29463-7** *Body weight*, with the unit `kg`. `try/codes.sh` runs all of these and checks the codes; CI runs it.

The routine, in short: search by name in the right code system; skip parts and near-misses; look the code up; check that its unit, specimen and status fit; and when a value set is bound to the element ([bindings](#bindings-tying-an-element-to-a-value-set)), choose from that instead of the whole code system. The [clinical terminologies guide](../../terminology/) teaches each system in depth, including how to read a LOINC name.

## Things to try

1. Find the LOINC code for a blood glucose measured after fasting, in serum or plasma, in mg/dL.

   <details><summary>What you should see</summary>

   Search `filter=fasting%20glucose`. Among the results is **1558-6** *Fasting glucose [Mass/volume] in Serum or Plasma*; its lookup gives `EXAMPLE_UCUM_UNITS` `mg/dL`. Near-misses to skip: the `LP` parts, the same test in moles per volume (for mmol/L), and glucose tests in other specimens or at other times.

   </details>

2. A clinician writes "high blood pressure". Find a SNOMED CT concept for it, and say why `display` in your Coding should be SNOMED's term, not the clinician's words.

   <details><summary>What you should see</summary>

   A plain search for `hypertension` returns a mix (hypertensive retinopathy, hypertension screening…), because the server matches words, not meaning. Search for `hypertensive disorder` and the first result is **38341003** *Hypertensive disorder*; `essential hypertension` gives **59621000** *Essential hypertension*, the diagnosis used in [Part 30](../consent-and-provenance/). Choose by what the clinician means, as with diabetes. `display` is the code system's own term for the code, so a reader, or a validator, can check that the code says what the record means. Keep the clinician's words in `CodeableConcept.text`.

   </details>

## Sources

- HL7 FHIR R4, *Terminology module*: Coding, CodeableConcept, CodeSystem, ValueSet, ConceptMap, binding strengths and the terminology operations ([hl7.org/fhir/R4/terminology-module.html](https://hl7.org/fhir/R4/terminology-module.html)).
- SNOMED International, the Global Patient Set and its expansion of 11 March 2026 ([snomed.org/gps](https://www.snomed.org/gps)); Regenstrief, LOINC 2.83 and its licence ([loinc.org](https://loinc.org/)); UCUM ([ucum.org](https://ucum.org/)).
- tx.fhir.org, HL7's public terminology server, used for the lookups in this part, December 2026.

---
title: "LOINC"
description: "LOINC, the code system for observations: the six parts of a LOINC name, laboratory and clinical codes, panels and forms, answer lists, parts and groups, how to search it, and its licence."
sidebar:
  order: 5
  label: "5. LOINC"
---

**LOINC** (Logical Observation Identifiers Names and Codes) identifies **observations**: the question, not the answer. *Systolic blood pressure*, *Measles virus IgM antibody in serum*, *Protein in urine by test strip* and *Pregnancy status* are LOINC codes. The value that goes with each, 150 mm[Hg], *positive*, *2+*, *pregnant*, is the answer, recorded separately.

LOINC is developed by the Regenstrief Institute, a non-profit research institute in the United States, and is used around the world for laboratory tests, vital signs, clinical measurements, survey instruments and document types. It is released twice a year, in February and August. Version 2.83, released in August 2026, spans more than 112,000 concepts.

In FHIR, LOINC's system URI is `http://loinc.org`, and a LOINC code typically goes in `Observation.code`.

## A LOINC code and its name

A LOINC code is a number, a hyphen and a check digit: `35276-5`. Like a SNOMED CT identifier, the number carries no meaning. The meaning is in the term's **fully specified name**, which is built from five or six parts separated by colons:

```text
Measles virus Ab.IgM : PrThr : Pt : Ser : Ord : IA
```

| Part | Question it answers | In `35276-5` |
|---|---|---|
| **Component** (analyte) | What is measured? | `Measles virus Ab.IgM`: IgM antibody to measles virus |
| **Property** | What kind of quantity? | `PrThr`: presence or threshold |
| **Time aspect** | At a moment, or over a period? | `Pt`: a point in time |
| **System** | In what? (specimen, or the patient) | `Ser`: serum |
| **Scale** | What kind of result? | `Ord`: ordinal, such as positive or negative |
| **Method** | How? (optional) | `IA`: immunoassay |

The display you usually see, *Measles virus IgM Ab [Presence] in Serum by Immunoassay*, is the **long common name**, written from these parts for people.

The six parts are what make LOINC precise. Two measles IgM tests that differ in any part are different LOINC codes:

| Code | Long common name | What differs |
|---|---|---|
| `35276-5` | Measles virus IgM Ab [Presence] in Serum by Immunoassay | |
| `21503-8` | Measles virus IgM Ab [Presence] in Serum | No method |
| `108192-6` | Measles virus IgM Ab [Presence] in Saliva (oral fluid) by Immunoassay | System: saliva |
| `22506-0` | Measles virus IgM Ab [Titer] in Serum | Property: titre, so a number, not positive/negative |
| `7963-2` | Measles virus IgM Ab [Units/volume] in Serum | Property: a quantity with units |

Choosing the right code means knowing what the test actually reports. A laboratory that reports *positive* or *negative* from an ELISA (an immunoassay that detects antibodies with an enzyme-linked colour change) on serum can use `35276-5`. The method-less `21503-8` is also correct for it: LOINC's usual advice is to use a term without a method unless the method changes how the result is read, and many laboratories do. What is never correct is a code whose other parts differ: if the laboratory reports a titre, `35276-5` and `21503-8` are both wrong, however close the names look.

The **scale** part decides what kind of value goes with the code: `Qn` (quantitative) a number with units, `Ord` (ordinal) one of an ordered set of answers, `Nom` (nominal) one of an unordered set, `Nar` (narrative) free text, and `Doc` a document.

## Laboratory and clinical codes

LOINC began with laboratory tests and has grown well beyond them. Every term has a **class type**:

| Class type | Covers | Example |
|---|---|---|
| 1 Laboratory | Tests on specimens | `35276-5` Measles virus IgM; `20454-5` Protein [Presence] in Urine by Test strip |
| 2 Clinical | Vital signs, body measurements, clinical documents, findings | `8480-6` Systolic blood pressure; `29463-7` Body weight; `18842-5` Discharge summary |
| 3 Claims attachments | Insurance claim attachments (mostly used in the United States) | |
| 4 Surveys | Standardised questionnaires and their questions | `44249-1` PHQ-9 quick depression assessment panel [Reported.PHQ] |

For clinical observations, the *system* is often the patient or a body system rather than a specimen. Systolic blood pressure is `Intravascular systolic : Pres : Pt : Arterial system : Qn`. LOINC also tells you the expected unit: for `8480-6`, the example UCUM unit is `mm[Hg]` ([Part 7](../other-code-systems/#ucum-units-of-measure) explains UCUM).

## Panels and forms

A **panel** is a LOINC code for a set of observations that are ordered or recorded together. The panel has its own code, and lists its members, each marked required (`R`), optional (`O`) or conditional (`C`). LOINC's blood pressure panel:

| Code | Name | Required? | UCUM unit |
|---|---|---|---|
| `85354-9` | Blood pressure panel with all children optional | | |
| `8480-6` | Systolic blood pressure | O | `mm[Hg]` |
| `8462-4` | Diastolic blood pressure | O | `mm[Hg]` |
| `8478-0` | Mean blood pressure | O | `mm[Hg]` |
| `8357-6` | Blood pressure method | O | |
| `41904-4` | Blood pressure measurement site | O | |
| `8358-4` | Blood pressure device Cuff size | O | `cm` |
| `41901-0` | Type of Blood pressure device | O | |

In FHIR, a blood pressure reading is one `Observation` with `code` `85354-9` and two `component`s, coded `8480-6` and `8462-4`. Panels can contain panels, and survey panels define complete forms: LOINC publishes the structure of each, and tools can turn it into a FHIR `Questionnaire`. Each term also says whether it is used for ordering, for reporting results, or both.

## Answer lists

For ordinal and nominal codes, LOINC can define the allowed answers. An **answer list** has an `LL` code; each answer has an `LA` code. *Pregnancy status*, `82810-3`, uses the answer list `LL4129-4`:

| Answer | LA code |
|---|---|
| Pregnant | `LA15173-0` |
| Not pregnant | `LA26683-5` |
| Unknown | `LA4489-6` |

LOINC also lists a SNOMED CT code for some answers; here, `261665006 |Unknown|`. A terminology server shows a code's answer list as a property, and returns the list itself when you look it up:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://loinc.org&code=LL4129-4" | python3 -m json.tool
```

Each answer list is bound to a LOINC term with a strength, which is LOINC's equivalent of a FHIR binding strength ([Part 8](../value-set-design/#binding-strengths)):

- **Normative**: only these answers are allowed. Used for validated instruments, where changing the answers changes the instrument.
- **Preferred**: a recommended set; other answers may be used if needed.
- **Example**: a starting point to adapt. Many laboratory answer lists are examples, because laboratories report *positive*, *detected*, *reactive* and so on for the same idea.

In FHIR, answer lists are value sets with URLs of the form `http://loinc.org/vs/LL4129-4`.

## Parts, hierarchies and groups

Each part of a LOINC name has its own code, starting with `LP`: `LP39008-5` is the component *Measles virus Ab.IgM*, and `LP7567-3` is the system *Ser*. Parts let you select LOINC codes by their meaning instead of by listing them. A terminology server exposes the parts as properties, so a value set can say “every LOINC code whose component is measles virus IgM antibody”:

```json
{ "system": "http://loinc.org",
  "filter": [{ "property": "COMPONENT", "op": "=", "value": "LP39008-5" }] }
```

To expand the rule, wrap it in a `ValueSet` and send it with the examples' `tx.py` client ([Part 10](../terminology-server-operations/#using-operations-from-code)). From `examples/terminology`:

```python
import tx
vs = {"resourceType": "ValueSet", "compose": {"include": [{"system": "http://loinc.org",
      "filter": [{"property": "COMPONENT", "op": "=", "value": "LP39008-5"}]}]}}
print(tx.expand(vs)["expansion"]["total"])
```

<!-- check-output dir=examples/terminology run='python3 -c "import tx; vs = {'"'"'resourceType'"'"': '"'"'ValueSet'"'"', '"'"'compose'"'"': {'"'"'include'"'"': [{'"'"'system'"'"': '"'"'http://loinc.org'"'"', '"'"'filter'"'"': [{'"'"'property'"'"': '"'"'COMPONENT'"'"', '"'"'op'"'"': '"'"'='"'"', '"'"'value'"'"': '"'"'LP39008-5'"'"'}]}]}}; print(tx.expand(vs)['"'"'expansion'"'"']['"'"'total'"'"'])"' live='^\d+$' -->
```text
17
```

On tx.fhir.org that rule expands to 17 codes in LOINC 2.83: IgM in serum, in saliva, in cerebrospinal fluid, as presence, as titre, as units per volume. The capstone uses this kind of rule, and [Part 8](../value-set-design/) discusses when it is a good idea. LOINC also publishes **part hierarchies** and **LOINC Groups** (`LG` codes), which gather related terms for analysis, such as all the terms for one analyte that can be treated as equivalent.

## How to search LOINC

- **SearchLOINC**, at [loinc.org/search](https://loinc.org/search/), searches terms, parts, answer lists and groups. It needs a free LOINC account. Each term also has a public page, such as [loinc.org/35276-5](https://loinc.org/35276-5), showing its parts, panel structure and answer list.
- **RELMA**, the Regenstrief LOINC Mapping Assistant, is a free desktop program for searching and for mapping local test codes to LOINC in bulk. It also needs an account. Regenstrief has put it in maintenance mode as it prepares to discontinue it: it is still updated with each LOINC release (7.16 in August 2026), but gets no new features. For searching, start with LOINC search.
- **LOINC's FHIR terminology server**, at `https://fhir.loinc.org`, offers `$lookup`, `$validate-code`, `$expand` and `$translate` for the current LOINC, with answer lists and groups as value sets. It needs a free LOINC account, sent as HTTP basic authentication.
- **Any FHIR terminology server that hosts LOINC**, such as tx.fhir.org. To search, expand the implicit value set of all LOINC codes, `http://loinc.org/vs`, with a text filter:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$expand" \
  --data-urlencode "url=http://loinc.org/vs" --data-urlencode "filter=measles IgM" --data-urlencode "count=10"
```

On tx.fhir.org the results mix LOINC codes with part codes (`LP…`), because its LOINC code system includes parts. Check the code format before you use a result: a part is not an observation code.

### Codes that are no longer active

Each LOINC term has a **status**: `ACTIVE`; `TRIAL`, for new terms that may still change; `DISCOURAGED`, for terms that should not be used for new data but remain valid; and `DEPRECATED`, for terms that should not be used at all, often because they were duplicates or wrong. Look the status up with `$lookup`, asking for the `STATUS` property:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup" \
  --data-urlencode "system=http://loinc.org" --data-urlencode "code=101721-9" \
  --data-urlencode "property=STATUS" | python3 -m json.tool
```

The answer shows the property `STATUS` with the value `DEPRECATED`, and the display itself starts with *Deprecated* (ask for `property=*` and it also shows `inactive` as true). Which code replaces a deprecated one is in LOINC's **MapTo** table, part of the LOINC download and shown on each term's page at loinc.org; tx.fhir.org did not return it in December 2026. As with SNOMED CT, keep old codes in old records, and update forms, value sets and maps.

When you map a local laboratory test, take the details from the laboratory, not from the test's name in your system: what is measured, in which specimen, how it is reported, and by which method if it matters. Most mapping errors come from guessing one of the six parts.

## LOINC and SNOMED CT

LOINC and SNOMED CT overlap at the edges, and are designed to be used together: LOINC for the question, SNOMED CT for many of the answers (organisms, findings, specimens, body sites). Regenstrief and SNOMED International also publish the **LOINC Ontology**, which represents LOINC terms as SNOMED CT concepts, so that SNOMED CT tools can reason over LOINC. It covers only part of LOINC, mostly laboratory terms, and using it needs both licences: LOINC's and an Affiliate Licence for SNOMED CT. If your country uses SNOMED CT, ask whether it expects LOINC codes, LOINC Ontology concepts, or both, for laboratory results.

## Licence

LOINC is free to use, in commercial and non-commercial systems, without fees or royalties. The licence, last updated in August 2026, sets conditions. The main ones:

- Keep LOINC codes and their content unchanged. You may add your own fields, but not change the meaning or the content of LOINC's.
- Information you take from LOINC must keep its LOINC code and a corresponding display name.
- Include the LOINC copyright notice, and the licence or a link to it, with copies and in products that use LOINC.
- Local additions are allowed, but local codes must start with the letter `X` and are not LOINC codes.
- Do not use LOINC to build a competing code system for observations.

Some terms carry an additional third-party copyright, noted in the term's `EXTERNAL_COPYRIGHT_NOTICE` field; their conditions apply too. Read the full licence on [loinc.org/license](https://loinc.org/license/).

## Things to try

1. Find the LOINC code for a measles IgM test on saliva, reported as positive or negative. Use the search request in [How to search LOINC](#how-to-search-loinc) with the filter `measles IgM saliva`.

   <details><summary>What you should see</summary>

   `108192-6`, *Measles virus IgM Ab [Presence] in Saliva (oral fluid) by Immunoassay*. The search also returns `LP448096-0`, a LOINC part, not an observation code: never put an `LP` code in a result.

   </details>

2. What kind of value goes with `8480-6`? Look up its scale: `curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://loinc.org&code=8480-6&property=SCALE_TYP"`.

   <details><summary>What you should see</summary>

   `SCALE_TYP` with the description `Qn`: quantitative, a number with units, in FHIR a `valueQuantity` with a UCUM code ([Part 7](../other-code-systems/#ucum-units-of-measure)).

   </details>

## Sources

- Regenstrief Institute, *LOINC Users' Guide*: major parts of a LOINC term; panels; LOINC answers and answer lists; parts; groups ([loinc.org/kb/users-guide](https://loinc.org/kb/users-guide/)).
- Regenstrief Institute, *LOINC version 2.83* release announcement, 19 August 2026 ([regenstrief.org](https://www.regenstrief.org/?p=22558)).
- Regenstrief Institute, LOINC term pages for `35276-5`, `20454-5` and `85354-9`, and answer list `LL4129-4` ([loinc.org](https://loinc.org/85354-9)).
- Regenstrief Institute, *LOINC Terminology Service using HL7 FHIR* ([loinc.org/fhir](https://loinc.org/fhir/)) and *Search API* ([loinc.org/kb/search-api](https://loinc.org/kb/search-api)); free account registration ([loinc.org/join](https://loinc.org/join/)).
- Regenstrief Institute, *LOINC License*, last updated 6 August 2026 ([loinc.org/license](https://loinc.org/license/)).
- HL7, *Using LOINC with HL7 standards*: filters, answer list value sets ([terminology.hl7.org](https://terminology.hl7.org/LOINC.html)).
- SNOMED International, *LOINC Implementation Guide*: the LOINC Ontology ([docs.snomed.org](https://docs.snomed.org/implementation-guides/loinc-implementation-guide)).
- LOINC 2.83 through tx.fhir.org: `$lookup` of `35276-5`, `8480-6`, `85354-9`, `82810-3`, `LL4129-4`, `44249-1`, `18842-5`, `29463-7`; `$expand` with the `COMPONENT` filter and with text filters, December 2026.

---
title: "Value set design"
description: "Designing value sets that stay correct: purpose, binding strength, lists or rules, the compose element, expansions, versioning and pinning, documentation, and the common mistakes."
sidebar:
  order: 8
  label: "8. Value set design"
---

A value set is a small artifact with a large effect. The value set behind a form decides what clinicians can record; the one behind a rule decides which patients it fires for; the one behind an indicator decides what gets counted. This part is about designing them well. The [FHIR guide](../../fhir/terminology/#codesystem-valueset-and-conceptmap) shows the `ValueSet` resource itself; here the focus is on the decisions.

## Start from the purpose

The same clinical idea needs different value sets for different jobs:

| Purpose | What the value set should be | Pre-eclampsia example |
|---|---|---|
| **Data capture**: a pick-list in a form | Short, clear, at the level clinicians record | A handful of entries, as ICD-10 has under `O14`: mild to moderate, severe, HELLP syndrome, unspecified |
| **Validation**: what a field may contain | Everything that is correct, at any level of detail | All of `<< 398254007` |
| **Decision support**: which patients a rule applies to | Everything that means the condition, however it was coded | `<< 398254007` in SNOMED CT, plus the matching ICD-10 and ICD-11 codes, because records arrive in all three |
| **Indicators and analysis**: what to count | Exactly the definition in the indicator's specification | Whatever the indicator says; possibly including eclampsia, possibly not |

So before you write a value set, write down its purpose in one sentence, and put that sentence in the value set's `description` and `purpose`. A value set without a stated purpose will be reused for a job it was not designed for.

## Binding strengths

A value set is attached to a data element by a **binding**, which has a strength. FHIR defines four:

| Strength | Meaning | Use when |
|---|---|---|
| `required` | Only codes from the value set are allowed | The list is complete and stable, and software depends on it: status codes, units in a narrow context |
| `extensible` | Use a code from the value set if one fits; otherwise another code is allowed | You have a good list, but real data may need concepts it lacks |
| `preferred` | The value set is recommended, not required | You want to guide, not constrain |
| `example` | Just an illustration | Specifications that leave the choice to implementers |

`required` is tempting and often wrong for clinical concepts: the day a clinician needs a concept that is missing, the system must either reject the data or force a wrong code. `extensible` is usually right for diagnoses, findings and procedures. LOINC's answer lists have similar strengths: normative, preferred and example ([Part 5](../loinc/#answer-lists)).

## Enumerate or write rules?

The two ways to define a value set ([Part 2](../core-ideas/#value-sets)) have different strengths:

| | Extensional (list the codes) | Intensional (write a rule) |
|---|---|---|
| Example | The capstone's 7 observation codes | `<< 398254007 |Pre-eclampsia|`; LOINC component = measles IgM |
| You see exactly what is in it | Yes | Only after expanding |
| Grows with the code system | No: new codes are missed until someone adds them | Yes: new subtypes join automatically |
| Can be reviewed by a clinician | Easily | Review the expansion, not the rule |
| Risk | Silently goes out of date | Silently includes codes you did not intend |
| Best for | Pick-lists, small fixed sets, cross-system sets with no shared hierarchy | Conditions, “anything that is a kind of X”, sets defined by attributes |

Here is a real example of the difference. The capstone's *Measles laboratory confirmation tests* value set is a rule: every LOINC code whose component is measles IgM antibody or measles virus RNA. On tx.fhir.org the same rule expands to **21 codes in LOINC 2.77** (February 2024) and **28 codes in LOINC 2.83** (August 2026). The seven new codes include `108106-6`, *Measles virus RNA [Presence] in Throat by NAA with probe detection*, which is exactly the test the capstone's clinic uses. An enumerated list written in 2024 would have rejected that clinic's results until someone noticed.

But the rule also brings in codes you may not want: IgM in cerebrospinal fluid, measured as units per volume, relevant to a rare complication rather than to case confirmation. Rules need review too. A good habit is to write the rule, expand it, and have a clinician or epidemiologist review the expansion, and to repeat the review when the code system changes.

You can combine the two: a rule, plus a few listed codes, minus a few excluded codes. FHIR's `compose` has `include` and `exclude` for that.

### A value set in FHIR

Here is a small, complete `ValueSet`, `examples/terminology/measles-disease.json`: the disease measles and every kind of it, in three code systems. Each `include` names one code system and gives either a list of codes (`concept`) or a rule (`filter`). For SNOMED CT the rule is ECL, in a filter with the property `constraint` and the operator `=`. For ICD-10 and ICD-11 it is the property `concept` with the operator `is-a`: the code and everything under it. (The copyright text is shortened here.)

```json
{
  "resourceType": "ValueSet",
  "id": "measles-disease",
  "url": "https://healthdataguides.com/terminology/ValueSet/measles-disease",
  "version": "1.0.0",
  "name": "MeaslesDisease",
  "title": "Measles (the disease)",
  "status": "draft",
  "experimental": true,
  "description": "The disease measles and every kind of it, in SNOMED CT, ICD-10 and ICD-11. ...",
  "copyright": "SNOMED CT concept identifiers ... ICD-10 ... ICD-11 ...",
  "compose": {
    "include": [
      { "system": "http://snomed.info/sct",
        "filter": [{ "property": "constraint", "op": "=", "value": "<< 14189004 |Measles|" }] },
      { "system": "http://hl7.org/fhir/sid/icd-10",
        "filter": [{ "property": "concept", "op": "is-a", "value": "B05" }] },
      { "system": "http://id.who.int/icd/release/11/mms",
        "filter": [{ "property": "concept", "op": "is-a", "value": "1F03" }] }
    ]
  }
}
```

`B05` and `1F03` are the measles categories of ICD-10 and ICD-11, and `is-a` brings in the categories below them too. The next section expands this value set.

## Expansions

An **expansion** is the list of codes a value set definition produces, computed by a terminology server at a moment in time against particular code system versions. A server that does not hold a value set can expand one sent in the request. From `examples/terminology`, send `measles-disease.json` to tx.fhir.org and print part of the answer (the value set uses SNOMED CT's hierarchy, so the licence note in [Part 4](../snomed-ct-in-practice/#following-this-guides-labs) applies):

```bash
curl -s -X POST -H "Content-Type: application/fhir+json" -H "Accept: application/fhir+json" \
  --data @measles-disease.json "https://tx.fhir.org/r4/ValueSet/\$expand?excludeNested=true" \
  | python3 -c "
import json,sys
e = json.load(sys.stdin)['expansion']
print('timestamp:', e['timestamp'])
[print('used-codesystem:', p['valueUri']) for p in e['parameter'] if p['name'] == 'used-codesystem']
print('total:', e['total'])
[print(c['system'], c['code'], c['display']) for c in e['contains'] if c['system'] != 'http://snomed.info/sct']
"
```

<!-- check-output dir=examples/terminology run='curl -s -X POST -H "Content-Type: application/fhir+json" -H "Accept: application/fhir+json" --data @measles-disease.json "https://tx.fhir.org/r4/ValueSet/\$expand?excludeNested=true" | python3 -c "import json,sys; e=json.load(sys.stdin)['"'"'expansion'"'"']; print('"'"'timestamp:'"'"', e['"'"'timestamp'"'"']); [print('"'"'used-codesystem:'"'"', p['"'"'valueUri'"'"']) for p in e['"'"'parameter'"'"'] if p['"'"'name'"'"'] == '"'"'used-codesystem'"'"']; print('"'"'total:'"'"', e['"'"'total'"'"']); [print(c['"'"'system'"'"'], c['"'"'code'"'"'], c['"'"'display'"'"']) for c in e['"'"'contains'"'"'] if c['"'"'system'"'"'] != '"'"'http://snomed.info/sct'"'"']"' mask='\d{4}-\d{2}-\d{2}T[0-9:.]+Z' live='\|.*$' live='(?<=total: )\d+' live='(?<=icd-10 ).*$' live='(?<=mms ).*$' -->
```text
timestamp: 2026-12-26T19:41:11.922Z
used-codesystem: http://snomed.info/sct|http://snomed.info/sct/900000000000207008/version/20260701
used-codesystem: http://hl7.org/fhir/sid/icd-10|2019-covid-expanded
used-codesystem: http://id.who.int/icd/release/11/mms|2026-01
total: 28
http://hl7.org/fhir/sid/icd-10 B05 Measles
http://hl7.org/fhir/sid/icd-10 B05.0 Measles complicated by encephalitis[G05.1]
http://hl7.org/fhir/sid/icd-10 B05.1 Measles complicated by meningitis[G02.0]
http://hl7.org/fhir/sid/icd-10 B05.2 Measles complicated by pneumonia[J17.1]
http://hl7.org/fhir/sid/icd-10 B05.3 Measles complicated by otitis media[H67.1]
http://hl7.org/fhir/sid/icd-10 B05.4 Measles with intestinal complications
http://hl7.org/fhir/sid/icd-10 B05.8 Measles with other complications
http://hl7.org/fhir/sid/icd-10 B05.9 Measles without complication
http://id.who.int/icd/release/11/mms 1826431497 Measles
...
```

The timestamp changes with every run; the other values are tx.fhir.org's on 26 December 2026, from the code system versions on the `used-codesystem` lines. The total, 28, includes the value set's 15 SNOMED CT concepts, which are left out of the printed list: which concepts fall under `<< 14189004` comes from SNOMED CT's hierarchy, which is outside the free Global Patient Set ([Part 4](../snomed-ct-in-practice/#licensing)), so the guide prints only their number. Your own run's answer has them all. The ICD-11 entries are shortened here to the first (`...`): there were 5 on that day, and their number can change with each ICD-11 release. They carry their entity ids as codes ([Part 6](../icd-10-and-icd-11/#icd-11-in-fhir) explains why), and ICD-10's titles keep WHO's cross-references to other codes, such as `[G05.1]`.

Read the `used-codesystem` parameters: they tell you exactly which version of each code system produced this list. Keep them whenever you store an expansion.

Useful expansion parameters, all from the FHIR `$expand` operation:

| Parameter | Effect |
|---|---|
| `filter` | Text search within the value set, for type-ahead pick-lists |
| `count`, `offset` | Paging, for large value sets |
| `displayLanguage` | Which language to return displays in |
| `includeDesignations` | Return synonyms and other designations as well as the display |
| `activeOnly` | Leave out inactive codes (servers differ in their default) |
| `excludeNested` | Return a flat list instead of a hierarchy; without it, ICD-10 and ATC expansions on tx.fhir.org come back nested under their parent codes |
| `system-version` | Which version of a code system to use, if the value set does not fix it |

Some value sets cannot be fully expanded: “all LOINC codes” or “all valid UCUM units” are effectively infinite. Validate against them with `$validate-code` instead of expanding.

## Versioning and pinning

A value set has its own version, in `ValueSet.version`. Change the version whenever you change the definition; use semantic versioning so that readers can tell a correction from a change of meaning.

Separately, you must decide whether the value set **pins** the code system versions it is built from:

- **Not pinned**: the server uses whatever versions it has. The value set grows with the code systems. Good for validation and decision support that should accept new codes; risky for indicators, where a count must mean the same thing from one year to the next.
- **Pinned**: each `compose.include` gives a `version`, or the expansion request passes `system-version`. The result is stable and reproducible. Good for indicators, regulatory reporting and anything you have tested and signed off.

Whichever you choose, **test it**. The capstone keeps the expected codes of each value set in a file (for SNOMED CT only the number of codes, because the lists come from the hierarchy) and has a check that re-expands the value sets and compares (`LIVE_CHECKS=1 python3 verify.py --online`). When a new code system release changes an expansion, the check fails, and a person decides whether the change is welcome. That is cheap, and it catches the silent problems in both directions.

## Document the value set

A value set should carry enough information for someone else to judge whether it fits their purpose:

- A **title** and a **description** that say what is in it and what is deliberately out. The capstone's pre-eclampsia value set says: “Eclampsia is deliberately not included.”
- Its **purpose**, as above.
- Its **status**, `draft` or `active`, and whether it is **experimental**.
- A **canonical URL** you control, and a **version**.
- **Who** maintains it and how to report a problem.
- For each rule, the human-readable term next to the code, as in `<< 398254007 |Pre-eclampsia|`.

## Common mistakes

These are the mistakes that turn up again and again:

- **The wrong kind of concept.** Including `14189004 |Measles|`, the disease, in a vaccine value set; including a body structure where a finding is needed. Check the semantic tag or the hierarchy of every enumerated SNOMED CT code.
- **Too narrow.** Listing only `398254007 |Pre-eclampsia|` and forgetting that records may carry a more specific code. For conditions, start from `<<`.
- **Too broad.** Writing `<< 404684003 |Clinical finding|` with a text filter, or a LOINC rule with no system restriction, and including things no one reviewed.
- **Attribute values without `<<`.** An ECL refinement on an exact attribute value misses concepts whose value is a more specific concept: in [Part 4](../snomed-ct-in-practice/#queries-over-attributes), 7 measles vaccines instead of 11.
- **Inactive codes in a list.** Enumerated value sets keep codes that the code system has since inactivated. Expand with `activeOnly` and review the warnings.
- **Grouping codes that are not meant for recording.** ICD-10's `O14` has four-character subcategories; ICD-11 blocks have no codes at all. A value set for coding should usually list the codes coders must use; one for analysis can include the groupings.
- **Mixing code system versions by accident.** An enumerated list built from one SNOMED CT edition and expanded against another may include codes the other does not have.
- **Copying expansions and never refreshing them.** A system that stores an expansion for offline use must also store its date and versions, and replace it on a schedule ([Part 11](../running-a-terminology-server/#offline-use-and-expansions-done-in-advance)).
- **Ignoring licences.** Each code system's terms apply to the value sets you build from it. For SNOMED CT, concept identifiers, fully specified names and preferred terms are in the free Global Patient Set, so a definition that lists codes, or names a concept in a rule, uses free content. What the Global Patient Set does not cover is the hierarchy: a value set defined by *is a* or ECL needs an Affiliate Licence to run, and its expansion, a list of which concepts fall under which, is hierarchy content, not codes alone. So are synonyms, reference sets and maps ([Part 4](../snomed-ct-in-practice/#licensing)). ICD-11, LOINC and ATC have their own conditions ([Part 6](../icd-10-and-icd-11/#licence), [Part 5](../loinc/#licence), [Part 7](../other-code-systems/#atc-medicines-by-class)).
- **The undocumented boundary decision.** Is eclampsia in or out of “pre-eclampsia”? Is HELLP syndrome? Either answer can be right; not writing it down is always wrong.

## Things to try

1. Open the capstone's `examples/terminology/capstone/valuesets/measles-vaccines.json`. Which code system's codes does it list one by one, rather than by a rule, and why?

   <details><summary>What you should see</summary>

   CVX: four codes, `03` MMR, `04` M/R, `05` measles and `94` MMRV. SNOMED CT, ATC and ICD-11 each have a hierarchy the value set can use with a rule (`<< 836382004`, `is-a J07BD`, `is-a XM28X5`); CVX has no useful hierarchy, so its codes can only be listed, and someone must add any new measles vaccine code by hand ([Enumerate or write rules?](#enumerate-or-write-rules)).

   </details>

2. A form asks a clinician for the type of pre-eclampsia, from a short pick-list. Which binding strength fits the list, and why not `required`?

   <details><summary>What you should see</summary>

   `extensible`: use a code from the list when one fits, and another code when none does. `required` would leave a clinician with a case the list lacks two bad choices, rejecting the record or picking a wrong code, which is why it is usually wrong for diagnoses ([Binding strengths](#binding-strengths)).

   </details>

## Sources

- HL7 FHIR R4: `ValueSet`, `ValueSet/$expand` and its parameters, binding strengths ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/valueset.html), [terminologies](https://hl7.org/fhir/R4/terminologies.html)).
- HL7 FHIR Terminology Ecosystem IG, expansion parameters and server behaviour ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/)).
- HL7, *Using LOINC with HL7 standards*, LOINC filters ([terminology.hl7.org](https://terminology.hl7.org/LOINC.html)), and *Using SNOMED CT with HL7 standards*, ECL in value sets ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html)).
- Expansions of the capstone's value sets and of `measles-disease.json` on tx.fhir.org, including the measles confirmation tests value set against LOINC 2.77 and 2.83 (with the `system-version` parameter), December 2026.

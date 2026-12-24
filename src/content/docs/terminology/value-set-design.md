---
title: "Value set design"
description: "How to design value sets that stay correct: start from the purpose, choose binding strengths, decide between listing codes and writing rules, understand expansions, version and pin, document, and avoid the common mistakes."
sidebar:
  order: 8
  label: "8. Value set design"
---

A value set is a small artifact with a large effect. The value set behind a form decides what clinicians can record; the one behind a rule decides which patients it fires for; the one behind an indicator decides what gets counted. This part is about designing them well. The [FHIR guide](../../fhir/terminology/#codesystem-valueset-and-conceptmap) shows the `ValueSet` resource itself; here the focus is on the decisions.

## Start from the purpose

The same clinical idea needs different value sets for different jobs:

| Purpose | What the value set should be | Pre-eclampsia example |
|---|---|---|
| **Data capture**: a pick-list in a form | Short, clear, at the level clinicians record | *Pre-eclampsia*, *Severe pre-eclampsia*, *HELLP syndrome*, *Maternal postpartum pre-eclampsia* |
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

### One code system or several?

The capstone's *Measles-containing vaccines* value set includes codes from four code systems: SNOMED CT, CVX, ATC and ICD-11. That is right for **validation and decision support**, where records arrive coded in different systems and all of them mean a measles-containing vaccine. It is wrong for **data capture**, where a form should offer one code system, so that the same choice is always recorded the same way. If you find yourself listing the same concept in three systems for a pick-list, you need a map, not a bigger value set ([Part 9](../mapping/)).

## Expansions

An **expansion** is the list of codes a value set definition produces, computed by a terminology server at a moment in time against particular code system versions. Expanding the capstone's pre-eclampsia value set on tx.fhir.org gives:

```json
"expansion": {
  "timestamp": "2026-12-19T18:29:25.500Z",
  "parameter": [
    { "name": "used-codesystem", "valueUri": "http://snomed.info/sct|http://snomed.info/sct/900000000000207008/version/20260701" },
    { "name": "used-codesystem", "valueUri": "http://hl7.org/fhir/sid/icd-10|2019-covid-expanded" },
    { "name": "used-codesystem", "valueUri": "http://id.who.int/icd/release/11/mms|2026-01" },
    …
  ],
  "total": 20,
  "contains": [
    { "system": "http://snomed.info/sct", "code": "398254007", "display": "Pre-eclampsia" },
    { "system": "http://snomed.info/sct", "code": "41114007", "display": "Mild pre-eclampsia" },
    …
  ]
}
```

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

Whichever you choose, **test it**. The capstone keeps the expected codes of each value set in a file and has a check that re-expands the value sets and compares (`python3 verify.py --online`). When a new code system release changes an expansion, the check fails, and a person decides whether the change is welcome. That is cheap, and it catches the silent problems in both directions.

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
- **Too narrow.** Listing only `398254007 |Pre-eclampsia|` and forgetting that records may say *Severe pre-eclampsia*. For conditions, start from `<<`.
- **Too broad.** Writing `<< 404684003 |Clinical finding|` with a text filter, or a LOINC rule with no system restriction, and including things no one reviewed.
- **Attribute values without `<<`.** An ECL refinement on an exact attribute value misses concepts whose value is a subtype, as [Part 4](../snomed-ct-in-practice/#queries-over-attributes) showed with live measles vaccines.
- **Inactive codes in a list.** Enumerated value sets keep codes that the code system has since inactivated. Expand with `activeOnly` and review the warnings.
- **Grouping codes that are not meant for recording.** ICD-10's `O14` has four-character subcategories; ICD-11 blocks have no codes at all. A value set for coding should usually list the codes coders must use; one for analysis can include the groupings.
- **Mixing code system versions by accident.** An enumerated list built from one SNOMED CT edition and expanded against another may include codes the other does not have.
- **Copying expansions and never refreshing them.** A system that stores an expansion for offline use must also store its date and versions, and replace it on a schedule ([Part 11](../running-a-terminology-server/#offline-use-and-expansions-done-in-advance)).
- **Ignoring licences.** Each code system's terms apply to the value sets you build from it. For SNOMED CT, concept identifiers, fully specified names and preferred terms are in the free Global Patient Set, so a definition that lists codes, or names a concept in a rule, uses free content. What the Global Patient Set does not cover is the hierarchy: a value set defined by *is a* or ECL needs an Affiliate Licence to run, and its expansion, a list of which concepts fall under which, is hierarchy content, not codes alone. So are synonyms, reference sets and maps ([Part 4](../snomed-ct-in-practice/#licensing)). ICD-11, LOINC and ATC have their own conditions ([Part 6](../icd-10-and-icd-11/#licence), [Part 5](../loinc/#licence), [Part 7](../other-code-systems/#atc-medicines-by-class)).
- **The undocumented boundary decision.** Is eclampsia in or out of “pre-eclampsia”? Is HELLP syndrome? Either answer can be right; not writing it down is always wrong.

## Things to try

1. Open the capstone's `examples/terminology/capstone/valuesets/preeclampsia-conditions.json`. Which ICD-10 code does it list by hand, rather than by a rule, and why is it there?

   <details><summary>What you should see</summary>

   `O11`, *Pre-eclampsia superimposed on chronic hypertension*. SNOMED CT files that condition under pre-eclampsia, so `<< 398254007` includes it; ICD-10 files it outside `O14`. Listing it keeps the value set's meaning the same in each code system ([Part 13](../capstone/#write-the-value-sets)).

   </details>

2. A form asks a clinician for the type of pre-eclampsia, from a short pick-list. Which binding strength fits the list, and why not `required`?

   <details><summary>What you should see</summary>

   `extensible`: use a code from the list when one fits, and another code when none does. `required` would leave a clinician with a case the list lacks two bad choices, rejecting the record or picking a wrong code, which is why it is usually wrong for diagnoses ([Binding strengths](#binding-strengths)).

   </details>

## Sources

- HL7 FHIR R4: `ValueSet`, `ValueSet/$expand` and its parameters, binding strengths ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/valueset.html), [terminologies](https://hl7.org/fhir/R4/terminologies.html)).
- HL7 FHIR Terminology Ecosystem IG, expansion parameters and server behaviour ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/)).
- HL7, *Using LOINC with HL7 standards*, LOINC filters ([terminology.hl7.org](https://terminology.hl7.org/LOINC.html)), and *Using SNOMED CT with HL7 standards*, ECL in value sets ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html)).
- Expansions of the capstone's value sets on tx.fhir.org, including the measles confirmation tests value set against LOINC 2.77 and 2.83 (with the `system-version` parameter), December 2026.

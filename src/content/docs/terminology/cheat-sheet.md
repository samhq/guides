---
title: "Cheat sheet"
description: "Cheat sheet for the clinical terminologies guide: which code system for which data, system URIs, code formats, ECL, server operations, bindings, map equivalences, UCUM and licences."
sidebar:
  order: 21
  label: "Cheat sheet"
---

Checked in December 2026 against tx.fhir.org, with SNOMED CT International Edition 20260701, LOINC 2.83, ICD-11 MMS 2026-01, ICD-10 2019, UCUM 2.2, ATC 2026 and CVX 20250715.

## Which code system for which data

| Data | First choice | Also common | Part |
|---|---|---|---|
| Diagnoses and problems, in clinical records | SNOMED CT | ICD-10, ICD-11 | [3](../snomed-ct-the-model/), [6](../icd-10-and-icd-11/) |
| Diagnoses for statistics, mortality, billing | ICD-10 or ICD-11 | National modifications (ICD-10-CM and others) | [6](../icd-10-and-icd-11/) |
| Procedures | SNOMED CT | National procedure classifications | [3](../snomed-ct-the-model/) |
| Laboratory tests and clinical measurements (the question) | LOINC | | [5](../loinc/) |
| Laboratory results that are coded (the answer) | SNOMED CT, LOINC answer lists | | [5](../loinc/#answer-lists) |
| Units of measure | UCUM | | [7](../other-code-systems/#ucum-units-of-measure) |
| Medicines by class | ATC | | [7](../other-code-systems/) |
| Medicinal products and vaccines | SNOMED CT, national product lists | CVX (US origin), ICD-11 extension codes | [7](../other-code-systems/) |
| Questionnaire questions | LOINC | Local codes | [5](../loinc/#panels-and-forms) |
| Administrative lists (status, gender, encounter type) | FHIR and HL7 code systems | National lists | [FHIR guide](../../fhir/terminology/) |

## System URIs

| Code system | URI for `Coding.system` |
|---|---|
| SNOMED CT | `http://snomed.info/sct` |
| LOINC | `http://loinc.org` |
| ICD-10 (WHO) | `http://hl7.org/fhir/sid/icd-10` |
| ICD-10-CM (US) | `http://hl7.org/fhir/sid/icd-10-cm` |
| ICD-11 MMS | `http://id.who.int/icd/release/11/mms` |
| UCUM | `http://unitsofmeasure.org` |
| ATC | `http://www.whocc.no/atc` |
| CVX | `http://hl7.org/fhir/sid/cvx` |

No trailing slash, and `http`, not `https`. A system URI is an identifier, not a web address.

## Code formats

| Code system | Looks like | Example |
|---|---|---|
| SNOMED CT | 6 to 18 digits, last digit a check digit | `398254007` Pre-eclampsia |
| SNOMED CT expression | Concepts joined by `:` and `=` | `80146002 : 260870009 = 25876001` |
| LOINC | Digits, hyphen, check digit | `8480-6` Systolic blood pressure |
| LOINC part, answer, answer list | `LP…`, `LA…`, `LL…` | `LP39008-5`, `LA15173-0`, `LL4129-4` |
| ICD-10 | Letter, two digits, optional `.` and digit | `O14.1` |
| ICD-11 stem code | Four characters (the first is the chapter, the second always a letter), then optionally a dot and one or two more | `JA24`, `JA24.1` |
| ICD-11 extension code | Starts with `X` | `XM8TF3` |
| ICD-11 cluster | Codes joined by `&` (or `/`) | `NC72.2&XK8G` |
| ICD-11 entity id | Digits | `479404771` |
| UCUM | Case-sensitive unit expression | `mm[Hg]`, `mg/dL`, `Cel` |
| ATC | Up to 7 characters, five levels | `J07BD52` |
| CVX | 1 to 3 digits, as text | `03` |

## ECL operators

| Operator | Meaning | Example |
|---|---|---|
| `<<` | The concept and all its descendants | `<< 398254007` (8 concepts) |
| `<` | Descendants only | `< 398254007` (7) |
| `<!` | Children only | `<! 398254007` (4) |
| `>>`, `>`, `>!` | Ancestors, the same three ways | `>! 398254007` |
| `^` | Members of a reference set | `^ 723264001` |
| `:` | Refinement by attribute | `< 404684003 : 246075003 = 52584002` |
| `AND`, `OR`, `MINUS` | Combine sets | `<< 836382004 AND << 1254676002` |
| `.` | Follow an attribute | `14189004 . 246075003` |
| `{{ term = "…" }}` | Filter by description | `<< 398254007 {{ term = "sev" }}` |
| `{{ +HISTORY-MIN }}` | Add associated inactive concepts | `<< 398254007 {{ +HISTORY-MIN }}` (14) |

## Terminology server operations

```bash
TX=https://tx.fhir.org/r4
# What does this code mean?
curl -s -H "Accept: application/fhir+json" "$TX/CodeSystem/\$lookup?system=http://loinc.org&code=8480-6"
# Is this code valid?
curl -s -H "Accept: application/fhir+json" "$TX/CodeSystem/\$validate-code?url=http://snomed.info/sct&code=46764007"
# How many codes are in this set? (an implicit SNOMED CT value set from ECL; counts only, see
# "Following this guide's labs" in Part 4 before you query SNOMED CT's hierarchy)
curl -s -H "Accept: application/fhir+json" "$TX/ValueSet/\$expand?url=http://snomed.info/sct?fhir_vs=ecl/%3C%3C%20398254007" | python3 -c "import json,sys; e=json.load(sys.stdin)['expansion']; print('total:', e.get('total'), ' in this answer:', len(e.get('contains', [])))"
# Search as the user types (the same, with a text filter and a page size)
curl -s -H "Accept: application/fhir+json" "$TX/ValueSet/\$expand?url=http://snomed.info/sct?fhir_vs=ecl/%3C%3C%20398254007&filter=sev&count=10" | python3 -c "import json,sys; e=json.load(sys.stdin)['expansion']; print('total:', e.get('total'), ' in this answer:', len(e.get('contains', [])))"
# Is this a kind of that? (the guide's invented teaching codes, which are not SNOMED CT, on the local HAPI FHIR server)
curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-1213"
# Translate with a map the server holds
curl -s -H "Accept: application/fhir+json" "$TX/ConceptMap/\$translate?url=<map url>&system=<source system>&code=<code>"
```

To check a code against a value set the server does not hold, `POST` to `ValueSet/$validate-code` with the value set inside a `Parameters` resource. The examples' `tx.py` does this ([Part 10](../terminology-server-operations/)).

Useful `$expand` parameters: `filter` (text search), `count` and `offset` (paging), `excludeNested`, `activeOnly`, `displayLanguage`, `system-version` (for example `http://loinc.org|2.77`).

## Implicit value sets

| URL | Means |
|---|---|
| `http://snomed.info/sct?fhir_vs` | All of SNOMED CT |
| `http://snomed.info/sct?fhir_vs=isa/398254007` | The concept and its descendants |
| `http://snomed.info/sct?fhir_vs=ecl/<ECL>` | The result of an ECL expression, URL-encoded |
| `http://snomed.info/sct?fhir_vs=refset/723264001` | Members of a reference set |
| `http://loinc.org/vs/LL4129-4` | A LOINC answer list |

## Binding strengths

| Strength | Meaning |
|---|---|
| `required` | Only codes from the value set |
| `extensible` | A code from the value set if one fits, otherwise another |
| `preferred` | Recommended |
| `example` | An illustration |

## Map equivalences (FHIR R4)

| Equivalence | From source to target |
|---|---|
| `equivalent` | Same meaning |
| `wider` | Target is broader |
| `narrower` | Target is more specific |
| `inexact` | Overlap, neither contains the other |
| `relatedto` | Related, not precisely |
| `unmatched` | No target |
| `disjoint` | Explicitly not a match |

FHIR R5 uses `equivalent`, `source-is-narrower-than-target`, `source-is-broader-than-target`, `related-to` and `not-related-to`.

## UCUM traps

| Write | Not | Why |
|---|---|---|
| `mm[Hg]` | `mmHg` | Square brackets mark special units |
| `mg/dL` | `MG/DL` | Case matters: `Mg` is a megagram |
| `Cel` | `°C` | The degree sign is not UCUM |
| `[iU]/L` | `IU/L` | International units are `[iU]` |

## Licences

| Code system | Licence | Main condition |
|---|---|---|
| SNOMED CT | Affiliate Licence; free in member countries and low-income economies, fees per site elsewhere | Hierarchy and full content need the licence; the Global Patient Set (codes and terms) is CC BY-ND 4.0 |
| LOINC | LOINC licence, free | Keep codes and content unchanged; local codes start with `X` |
| ICD-11 | CC BY-ND 3.0 IGO | Attribution, no distribution of modified versions |
| ICD-10 | WHO licence terms | Check WHO's terms for your use |
| UCUM | UCUM licence, free | Keep the copyright notice |
| ATC | WHO Collaborating Centre copyright | Reference the Centre; no commercial copying of the index |
| CVX | Published by CDC, free to use | |

[Part 4](../snomed-ct-in-practice/#licensing) covers SNOMED CT's licence in detail, including what it means for low- and middle-income countries.

## Capstone commands

```bash
cd examples/terminology/capstone
python3 expand.py                    # expand the value sets on tx.fhir.org
python3 expand.py --update-expected  # save the codes to expected/codes.json
python3 validate.py                  # check 18 records with $validate-code
python3 validate.py --offline        # the same, from expected/codes.json (SNOMED CT: not checked)
python3 map.py                       # translate and check the clinic's local codes
python3 practice.py valueset /tmp/my-preeclampsia.json   # check your own value set
python3 practice.py map /tmp/my-map.json                 # check your own map
python3 verify.py                    # all offline checks (what CI runs)
LIVE_CHECKS=1 python3 verify.py --online   # also compare today's expansions
node decision.mjs                    # the value set in CQL (needs npm ci in examples/cql)
TX=https://other.server/fhir python3 validate.py   # use another terminology server
```

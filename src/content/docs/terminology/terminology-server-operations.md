---
title: "Terminology server operations"
description: "The five operations of a FHIR terminology server, $lookup, $validate-code, $expand, $translate and $subsumes, with real requests and answers: how to call them and read the results."
sidebar:
  order: 10
  label: "10. Server operations"
---

A **terminology server** knows code systems, value sets and maps, and answers questions about them. Instead of loading SNOMED CT or LOINC into your own application, you ask the server. FHIR defines a standard set of operations for this, so the same requests work on any FHIR terminology server, whichever product it is.

This part goes through the five operations you will use, with real requests to tx.fhir.org and its real answers (December 2026), and, for the hierarchy, to the workbench's HAPI FHIR server with the guide's invented teaching codes. [Part 11](../running-a-terminology-server/) covers which servers exist and how to run your own.

| Operation | Question it answers | Endpoint |
|---|---|---|
| `$lookup` | What does this code mean? | `CodeSystem/$lookup` |
| `$validate-code` | Is this code valid, and in this value set? | `CodeSystem/$validate-code`, `ValueSet/$validate-code` |
| `$expand` | Which codes are in this value set? | `ValueSet/$expand` |
| `$translate` | What is this code in another code system? | `ConceptMap/$translate` |
| `$subsumes` | Is this code a kind of that one? | `CodeSystem/$subsumes` |

Every operation can be called with `GET` and query parameters, as below, or with `POST` and a FHIR `Parameters` resource in the body. Use `POST` when you need to send a resource, such as a value set the server does not hold, and for anything long. The answers are FHIR `Parameters` resources, except `$expand`, which returns a `ValueSet`.

## First, ask the server what it has

Before you send a real request to a server you have not used, ask which code systems and versions it holds. Every FHIR server answers `metadata`; with `mode=terminology` a terminology server should return a **TerminologyCapabilities** resource instead of the usual capability statement ([Part 11](../running-a-terminology-server/#things-to-try) shows one that does not):

```bash
curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/metadata?mode=terminology" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['codeSystem'])); [print(c['uri'], [v.get('code') for v in c.get('version', [])]) for c in d['codeSystem'] if c['uri'] in ('http://loinc.org', 'http://unitsofmeasure.org')]"
```

<!-- check-output dir=examples/terminology run='curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/metadata?mode=terminology" | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['"'"'codeSystem'"'"'])); [print(c['"'"'uri'"'"'], [v.get('"'"'code'"'"') for v in c.get('"'"'version'"'"', [])]) for c in d['"'"'codeSystem'"'"'] if c['"'"'uri'"'"'] in ('"'"'http://loinc.org'"'"', '"'"'http://unitsofmeasure.org'"'"')]"' live='^\d+$' live='\[.*\]' -->
```text
1304
http://loinc.org ['2.83', '2.77']
http://unitsofmeasure.org ['2.2']
```

tx.fhir.org listed 1,304 code systems in December 2026, LOINC in two versions. Which SNOMED CT editions and ICD-11 releases a server holds is in the same list; it is where this guide's version table comes from ([sources](../sources/)).

## $lookup: what does this code mean?

`$lookup` returns a code's display and, if you ask, its properties and designations. For a SNOMED CT concept, ask for its display and whether it is active:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://snomed.info/sct&code=46764007&property=inactive" \
  | python3 -m json.tool
```

<!-- check-output dir=examples/terminology run='curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://snomed.info/sct&code=46764007&property=inactive" | python3 -m json.tool' live='(?<="valueString": ")[^"]*' -->
```json
{
    "resourceType": "Parameters",
    "parameter": [
        {
            "name": "name",
            "valueString": "SNOMED CT International Edition"
        },
        {
            "name": "code",
            "valueCode": "46764007"
        },
        {
            "name": "system",
            "valueUri": "http://snomed.info/sct"
        },
        {
            "name": "version",
            "valueString": "http://snomed.info/sct/900000000000207008/version/20260701"
        },
        {
            "name": "display",
            "valueString": "Severe pre-eclampsia"
        },
        {
            "name": "property",
            "part": [
                {
                    "name": "code",
                    "valueCode": "inactive"
                },
                {
                    "name": "value",
                    "valueBoolean": false
                }
            ]
        }
    ]
}
```

Without `property` parameters, a server chooses what to return; tx.fhir.org returns everything it has, which for SNOMED CT includes every relationship and designation. Which properties exist depends on the code system: SNOMED CT has `parent`, `child`, `inactive`, `moduleId` and its attributes; LOINC has `COMPONENT`, `SYSTEM`, `SCALE_TYP`, `AnswerList` and the other LOINC fields ([Part 5](../loinc/)); ICD-11 has `classificationCode`, `parent`, `child` and `postcoordination`.

`parent` is how a server tells you where a code sits in the hierarchy. SNOMED CT's parents are relationships, outside the free Global Patient Set, so try it on the guide's teaching codes, which are invented, have made-up names and are not SNOMED CT ([How to use this guide](../#the-teaching-codes)), on the local server:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/CodeSystem/\$lookup?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&code=T-1213&property=parent" \
  | python3 -m json.tool
```

<!-- check-output dir=examples/terminology run='curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$lookup?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&code=T-1213&property=parent" | python3 -m json.tool' -->
```json
{
    "resourceType": "Parameters",
    "parameter": [
        {
            "name": "name",
            "valueString": "HealthDataGuidesTeachingCodes"
        },
        {
            "name": "version",
            "valueString": "1.0.0"
        },
        {
            "name": "display",
            "valueString": "Severe form of example disorder A"
        },
        {
            "name": "abstract",
            "valueBoolean": false
        },
        {
            "name": "property",
            "part": [
                {
                    "name": "code",
                    "valueCode": "parent"
                },
                {
                    "name": "value",
                    "valueCode": "T-1211"
                }
            ]
        }
    ]
}
```

`T-1213` *Severe form of example disorder A* has one parent, `T-1211` *Example disorder A*. A concept with two parents has two `parent` properties: try `T-1210`. (If you then look up its two parents, HAPI FHIR 9.0.0 returns no properties at all for the second, `T-1200`, although the stored code system holds them, December 2026.)

Use `$lookup` to show a display for a code, to check what a code means before you use it, and to explore a code system from software.

## $validate-code: is this code valid here?

`$validate-code` comes in two forms. Against a **code system**, it asks whether the code exists, and optionally whether a display is right for it:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/CodeSystem/\$validate-code?url=http://loinc.org&code=8480-6&display=Systolic%20blood%20pressure"
```

```json
{ "resourceType": "Parameters", "parameter": [
    { "name": "result", "valueBoolean": true },
    { "name": "system", "valueUri": "http://loinc.org" },
    { "name": "code", "valueCode": "8480-6" },
    { "name": "version", "valueString": "2.83" },
    { "name": "display", "valueString": "Systolic blood pressure" } ] }
```

Against a **value set**, it asks whether the code is in the value set. Is `LA33-6` *Yes* one of the answers in LOINC's answer list for pregnancy status, `LL4129-4` ([Part 5](../loinc/#answer-lists))?

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$validate-code" \
  --data-urlencode "url=http://loinc.org/vs/LL4129-4" \
  --data-urlencode "system=http://loinc.org" --data-urlencode "code=LA33-6" \
  | python3 -c "import json,sys; [print(p['name'], next((v for k, v in p.items() if k.startswith('value')), '(a resource)')) for p in json.load(sys.stdin)['parameter']]"
```

<!-- check-output dir=examples/terminology run='curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$validate-code" --data-urlencode "url=http://loinc.org/vs/LL4129-4" --data-urlencode "system=http://loinc.org" --data-urlencode "code=LA33-6" | python3 -c "import json,sys; [print(p['"'"'name'"'"'], next((v for k, v in p.items() if k.startswith('"'"'value'"'"')), '"'"'(a resource)'"'"')) for p in json.load(sys.stdin)['"'"'parameter'"'"']]"' live='(?<=^version ).*' live='(?<=^display ).*' live='(?<=\|)[0-9.]+' -->
```text
version 2.83
result False
system http://loinc.org
code LA33-6
display Yes
message The provided code 'http://loinc.org#LA33-6' is not in the value set 'http://loinc.org/vs/LL4129-4|2.83'
issues (a resource)
```

The one-liner prints each parameter's name and value; `issues` holds a resource, described below.

The answer to read is `result`. The other parameters explain it:

| Parameter | When you see it |
|---|---|
| `message` | Why the result is false, or a warning |
| `display` | The code's correct display, so you can show it or compare it |
| `inactive` | The code exists but is inactive ([Part 4](../snomed-ct-in-practice/#inactive-concepts)): `result` is true, with a warning |
| `normalized-code` | The code is valid but the server writes it differently, as with ICD-11 short codes and SNOMED CT expressions |
| `issues` | An `OperationOutcome` with each problem, classified, for software to act on |

Three behaviours to know about, all seen on tx.fhir.org:

- **A wrong display makes `result` false.** Sending `8480-6` with the display “Systolic BP” gives `result: false` and a message listing the valid displays, in every language the server has. The code is right; the display is not one the code system uses. Decide whether your application treats that as an error or a warning.
- **An unknown code system is not an error in the request.** Validating `8480-6` under `https://loinc.org` returns `result: false` with “A definition for CodeSystem 'https://loinc.org' could not be found”, and a parameter that names the unknown system: `x-caused-by-unknown-system` from `CodeSystem/$validate-code`, `x-unknown-system` from `ValueSet/$validate-code` (tx.fhir.org, December 2026; the HL7 Terminology Ecosystem IG uses the second name). It means “I cannot check this”, which may be a typo or a code system the server does not hold.
- **A value set the server does not hold can be sent in the request.** `POST` a `Parameters` resource with the value set in a `valueSet` parameter, and the `system` and `code` to check. The capstone validates all its records this way, without loading anything on the server ([Part 13](../capstone/#step-2-validate-coded-records)).

## $expand: which codes are in this value set?

`$expand` computes a value set's expansion ([Part 8](../value-set-design/#expansions)). LOINC's answer list for pregnancy status is a value set on any server that hosts LOINC:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$expand" \
  --data-urlencode "url=http://loinc.org/vs/LL4129-4" | python3 -m json.tool
```

```json
{
    "resourceType": "ValueSet",
    "url": "http://loinc.org/vs/LL4129-4",
    "version": "2.83",
    "status": "active",
    ...
    "expansion": {
        "timestamp": "2026-12-19T19:02:41.385Z",
        ...
        "parameter": [ { "name": "used-codesystem", "valueUri": "http://loinc.org|2.83" } ],
        "total": 3,
        "contains": [
            { "system": "http://loinc.org", "code": "LA15173-0", "display": "Pregnant" },
            { "system": "http://loinc.org", "code": "LA26683-5", "display": "Not pregnant" },
            { "system": "http://loinc.org", "code": "LA4489-6", "display": "Unknown" }
        ]
    }
}
```

Three ways to name the value set to expand:

- **By URL**, for a value set the server holds, as above.
- **As an implicit value set**, for SNOMED CT ECL (`http://snomed.info/sct?fhir_vs=ecl/<< 398254007`), SNOMED CT refsets (`…?fhir_vs=refset/723264001`), all of LOINC (`http://loinc.org/vs`) and similar patterns each code system defines.
- **In the request body**, with `POST` and a `valueSet` parameter, for your own value sets.

For a type-ahead search box, use `filter` with `count`: `$expand?url=…&filter=pree&count=10` returns the first ten matches as the user types. [Part 8](../value-set-design/#expansions) lists the other parameters.

## $translate: what is this code in another code system?

`$translate` looks a code up in a concept map. tx.fhir.org holds the maps defined in the FHIR specification, such as the one between FHIR's administrative gender codes and HL7 version 2's:

```bash
curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ConceptMap/\$translate?\
url=http://hl7.org/fhir/ConceptMap/cm-administrative-gender-v2&system=http://hl7.org/fhir/administrative-gender&code=female"
```

```json
{ "resourceType": "Parameters", "parameter": [
    { "name": "match", "part": [
        { "name": "concept", "valueCoding": { "system": "http://terminology.hl7.org/CodeSystem/v2-0001", "code": "F" } },
        { "name": "sourceConcept", "valueCoding": { "system": "http://hl7.org/fhir/administrative-gender", "code": "female" } },
        { "name": "equivalence", "valueCode": "equal" },
        { "name": "originMap", "valueCanonical": "http://hl7.org/fhir/ConceptMap/cm-administrative-gender-v2|4.0.1" },
        ... ] },
    { "name": "result", "valueBoolean": true } ] }
```

Each `match` gives the target code and the equivalence. For your own maps, the server needs to hold the ConceptMap: load it on a server you run, as [Part 11](../running-a-terminology-server/) does, and [Part 9](../mapping/#the-fhir-conceptmap) shows the result for the capstone's map. tx.fhir.org did not accept a ConceptMap sent in the request when tested, and does not expose SNOMED CT's ICD-10 map through `$translate`.

## $subsumes: is this a kind of that?

`$subsumes` compares two codes in the same code system ([Part 2](../core-ideas/#hierarchies-and-subsumption)). On the guide's invented teaching codes, on the local server:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-1214" \
  | python3 -m json.tool
```

<!-- check-output dir=examples/terminology run='curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-1214" | python3 -m json.tool' -->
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

The answer, `outcome`, is one of `equivalent`, `subsumes` (A is broader), `subsumed-by` (A is narrower) or `not-subsumed`. Here it is `subsumes`: in the teaching codes, `T-1211` *Example disorder A* subsumes `T-1214` *Example syndrome S*, through `T-1213` *Severe form of example disorder A*, two levels down. HAPI FHIR 9.0.0 answers `not-subsumed`, not `equivalent`, when both codes are the same (December 2026). On SNOMED CT the same operation needs a server that holds it, and an Affiliate Licence to use the answers ([Part 4](../snomed-ct-in-practice/#licensing)). For checking many codes against one parent, a value set (an `is-a` filter, or ECL for SNOMED CT) and `$validate-code` or a cached expansion are usually more efficient than one `$subsumes` call per code.

## Using operations from code

The examples' [`tx.py`](https://github.com/samhq/guides/tree/main/examples/terminology) is a small Python client for `$lookup`, `ValueSet/$validate-code` and `$expand`, using only the standard library. A few habits it shows:

- **Send `Accept: application/fhir+json`**, or you may get XML.
- **Separate “the answer is no” from “the request failed”.** A `$validate-code` that finds a code invalid returns HTTP 200 with `result: false`. A request the server cannot process returns an HTTP error with an `OperationOutcome`. Handle both.
- **Do not call the server once per record in a hot loop** if you can avoid it. Expand a value set once, cache the expansion with its versions, and check membership locally; call `$validate-code` for codes the cache does not settle and for display checks ([Part 11](../running-a-terminology-server/#offline-use-and-expansions-done-in-advance)).
- **Validate each distinct code once.** A thousand records usually hold a few dozen distinct codes. Validate those, and apply the answers to every record. A FHIR `batch` Bundle can carry many requests in one HTTP call: HAPI FHIR accepts one, while tx.fhir.org answered `Unknown path on this server` in December 2026.
- **Validate the whole CodeableConcept when a record has several codings.** `ValueSet/$validate-code` takes a `codeableConcept` parameter. A record that carries a local code and a LOINC code is valid if any coding is in the value set, and the answer says which codings could not be checked: tx.fhir.org reports “this coding was not checked. The CodeableConcept is still valid: another coding is in the value set”.
- **Send your own code system with the request.** A server that does not hold your local code system cannot check its codes: it answers `A definition for CodeSystem '…' could not be found`. The `tx-resource` parameter sends a CodeSystem, or a value set it depends on, along with a `POST`, for that request only. Sending the capstone's `local/codesystem.json` as `tx-resource` with a value set of clinic codes made tx.fhir.org answer `result: true` for `MR`, with its display. It is how validators check codes from an implementation guide's own code systems without loading them.
- **Record the version** the server reports with every answer you store.
- **Test on the server you will use.** Servers differ in text search, in default parameters, in which implicit value sets they support, and in how they write ICD-11 codes.

## Things to try

1. Validate `8480-6` under the system `https://loinc.org` (with an `s`): `curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$validate-code?url=https://loinc.org&code=8480-6"`.

   <details><summary>What you should see</summary>

   `result` false, with the message that the code system could not be found and the parameter `x-caused-by-unknown-system`. The code is fine; the system URI is wrong, and the server cannot check what it does not know. Treat this as “not checked”, not as “invalid code”.

   </details>

2. Page through an expansion: expand `<< 836382004` with `count=5` and `offset=5` (add `--data-urlencode "count=5" --data-urlencode "offset=5"` to the ECL command of [Part 4](../snomed-ct-in-practice/#the-expression-constraint-language)). What do `total` and the number of entries tell you?

   <details><summary>What you should see</summary>

   `total: 11  in this answer: 5`: five entries, the sixth to tenth. `total` is the size of the whole expansion; `count` and `offset` choose a page of it. Read every page before you treat an expansion as complete.

   </details>

## Sources

- HL7 FHIR R4, *Terminology Service* and the operations `CodeSystem/$lookup`, `CodeSystem/$validate-code`, `ValueSet/$validate-code`, `ValueSet/$expand`, `ConceptMap/$translate`, `CodeSystem/$subsumes` ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/terminology-service.html)).
- HL7, *FHIR Terminology Ecosystem IG*: server behaviour, `normalized-code`, unknown code systems ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/)).
- HL7, implicit value sets for SNOMED CT and LOINC ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html), [LOINC](https://terminology.hl7.org/LOINC.html)).
- Requests and responses from tx.fhir.org, December 2026, and from HAPI FHIR v9.0.0 with the guide's invented teaching codes, as shown on this page.

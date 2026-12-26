---
title: "SNOMED CT: the model"
description: "How SNOMED CT is built: identifiers, descriptions, relationships and the hierarchy, the concept model and its attributes, defined and primitive concepts, and post-coordinated expressions."
sidebar:
  order: 3
  label: "3. SNOMED CT: the model"
---

**SNOMED CT** is the most comprehensive clinical terminology in the world. It is owned and maintained by **SNOMED International**, a not-for-profit organisation whose members are countries. The International Edition, released monthly, has more than 360,000 concepts, covering clinical findings, procedures, body structures, organisms, substances, medicines and much more. Use SNOMED CT when you need to record clinical meaning in detail: diagnoses and problems, procedures, allergies, vaccines and medicines, findings, specimens and body sites.

This part explains how SNOMED CT is built. [Part 4](../snomed-ct-in-practice/) shows how to query it, how its releases are organised, and its licence.

In FHIR, SNOMED CT's system URI is `http://snomed.info/sct`.

## Three kinds of component

SNOMED CT is made of three kinds of **component**:

- **Concepts**: clinical meanings, each with a numeric identifier.
- **Descriptions**: the human-readable names of concepts.
- **Relationships**: links between concepts, which build the hierarchy and define each concept's meaning.

A fourth structure, **reference sets**, holds everything else: language preferences, subsets, maps to other code systems, and more ([Part 4](../snomed-ct-in-practice/#reference-sets)).

## Concepts and their identifiers

Every concept has a **SNOMED CT identifier** (SCTID), such as `398254007` for *Pre-eclampsia*. SNOMED International's specification says plainly that the number carries no meaning: you cannot tell anything about a concept from its digits. The number does have a structure, though, which tells you what kind of component it identifies and whether it was typed correctly:

| Part | Where | Meaning |
|---|---|---|
| Check digit | The last digit | Computed with the Verhoeff algorithm; catches typing and copy-paste errors |
| Partition identifier | The two digits before it | `00` concept, `01` description, `02` relationship (short format); `10`, `11`, `12` the same in long format |
| Namespace identifier | Seven digits before the partition, in long format only | The organisation that created the component, such as a national extension |
| Item identifier | Everything before that | A sequence number |

So `398254007` ends in `00` + `7`: a concept in short format, created by SNOMED International. `2231000221105`, a measles-rubella vaccine concept, ends in `10` + `5`: a concept in long format, created in namespace `1000221`. Concepts keep their identifiers when they move between **extensions** (content that a member country or an organisation adds in its own namespace; [Part 4](../snomed-ct-in-practice/#modules-extensions-editions-and-versions)) and the International Edition, which is why some long-format identifiers appear in the International Edition.

The check digit is useful in practice. Before you send a code to a server, check it locally. The examples folder's `sctid.py` does that for the identifiers you give it:

```python
import sys

# Verhoeff check, as used for SNOMED CT identifiers
D = [[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],
     [4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],
     [8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]]
P = [[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],
     [9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]]


def valid_sctid(sctid: str) -> bool:
    if not (sctid.isdigit() and 6 <= len(sctid) <= 18):
        return False
    c = 0
    for i, digit in enumerate(reversed(sctid)):
        c = D[c][P[i % 8][int(digit)]]
    return c == 0


def describe(sctid: str) -> str:
    partition = sctid[-3:-1]
    kind = {"0": "concept", "1": "description", "2": "relationship"}.get(partition[1], "unknown kind")
    if partition[0] == "0":
        return f"{kind}, short format"
    return f"{kind}, long format, namespace {sctid[-10:-3]}"


for s in sys.argv[1:]:
    print(s, valid_sctid(s), describe(s) if valid_sctid(s) else "")
```

From the root of the guides repository:

```bash
cd examples/terminology
python3 sctid.py 398254007 2231000221105 398254008
```

<!-- check-output dir=examples/terminology run="python3 sctid.py 398254007 2231000221105 398254008" -->
```text
398254007 True concept, short format
2231000221105 True concept, long format, namespace 1000221
398254008 False
```

A wrong last digit, as in `398254008`, fails the check. A valid check digit does not prove the concept exists, of course; only a terminology server or the release files can tell you that.

## Descriptions

Each concept has several **descriptions**, each with its own identifier:

- One **fully specified name** (FSN) per language, which is unique and unambiguous. It ends with a **semantic tag** in brackets that says which kind of concept it is: *Pre-eclampsia (disorder)*, *Measles (disorder)*, *Vaccine product containing only live attenuated Measles morbillivirus antigen (medicinal product)*. The FSN is for disambiguation, not for display.
- **Synonyms**: the other terms people use, such as spelling variants, abbreviations and older names. A common disorder can have a dozen or more in English.
- Optionally, a **text definition**.

Which synonym is shown is decided by a **language reference set**, one per language or dialect. In each, exactly one synonym is **preferred**, the **preferred term** (PT), and others are **acceptable**. That is how a British and an American spelling of the same term can both exist for one concept: each dialect prefers its own spelling. When a FHIR terminology server returns a `display`, it gives the preferred term for the requested language.

## Relationships and the hierarchy

**Relationships** link a source concept to a destination concept through a relationship type. The most important type is **is a** (`116680003`), which builds the hierarchy: a specific form of a disorder *is a* kind of the general disorder, which in turn *is a* kind of some broader group of disorders. A concept can have several parents, so the hierarchy is a **polyhierarchy**, not a tree: a syndrome can be a kind of one disorder and, at the same time, a kind of another.

Below the single root concept, `138875005 |SNOMED CT Concept|`, sit **19 top-level concepts**. Each names a hierarchy, and every concept belongs to at least one. SNOMED International's [Editorial Guide](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-editorial-guide/readme/concept-model-overview/root-and-top-level-concepts) lists all of them and what each holds.

The guide's teaching codes, which are invented, have made-up names and are not SNOMED CT ([How to use this guide](../#the-teaching-codes)), copy the idea on a small scale, with four top-level concepts:

| Top-level teaching code | What is under it |
|---|---|
| `T-1000` *Example findings* | *Example disorder A* and its kinds, *Example disorder B*, and the groups above them |
| `T-3000` *Example measurements* | *Example measurement M* |
| `T-4000` *Example qualifiers* | *Example value H*, a value for an attribute |
| `T-5000` *Example situations* | *Family history of example disorder A* |

The semantic tag usually tells you the hierarchy: `(disorder)` and `(finding)` are clinical findings, `(procedure)` is a procedure, `(medicinal product)` is a product.

## The concept model: defining meaning

Apart from *is a*, relationships use **attributes** to state what a concept means. A terminology server returns them as **properties** when you look a concept up. SNOMED CT's attributes are relationships, outside the free Global Patient Set ([Part 4](../snomed-ct-in-practice/#licensing)), so this lab uses the teaching codes, which have three invented attributes with made-up names. With the teaching codes loaded ([How to use this guide](../#the-teaching-codes)), look up `T-1211` *Example disorder A* on the local server, from `examples/terminology`:

```bash
curl -s -G -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$lookup" \
  --data-urlencode "system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes" \
  --data-urlencode "code=T-1211" \
  | python3 -c "import json,sys; d=json.load(sys.stdin)['parameter']; [print('display', p['valueString']) for p in d if p['name'] == 'display']; [print(p['part'][0]['valueCode'], next(v for k, v in p['part'][1].items() if k.startswith('value'))) for p in d if p['name'] == 'property']"
```

<!-- check-output dir=examples/terminology run='curl -s -G -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$lookup" --data-urlencode "system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes" --data-urlencode "code=T-1211" | python3 -c "import json,sys; d=json.load(sys.stdin)['"'"'parameter'"'"']; [print('"'"'display'"'"', p['"'"'valueString'"'"']) for p in d if p['"'"'name'"'"'] == '"'"'display'"'"']; [print(p['"'"'part'"'"'][0]['"'"'valueCode'"'"'], next(v for k, v in p['"'"'part'"'"'][1].items() if k.startswith('"'"'value'"'"'))) for p in d if p['"'"'name'"'"'] == '"'"'property'"'"']"' -->
```text
display Example disorder A
parent T-1210
child T-1212
child T-1213
exampleMeasurement T-3100
exampleValue T-4100
```

The first line is the display; each other line is a property code and its value:

- `parent` and `child`: the concepts directly above and below it in the hierarchy, `T-1210` *Example family F* above, and the mild and severe forms below. FHIR defines both as common concept properties that any code system can use; the code system's `hierarchyMeaning`, here `is-a`, says what the link means.
- `exampleMeasurement` and `exampleValue`: two invented **attributes**, each with a concept as its value. Look up `T-3100` and `T-4100` with the same command to read their displays, *Example measurement M* and *Example value H*.

Put together, the parent and attributes read like a definition: an example family F disorder, about measurement M, with value H. But look up `T-1230` *Example disorder B*: it has the same parent and the same two attribute values. So these attributes do not tell A from B. In the terms of the next section, both concepts are **primitive**: something that is not stated tells them apart. (HAPI FHIR 9.0.0 returns every property when the request names none, as here, and none for `property=*`, December 2026.)

SNOMED CT concepts are defined the same way, with SNOMED CT's own attributes, such as `363698007 |Finding site|` and `246075003 |Causative agent|`. A server that holds SNOMED CT returns a concept's parents, children and attribute values with `$lookup`; they are not in the free Global Patient Set, so this guide does not show them, and using them in a system of your own needs an Affiliate Licence ([Part 4](../snomed-ct-in-practice/#licensing)).

Some attributes take a **concrete value**, a number rather than a concept; SNOMED CT uses them for counts and strengths in the medicinal product model, such as how many active ingredients a vaccine product contains.

The **concept model** sets the rules: which attributes may be used in which hierarchy (an attribute's **domain**) and which values each may take (its **range**). *Causative agent* is used with clinical findings and its values are organisms or substances; *Has active ingredient* is used with products and its values are substances. SNOMED International publishes these rules in machine-readable form, the **Machine Readable Concept Model** (MRCM). The rules matter to you when you write queries over attributes ([Part 4](../snomed-ct-in-practice/#queries-over-attributes)) and when you build post-coordinated expressions.

Some attributes are **grouped**: a set of attribute-value pairs that belong together, such as the morphology and the site of the same lesion. Grouping stops a concept with two lesions from being read as having each morphology at each site.

### Defined and primitive concepts

A concept is **fully defined** when its attributes are enough to tell it apart from every other concept: anything with the same parents and attributes would be a subtype of it. Otherwise it is **primitive**: the attributes describe it, but something unstated also distinguishes it. Many concepts are primitive, often because the clinical meaning cannot be fully stated with the available attributes.

The difference matters because SNOMED CT is maintained with a **description logic classifier**. Authors write **stated** relationships; the classifier computes the full hierarchy, the **inferred** relationships, that the release distributes. Fully defined concepts are placed automatically under everything their definition implies. When a query or a value set depends on the hierarchy, it uses the inferred view.

## Post-coordinated expressions

Most SNOMED CT data uses single concept identifiers, which are **pre-coordinated expressions**. SNOMED CT also lets you combine concepts into **post-coordinated expressions**, using its **compositional grammar**. The SNOMED CT Starter Guide gives these examples, each more refined than the last:

```text
80146002 |Appendectomy|
80146002 |Appendectomy| : 260870009 |Priority| = 25876001 |Emergency|
161615003 |History of surgery| : 363589002 |Associated procedure| =
    (80146002 |Appendectomy| : 260870009 |Priority| = 25876001 |Emergency|)
```

After the colon come refinements, attribute = value, and values can themselves be refined, in brackets. The text between vertical bars is for people; a computer reads only the numbers. A refinement is only valid if the concept model allows that attribute in that hierarchy, with that kind of value.

Some terminology servers can check expressions. tx.fhir.org accepts the second expression above and returns it in a **normal form**, `80146002:{260870009=25876001}`, which is what you would store and compare:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$validate-code" \
  --data-urlencode "url=http://snomed.info/sct" \
  --data-urlencode "code=80146002 |Appendectomy| : 260870009 |Priority| = 25876001 |Emergency|"
```

The answer says `result: true`, with `normalized-code` `80146002:{260870009=25876001}`. Change the value to `7771000 |Left|`, which is not a priority, and the answer is `result: false`: the concept model does not allow *Left* as a value of *Priority*. The `message` just says “Unknown code”, but the same answer also has an `issues` parameter, an `OperationOutcome` whose text gives the exact reason: that the concept model does not allow `7771000 |Left|` as the value of `260870009 |Priority|`. Read `issues`, not just `message`; [Part 10](../terminology-server-operations/#validate-code-is-this-code-valid-here) comes back to it.

Post-coordination lets a small terminology express a huge range of meanings, but every system that receives an expression must be able to parse it, check it against the concept model, and compare it with other expressions. Many systems cannot. Unless a national standard or an implementation guide you follow requires post-coordination, record pre-coordinated concepts, and request new concepts from your national release centre (the body that manages SNOMED CT in a member country) when they are missing.

## Things to try

1. Run `sctid.py` on `398245007` (the digits 5 and 4 of pre-eclampsia's identifier swapped) and on `16740331000119109`: `python3 sctid.py 398245007 16740331000119109`, from `examples/terminology`. What does each result tell you?

   <details><summary>What you should see</summary>

   `398245007 False`: the Verhoeff algorithm catches swapped neighbouring digits, the most common typing error, so the code never reaches a server. `16740331000119109 True concept, long format, namespace 1000119`: a valid concept identifier from an extension, here the namespace of the United States edition, not from the International Edition's core.

   </details>

2. Which top-level hierarchy does `836382004` belong to? Look it up asking for its `semanticTag`: `curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup?system=http://snomed.info/sct&code=836382004&property=semanticTag"`.

   <details><summary>What you should see</summary>

   The semantic tag is `medicinal product`, and the display *Measles morbillivirus antigen-containing vaccine product*. It is a product, not a disorder or a procedure, so it belongs in a vaccine value set, while `14189004 |Measles|` is the disease ([Descriptions](#descriptions)).

   </details>

## Sources

- SNOMED International, *SNOMED CT Starter Guide*: SNOMED CT basics, logical model, concept model, expressions ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-starter-guide)).
- SNOMED International, *Release File Specification*, chapter 6, SNOMED CT identifiers: representation, partition identifier, check digit and example identifiers ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-release-file-specification/snomed-ct-identifiers)).
- SNOMED International, *Editorial Guide*, root and top-level concepts ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-editorial-guide/readme/concept-model-overview/root-and-top-level-concepts)).
- SNOMED International, *SNOMED CT Compositional Grammar* specification ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-compositional-grammar-specification/)).
- SNOMED International, *Machine Readable Concept Model* FAQ ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/authoring-user-guide/faqs/machine-readable-concept-model-mrcm)).
- SNOMED International, *What is SNOMED CT?* ([snomed.org](https://www.snomed.org/what-is-snomed-ct)).
- SNOMED CT International Edition, July 2026, through tx.fhir.org, including `$validate-code` of the two expressions and the number of the root's children (ECL `<! 138875005`), checked again on 26 December 2026.
- The guide's invented teaching codes (`examples/terminology/teaching-codes.tsv`), loaded into HAPI FHIR v9.0.0, December 2026; HL7 FHIR R4, *concept properties* `parent` and `child` ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/codesystem-concept-properties.html)).
- HL7, *Using SNOMED CT with HL7 standards* ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html)).

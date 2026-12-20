---
title: "SNOMED CT: the model"
description: "How SNOMED CT is built: concepts and their identifiers, descriptions, relationships, the concept model and its attributes, the 19 top-level hierarchies, defined and primitive concepts, and post-coordinated expressions."
sidebar:
  order: 3
  label: "3. SNOMED CT: the model"
---

**SNOMED CT** is the most comprehensive clinical terminology in the world. It is owned and maintained by **SNOMED International**, a not-for-profit organisation whose members are countries. The International Edition, released monthly, has more than 360,000 concepts, covering clinical findings, procedures, body structures, organisms, substances, medicines and much more. Use SNOMED CT when you need to record clinical meaning in detail: diagnoses and problems, procedures, allergies, vaccines and medicines, findings, specimens and body sites.

This chapter explains how SNOMED CT is built. [Part 4](../04-snomed-ct-in-practice/) shows how to query it, how its releases are organised, and its licence.

In FHIR, SNOMED CT's system URI is `http://snomed.info/sct`.

## Three kinds of component

SNOMED CT is made of three kinds of **component**:

- **Concepts**: clinical meanings, each with a numeric identifier.
- **Descriptions**: the human-readable names of concepts.
- **Relationships**: links between concepts, which build the hierarchy and define each concept's meaning.

A fourth structure, **reference sets**, holds everything else: language preferences, subsets, maps to other code systems, and more ([Part 4](../04-snomed-ct-in-practice/#reference-sets)).

## Concepts and their identifiers

Every concept has a **SNOMED CT identifier** (SCTID), such as `398254007` for *Pre-eclampsia*. SNOMED International's specification says plainly that the number carries no meaning: you cannot tell anything about a concept from its digits. The number does have a structure, though, which tells you what kind of component it identifies and whether it was typed correctly:

| Part | Where | Meaning |
|---|---|---|
| Check digit | The last digit | Computed with the Verhoeff algorithm; catches typing and copy-paste errors |
| Partition identifier | The two digits before it | `00` concept, `01` description, `02` relationship (short format); `10`, `11`, `12` the same in long format |
| Namespace identifier | Seven digits before the partition, in long format only | The organisation that created the component, such as a national extension |
| Item identifier | Everything before that | A sequence number |

So `398254007` ends in `00` + `7`: a concept in short format, created by SNOMED International. `2231000221105`, a measles-rubella vaccine concept, ends in `10` + `5`: a concept in long format, created in namespace `1000221`. Concepts keep their identifiers when they move between extensions and the International Edition, which is why some long-format identifiers appear in the International Edition.

The check digit is useful in practice. Before you send a code to a server, check it locally:

```python
# Verhoeff check, as used for SNOMED CT identifiers
D = [[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],
     [4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],
     [8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]]
P = [[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],
     [9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]]

def valid_sctid(sctid: str) -> bool:
    c = 0
    for i, digit in enumerate(reversed(sctid)):
        c = D[c][P[i % 8][int(digit)]]
    return c == 0

def describe(sctid: str) -> str:
    partition = sctid[-3:-1]
    kind = {"0": "concept", "1": "description", "2": "relationship"}[partition[1]]
    if partition[0] == "0":
        return f"{kind}, short format"
    return f"{kind}, long format, namespace {sctid[-10:-3]}"

for s in ["398254007", "2231000221105", "398254008"]:
    print(s, valid_sctid(s), describe(s) if valid_sctid(s) else "")
```

```text
398254007 True concept, short format
2231000221105 True concept, long format, namespace 1000221
398254008 False
```

A wrong last digit, as in `398254008`, fails the check. A valid check digit does not prove the concept exists, of course; only a terminology server or the release files can tell you that.

## Descriptions

Each concept has several **descriptions**, each with its own identifier:

- One **fully specified name** (FSN) per language, which is unique and unambiguous. It ends with a **semantic tag** in brackets that says which kind of concept it is: *Pre-eclampsia (disorder)*, *Measles (disorder)*, *Vaccine product containing only live attenuated Measles morbillivirus antigen (medicinal product)*. The FSN is for disambiguation, not for display.
- **Synonyms**: the other terms people use. *Pre-eclampsia* has twelve English synonyms, counting the preferred term, from *Preeclampsia* to *Toxaemia of pregnancy*.
- Optionally, a **text definition**.

Which synonym is shown is decided by a **language reference set**, one per language or dialect. In each, exactly one synonym is **preferred**, the **preferred term** (PT), and others are **acceptable**. That is how *Pre-eclamptic toxaemia* (British spelling) and *Pre-eclamptic toxemia* (American) can both exist for one concept: each dialect prefers its own spelling. When a FHIR terminology server returns a `display`, it gives the preferred term for the requested language.

## Relationships and the hierarchy

**Relationships** link a source concept to a destination concept through a relationship type. The most important type is **is a** (`116680003`), which builds the hierarchy: *Severe pre-eclampsia* is a *Pre-eclampsia*, which is a *Pregnancy-induced hypertension*. A concept can have several parents, so the hierarchy is a **polyhierarchy**, not a tree. *HELLP syndrome* is a kind of severe pre-eclampsia and also a kind of acquired thrombocytopenia.

Below the single root concept, `138875005 |SNOMED CT Concept|`, sit **19 top-level concepts**. Each names a hierarchy, and every concept belongs to at least one:

| Top-level concept | What is in it |
|---|---|
| `404684003 |Clinical finding|` | Disorders, diseases and findings: *Pre-eclampsia*, *Measles* |
| `71388002 |Procedure|` | Things done: *Appendectomy*, vaccination procedures |
| `363787002 |Observable entity|` | Things that can be observed or measured: *Systolic blood pressure* |
| `373873005 |Pharmaceutical / biologic product|` | Medicines and vaccines: *Measles-containing vaccine product* |
| `105590001 |Substance|` | Chemicals, active ingredients, allergens |
| `410607006 |Organism|` | Bacteria, viruses: *Measles morbillivirus* |
| `123037004 |Body structure|` | Anatomy and morphology |
| `123038009 |Specimen|` | Samples: *Serum specimen* |
| `243796009 |Situation with explicit context|` | Findings and procedures with context: family history, absence, things planned |
| `272379006 |Event|` | Occurrences such as accidents and outbreaks |
| `362981000 |Qualifier value|` | Values for attributes: *Left*, *Severe*, *Emergency* |
| `419891008 |Record artifact|` | Documents and record entries |
| `48176007 |Social context|` | Occupations, family relationships, ethnic groups |
| `308916002 |Environment or geographical location|` | Places and settings |
| `260787004 |Physical object|` | Devices and other objects |
| `78621006 |Physical force|` | Forces such as heat and radiation |
| `254291000 |Staging and scales|` | Assessment scales and staging systems |
| `370115009 |Special concept|` | Navigational and inactive-concept groupers |
| `900000000000441003 |SNOMED CT Model Component|` | Metadata: relationship types, reference sets, modules |

The semantic tag usually tells you the hierarchy: `(disorder)` and `(finding)` are clinical findings, `(procedure)` is a procedure, `(medicinal product)` is a product.

## The concept model: defining meaning

Apart from *is a*, relationships use **attributes** to state what a concept means. A terminology server returns them as properties when you look a concept up. Here is what SNOMED CT says about measles and pre-eclampsia (International Edition, July 2026):

| Concept | Attribute | Value |
|---|---|---|
| `14189004 |Measles|` | Is a | `74325003 |Disease caused by Morbillivirus|` |
| | Causative agent (`246075003`) | `52584002 |Measles morbillivirus|` |
| | Pathological process (`370135005`) | `441862004 |Infectious process|` |
| `398254007 |Pre-eclampsia|` | Is a | `48194001 |Pregnancy-induced hypertension|` |
| | Finding site (`363698007`) | `51840005 |Systemic circulatory system structure|` |
| | Interprets (`363714003`) | `75367002 |Blood pressure|` |
| | Has interpretation (`363713009`) | `35105006 |Increased|` |
| | Occurrence (`246454002`) | `1156670009 |Maternal pregnancy period|` |
| | Due to (`42752001`) | `77386006 |Pregnancy|` |
| `871766009 |Live attenuated Measles morbillivirus antigen only vaccine product|` | Has active ingredient (`127489000`) | `841000221106 |Live attenuated Measles morbillivirus antigen|` |
| | Plays role (`766939001`) | `318331000221102 |Active immunity stimulant role|` |
| | Count of base of active ingredient (`1142139005`) | `1` |

Read the pre-eclampsia rows as a sentence: *a pregnancy-induced hypertension, in which blood pressure is interpreted as increased, in the systemic circulation, during pregnancy, due to pregnancy*. That is a formal definition a computer can use. (These rows are quoted to explain the model. Relationships are not in the free Global Patient Set, so using them in a system of your own needs an Affiliate Licence: [Part 4](../04-snomed-ct-in-practice/#licensing).) The last row of the vaccine shows a **concrete value**, a number rather than a concept; SNOMED CT uses them for counts and strengths in the medicinal product model.

The **concept model** sets the rules: which attributes may be used in which hierarchy (an attribute's **domain**) and which values each may take (its **range**). *Causative agent* is used with clinical findings and its values are organisms or substances; *Has active ingredient* is used with products and its values are substances. SNOMED International publishes these rules in machine-readable form, the **Machine Readable Concept Model** (MRCM). The rules matter to you when you write queries over attributes ([Part 4](../04-snomed-ct-in-practice/#queries-over-attributes)) and when you build post-coordinated expressions.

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

The answer says `result: true`, with `normalized-code` `80146002:{260870009=25876001}`. Change the value to `7771000 |Left|`, which is not a priority, and the answer is `result: false`: the concept model does not allow *Left* as a value of *Priority*. (The server's message just says “Unknown code”, which is less helpful than it could be.)

Post-coordination lets a small terminology express a huge range of meanings, but every system that receives an expression must be able to parse it, check it against the concept model, and compare it with other expressions. Many systems cannot. Unless a national standard or an implementation guide you follow requires post-coordination, record pre-coordinated concepts, and request new concepts from your national release centre when they are missing.

## Sources

- SNOMED International, *SNOMED CT Starter Guide*: SNOMED CT basics, logical model, concept model, expressions ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-starter-guide)).
- SNOMED International, *Release File Specification*, chapter 6, SNOMED CT identifiers: representation, partition identifier, check digit and example identifiers ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-release-file-specification/snomed-ct-identifiers)).
- SNOMED International, *Editorial Guide*, root and top-level concepts ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-editorial-guide/readme/concept-model-overview/root-and-top-level-concepts)).
- SNOMED International, *SNOMED CT Compositional Grammar* specification ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-compositional-grammar-specification/)).
- SNOMED International, *Machine Readable Concept Model* FAQ ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/authoring-user-guide/faqs/machine-readable-concept-model-mrcm)).
- SNOMED International, *What is SNOMED CT?* ([snomed.org](https://www.snomed.org/what-is-snomed-ct)).
- SNOMED CT International Edition, July 2026, through tx.fhir.org, including `$validate-code` of the two expressions: the 19 children of `138875005` (ECL `<! 138875005`), and `$lookup` of `14189004`, `398254007`, `871766009`, `95605009`.
- HL7, *Using SNOMED CT with HL7 standards* ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html)).

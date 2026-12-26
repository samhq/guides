---
title: "SNOMED CT in practice"
description: "Working with SNOMED CT: ECL queries, reference sets, inactive concepts, editions and versions, searching, and its licence, including what it means for low- and middle-income countries."
sidebar:
  order: 4
  label: "4. SNOMED CT in practice"
---

[Part 3](../snomed-ct-the-model/) explained how SNOMED CT is built. This part is about using it: selecting sets of concepts with ECL, reference sets, inactive concepts, editions and versions, searching, and the licence.

## The Expression Constraint Language

The **Expression Constraint Language** (ECL) is SNOMED CT's query language. An ECL expression selects a set of concepts, and it is the standard way to define an intensional SNOMED CT value set ([Part 8](../value-set-design/)). The current version is ECL 2.3.

Every example below was run on tx.fhir.org against the July 2026 International Edition. A FHIR terminology server accepts ECL inside an **implicit value set** URL, `http://snomed.info/sct?fhir_vs=ecl/` followed by the expression:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$expand" \
  --data-urlencode "url=http://snomed.info/sct?fhir_vs=ecl/<< 398254007" \
  | python3 -c "import json,sys; e=json.load(sys.stdin)['expansion']; print('total:', e.get('total'), ' in this answer:', len(e.get('contains', []))); [print('edition:', p['valueUri'].split('|')[1]) for p in e.get('parameter', []) if p['name'] == 'used-codesystem']"
```

<!-- check-output dir=examples/terminology run='curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$expand" --data-urlencode "url=http://snomed.info/sct?fhir_vs=ecl/<< 398254007" | python3 -c "import json,sys; e=json.load(sys.stdin)['"'"'expansion'"'"']; print('"'"'total:'"'"', e.get('"'"'total'"'"'), '"'"' in this answer:'"'"', len(e.get('"'"'contains'"'"', []))); [print('"'"'edition:'"'"', p['"'"'valueUri'"'"'].split('"'"'|'"'"')[1]) for p in e.get('"'"'parameter'"'"', []) if p['"'"'name'"'"'] == '"'"'used-codesystem'"'"']"' live='(?<=total: )\d+' live='(?<=in this answer: )\d+' live='(?<=version/)\d+' -->
```text
total: 8  in this answer: 8
edition: http://snomed.info/sct/900000000000207008/version/20260701
```

The first line gives the total, pre-eclampsia itself and its seven subtypes, and the number of codes in this answer, which is smaller when you ask for one page (`count`). The second is the SNOMED CT edition and version that answered. The command prints only these, not the codes: the guide does not list the results of hierarchy queries, because the hierarchy is not part of the free Global Patient Set (see [Licensing](#licensing), and [Following this guide's labs](#following-this-guides-labs) on whether you may run them).

`--data-urlencode` takes care of the spaces and symbols in the expression. Change the ECL after `ecl/` to try the other examples. Terms between vertical bars, such as `<< 398254007 |Pre-eclampsia|`, are allowed in ECL and make it readable, but tx.fhir.org does not accept them in this URL: it answers `ValueSet not found`, which does not point to the cause. **Remove everything between bars, bars included, before you paste an example**; the examples below give the line to paste where they show terms. (tx.fhir.org does accept terms when the value set is sent in a request body, as the capstone does.)

### Hierarchy operators

| ECL | Means | Example result |
|---|---|---|
| `398254007` | The concept itself | 1 concept |
| `< 398254007` | Its descendants (subtypes), not itself | 7 concepts |
| `<< 398254007` | Itself and its descendants | 8 concepts |
| `<! 398254007` | Its children only | 4 concepts |
| `> 398254007` | Its ancestors | Every concept above it, up to the root |
| `>> 398254007` | Itself and its ancestors | 20 concepts |
| `>! 398254007` | Its parents only | 1 concept |
| `<! 138875005` | The root's children | 19 concepts, the top-level concepts of [Part 3](../snomed-ct-the-model/#relationships-and-the-hierarchy) |

`<<` is the one you will use most. A value set for a condition almost always means “this concept and every kind of it”. For that common case FHIR also defines a shorter implicit value set without ECL, `http://snomed.info/sct?fhir_vs=isa/398254007`, which gives the same 8 concepts.

### Combining sets

`AND`, `OR` and `MINUS` combine expressions. Live attenuated measles vaccines are the measles-containing vaccines that are also live attenuated virus vaccines:

```text
<< 836382004 |Measles morbillivirus antigen-containing vaccine product|
  AND << 1254676002 |Live attenuated virus antigen-containing vaccine product|
```

To paste: `<< 836382004 AND << 1254676002`. That gives four concepts.

### Queries over attributes

A **refinement**, after a colon, selects concepts by their attributes. All clinical findings caused by the measles virus:

```text
< 404684003 |Clinical finding| : 246075003 |Causative agent| = 52584002 |Measles morbillivirus|
```

To paste: `< 404684003 : 246075003 = 52584002`. This returns 16 concepts.

Attribute queries are powerful, and they are also where most ECL mistakes happen. Compare two ways to ask for measles-containing vaccines:

| ECL | Concepts |
|---|---|
| `<< 836382004` (by hierarchy) | 11 |
| `< 787859002 |Vaccine product| : 127489000 |Has active ingredient| = 120997001 |Measles morbillivirus Ag|` | 7 |
| `< 787859002 : 127489000 = << 120997001` | 11 |

The second query finds 7 of the 11. An attribute value written without `<<` matches only concepts whose attribute has exactly that value, not a more specific concept below it. Adding `<<` before the attribute value, as in the third query, gives all 11. The lesson: use `<<` on attribute values unless you really mean one exact value, and always check an attribute query against a hierarchy query, or against the concepts you expect.

### More operators

A few more parts of ECL that you will meet:

- **Dotted attributes** follow an attribute from a concept: `14189004 |Measles| . 246075003 |Causative agent|` returns the values of that attribute for measles: 1 concept on tx.fhir.org in December 2026.
- **Member of**, `^`, selects the members of a reference set: `^ 723264001 |Lateralizable body structure reference set|`. That refset is large: tx.fhir.org refuses to expand more than 10,000 codes, so add `--data-urlencode "count=10"` to the command to ask for the first ten. The answer then says `total: None  in this answer: 10`: for this expansion the server reports no total.
- **Filters**, in double braces, restrict by description, module and more: `<< 398254007 {{ term = "sev" }}` returns the pre-eclampsia concepts that have a description with a word starting *sev*: 1 concept on tx.fhir.org in December 2026. By default the term filter matches the start of words, in any order, across all of a concept's descriptions in the server's language, not just the preferred term.
- **Cardinality** and **groups** constrain how many times an attribute appears, and whether attributes share a group: `[1..1]`, `{ … }`.

The full specification has many more examples. ECL is precise, so read it carefully before you use a feature you have not tested.

## Reference sets

A **reference set** (refset) is a list of components with extra data attached. SNOMED CT uses refsets for almost everything beyond concepts, descriptions and relationships. The International Edition on tx.fhir.org lists 27 of them, which fall into a few kinds:

| Kind | What it holds | Examples |
|---|---|---|
| Simple | A subset of concepts, for a purpose | *Lateralizable body structure reference set* |
| Language | For each description, whether it is preferred or acceptable in a language or dialect | *GB English*, *US English* |
| Map | Links from concepts to codes in another system | *SNOMED CT to ICD-10 extended map*, *SNOMED CT to ICD-O simple map* |
| Association | Links from inactive concepts to active ones | *REPLACED BY*, *SAME AS*, *POSSIBLY EQUIVALENT TO* |
| Concept model | The machine-readable concept model rules | *MRCM domain international reference set* |
| Metadata | Module dependencies, descriptor of each refset | *Module dependency* |

You can see the list yourself: `GET https://tx.fhir.org/r4/ValueSet/$expand?url=http://snomed.info/sct?fhir_vs=refset`. Simple refsets also work as value sets: `http://snomed.info/sct?fhir_vs=refset/723264001` is the lateralizable body structures. Countries and projects publish their own refsets, for example a national list of problems for primary care. Using a published refset is often better than writing your own value set.

## Inactive concepts

SNOMED CT never deletes concepts. When one turns out to be ambiguous, duplicated or wrong, it is made **inactive**, and stays in the release so old records still make sense. An **inactivation reason** says why, and **association** refsets point to the active concepts to use instead. For example, `309794002 |Finding of body product|` was inactivated in the July 2026 release. A terminology server still recognises it, and warns:

```json
{ "name": "result", "valueBoolean": true },
{ "name": "inactive", "valueBoolean": true },
{ "name": "message", "valueString": "The concept '309794002' has a status of inactive and its use should be reviewed" }
```

So: keep inactive codes in old data, never use them for new data, and use the associations to update forms and value sets. A server exposes each association reference set as an implicit concept map, `http://snomed.info/sct?fhir_cm=` followed by the refset's id, and `$translate` follows it. For `309794002`, ask the *ALTERNATIVE* association (`900000000000530003`):

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ConceptMap/\$translate" \
  --data-urlencode "url=http://snomed.info/sct?fhir_cm=900000000000530003" \
  --data-urlencode "system=http://snomed.info/sct" --data-urlencode "code=309794002" \
  --data-urlencode "target=http://snomed.info/sct" | python3 -m json.tool
```

The answer has one `match`, with an active concept to use instead and the equivalence `inexact`. (Run it to see which: associations are reference sets, outside the free Global Patient Set, so the guide does not print the result.) Asking the *REPLACED BY* map (`900000000000526001`) for the same concept gives `No translations found`: which kinds of association a concept has depends on why it was inactivated, so try the kinds in turn, and keep a person in the loop, because *alternative* and *possibly equivalent* are suggestions, not replacements. The association refsets are in the refset listing above.

By default, ECL results contain only active concepts. ECL 2.x can bring inactive ones in on purpose, with **history supplements**: `<< 398254007 {{ +HISTORY-MIN }}` gives 14 concepts on tx.fhir.org instead of 8, adding the inactive concepts associated with the results. That is what you want when you query old data, coded before a concept was inactivated. A value set that lists codes one by one can still contain inactive ones, and servers differ in whether `$expand` returns them ([Part 8](../value-set-design/#expansions)).

## Modules, extensions, editions and versions

SNOMED CT content is organised into **modules**. The International Edition's clinical content is in the *SNOMED CT core* module, `900000000000207008` (the other modules hold, mainly, the metadata that describes SNOMED CT itself, in the model component module, and content such as the ICD-10 map and the LOINC collaboration content). Members and other organisations add content in modules under their own namespace. That content is called an **extension**: national concepts, national drug products, translations into other languages, national refsets.

An **edition** is a module plus everything it depends on. A national edition, such as the UK edition, is the International Edition plus the national extension. Each edition is identified by its module, and each release of it by a date. In FHIR the **version** of SNOMED CT is a URI that combines them:

```text
http://snomed.info/sct/[module]/version/[YYYYMMDD]

http://snomed.info/sct/900000000000207008/version/20260701    International Edition, July 2026
http://snomed.info/sct/83821000000107/version/20261021        UK edition, 21 October 2026
http://snomed.info/sct/11000146104/version/20260930           Netherlands edition, 30 September 2026
```

tx.fhir.org hosts all three, among others. Ask for an edition with the `system-version` parameter of `$expand`. Expanding `<< 398254007` in the UK edition (21 October 2026) also gives 8 concepts. An edition's displays can differ from the International Edition's, because each edition's language reference set chooses its preferred terms.

Some things to know about versions:

- **The International Edition is released every month.** National editions follow their own schedules, often twice a year.
- **A version is a whole snapshot.** You cannot mix concepts from two versions in one expansion.
- **Releases are distributed as RF2 files**, tab-separated files of concepts, descriptions, relationships and refsets, as a *snapshot* (the current state) and a *full* release (all history); some releases, such as Australia's national edition, also include a *delta* (the changes since the previous release). Members distribute them through SNOMED International's **Member Licensing and Distribution Service** (MLDS) or a national release centre.
- **Within the International Edition, a concept's code never changes meaning.** Its descriptions, relationships and active status can change.

## Searching SNOMED CT

To find a concept by hand, use a browser:

- The **SNOMED International SNOMED CT Browser**, at [browser.ihtsdotools.org](https://browser.ihtsdotools.org/), shows the International Edition and several national editions. For each concept it shows the descriptions, the stated and inferred relationships, the hierarchy, refset memberships and maps, including the map to ICD-10. It is the best way to learn SNOMED CT. Use it in a browser: it is a reference tool, not an API for software. SNOMED International offers it to anyone for reference purposes under its own licence agreement, which you accept on the landing page, and says its interface and APIs are not for production systems.
- **National browsers**, run by member countries for their editions.

To search from software, use a terminology server's `$expand` with a text `filter`, inside an ECL that limits the hierarchy. Search for “preeclampsia” among clinical findings:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$expand" \
  --data-urlencode "url=http://snomed.info/sct?fhir_vs=ecl/< 404684003" \
  --data-urlencode "filter=preeclampsia" --data-urlencode "count=10"
```

On tx.fhir.org in December 2026 this finds 1 concept; the same search for `pre-eclampsia`, with the hyphen, finds 14. How a server splits text into words decides what a search finds. Restricting the hierarchy matters: without it, a search for “measles” returns vaccines, organisms, antibody tests and disorders all mixed together. Text matching differs between servers, so test your searches on the server you will use.

## Licensing

:::note[The short version]
- **Codes and their names are free everywhere**, through the Global Patient Set: you may store, exchange, display and validate SNOMED CT codes without a licence.
- **Using the hierarchy needs an Affiliate Licence**: value sets by rule, subsumption, ECL, decision support or analytics by hierarchy, and synonyms, reference sets and maps.
- **The Affiliate Licence is free** in member countries and low-income countries, and costs money elsewhere.
:::

SNOMED CT is owned by SNOMED International and is not free for everyone. The rules depend on where it is used.

**In member countries**, SNOMED CT is free. SNOMED International had 55 members in December 2026, including Australia, Canada, India, Indonesia, Malaysia, the Philippines, Thailand, the United Kingdom, the United States, most of Europe, and recent members such as South Africa and Costa Rica. Users still need an **Affiliate Licence**, which is free and issued through MLDS or the national release centre. A vendor holding a licence can give its customers a sublicence.

**In non-member countries**, users need an Affiliate Licence from SNOMED International, renewed every year, and fees may apply. The fees depend on the country's World Bank income group and on the use. The published annual fees, per hospital or institution, per data processing system, are:

| Territory band | World Bank income group | Hospital or institution | Practice |
|---|---|---|---|
| A | High income | USD 1,954 | USD 652 |
| B | Upper-middle income | USD 1,303 | USD 652 |
| C | Lower-middle income | USD 652 | USD 652 |
| Low income | Low income | Free (licence and registration still needed) | Free (licence and registration still needed) |

Mobile apps and web applications need separate permission and fees, arranged with SNOMED International. **Qualifying research** is free in any country, on application to SNOMED International, and SNOMED International considers applications from not-for-profit organisations working non-commercially in poorer countries. Every licence holder also files an annual statement of how SNOMED CT is used.

**The Global Patient Set** (GPS) changes the picture for many countries. Since March 2026, the GPS includes every concept identifier in the International Edition, with its fully specified name, its international English preferred term and its active status, under a Creative Commons Attribution-NoDerivatives 4.0 licence. Anyone, anywhere, can use it without an Affiliate Licence to receive, store, exchange, display and validate SNOMED CT codes. What the GPS does **not** include, and does not permit, is the structure: the hierarchy, relationships, synonyms, refsets and maps. SNOMED International's GPS guide lists what needs a full licence: using *is a* hierarchies, subsumption, value sets built by hierarchy, logical definitions, and terminology-driven decision support or analytics.

### What this means for low- and middle-income countries

- **Low-income countries** can use the full SNOMED CT free of charge, after registering for a licence.
- **Lower-middle-income countries** that are not members, such as Bangladesh, Pakistan, Kenya or Nigeria (none of them members in December 2026, all lower-middle income in the World Bank's classification), face fees per hospital and per system that add up quickly across a national programme. Many choose to become members instead; the membership fee is based on the country's gross national income, and it makes use free for everyone in the country.
- **Without a licence**, you can still exchange and store SNOMED CT codes using the GPS, for example to receive patient summaries from member countries or to report to an international programme. But you cannot build value sets with ECL, test subsumption or drive decision support from the hierarchy, which is much of what makes SNOMED CT valuable.
- **Licensing follows use, not the server.** Expanding a value set on a public server hosted in a member country does not make a production system in a non-member country licensed. This guide uses tx.fhir.org for learning; check your licence before you use SNOMED CT in a real system.

### Working with the Global Patient Set alone

For a system in a country without a licence, the GPS is the legal route, so it is worth knowing how to use it:

- **Get it from SNOMED International.** The download is on [snomed.org/gps](https://www.snomed.org/gps), behind a short registration form (name, organisation, country, and the target language if you plan to translate). It holds every concept identifier in the International Edition with its fully specified name, its international English preferred term and whether it is active, and nothing else. This guide has not downloaded it, because of the registration step; the description here is from SNOMED International's pages, read on 25 December 2026.
- **Use it as a flat list.** Load it into your system, or into a terminology server as a code system with no hierarchy, and you can check that a received code exists and is active, show its preferred term, and store it. The labs in this guide that only look a code up or validate that it exists stay within what the GPS gives you.
- **Store the GPS release with each code.** SNOMED International's implementation guide advises storing the GPS version alongside the identifiers you keep, so that you know later which release a code was checked against.
- **Know what it cannot do.** It cannot answer "is this a kind of pre-eclampsia?", expand `<< 398254007`, show synonyms, or drive decision support or analytics from the hierarchy. A national programme that needs those needs a licence, or membership ([What this means for low- and middle-income countries](#what-this-means-for-low--and-middle-income-countries)).
- **Do not redistribute changed copies.** The GPS is licensed CC BY-ND 4.0: you may not distribute a modified version without SNOMED International's approval. SNOMED International also provides tools that cut the GPS into smaller lists for a purpose; check with it (gps@snomed.org) before you publish one.

### Following this guide's labs

A few labs in this guide ask tx.fhir.org to use SNOMED CT's hierarchy: the ECL examples on this page, the expansion in [Part 8](../value-set-design/#expansions), the paging exercise in [Part 10](../terminology-server-operations/#things-to-try), the type-ahead search and the run with the server's expansion in [Part 12](../terminology-in-practice/#forms-capturing-codes-at-the-source), and the capstone's SNOMED CT rules ([Part 13](../capstone/)). The pages print only counts and the edition. Hierarchy, subsumption and attributes are taught on the guide's invented teaching codes, on your own server ([How to use this guide](../#the-teaching-codes)). Be clear about what the labs on tx.fhir.org mean:

- **tx.fhir.org gives you no licence** to the content it serves. Its terms cover the service, not SNOMED CT.
- **SNOMED International publishes no exemption for learning or evaluation.** Its [fee exemptions](https://www.snomed.org/fee-exemptions) page (checked 24 December 2026) lists low-income countries, development licences, qualifying research projects, and humanitarian or charitable uses, most of them by application. This guide cannot tell you that following its labs is covered in your country.
- **In a member country or a low-income country**, register for the free Affiliate Licence (through MLDS or your national release centre), and the labs are covered by it.
- **Elsewhere**, explore the hierarchy in SNOMED International's own [SNOMED CT Browser](https://browser.ihtsdotools.org/), which is offered for reference use under its own terms, and read the labs' commands and the sizes of their results on these pages. If you need more, ask SNOMED International.

The labs that use only codes and their names (looking a code up, validating that a code exists) stay within the Global Patient Set, and the teaching-code labs use no SNOMED CT content at all.

Licence terms change. Read the current Affiliate Licence and fee schedule on [snomed.org](https://www.snomed.org/licensing), and talk to SNOMED International or your national release centre before you decide.

## Things to try

1. How many concepts does `<< 46764007` give (the concept `46764007 |Severe pre-eclampsia|` and every concept below it)? Paste it after `ecl/` in the first command of this part.

   <details><summary>What you should see</summary>

   `total: 3`, in the July 2026 edition. (The guide gives the size, not the list, for the licence reason in [Licensing](#licensing).)

   </details>

2. Find the SNOMED CT concept for the disease measles, as opposed to the vaccine or the virus. Search only diseases, with the hierarchy `<< 64572001` (*Disease*) and the text filter `measles`, as in [Searching SNOMED CT](#searching-snomed-ct).

   <details><summary>What you should see</summary>

   22 concepts, in the July 2026 edition. The disease itself is `14189004 |Measles|`: look it up with `property=semanticTag`, as in [Part 3](../snomed-ct-the-model/#things-to-try), and its tag is `disorder`. Restricting the hierarchy is what keeps vaccines and laboratory tests out of the answer.

   </details>

## Sources

- SNOMED International, *Expression Constraint Language – Specification and Guide*, ECL v2.3 ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-expression-constraint-language/)).
- HL7, *Using SNOMED CT with HL7 standards*: version URIs and implicit value sets ([terminology.hl7.org](https://terminology.hl7.org/SNOMEDCT.html)).
- SNOMED International, *Release File Specification* and glossary: modules, editions, extensions, reference sets ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-release-file-specification)).
- SNOMED International, *SNOMED CT Browser* user guide ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/snomed-ct-browser-guide)).
- SNOMED International, *Licensing* and fee table ([snomed.org/licensing](https://www.snomed.org/licensing)), *Fee exemptions* ([snomed.org](https://www.snomed.org/fee-exemptions)), *Members* ([snomed.org/members](https://www.snomed.org/members)), and the SNOMED International help centre article on which licence you need ([ihtsdo.freshdesk.com](https://ihtsdo.freshdesk.com/support/solutions/articles/4000217735-what-license-do-i-need-in-order-to-use-snomed-ct-and-where-do-i-get-it-)).
- SNOMED International, *SNOMED International significantly expands the scope of the Global Patient Set*, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)), and the *Implementation Guide for the Global Patient Set*, technical application ([docs.snomed.org](https://docs.snomed.org/implementation-guides/gps-implementation-guide/technical-application)).
- World Bank country income classifications, used for SNOMED CT territory bands ([datahelpdesk.worldbank.org](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups)).
- SNOMED CT International Edition (July 2026), UK edition (21 October 2026) and their reference sets, queried on tx.fhir.org in December 2026.

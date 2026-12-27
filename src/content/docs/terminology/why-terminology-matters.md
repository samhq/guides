---
title: "Why terminology matters"
description: "The same clinical fact can be written many ways. Why systems need one agreed code for it, and what goes wrong in data exchange, decision support and indicators when the code is missing or wrong."
sidebar:
  order: 1
  label: "1. Why terminology matters"
---

A nurse gives a 9-month-old child a dose of measles-rubella vaccine. That one fact can end up in a computer in many forms:

| How it was recorded | Where you might see it |
|---|---|
| `Measles-Rubella (MR) vaccine` | Free text in a register, typed by the nurse |
| `MR` | A clinic's own list of vaccine codes |
| `04` *M/R* | CVX, the vaccine code list of the US CDC, common in FHIR examples |
| `J07BD53` *measles, combinations with rubella, live attenuated* | ATC, WHO's classification of medicines |
| `XM21H2` *Measles, combinations with rubella, live attenuated* | ICD-11, as used in the WHO SMART Guidelines for immunisation |
| `2231000221105` *Live attenuated Measles morbillivirus and Rubella virus antigens only vaccine product* | SNOMED CT |

A person reads all six and sees the same thing. A computer sees six unrelated strings. Unless someone has told it that they mean the same, it cannot count them together, check them against a rule, or pass them on to another system that understands them.

**Clinical terminology** is the discipline of giving each clinical meaning an agreed, stable code, so that computers can treat the same meaning the same way. This guide is about the code systems that provide those codes, and about the everyday work of choosing, checking, grouping and translating codes.

## Free text is not enough

Free text is how clinicians think and write, and it should stay in the record. But it fails as the only representation of data that software has to act on:

- **Spelling and wording vary.** “Pre-eclampsia”, “preeclampsia”, “pre eclampsia”, abbreviations such as “PE” and “PET”, and older names for the same condition all appear in real records. A clinical terminology gives the condition one code, `398254007 |Pre-eclampsia|` in SNOMED CT, and records the different wordings as names of that one concept, so software can treat them as the same thing.
- **Abbreviations collide.** “PE” is pre-eclampsia on an antenatal ward and pulmonary embolism in an emergency department.
- **Language changes.** A national system may hold Bangla, French and English text for the same diagnosis.
- **Software cannot reason over text.** It cannot know that *severe pre-eclampsia* is a kind of *pre-eclampsia*, or that MMR vaccine contains measles antigen. Codes in a good terminology carry exactly that knowledge.

## What goes wrong when codes are wrong

Bad coding rarely fails loudly. Systems keep running; they just quietly give wrong answers. Three examples, all from the running topics of this site's guides:

**Exchange.** A clinic sends an immunisation record to the national registry with `vaccineCode` set to its own code `MR`, under the clinic's own system URI. The registry does not know that code system. It may reject the record, store it as “unknown vaccine”, or store it and never use it. The dose happened; the national record says it did not.

**Decision support.** The WHO SMART Guidelines logic for measles decides whether a child is due for a dose by counting earlier doses whose vaccine code (the `vaccineCode` element of a FHIR `Immunization` record) is in the value set *Measles-containing vaccines*, a named list of the codes that count ([Part 8](../value-set-design/)). If the clinic's code is not in that value set, the logic sees no doses, and recommends MCV1 (the first dose of measles-containing vaccine) to a child who has already had two. The [WHO SMART Guidelines guide](../../smart/capstone/#things-to-try) has you break the codes on purpose and watch exactly this happen.

**Indicators.** The [DHIS2 guide's capstone](../../dhis2/capstone/) computes *measles doses given* from FHIR records, counting doses whose vaccine code is in a value set. Every dose recorded under a code missing from that value set is silently missing from the monthly report, and from the national coverage figure built on it. Coverage looks low; the problem is not in the clinic, it is in the codes.

## Codes that look right but are not

Even with a standard code system, small errors break meaning. You will see each of these again later in the guide:

- **The right code under the wrong system.** `8480-6` is *Systolic blood pressure* in LOINC only if `Coding.system` is exactly `http://loinc.org`. Ask a terminology server to check it under `https://loinc.org` and it replies that it has no such code system. One letter, `s`, made the code meaningless.
- **The right system, the wrong kind of concept.** `14189004 |Measles|` is a real SNOMED CT code, but it means the disease. Put it in `Immunization.vaccineCode` and the record says the child was vaccinated with measles.
- **A display that contradicts the code.** A record says `836382004` with the display “MMR vaccine”. The code actually means *any* measles-containing vaccine. Which did the sender mean? A terminology server will flag the mismatch; many systems never ask one.
- **A code from another version.** Code systems change. New codes appear; old ones are retired or change meaning. A value set built from last year's release may miss this year's codes ([Part 8](../value-set-design/#versioning-and-pinning)).
- **A classification code used for clinical detail.** ICD-10 `O14.9` *Pre-eclampsia, unspecified* is fine for statistics. It cannot record which features a patient had, because a classification is built to count, not to describe ([Part 6](../icd-10-and-icd-11/#classification-versus-terminology)).

## What terminology gives you

Done well, terminology turns records into data you can use:

- **Exchange without loss.** A receiving system recognises the code without a phone call to the sender.
- **Safe decision support.** Rules fire for the patients they were written for, and only for them.
- **Correct counts.** Indicators count every relevant record, however it was coded, because the value set behind them lists every relevant code.
- **Analysis at any level of detail.** Because a terminology with a hierarchy records which concepts are kinds of which, you can count at whichever level a question needs ([Part 12](../terminology-in-practice/#analytics-grouping-by-hierarchy)).

None of this happens by itself. Someone has to choose the code system for each data element, design the value sets, map the local codes, and check the data. That someone is often a developer who was never taught terminology. The rest of this guide is for them.

## Things to try

1. “PE” means pre-eclampsia on an antenatal ward. Search SNOMED CT for what it means in an emergency department:

   ```bash
   curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/ValueSet/\$expand" \
     --data-urlencode "url=http://snomed.info/sct?fhir_vs" \
     --data-urlencode "filter=pulmonary embolism" --data-urlencode "count=3" \
     | python3 -c "import json,sys; [print(c['code'], c['display']) for c in json.load(sys.stdin)['expansion']['contains']]"
   ```

   The request asks the server for the codes in `http://snomed.info/sct?fhir_vs`, which means all of SNOMED CT, whose names match the words in `filter`, at most three of them; [Part 10](../terminology-server-operations/#expand-which-codes-are-in-this-value-set) explains `$expand`.

   <details><summary>What you should see</summary>

   The first line is `59282003 Pulmonary embolism`, a different concept with a different code from `398254007 |Pre-eclampsia|`. Two meanings that share an abbreviation in text never share a code, which is why codes, not text, carry the meaning.

   </details>

2. Ask the server whether `8480-6` may be shown as “Systolic BP”: `curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$validate-code?url=http://loinc.org&code=8480-6&display=Systolic%20BP"`.

   <details><summary>What you should see</summary>

   `result` is false, with the message `Wrong Display Name 'Systolic BP' for http://loinc.org#8480-6. Valid display is one of 10 choices`, listing *Systolic blood pressure* and the names in other languages. The code is right; the display is not one the code system uses ([Part 2](../core-ideas/#displays-and-designations)).

   </details>

## Sources

- SNOMED CT International Edition, July 2026: concept `398254007 |Pre-eclampsia|`, `2231000221105`, `836382004`, `14189004`, read through tx.fhir.org `CodeSystem/$lookup`.
- LOINC 2.83, `8480-6`; CVX (CDC), code `04`; ATC 2026, `J07BD53`; ICD-11 MMS 2026-01, `XM21H2`; all read through tx.fhir.org.
- tx.fhir.org `CodeSystem/$validate-code` responses for `https://loinc.org` and for a wrong display, December 2026.
- WHO SMART Guidelines immunisation IG 1.0.0, decision logic for measles, as described in this site's [WHO SMART Guidelines guide](../../smart/decision-support/).
- The [DHIS2 guide's capstone](../../dhis2/capstone/) on this site.

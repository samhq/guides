---
title: "Mapping"
description: "Mapping local codes to standard ones, and one standard to another: the mapping process, how to record the relationship between source and target, the FHIR ConceptMap and $translate, SNOMED CT to ICD-10 and its rules, maps that are not one-to-one, and keeping maps maintained."
sidebar:
  order: 9
  label: "9. Mapping"
---

A **map** links codes in one code system to codes in another. You need maps whenever data crosses a boundary between systems that use different codes: a clinic's local lab codes into a national laboratory system, a hospital's SNOMED CT diagnoses into ICD-10 for statistics, CVX vaccine codes from imported software into a national immunization registry. This part covers how to make maps that are honest about what they say, and how to keep them working.

## Two kinds of mapping job

- **Local to standard.** A system has its own codes, often abbreviations typed into a configuration screen years ago, and you need standard codes for exchange or reporting. You make the map once, then use it on every record. This is the most common job and the one the capstone does.
- **Standard to standard.** SNOMED CT to ICD-10, ICD-10 to ICD-11, CVX to SNOMED CT. Often someone has published a map already: use it if it fits your purpose, rather than making your own.

Maps are **directional**. A map from local codes to SNOMED CT is not automatically a map from SNOMED CT back to local codes: many local codes may map to one SNOMED CT concept, and one local code may map to a concept far more specific than the local code meant.

## The mapping process

Good maps come from a process, not from a spreadsheet filled in an afternoon:

1. **Collect the source codes with their context.** For each local code: its display, how it is used, which screen or device produces it, and how often it appears in real data. Usage counts tell you which codes matter; an unused code may not need mapping at all.
2. **Find out what each code really means.** Ask the people who use it. A local lab code called “Measles PCR” could be a throat swab, a urine sample or any specimen; the LOINC code depends on which ([Part 5](../loinc/#how-to-search-loinc)). “Toxaemia of pregnancy” in a legacy system may have meant pre-eclampsia, or any raised blood pressure in pregnancy.
3. **Search for candidate targets**, using a browser or a terminology server, in the hierarchy where the target should be.
4. **Choose a target and record how it relates to the source**: equivalent, broader, narrower, or no match. Say why in a comment when it is not plainly equivalent.
5. **Review.** A second person checks each map, ideally without seeing the first person's choice first. Clinical maps need a clinician or a coding expert.
6. **Test with real data.** Run the map over real records and check that the results make sense: the counts per target, the records that end up unmapped.
7. **Publish and maintain** the map as a versioned artifact, not a private spreadsheet.

Tools help with steps 3 to 5. For SNOMED CT, SNOMED International's **Snap2SNOMED** supports collaborative mapping to SNOMED CT for member countries; for LOINC, **RELMA** maps local laboratory test lists (it is in maintenance mode, with no new features); open-source terminology management platforms such as **Open Concept Lab** hold code systems and maps together and are used for national terminology services.

## Saying how source and target relate

A map that only says “A goes to B” loses information that someone will need. FHIR R4's `ConceptMap` records the relationship as an **equivalence**:

| Equivalence | Meaning, from source to target |
|---|---|
| `equivalent` | Same meaning |
| `equal` | Same meaning, and identical in every respect (rare in practice) |
| `wider` | The target is broader than the source |
| `narrower` | The target is more specific than the source; say how in a comment |
| `subsumes`, `specializes` | Like `wider` and `narrower`, but stated by the code systems' hierarchies |
| `inexact` | Overlapping meanings, neither containing the other; say how in a comment |
| `relatedto` | Related, without a precise relationship |
| `unmatched` | No match for the source in the target code system. R5 drops this relationship: a source with no match is recorded with the element `noMap` instead |
| `disjoint` | An explicit statement that this source and target do not match |

FHIR R5 simplifies these to five relationships: `related-to`, `equivalent`, `source-is-narrower-than-target`, `source-is-broader-than-target` and `not-related-to`. Either way, two cautions:

- **Read the direction carefully.** In R4, `wider` means the *target* is wider. A local code “Measles vaccine, type not recorded” mapped to SNOMED CT's general measles vaccine concept is `equivalent`; mapping a local “MMR vaccine” to that general concept would be `wider`, and loses the information that it was MMR.
- **Use `narrower` only with care.** A narrower target asserts more than the source said. Mapping a local “Measles PCR” to the throat-swab LOINC code, without knowing the specimen, invents a fact.

## The FHIR ConceptMap

A `ConceptMap` holds a map. It has groups, one per pair of source and target code systems; each group lists source **elements**, each with one or more **targets**. Here are two entries from the capstone's map of a fictional clinic's codes:

```json
{
  "resourceType": "ConceptMap",
  "url": "https://healthdataguides.com/terminology/ConceptMap/riverside-clinic-to-standard",
  "version": "1.1.0",
  "status": "draft",
  "group": [{
    "source": "https://healthdataguides.com/terminology/CodeSystem/riverside-clinic",
    "target": "http://snomed.info/sct",
    "element": [
      { "code": "DX-PIH", "display": "Toxaemia of pregnancy",
        "target": [{ "code": "48194001", "display": "Pregnancy-induced hypertension", "equivalence": "narrower",
                     "comment": "Old name for pre-eclampsia, but clinicians at this clinic used it for any raised blood pressure in pregnancy. Pregnancy-induced hypertension leaves out hypertension that began before the pregnancy, so the target says more than some of these records did: review them before clinical use." }] },
      { "code": "PENTA", "display": "Pentavalent vaccine (DTP-HepB-Hib)",
        "target": [{ "equivalence": "unmatched",
                     "comment": "Out of scope for this map, which covers measles and pre-eclampsia only." }] }
    ]
  }]
}
```

(Messages from hospital systems often arrive as HL7 version 2, with local codes in them; the FHIR guide's [HL7 v2 part](../../fhir/hl7-v2/) turns them into FHIR.)

Two decisions are worth noticing. `DX-PIH` does not map to *Pre-eclampsia*, even though “toxaemia of pregnancy” is an old name for pre-eclampsia, because the clinic did not use the term that way; the map follows what the source meant, not what its words resemble. As the clinic used it, the code covered any raised blood pressure in pregnancy, including hypertension that began before the pregnancy, which *Pregnancy-induced hypertension* leaves out. So the target is narrower than the source, the map says `narrower`, and the comment tells whoever uses it that these records need a clinician's review. No SNOMED CT concept matches the clinic's loose usage exactly, which is common with old local codes. And `PENTA` is listed as `unmatched` with a reason, instead of being left out, so a reader can tell “decided not to map” from “forgot”.

A terminology server that holds a ConceptMap answers the `$translate` operation. On a local HAPI FHIR server loaded with the capstone's map, the request and answer look like this. Read them here: the map is loaded into the server in [Part 11](../running-a-terminology-server/#running-hapi-fhir-with-your-own-code-systems), where you run this request yourself.

```bash
curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/ConceptMap/\$translate?\
url=https://healthdataguides.com/terminology/ConceptMap/riverside-clinic-to-standard&\
system=https://healthdataguides.com/terminology/CodeSystem/riverside-clinic&code=DX-PIH"
```

```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "result", "valueBoolean": true },
    { "name": "message", "valueString": "Matches found" },
    { "name": "match", "part": [
      { "name": "equivalence", "valueCode": "narrower" },
      { "name": "concept", "valueCoding": { "system": "http://snomed.info/sct", "code": "48194001", "display": "Pregnancy-induced hypertension" } },
      { "name": "source", "valueUri": "https://healthdataguides.com/terminology/ConceptMap/riverside-clinic-to-standard" }
    ] }
  ]
}
```

Notice that the answer carries the equivalence. Software that uses a map should look at it: a `narrower`, `wider` or `inexact` match may be fine for statistics and wrong for a clinical record.

## Maps that are not one-to-one

Real maps have every shape:

- **Many to one.** Several local codes, such as `MEAS`, `MEASLES` and `MV`, all mean the monovalent measles vaccine. Fine, as long as they really mean the same.
- **One to many, all needed.** Some source concepts need two target codes together. ICD-10's dagger and asterisk pairs are an example: one SNOMED CT concept can need two ICD-10 codes ([Part 6](../icd-10-and-icd-11/#icd-10)).
- **One to many, choose one.** The right target depends on something the source code does not say, such as the patient's age or sex. Then the map needs rules, as SNOMED CT's ICD-10 map has.
- **One to none.** The target code system has nothing that fits. Record `unmatched`, and decide what the receiving system should do: reject the record, keep the local code, or file it under an *other* category.

## SNOMED CT to ICD-10

SNOMED International publishes a map from SNOMED CT to WHO's ICD-10, as the *SNOMED CT to ICD-10 extended map* reference set (`447562003`) in every International Edition release. It was designed with WHO, follows ICD-10's coding rules, and is maintained with each release: the July 2026 release added 84 newly mapped concepts and retired 54.

Its structure handles the hard shapes above. For each SNOMED CT concept, map records are arranged in:

- **Map groups**: one group for each ICD-10 code needed. A concept that needs a dagger code and an asterisk code has two groups.
- **Map priorities** within a group: candidate targets in order. Software checks them in order and takes the first whose rule is true.
- **Map rules**: a condition that must be true for the record to apply, such as `IFA 248152002 | Female (finding) |` (if the patient is female), a rule about age, or simply `TRUE`. The last record in a group often has the rule `OTHERWISE TRUE`.
- **Map advice**: human-readable guidance that restates the rule, such as an instruction to choose one code if the patient is female, or a statement that the map of the source concept depends on context.

So mapping a SNOMED CT record to ICD-10 is not a lookup but a small program: it needs the patient's age and sex, and sometimes other facts in the record. Where the map cannot decide, it says so, and a coder must. The map is a good starting point for statistics from clinical data, and not a replacement for trained coders where coding has legal or financial weight.

The SNOMED CT browser shows each concept's ICD-10 map. To use it in software you need the release files or a terminology server that exposes the map; tx.fhir.org lists the map reference set but did not translate through it when tested. Using the map in a system needs both a SNOMED CT licence and the right to use ICD-10, which WHO or a national body licenses ([Part 6](../icd-10-and-icd-11/#licence)).

Maps you make yourself carry licence conditions too. ICD-11's licence requires a written agreement with WHO before you publish or distribute a mapping or crosswalk to or from ICD-11, and SNOMED International's maps and reference sets are outside the free Global Patient Set ([Part 4](../snomed-ct-in-practice/#licensing)). A map from your own local codes to LOINC is fine under LOINC's licence, as long as your local codes are not presented as LOINC ([Part 5](../loinc/#licence)).

## Keeping maps maintained

A map is only correct for the versions it was made against. Over time:

- **Source codes change.** The clinic adds a new local code; a laboratory changes analyser and its test codes. Unmapped codes start appearing in the data.
- **Targets change.** SNOMED CT inactivates a concept; LOINC deprecates a code; ICD-11 moves to a new release. Mapped targets stop being valid.
- **Meanings drift.** A local code starts being used for something slightly different.

So treat a map like code:

- **Version it**, and record the versions of the code systems it targets. The capstone's map is at version 1.1.0 because a review changed one entry: `DX-PIH` was first mapped as `wider`, which read the old term's literal meaning rather than how the clinic used it, and became `narrower`. Anyone who stored translations made with 1.0.0 can see that something changed and look again.
- **Check every target** against the current release: does it exist, is it active, does its display still match? The capstone's `map.py` does this with `$lookup` for each target.
- **Check coverage** in the data: report local codes that appear in records but not in the map, and map entries never used.
- **Check the destination**: if the mapped codes must land in a value set, as the clinic's measles vaccine codes must land in the measles vaccine value set, test that they do.
- **Review on a schedule**, and whenever a new code system release arrives.

## Things to try

1. In R4, a local code “MMR vaccine” is mapped to SNOMED CT's general measles-containing vaccine concept. Which equivalence is right?

   <details><summary>What you should see</summary>

   `wider`: the target is wider than the source, because the general concept covers every measles-containing vaccine, not only MMR. Mapping it the other way round, the general local code to a specific product, would be `narrower` and would invent detail ([Saying how source and target relate](#saying-how-source-and-target-relate)).

   </details>

2. How many of the capstone clinic's codes are `unmatched`, and which? From the repository root: `jq -r '.group[].element[] | select(.target[0].equivalence == "unmatched") | .code' examples/terminology/capstone/local/conceptmap.json`.

   <details><summary>What you should see</summary>

   One, `PENTA`, the pentavalent vaccine, with a comment saying it is out of scope. Listing it as unmatched records a decision; leaving it out would look like a gap.

   </details>

## Sources

- HL7 FHIR R4: `ConceptMap`, `ConceptMap/$translate`, and the concept map equivalence codes ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/conceptmap.html), [equivalence codes](https://hl7.org/fhir/R4/valueset-concept-map-equivalence.html)); FHIR R5 concept map relationship codes ([hl7.org/fhir/R5](https://hl7.org/fhir/R5/valueset-concept-map-relationship.html)).
- SNOMED International, *ICD-10 Mapping Technical Guide*: scope and procedures, map data sets, mapping heuristics for gender ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-to-icd-10-map-specification)); *Release File Specification*, complex and extended map reference sets ([docs.snomed.org](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-release-file-specification/reference-set-release-file-specification/5.2-reference-set-types/5.2.3-map-reference-sets/5.2.3.3-complex-and-extended-map-from-snomed-ct-reference-sets)); July 2026 International Edition release notes ([conf.spaces.snomed.org](https://conf.spaces.snomed.org/wiki/spaces/RMT/pages/972029981/SNOMED+CT+July+2026+International+Edition+-+SNOMED+International+Release+notes)).
- SNOMED International, *SNOMED CT Mapping Guide* and *Snap2SNOMED User Guide* ([docs.snomed.org](https://docs.snomed.org/snomed-ct-user-guides/snap2snomed-user-guide/)).
- Regenstrief Institute, RELMA ([loinc.org](https://loinc.org/relma/)); Open Concept Lab ([openconceptlab.org](https://openconceptlab.org/)).
- The capstone's ConceptMap, translated with `$translate` on a local HAPI FHIR server (v9.0.0), December 2026.

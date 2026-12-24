---
title: "Versions in practice: R4, R4B, R5 and R6"
description: "For new work in late 2026, R4 remains the safe default: it is what most servers, IGs, regulations and libraries support. R5 is the latest published release and is used where its new features matter."
sidebar:
  order: 26
  label: "26. Versions in practice"
---

For new work in late 2026, **R4 remains the safe default**: it is what most servers, IGs, regulations and libraries support. R5 is the latest published release and is used where its new features matter. R6, which will make most common resources normative, is still in balloting.

<figure class="guide-figure">
<svg viewBox="0 0 740 150" role="img" aria-label="FHIR releases from DSTU2 in 2015 to R6, still in ballot in 2026">
<line class="g-link" x1="40" y1="70" x2="710" y2="70"/>
<text class="g-quiet" x="70" y="40" text-anchor="middle">2015</text>
<circle class="g-node" cx="70" cy="70" r="9"/>
<text class="g-ink g-strong" x="70" y="104" text-anchor="middle">DSTU2</text>
<text class="g-quiet" x="70" y="122" text-anchor="middle">1.0.2</text>
<text class="g-quiet" x="190" y="40" text-anchor="middle">2017</text>
<circle class="g-node" cx="190" cy="70" r="9"/>
<text class="g-ink g-strong" x="190" y="104" text-anchor="middle">STU3</text>
<text class="g-quiet" x="190" y="122" text-anchor="middle">3.0.2</text>
<text class="g-quiet" x="310" y="40" text-anchor="middle">2018</text>
<circle class="g-hub" cx="310" cy="70" r="9"/>
<text class="g-ink g-strong" x="310" y="104" text-anchor="middle">R4</text>
<text class="g-quiet" x="310" y="122" text-anchor="middle">4.0.1</text>
<text class="g-quiet" x="430" y="40" text-anchor="middle">2022</text>
<circle class="g-node" cx="430" cy="70" r="9"/>
<text class="g-ink g-strong" x="430" y="104" text-anchor="middle">R4B</text>
<text class="g-quiet" x="430" y="122" text-anchor="middle">4.3.0</text>
<text class="g-quiet" x="550" y="40" text-anchor="middle">2023</text>
<circle class="g-node" cx="550" cy="70" r="9"/>
<text class="g-ink g-strong" x="550" y="104" text-anchor="middle">R5</text>
<text class="g-quiet" x="550" y="122" text-anchor="middle">5.0.0</text>
<text class="g-quiet" x="670" y="40" text-anchor="middle">2027+</text>
<circle class="g-node g-dashed" cx="670" cy="70" r="9"/>
<text class="g-ink g-strong" x="670" y="104" text-anchor="middle">R6</text>
<text class="g-quiet" x="670" y="122" text-anchor="middle">in ballot</text>
<text class="g-quiet" x="310" y="142" text-anchor="middle">most widely deployed</text>
</svg>
<figcaption>R4 remains the default for new work. R6 was still in balloting during 2026, with release expected no earlier than late 2027.</figcaption>
</figure>

## What stays the same

The core ideas in this guide are stable across versions: resources, data types, references, the REST API, search, Bundles, terminology and profiles. Normative content from R4, such as Patient, Observation, Bundle, the data types and the REST API, is protected from breaking changes. A developer who knows R4 can read R5 or R6 with little effort.

## R4B: a small step

R4B (4.3.0, 2022) is a minor update of R4. It mostly added resources for regulated medicinal product information, plus a few others, such as early versions of the topic-based subscription resources and evidence-based medicine resources. For typical clinical work, R4 and R4B data look almost the same. Most systems stayed on R4.

## R5: the notable changes

R5 (5.0.0, March 2023) contains many changes. The ones developers run into first:

| Area | R4 | R5 |
| --- | --- | --- |
| Codes or references | Separate pairs, such as `reasonCode` + `reasonReference` | One **CodeableReference** element, such as `reason` |
| Medication in orders | `MedicationRequest.medication[x]` (CodeableConcept or Reference) | `MedicationRequest.medication`, a CodeableReference |
| Encounter class | `Encounter.class`, a single Coding | `Encounter.class`, a list of CodeableConcepts |
| Encounter timing | `Encounter.period`, `Encounter.hospitalization` | `Encounter.actualPeriod`, `Encounter.admission` |
| Subscriptions | Criteria-based Subscription | Topic-based: **SubscriptionTopic**, Subscription, SubscriptionStatus |
| Device use | DeviceUseStatement | DeviceUsage |
| Request groups | RequestGroup | RequestOrchestration |
| Media | A separate Media resource | Removed; use DocumentReference |
| New data types |  | `integer64`, `CodeableReference`, `RatioRange`, `Availability`, `ExtendedContactDetail` |
| New resources |  | Including Transport, InventoryItem, Permission, ImagingSelection, GenomicStudy, ActorDefinition, Requirements |

The full list of changes is on each resource page’s “Changes” section in the R5 spec. Read it for every resource you use before migrating.

## R6: where things stand

R6 has been through several ballot rounds, including full ballots in 2026. Its headline goal is to make most commonly used clinical and administrative resources **normative**, so they stop changing in breaking ways. It also introduces a model of “additional resources” published outside the core release cycle.

As of late 2026, R6 is not released. HL7 planning discussed in mid-2026 expected another ballot in 2027, with release no earlier than late 2027. Some servers, such as Aidbox, already support R6 ballot versions for experiments. A common strategy is to stay on R4 now, avoid R5-only features you do not need, and plan a later move straight to R6.

## Working across versions

You will sometimes need to exchange data between systems on different versions:

- **Converters.** HL7’s Java core library includes version converters (the `org.hl7.fhir.convertors` package). They convert resources between DSTU2, STU3, R4, R4B and R5. Conversions can lose data where the models differ, so always test.
- **Cross-version extensions.** HL7 publishes extensions that let an R4 resource carry an R5 element that has no R4 equivalent, and the reverse.
- **Keep version-specific code in one place.** Hide version details behind your own interfaces, so a future upgrade touches one layer, not your whole codebase.
- **Mind the IGs.** An IG is published for one FHIR version. Moving versions means moving to that IG’s version for the new release, if it exists yet.

## Try it: one resource, two versions

`examples/fhir/versions/medicationstatement-r4.json` is the stopped amlodipine from [Part 3](../anatomy-of-a-resource/#things-to-try), in R4:

```json
{
  "resourceType": "MedicationStatement",
  "id": "amlodipine-stopped",
  "status": "stopped",
  "statusReason": [{ "text": "Ankle swelling" }],
  "medicationCodeableConcept": {
    "coding": [{ "system": "http://www.whocc.no/atc", "code": "C08CA01", "display": "amlodipine" }]
  },
  "subject": { "reference": "Patient/amina-01" },
  "effectivePeriod": { "start": "2026-11-03", "end": "2026-11-17" },
  "informationSource": { "reference": "Patient/amina-01" }
}
```

Validate it as R4, then as R5. From `examples/fhir/versions`:

```bash
validator medicationstatement-r4.json -version 4.0.1
validator medicationstatement-r4.json -version 5.0
```

```text
Success: 0 errors, 1 warnings, 0 notes
...
*FAILURE*: 6 errors, 1 warnings, 0 notes
  Error @ MedicationStatement.informationSource (line 11, col59): The property informationSource must be a JSON Array, not an Object (at MedicationStatement)
  Error @ MedicationStatement (line 5, col49): Unrecognized property 'statusReason'
  Error @ MedicationStatement (line 6, col4): Unrecognized property 'medicationCodeableConcept'
  Error @ MedicationStatement (line 1, col2): MedicationStatement.medication: minimum required = 1, but only found 0 (from http://hl7.org/fhir/StructureDefinition/MedicationStatement|5.0.0), validating against Base FHIR Standard
  Error @ MedicationStatement.status (line 4, col22): The System URI could not be determined for the code 'stopped' in the ValueSet 'http://hl7.org/fhir/ValueSet/medication-statement-status|5.0.0', validating against Base FHIR Standard
  ...
```

The warning in both is a best-practice note: the resource has no narrative. The six errors are the version differences, in one small resource: a choice element became a **CodeableReference**, an element became a list, an element moved, and a status code went away.

Now write the R5 version yourself, in a new file, until `validator <your file> -version 5.0` reports no errors. The R5 MedicationStatement page ([hl7.org/fhir/R5/medicationstatement.html](https://hl7.org/fhir/R5/medicationstatement.html)) has what you need.

<details><summary>One answer</summary>

```json
{
  "resourceType": "MedicationStatement",
  "id": "amlodipine-stopped",
  "status": "recorded",
  "medication": {
    "concept": {
      "coding": [{ "system": "http://www.whocc.no/atc", "code": "C08CA01", "display": "amlodipine" }]
    }
  },
  "subject": { "reference": "Patient/amina-01" },
  "effectivePeriod": { "start": "2026-11-03", "end": "2026-11-17" },
  "informationSource": [{ "reference": "Patient/amina-01" }],
  "adherence": {
    "code": { "coding": [{ "system": "http://hl7.org/fhir/CodeSystem/medication-statement-adherence", "code": "not-taking" }] },
    "reason": { "text": "Ankle swelling" }
  }
}
```

`medication` is a CodeableReference, which holds a `concept` (a code) or a `reference` (to a Medication); `informationSource` is a list. R5's `status` says only whether the *record* is valid (`recorded`, `draft`, `entered-in-error`); whether she is taking the medicine moved to `adherence.code`, here `not-taking`, and the reason to `adherence.reason`. `versions/check.sh` validates both files as both versions; CI runs it.

</details>

Conversions like this are what the HL7 cross-version converters automate, inside the Java library `org.hl7.fhir.convertors` that HAPI and the validator use. The validator 7.0.10 also has a `-to-version` option; on this resource it reported "Version conversion completed successfully" but wrote no file, after an `IndexOutOfBoundsException`. Check the output of any automatic conversion, and expect to map some things by hand.

## Sources

- HL7 FHIR R5, *Differences from R4*, and the R4 to R5 and R5 to R4 conversion maps ([hl7.org/fhir/R5/diff.html](https://hl7.org/fhir/R5/diff.html)); the R6 ballot ([build.fhir.org/ballot-intro.html](https://build.fhir.org/ballot-intro.html)), read 24 December 2026.
- HL7 FHIR R4, *Version management* and the cross-version extensions ([hl7.org/fhir/R4/versioning.html](https://hl7.org/fhir/R4/versioning.html)).

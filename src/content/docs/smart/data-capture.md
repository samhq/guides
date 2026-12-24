---
title: "Data capture: from data dictionary to forms and FHIR data"
description: "How the DAK data dictionary becomes Questionnaires, how Structured Data Capture (SDC) renders them and extracts FHIR resources from the answers, and what to watch for, with a lab that runs WHO's extraction map and feeds the result to the measles decision."
sidebar:
  order: 9
  label: "9. Data capture"
---

Decision support and indicators both read FHIR data: `Patient`, `Immunization`, `Observation`. Somebody has to create that data, usually a health worker filling in a form. SMART IGs define those forms too, as FHIR **Questionnaires**, and define how the answers become FHIR resources. This part explains how that works, using the immunizations IG, runs one of WHO's extraction maps on a filled form, and points to the places to go deeper.

## The pipeline

```mermaid
flowchart LR
  DD["DAK data dictionary<br/>(one activity, e.g. IMMZ.D1)"] --> Q["Questionnaire<br/>QIMMZD1"]
  Q -- "form engine renders,<br/>health worker answers" --> QR["QuestionnaireResponse"]
  QR -- "StructureMap<br/>IMMZ.D1.QRToLM" --> LM["Logical model<br/>IMMZD1"]
  LM -- "StructureMap<br/>IMMZ.D1.LMToBundle" --> B["Bundle of profiled resources<br/>Immunization, Observation, ..."]
  B --> CDS["Decision support and<br/>indicators read them"]
```

Each data-capturing activity in a workflow gets its own Questionnaire: `QIMMZC4` for creating the client record, `QIMMZD1` for capturing or updating client history, `QIMMZD2`, `QIMMZD5` and so on. The questions are the activity's data elements from the dictionary, in the same order, with the same answer options.

## Questionnaires and SDC

A plain FHIR `Questionnaire` is a list of items: each has a `linkId`, text, a type (boolean, choice, date, …) and possibly a list of allowed answers. The HL7 **Structured Data Capture** IG (SDC), version 3.0.0 as used here, adds what real forms need:

- **Value sets for answers.** `answerValueSet` points to the value set built from the dictionary's input options, so a “Type of dose” question offers exactly *Primary series*, *Dose 0*, *Supplementary dose* and *Booster dose*.
- **Codes on questions.** Each item carries the DAK code it captures, such as `IMMZ.D#DE258` for “Type of dose”. That is the traceability link back to the dictionary.
- **Conditional display.** `enableWhen`, or the more powerful `enableWhenExpression` written in FHIRPath, shows a question only when it applies. In `QIMMZD1`, the “Birth dose” question appears only when the vaccine type is in the hepatitis B or polio value sets, which encodes the dictionary's “conditional” column.
- **Calculations, pre-population and validation**, through further FHIRPath and CQL expressions.

Any SDC-capable form engine can render these Questionnaires, on the web or on a phone. When the health worker submits, the engine produces a **QuestionnaireResponse**: the answers, keyed by `linkId`. The FHIR guide introduces [Questionnaire and QuestionnaireResponse](../../fhir/anatomy-of-a-resource/) among the resource types, and builds a form with pre-filling, calculation, checking and extraction in its [forms part](../../fhir/forms/), with SDC 4.0.0, the current release.

## Extraction: from answers to FHIR resources

A QuestionnaireResponse is a record of a form, not clinical data. Decision support needs an `Immunization` with a `vaccineCode` and an `occurrenceDateTime`, not an answer with `linkId` `vaccineType`. **Extraction** converts one to the other. SDC defines several ways to do it:

| Method | How it works |
|---|---|
| **Observation-based** | Items with a code and a flag become `Observation`s. Simple, but only for observations |
| **Definition-based** | Items point to the elements they fill, through `definition`; the engine builds resources from those links |
| **StructureMap-based** | The Questionnaire names a **StructureMap**, a transformation program, that turns the response into resources |
| **Template-based** | The Questionnaire contains resources as templates, with expressions that fill in the answers; new in SDC 4.0.0, so not used by this IG, which is built on SDC 3.0.0 |

The immunizations IG uses **StructureMap-based** extraction. All ten Questionnaires declare SDC's `sdc-questionnaire-extr-smap` profile, but in 1.0.0 only five name a map, in the `sdc-questionnaire-targetStructureMap` extension: those for C4, D1, D5, D13 and D17. For `QIMMZD1` the map is `IMMZ.D1.QRToBundle`. The other five (D2, D7, D18, D20, D21) have no extraction yet.

SDC also defines the operation that runs an extraction, **`$extract`**: post a QuestionnaireResponse to `QuestionnaireResponse/$extract` and get back the resources, whatever the method. A server that supports StructureMaps can also run a map directly with `StructureMap/$transform`, which is what the IG's own testing setup does (below).

The maps are written in the **FHIR Mapping Language** and come in steps. `IMMZ.D1.QRToLM` turns the response into the `IMMZD1` logical model, and `IMMZ.D1.LMToBundle` turns the logical model into a transaction Bundle of profiled resources. `IMMZ.D1.QRToBundle` chains the two. The first lines of `QRToLM`:

```text
map "http://smart.who.int/immunizations/StructureMap/IMMZ.D1.QRToLM" = "IMMZ.D1.QRToLM"

uses "http://hl7.org/fhir/StructureDefinition/QuestionnaireResponse" alias QResp as source
uses "http://smart.who.int/immunizations/StructureDefinition/IMMZD1" alias IMMZD1 as target

group QRespToIMMZD1 ( source qr : QResp, target immz : IMMZD1) {
  qr.subject as subject -> immz.patient = subject "setPatient";
  ...
}
```

Going through the logical model keeps each step simple: the first map only reorganises answers into DAK data elements; the second only knows how DAK data elements land in FHIR resources.

### Where the details matter

Extraction is where data meets logic, so small choices have big effects. One example from the immunizations maps: the form captures *Type of dose* as a coded answer, `IMMZ.D#DE259 "Primary series"`. The Immunization profile stores it in `protocolApplied.series`, which is a string. The helper map writes the code into `series`, then overwrites it with the display text if there is one:

```text
typeOfDose.code as code -> pa.series = code "SetSeriesToCode"; // if display is missing
typeOfDose.display as display -> pa.series = display "SetSeriesToDisplay";
```

The decision logic counts doses with `series = 'Primary series'`. So a response whose answer arrives without a display would produce `series = 'DE259'`, and the measles logic would not count that dose. The lesson is general: **test extraction and decision support together**, from a filled form to a recommendation, not each on its own.

## Trying it

The IG ships completed example responses for each antigen, such as `Example.IMMZ.D1.QuestionnaireResponse.Measles`, in its examples. You can run WHO's extraction map on one with the FHIR **validator**, which includes a StructureMap engine and is in the workbench, and then feed the result to the measles decision from [Part 13](../capstone/). From the root of the guides repository, after `node fetch.mjs` in `examples/smart/capstone` (it downloads the package):

```bash
cd examples/smart/capture
./run.sh
```

`run.sh` transforms the example response with `IMMZ.D1.QRToBundle` (`validator transform <map url> <response> -ig <package>`), and again with the display of the *Type of dose* answer removed. `check.mjs` then gives each extracted Immunization to a child who was 9 months old at the dose and is 16 months old today, so the measles decision should propose MCV2 if the dose counts. The output, trimmed:

```text
response.json became a transaction Bundle: 1 Immunization and 8 Observation
  Immunization.vaccineCode: {"system":"http://smart.who.int/immunizations/CodeSystem/IMMZ.Z","code":"DE9",...}
  Immunization.protocolApplied: [{"series":"Primary series","doseNumberInteger":1}]
  decision on 2021-11-01, as extracted: Should vaccinate client with MCV1 as no measles doses were administered, ...
  decision on 2021-11-01, vaccineCode wrapped as a CodeableConcept: Should vaccinate client with MCV2 as client is within ...

response-no-display.json became a transaction Bundle: 1 Immunization and 8 Observation
  Immunization.protocolApplied: [{"series":"DE259","doseNumberInteger":1}]
  decision on 2021-11-01, vaccineCode wrapped as a CodeableConcept: Should vaccinate client with MCV1 as no measles doses were administered, ...
```

Two problems show up, and neither is visible by reading the form or the logic alone:

- **The vaccine code comes out in the wrong shape.** The map copies the answer, a `Coding`, into `Immunization.vaccineCode`, which FHIR defines as a `CodeableConcept` (a list of codings plus text). The validator's engine writes the Coding fields straight into it, which is not valid FHIR, and the decision engine then finds no code at all and treats the child as unvaccinated. Wrapped as `{"coding": [ ... ]}`, the dose counts and MCV2 is proposed. Other StructureMap engines may convert the type for you; check yours, and validate extracted resources against the IG's profiles before you store them.
- **Without the display, the series is the code.** The second response's dose has `series = "DE259"`, so even with the vaccine code wrapped, the dose does not count and MCV1 is proposed again: the case described above, now seen.

CI runs this lab on every change. WHO's own *Testing* page describes another set-up, with **matchbox**, an open-source FHIR server that runs StructureMap transformations through `StructureMap/$transform`.

On mobile, the **Android FHIR SDK**'s SDC library renders Questionnaires and supports extraction on the device, which is how several offline SMART implementations capture data ([Part 12](../implementing-l3-in-software/)).

## What to take from this part

- Each data-capturing workflow activity has a Questionnaire whose items are the DAK's data elements, coded and with the dictionary's answer options and conditions.
- The forms are a reference. Countries and vendors often build their own screens, and that is fine, **as long as the data they produce matches the profiles** that decision support and indicators read.
- Extraction is the contract between data capture and logic. Read the maps, and test them from a filled form to a decision, before trusting either side: the lab above found two ways a correctly filled form can produce a dose the logic never sees.

## Things to try

1. Which Questionnaires say which StructureMap extracts their answers? In `smart-work`:

   ```bash
   for f in immz/package/Questionnaire-*.json; do
     jq -r '"\(.id) -> \([(.extension // [])[] | select(.url | test("targetStructureMap")) | .valueCanonical | split("/") | last] | join(""))"' "$f"
   done
   ```

   <details><summary>What you should see</summary>

   Five have a map: `QIMMZC4 -> IMMZ.C4.QRToPatient`, `QIMMZD1 -> IMMZ.D1.QRToBundle`, `QIMMZD13 -> IMMZ.D13.QRToBundle`, `QIMMZD17 -> IMMZ.D17.QRToBundle` and `QIMMZD5 -> IMMZ.D5.QRToBundle`. The other five (`QIMMZD18`, `QIMMZD2`, `QIMMZD20`, `QIMMZD21`, `QIMMZD7`) have none, so in 1.0.0 their answers have no defined way into FHIR resources. Each named map is the combined one, from response straight to resources.

   </details>

2. In the lab above, the response without a display gave the series `DE259`. Find where the map makes that choice: in `smart-work/smart-immunizations`, run `grep -n "pa.series" input/maps/IMMZ.Helpers.fml`.

   <details><summary>What you should see</summary>

   ```text
   265:      typeOfDose.code as code -> pa.series = code "SetSeriesToCode"; // if display is missing
   266:      typeOfDose.display as display -> pa.series = display "SetSeriesToDisplay";
   ```

   Two rules write the same field: first the answer's code, then its display, which overwrites the code when there is one. Without a display the code `DE259` stays, in a field the logic compares with the text `Primary series`. The fix belongs in the map or in the form, not in the logic.

   </details>

## Sources

- WHO Immunizations IG source, tag `v1.0.0`: `input/fsh/questionnaires/QIMMZD1.fsh`, `input/maps/IMMZ.D1.QRToLM.fml`, `input/maps/IMMZ.Helpers.fml`, `input/fsh/examples/IMMZ.D1.QuestionnaireResponse.Measles.fsh`, `input/pagecontent/testing.md` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input)).
- HL7 Structured Data Capture IG 3.0.0: forms, behaviour and extraction ([hl7.org/fhir/uv/sdc](https://hl7.org/fhir/uv/sdc/extraction.html)).
- HL7 FHIR R4, FHIR Mapping Language and `StructureMap/$transform` ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/mapping-language.html)).
- matchbox FHIR server ([github.com/ahdis/matchbox](https://github.com/ahdis/matchbox)).
- Android FHIR SDK, Structured Data Capture library ([google.github.io/android-fhir](https://google.github.io/android-fhir/)).

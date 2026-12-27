---
title: "Forms: Questionnaire and SDC"
description: "Build a clinical form in FHIR: Questionnaire and QuestionnaireResponse, item types, conditional questions, answer options, then Structured Data Capture: pre-filling from the record, calculated answers, checking a response, and extracting Observations from it. With a small form engine in Python and a browser renderer."
sidebar:
  order: 27
  label: "27. Forms: Questionnaire and SDC"
---

Much clinical data starts as a form: an intake sheet, a follow-up checklist, a screening questionnaire. FHIR has two resources for forms. A **Questionnaire** is the form itself: its questions, their types and the rules between them. A **QuestionnaireResponse** is one filled-in copy. The **Structured Data Capture** (SDC) implementation guide adds what makes forms useful in a clinic: filling in what the record already knows, calculating answers, and turning answers into ordinary resources such as Observations. SDC's current release is 4.0.0 (STU 4), published in March 2026, for FHIR R4.

This part builds the Riverside clinic's hypertension follow-up form. A small form engine in Python, about 250 lines, fills it in, checks it and extracts Observations, so you can see what each SDC feature really does. Then a ready-made renderer draws the same form in a browser.

## Run it

Start a FHIR server, as for the capstone ([Part 21](../capstone/#run-it)), or use the workbench:

:::note[In the workbench]
The `fhir` profile already runs the server. See [running the examples](../../run-the-examples/).
:::

From `examples/fhir`:

```bash
pip install requests fhirpathpy simplejson
python3 forms/run.py
```

It stores the form, sets up a patient with some past measurements, fills the form in as a nurse would, checks it, sends it, and reads the results back. The steps below follow its output.

## The form

`forms/questionnaire.json` has four groups of questions:

| Group | Questions | What it shows |
|---|---|---|
| Patient | name, date of birth | read-only answers filled in from the record |
| Blood pressure | systolic, diastolic, position | required numbers with limits; a choice with a default |
| Weight and height | weight, height, BMI | answers filled in from earlier Observations; a calculated answer |
| Since the last visit | headaches, details, medicines | a question that appears only after another answer |

A Questionnaire is a tree of **items**. Each has a `linkId`, unique in the form, a `type` and usually `text`. Groups hold other items. Here is the systolic question:

```json
{
  "linkId": "bp.systolic",
  "type": "integer",
  "text": "Systolic (mmHg)",
  "required": true,
  "code": [{ "system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure" }],
  "extension": [
    { "url": "http://hl7.org/fhir/StructureDefinition/minValue", "valueInteger": 50 },
    { "url": "http://hl7.org/fhir/StructureDefinition/maxValue", "valueInteger": 300 }
  ]
}
```

The item types you will use most:

| Type | Answer | Example |
|---|---|---|
| `group` | none; holds other items | Blood pressure |
| `display` | none; just text | instructions |
| `boolean` | `valueBoolean` | Any headaches? |
| `integer`, `decimal` | `valueInteger`, `valueDecimal` | systolic, weight |
| `string`, `text` | `valueString` (one line, or many) | describe the headaches |
| `date`, `dateTime` | `valueDate`, `valueDateTime` | date of birth |
| `choice` | `valueCoding`, from `answerOption` or `answerValueSet` | position |
| `quantity` | `valueQuantity` | a value with its unit |
| `attachment`, `reference` | a file; a reference to a resource | a photo; a practitioner |

The item's `code` says what the question means, in a code system: LOINC 8480-6 is systolic blood pressure. A form engine needs it to fill the answer in from the record and to make an Observation from the answer. Give every clinical question a code.

**Choices** come from `answerOption`, a list in the item, or from `answerValueSet`, a value set by canonical URL ([terminology Part 8](../../terminology/value-set-design/)). Lists of a few options can sit in the form; long or shared lists belong in a value set. `initialSelected` marks the default: position starts as *Sitting*.

**Conditional questions** use `enableWhen`. The details question appears only when the headache answer is `true`:

```json
{
  "linkId": "headache.details",
  "type": "text",
  "text": "Describe the headaches: when, how often, how bad",
  "required": true,
  "enableWhen": [{ "question": "headache", "operator": "=", "answerBoolean": true }]
}
```

`required` applies only while a question is shown. With several conditions, `enableBehavior` says whether `any` or `all` must hold.

## Filling in what the record knows

A form that asks for the patient's name and last weight wastes the nurse's time and invites typing errors. SDC's **population** fills those answers in before anyone types. The form says what it needs:

- A **launch context** declares what the form is opened with: here a Patient, available to expressions as `%patient`.
- An **initialExpression** on an item is a FHIRPath expression ([Part 11](../validation-and-fhirpath/)) whose result becomes the answer: `%patient.name.first().select(given.first() + ' ' + family)`.
- An **observationLinkPeriod** on a coded item says: use the patient's most recent Observation with this code, if it was taken within this period. Weight looks back 90 days; height, which changes slowly, a year.

<!-- check-output dir=examples/fhir run="python3 forms/run.py" mask="(Observation|QuestionnaireResponse)/\d+" -->
```text
...
== Populate: open the form with what the record already says
ok   name from the patient record (initialExpression)
ok   date of birth from the patient record
ok   weight: the newest one within 90 days (observationLinkPeriod), never one entered in error: 68.5 kg
ok   height: within a year, so it is used: 158 cm, from Observation/2779
ok   BMI calculated from them (calculatedExpression): 27.4
ok   position starts as sitting (initialSelected)
...
```

The patient has two weights on record, from 150 and 40 days ago, and a third, from 10 days ago, that was marked `entered-in-error`. The engine takes the newer of the two that stand; had both been older than 90 days, the weight would stay empty for the nurse to measure. That is the point of the period: an old value is worse than none, because nobody notices it is old. And a mistaken value is worse still: had the 86.5 kg entered in error been used, the form would have filled it in and worked out the BMI from it.

In `forms.py`, population is a walk over the items:

```python
for item in walk(questionnaire["item"]):
    initial = ext(item, SDC + "sdc-questionnaire-initialExpression")
    link = ext(item, SDC + "sdc-questionnaire-observationLinkPeriod")
    if initial:
        set_answer(response, item, fhirpath(patient, initial["valueExpression"]["expression"], variables))
    elif link and item.get("code"):
        obs = find_latest(item["code"][0]["code"], period_start(link["valueDuration"], now))
        if obs and "valueQuantity" in obs:
            set_answer(response, item, obs["valueQuantity"]["value"])
```

Numbers stay exact. The weight comes back from the server as `68.5` and FHIRPath works in decimals, so `forms.py` keeps every number as a Python `Decimal`, and `run.py` reads JSON with `parse_float=Decimal` and sends it with `simplejson.dumps(..., use_decimal=True)`, because the standard `json` module cannot write a `Decimal`. A weight entered as `68.50` stays `68.50` ([Part 4](../data-types/) says why that matters).

`find_latest` is a search: `Observation?subject=Patient/2776&status=final,amended,corrected&code=http://loinc.org|29463-7&date=ge2026-09-24&_sort=-date&_count=1`. `status=final,amended,corrected` keeps only results that stand, so a reading entered in error never fills a form ([Part 3](../anatomy-of-a-resource/#modifier-elements-the-ones-you-must-not-ignore)). The engine also remembers which answers came from which Observation, which matters for extraction below.

SDC defines this as the **`$populate`** operation, which a server or a form-filling app can offer. It also defines population through FHIR queries (`x-fhir-query`) and through StructureMaps, for forms that need more than one resource's worth of data.

## Calculated answers

BMI is weight divided by height in metres squared. The form calculates it, so nobody does the arithmetic by hand:

```json
"extension": [
  { "url": "http://hl7.org/fhir/StructureDefinition/variable",
    "valueExpression": { "name": "weight", "language": "text/fhirpath",
      "expression": "%resource.repeat(item).where(linkId='body.weight').answer.value" } },
  { "url": "http://hl7.org/fhir/StructureDefinition/variable",
    "valueExpression": { "name": "height", "language": "text/fhirpath",
      "expression": "%resource.repeat(item).where(linkId='body.height').answer.value" } }
]
```

Those two **variables** sit on the *Weight and height* group, so the items inside it can use them. The BMI item, marked `readOnly`, has a **calculatedExpression**: `(%weight / (%height / 100).power(2)).round(1)`. `%resource` is the QuestionnaireResponse being filled in. The engine works every calculation out again whenever an answer changes:

<!-- check-output dir=examples/fhir run="python3 forms/run.py" mask="(Observation|QuestionnaireResponse)/\d+" -->
```text
...
== The nurse fills in the form
ok   BMI follows the new weight: 27.2
ok   the details question appears once headache is yes (enableWhen)
ok   the completed form has no problems
...
```

The nurse weighed the patient again, 68.0 kg, and the BMI followed. (An `initialExpression` is worked out once, when the form opens; a `calculatedExpression` keeps following its inputs.)

## Checking a response

A response must match its form. `forms.check()` tests what the form says: required questions answered, hidden questions not answered, answers of the right type, within limits, among the options, and calculated answers that agree with the calculation. It catches the usual mistakes:

<!-- check-output dir=examples/fhir run="python3 forms/run.py" mask="(Observation|QuestionnaireResponse)/\d+" -->
```text
...
== Checks catch mistakes
ok   an answer to a hidden question: headache.details: answered, but the question is not shown
ok   a calculated answer that was changed by hand: body.bmi: 31.0 does not match the calculation (27.2)
ok   a value above the maximum: bp.systolic: 480 is above the maximum
...
```

The server can check too. A QuestionnaireResponse names its form by canonical URL and version, `"questionnaire": "https://healthdataguides.com/ig/clinic/Questionnaire/hypertension-follow-up|1.0.0"`. When the server holds that Questionnaire, its validator checks the response against it:

<!-- check-output dir=examples/fhir run="python3 forms/run.py" mask="(Observation|QuestionnaireResponse)/\d+" -->
```text
...
== The server checks the response against the form
ok   the completed response validates on the server
ok   an answer that is not an option is refused by the server: The code https://healthdataguides.com/ig/clinic/CodeSystem/medication-adherence::sometimes is not in the set of permitted values
...
```

That is `POST /QuestionnaireResponse/$validate` on HAPI FHIR, the same operation as in [Part 11](../validation-and-fhirpath/). Check in the app, where the nurse can fix the problem, and on the server, which should not trust any app.

Forms change. Version them (`version`, and the `|1.0.0` in each response), never change a published version, and keep old versions on the server, so old responses can still be read and checked.

## Extracting resources

A QuestionnaireResponse is a record of what was asked and answered. But the rest of the system looks for Observations: the BP chart, the CQL rules ([CQL guide](../../cql/)), the indicators. **Extraction** turns answers into those resources. SDC defines four ways:

| Method | How the form says what to make | Good for |
|---|---|---|
| **Observation-based** | `observationExtract` on coded items | measurements: one Observation per answer |
| **Definition-based** | each item's `definition` points at an element of a resource or profile | filling one or a few resources, such as a Patient |
| **Template-based** | resources embedded in the form, with expressions for the values (new in SDC 4, and still marked draft) | several resources with a fixed shape |
| **StructureMap-based** | a FHIR Mapping Language map | anything; the most powerful and the hardest |

SDC names the operation **`QuestionnaireResponse/$extract`**: a server or form app that offers it takes a completed response and returns the resources, usually as a transaction Bundle for you to check and send. `forms.extract()` is a small version of it.

This form uses the first method. Weight, height and BMI are marked `observationExtract`, so each answer becomes an Observation with the item's code, the patient, the time the form was completed, the value and unit, and a `derivedFrom` reference back to the response:

<!-- check-output dir=examples/fhir run="python3 forms/run.py" mask="(Observation|QuestionnaireResponse)/\d+" -->
```text
...
== Extract: Observations from the answers, sent with the response in one transaction
ok   weight and BMI are extracted; the unchanged height is not: 29463-7, 39156-5
ok   the transaction succeeds: HTTP 200
     QuestionnaireResponse/2780
     Observation/2781
     Observation/2782
     Observation/2783
...
```

Notice what is not extracted: the **height**. It came from an Observation eight months old and nobody changed it. Extracting it would record a new height measurement today that was never taken, and the next form would fill in that copy as if it were fresh. `forms.extract()` skips answers that are unchanged copies of an existing Observation. This is SDC's own rule, not only good sense: its extraction page says not to create a new Observation for an answer that was populated from one and not changed. Not every engine follows it; it is worth testing yours.

The blood pressure is extracted differently. The clinic's IG profiles it as one Observation with two components and a position extension ([Part 13](../designing-an-ig/)), which observation-based extraction cannot produce. So `run.py` builds it with the capstone's `ClinicClient.blood_pressure()`, the same code the clinic app uses. In a real system, a template or a map would do this; the lesson is that extraction must produce what your profiles require, and checking that the extracted resources validate belongs in your tests.

Everything goes in one **transaction** ([Part 9](../bundles-and-transactions/)): the response and its Observations succeed or fail together, and the Observations refer to the response by its temporary `urn:uuid:` until the server gives it an id. Reading back:

<!-- check-output dir=examples/fhir run="python3 forms/run.py" mask="(Observation|QuestionnaireResponse)/\d+" -->
```text
...
== Read back
ok   three Observations point back to the response (derivedFrom): 29463-7, 39156-5, 85354-9
ok   the stored response keeps the details text
ok   the new weight is now the latest
ok   there is still one height measurement
...
```

The details text and the medicine answer stay only in the response: not every answer needs to become a resource. Keep the response anyway; it is the record of what the nurse was asked and said.

### Extraction with a StructureMap

The fourth method in the table, a **StructureMap**, is written in the **FHIR Mapping Language** (FML). WHO SMART Guidelines use it for their forms, so it is worth reading one. `forms/map/weight.map` turns the weight answer into an Observation:

```text
map "https://healthdataguides.com/ig/clinic/StructureMap/weight-from-form" = "WeightFromForm"

uses "http://hl7.org/fhir/StructureDefinition/QuestionnaireResponse" alias QR as source
uses "http://hl7.org/fhir/StructureDefinition/Observation" alias Observation as target

group WeightFromForm(source qr : QR, target obs : Observation) {
  qr -> obs.status = 'final' "status";
  qr -> obs.code = cc('http://loinc.org', '29463-7', 'Body weight') "code";
  qr.subject as subject -> obs.subject = subject "subject";
  qr.authored as authored -> obs.effective = authored "when";
  qr.item as group where linkId = 'body' then {
    group.item as item where linkId = 'body.weight' then {
      item.answer as answer then {
        answer.value as weight -> obs.value = create('Quantity') as q then {
          weight -> q.value = weight, q.unit = 'kg', q.system = 'http://unitsofmeasure.org', q.code = 'kg' "unit";
        } "value";
      } "answer";
    } "weight";
  } "body";
}
```

A map declares its source and target structures, then rules: `source -> target` with an optional name in quotes. `qr.item as group where linkId = 'body' then { ... }` walks into the answers the way a FHIRPath expression does, and `create('Quantity')` builds the value. The HL7 validator runs maps; from `examples/fhir`:

```bash
cd forms/map
validator transform https://healthdataguides.com/ig/clinic/StructureMap/weight-from-form response.json \
  -version 4.0.1 -ig weight.map -output weight-observation.json
```

`response.json` is a small QuestionnaireResponse with a weight of `68.0`; the result is an Observation with the LOINC code, the patient, the time the form was authored, and `"valueQuantity": {"value": 68.0, "unit": "kg", "system": "http://unitsofmeasure.org", "code": "kg"}`. `forms/map/run.sh` runs it and checks the result; CI runs it. Maps are powerful and hard to debug: start small, keep a test response for every path through the map, and check what comes out, as here.

## Drawing the form

Real forms are drawn by a **renderer**, a component that reads a Questionnaire and handles the SDC behaviour. `forms/render/index.html` uses **LHC-Forms**, the U.S. National Library of Medicine's open-source renderer, which supports every SDC feature this form uses. Serve the folder and open the page:

```bash
cd forms && python3 -m http.server 8000
```

Then open <http://localhost:8000/render/>. The page loads LHC-Forms 45.0.0 from the jsDelivr copy of its npm package, so it needs internet access. Each script tag carries an `integrity` hash (Subresource Integrity), so the browser refuses a file that differs from the one tested. That is fine for a lab; a production page should serve its own copy of the renderer rather than depend on a public CDN.

![The hypertension follow-up form drawn by LHC-Forms, with the BMI calculated as 27.2 and the headache details question shown after answering yes](../../../assets/fhir/forms-lhc.png)

Type a weight and a height and the BMI appears; answer *Yes* to headaches and the details question appears. *Show the QuestionnaireResponse* prints what the renderer made. Save it to a file and check it with the engine from this part:

```bash
python3 forms/forms.py response.json
```

The name and date of birth stay empty here, because the page is not connected to a patient. LHC-Forms can populate from a FHIR server through a SMART launch ([Part 22](../smart-app-launch/)); its documentation shows how.

Other renderers: the **Android FHIR SDK**'s Structured Data Capture library for Android apps, the **Smart Forms** renderer (React) from Australia's CSIRO, and form builders such as the NLM's **Form Builder**. They differ in which SDC features they support. Test your form in the renderer your users will have.

## Forms in WHO SMART Guidelines

WHO's SMART Guidelines publish their data dictionaries as Questionnaires, with extraction to the resources their logic expects. The [SMART Guidelines guide](../../smart/data-capture/) reads the immunizations IG's forms and their StructureMaps. The pattern is the one in this part: the form captures, extraction feeds the record, and the logic reads the record.

## Things to try

These change `forms/questionnaire.json`. Undo each change afterwards with `git checkout forms/questionnaire.json`, so the next run and later parts see the original form.

1. Add a *Smoking status* question (`type` `choice`, LOINC 72166-2) with `answerValueSet` pointing at a value set instead of `answerOption`. Answer it in a response (a QuestionnaireResponse with an item for it, its answer set with `forms.set_answer()`) and run `forms.check()` on the changed form and the response. What does the form engine need to show the options and check the answer?

   <details><summary>What you should see</summary>

   `check()` stops with `KeyError: 'answerOption'`: the engine only knows options listed in the form. With `answerValueSet`, the renderer must **expand** the value set (`ValueSet/$expand` on a terminology server, [Part 6](../terminology/)) to show the options, and the checker must ask whether the answer is in it (`ValueSet/$validate-code`). LHC-Forms can do the expansion itself when the form names a terminology server (the SDC `preferredTerminologyServer` extension).

   </details>

2. Change the weight's `observationLinkPeriod` to 30 days and run `forms/run.py` again. What does the nurse see?

   <details><summary>What you should see</summary>

   Three `FAIL` lines, which is the right outcome here: the weight is empty (the newest one is 40 days old), so the BMI is empty too, and the weight joins the list of required questions not yet answered. The rest of the run passes, because the nurse weighs the patient in the next step. An empty weight is what the period is for: the nurse measures it again instead of copying an old value.

   </details>

3. Add a `display` item at the top with instructions for the nurse (`{"linkId": "intro", "type": "display", "text": "…"}`) and run `forms/run.py`. Does `check()` need to change?

   <details><summary>What you should see</summary>

   `check()` needs no change: a display item has no answer and is never required. But the server's check fails, with `LinkId 'intro' not found in questionnaire`. The response points at the form as `…|1.0.0`, and the server still validates against the copy of version 1.0.0 it read before. Change `version` to `1.0.1` and everything passes. That is the rule anyway: a changed form is a new version, because every response records exactly which form it answered.

   </details>

4. Extract the headache answer as an Observation with a code of your choice. Should it be extracted when the answer is *No*?

   <details><summary>What you should see</summary>

   Usually yes. "No headache" is a finding a clinician may want to see in the record, and leaving it out makes "asked, and the answer was no" look the same as "never asked". Extract it as an Observation with `valueBoolean: false`, or with a code for absence. The code is a real choice: a local code works only inside the clinic, so prefer a SNOMED CT or LOINC concept ([Part 6](../terminology/)).

   </details>

## Sources

- HL7, *Structured Data Capture* 4.0.0 (STU 4), dated 24 March 2026 in its package: population, calculated expressions, behaviour, extraction and `$extract`, including the rule on unchanged populated answers ([hl7.org/fhir/uv/sdc](https://hl7.org/fhir/uv/sdc/)).
- HL7 FHIR R4, *Questionnaire* and *QuestionnaireResponse* ([hl7.org/fhir/R4/questionnaire.html](https://hl7.org/fhir/R4/questionnaire.html)).
- HL7 FHIR R4, the `variable`, `minValue`, `maxValue` and `questionnaire-unit` extensions.
- LHC-Forms 45.0.0 (17 December 2026), U.S. National Library of Medicine, and its list of supported SDC features ([lhncbc.github.io/lforms](https://lhncbc.github.io/lforms/)); used under its own terms of use.
- fhirpathpy 3.0.3, a FHIRPath engine for Python ([github.com/beda-software/fhirpath-py](https://github.com/beda-software/fhirpath-py)).
- Run against HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`), December 2026.

---
title: "Worked example: a quality measure end to end"
description: "Build a complete proportion measure for HbA1c control in diabetes: the definition in words, two CQL libraries, an exclusion, a stratifier, test patients and a run on a FHIR server."
sidebar:
  order: 15
  label: "15. Worked example: a measure"
---

This part builds a complete proportion measure: “Adults aged 18 to 75 with diabetes whose most recent HbA1c in the year is above 9%, or who had no HbA1c test.” It covers the clinical definition, two CQL libraries, a denominator exclusion and a stratifier, test patients with expected results, and the FHIR resources to run it on a server. Lower scores are better.

:::caution[A teaching measure]
This measure is simplified for teaching. It resembles published HbA1c poor-control measures, but leaves out most of their criteria and exclusions, uses made-up value sets, and has not been validated. Do not use it, or the reminder rule built on it in [Part 14](../cql-in-the-fhir-ecosystem/), for reporting or for patient care.
:::

This part is the guide's capstone: it uses most of what [Part 4](../anatomy-of-a-library/) to [Part 14](../cql-in-the-fhir-ecosystem/) teach, with every command and its output. [Part 16](../testing-your-cql/) then tests the measure it builds.

The libraries are `libraries/DiabetesCare.cql` and `libraries/DiabetesHbA1cPoorControl.cql` in `examples/cql`; `node run.mjs DiabetesHbA1cPoorControl amina.json,tariq.json,purnima.json,zahid.json,nadia.json,salma.json valuesets.json` runs the measure on all six test patients.

## Step 1: the clinical definition in words

| Population | Definition |
| --- | --- |
| Initial population | Patients aged 18 to 75 at the start of the year, with active diabetes and at least one finished office visit during the year |
| Denominator | Same as the initial population |
| Denominator exclusion | Patients who received palliative care (a completed procedure) during the year. Palliative care treats the discomfort, symptoms and stress of serious illness |
| Numerator | Patients whose most recent valid HbA1c in the year is above 9%, or who had no valid HbA1c in the year |
| Stratifier | Age at the start of the year: 18–44, 45–64, 65–75 |

Writing it in words first, and agreeing it with a clinician, is not optional. Most measure bugs are ambiguities in the words, not mistakes in the code.

## Step 2: a reusable clinical library

```cql
library DiabetesCare version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "LOINC": 'http://loinc.org'
codesystem "SNOMEDCT": 'http://snomed.info/sct'
codesystem "ConditionClinicalStatus": 'http://terminology.hl7.org/CodeSystem/condition-clinical'
codesystem "ConditionVerificationStatus": 'http://terminology.hl7.org/CodeSystem/condition-ver-status'

valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'

code "HbA1c": '4548-4' from "LOINC" display 'Hemoglobin A1c/Hemoglobin.total in Blood'
code "Active": 'active' from "ConditionClinicalStatus"
code "Recurrence": 'recurrence' from "ConditionClinicalStatus"
code "Relapse": 'relapse' from "ConditionClinicalStatus"
code "Refuted": 'refuted' from "ConditionVerificationStatus"
code "Entered in Error": 'entered-in-error' from "ConditionVerificationStatus"

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

define "Age at Start":
  AgeInYearsAt(date from start of "Measurement Period")

define "Is Adult":
  "Age at Start" >= 18

define "Active Diabetes":
  [Condition: "Diabetes"] C
    where (C.clinicalStatus ~ "Active" or C.clinicalStatus ~ "Recurrence" or C.clinicalStatus ~ "Relapse")
      and not (C.verificationStatus ~ "Refuted" or C.verificationStatus ~ "Entered in Error")

define "Has Diabetes":
  exists "Active Diabetes"

define "HbA1c Tests":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) during "Measurement Period"
      and (O.value as Quantity) is not null

define "Most Recent HbA1c":
  Last(
    "HbA1c Tests" O
      sort by (effective as dateTime).value
  )

define "Most Recent HbA1c Value":
  "Most Recent HbA1c".value as Quantity

define "Poor Control":
  "Most Recent HbA1c Value" > 9 '%'

define "HbA1c Values":
  "HbA1c Tests" O
    return (O.value as Quantity).value

define "Average HbA1c":
  Avg("HbA1c Values")
```

This library knows nothing about measures. It describes diabetes care facts that a measure, a reminder rule or a dashboard can all reuse.

## Step 3: the measure library

```cql
library DiabetesHbA1cPoorControl version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

valueset "Office Visit": 'http://example.org/fhir/ValueSet/office-visit'
valueset "Palliative Care": 'http://example.org/fhir/ValueSet/palliative-care'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

define "Qualifying Visits":
  [Encounter: "Office Visit"] E
    where E.status = 'finished'
      and E.period during "Measurement Period"

define "Initial Population":
  AgeInYearsAt(date from start of "Measurement Period") between 18 and 75
    and DC."Has Diabetes"
    and exists "Qualifying Visits"

define "Denominator":
  "Initial Population"

// Patients receiving palliative care are taken out of the denominator: tight HbA1c control is
// not a goal of their care. A completed procedure in the period counts, whether it records a
// time or a period.
define "Denominator Exclusion":
  exists (
    [Procedure: "Palliative Care"] P
      where P.status = 'completed'
        and ((P.performed as dateTime) during "Measurement Period"
          or (P.performed as Period) overlaps "Measurement Period")
  )

define "Numerator":
  DC."Most Recent HbA1c" is null
    or DC."Poor Control"

// The stratifier: one group per age band, at the start of the period.
define "Age Group":
  case
    when AgeInYearsAt(date from start of "Measurement Period") < 45 then '18-44'
    when AgeInYearsAt(date from start of "Measurement Period") < 65 then '45-64'
    else '65-75'
  end
```

Notice how closely the definitions follow the words in Step 1. A clinician can review this file.

Two things are worth a second look. The measure computes the age itself instead of using `DC."Age at Start"`: parameters belong to each library, so `DiabetesCare`'s `"Age at Start"` uses `DiabetesCare`'s own `"Measurement Period"`, and whether an engine passes the measure's period to included libraries depends on the engine. Keeping the period-dependent logic in the measure removes the doubt. And `"Denominator Exclusion"` accepts `performed` as a time or as a period, because `performed[x]` is a choice ([Part 11](../working-with-fhir-data/#pitfall-2-choice-elements-need-as-or-is)).

## Step 4: test patients and expected results

| Patient | Situation | Initial population | Numerator | Counted in numerator? |
| --- | --- | --- | --- | --- |
| Amina, 37 | Diabetes, two visits, latest valid HbA1c 9.4% | true | true | Yes |
| Tariq, 51 | Diabetes, one visit, HbA1c 7.0% | true | false | No |
| Purnima, 79 | Diabetes, HbA1c 10.2%, but over 75 | false | true | No: not in the denominator |
| Zahid, 35 | Diabetes, one visit, no HbA1c test | true | true | Yes: a missing test counts as poor control |
| Nadia, 30 | No diabetes, one visit | false | true | No: not in the denominator |
| Salma, 67 | Diabetes, one visit, HbA1c 10.4%, palliative care in August | true | true | No: excluded from the denominator |

Ages are at 1 January 2026. Every row was run through the engine and matched expectations. The score is 2 numerator patients out of 3 denominator patients who are not excluded: 66.7%. Salma is in the denominator and in the numerator's definition, but the exclusion takes her out of both counts, so she neither helps nor hurts the score.

`node tally.mjs` counts the measure the way a measure engine does, from the per-patient results, overall and for each age group:

<!-- check-output dir=examples/cql run="node tally.mjs" -->
```text
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
all patients  {"ip":4,"denominator":4,"exclusion":1,"numerator":2,"score":0.667}
age 18-44      {"ip":2,"denominator":2,"exclusion":0,"numerator":2,"score":1}
age 45-64      {"ip":1,"denominator":1,"exclusion":0,"numerator":0,"score":0}
age 65-75      {"ip":1,"denominator":1,"exclusion":1,"numerator":0,"score":null}
```

A stratum is the same measure for a subgroup: here everyone aged 18 to 44 is in poor control, and the 65 to 75 group has no one left once Salma is excluded, so it has no score. In the per-patient results, Purnima, aged 79, also gets `"Age Group"` `'65-75'`, because the stratifier's `else` takes everyone from 65 up; no count includes her, because she is not in the initial population. With real numbers, strata this small would also identify people; the [analytics guide](../../analytics/) covers suppressing them.

Six patients show that the logic works for typical cases. They do not test the edges. [Part 16](../testing-your-cql/) writes tests for every phrase of the definition, and those found three bugs in the first version of these libraries: a birthday on the first day of the year gave no answer, refuted diagnoses counted, and an HbA1c with no result made the patient look well controlled. The libraries above are the fixed versions.

```mermaid
flowchart TD
  All["6 test patients"] --> IP["Initial population: 4<br/>Amina, Tariq, Zahid, Salma"]
  All -. "Purnima: aged 79" .-> Out1["Not in population"]
  All -. "Nadia: no diabetes" .-> Out1
  IP --> Den["Denominator: 4"]
  Den -. "Salma: palliative care" .-> Ex["Denominator exclusion: 1"]
  Den --> Num["Numerator: 2<br/>Amina (9.4%), Zahid (no test)"]
  Den --> NotNum["Not in numerator: 1<br/>Tariq (7.0%)"]
  Num --> Score["Score: 2 / 3 = 66.7%<br/>(lower is better)"]
```

Purnima and Nadia show something important. CQL evaluates each population definition independently, so `"Numerator"` is `true` for them. The **measure evaluator** applies the population rules afterwards: a patient counts in the numerator only if they are also in the denominator. You do not need to repeat `"Denominator" and ...` inside the numerator, although some authors do for clarity.

## Step 5: terminology resources

The server needs the two value sets, with `url` values that match the CQL declarations exactly:

```json
{
  "resourceType": "ValueSet",
  "id": "diabetes",
  "url": "http://example.org/fhir/ValueSet/diabetes",
  "version": "1.0.0",
  "name": "Diabetes",
  "status": "active",
  "compose": {
    "include": [
      { "system": "http://snomed.info/sct", "concept": [{ "code": "44054006", "display": "Type 2 diabetes mellitus" }] },
      { "system": "http://hl7.org/fhir/sid/icd-10", "concept": [{ "code": "E11", "display": "Type 2 diabetes mellitus" }] }
    ]
  }
}
```

`office-visit` is made the same way, with SNOMED CT `185349003` (“Encounter for check up”). `server/build.py` writes both, from the codes in `data/` that the local tests use, and adds an `expansion` listing the codes, so the server can use them without loading SNOMED CT or ICD-10. A real measure would use a published, much larger value set.

## Step 6: package the libraries

`make_library.py`, in `examples/cql`, turns a `.cql` file into a Library resource. The whole of its work is this: base64-encode the CQL and put it in `content`:

```python
with open(path, "rb") as f:
    data = base64.b64encode(f.read()).decode("ascii")

library = {
    "resourceType": "Library",
    "id": name,
    "url": f"{base}/Library/{name}",
    "version": version,
    "name": name,
    "status": "draft",
    "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/library-type", "code": "logic-library"}]},
    "content": [{"contentType": "text/cql", "data": data}],
}
```

From `examples/cql`:

```bash
mkdir -p server/out
python3 make_library.py DiabetesCare 1.0.0 libraries/DiabetesCare.cql http://example.org/fhir > server/out/Library-DiabetesCare.json
python3 make_library.py DiabetesHbA1cPoorControl 1.0.0 libraries/DiabetesHbA1cPoorControl.cql http://example.org/fhir > server/out/Library-DiabetesHbA1cPoorControl.json
```

`server/out/` is ignored by git. `server/build.py`, which Step 7 runs, writes the same two files there.

The HAPI clinical reasoning module translates CQL to ELM itself and ships FHIRHelpers built in, so these minimal Library resources are enough to start. For engines that cannot translate CQL, and for published libraries generally, include the compiled ELM too: translate with `node tooling/translate.mjs DiabetesCare` ([Part 18](../existing-tooling/#in-javascript)), then give the ELM file as a fifth argument, and the Library gets a second `content` entry of type `application/elm+json`:

```bash
node tooling/translate.mjs DiabetesCare
python3 make_library.py DiabetesCare 1.0.0 libraries/DiabetesCare.cql http://example.org/fhir tooling/elm/DiabetesCare.json > server/out/Library-DiabetesCare-elm.json
```

<!-- check-output dir=examples/cql run="python3 pages/run_block.py worked-example.md 'mkdir -p server/out' 'node tooling/translate.mjs DiabetesCare'" -->
```text
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
wrote tooling/elm/DiabetesCare.json
wrote tooling/elm/FHIRHelpers.json
```

The translator writes the ELM of `DiabetesCare` and of the library it includes, FHIRHelpers, to `tooling/elm/`; the Library with both `content` entries is `server/out/Library-DiabetesCare-elm.json`.

In a published IG, the IG Publisher does this for you: CQL files in `input/cql` are translated, checked and attached to their Library resources as part of the build (the [FHIR guide's Part 12](../../fhir/writing-an-ig/) builds an IG).

## Step 7: load and evaluate on HAPI

Now run the same measure inside a FHIR server, with the server from [Part 3](../first-library/#running-cql-on-a-local-fhir-server) at `http://localhost:8080/fhir` (in the workbench, the `cql` profile). The server needs everything the measure refers to, as FHIR resources:

| File, in `server/out/` | What it is |
|---|---|
| `ValueSet-diabetes.json`, `ValueSet-office-visit.json`, `ValueSet-palliative-care.json` | The value sets of Step 5, and the one the exclusion uses |
| `Library-DiabetesCare.json`, `Library-DiabetesHbA1cPoorControl.json` | The two libraries of Step 6 |
| `Measure-diabetes-hba1c-poor-control.json` | The Measure from [Part 14](../cql-in-the-fhir-ecosystem/#measure-quality-measures), with an `id` on its group and each population, the exclusion and the stratifier |
| `amina-transaction.json` and five more | Each test patient's record as a transaction Bundle |

`server/build.py` writes them all. Load them, printing each status so that a failure shows. From the root of the guides repository:

```bash
cd examples/cql
python3 server/build.py
BASE=http://localhost:8080/fhir
JSON='Content-Type: application/fhir+json'

for r in ValueSet-diabetes ValueSet-office-visit ValueSet-palliative-care Library-DiabetesCare Library-DiabetesHbA1cPoorControl Measure-diabetes-hba1c-poor-control; do
  type=${r%%-*}; id=${r#*-}
  echo "$r $(curl -s -o /dev/null -w '%{http_code}' -X PUT "$BASE/$type/$id" -H "$JSON" --data @server/out/$r.json)"
done

for p in amina tariq purnima zahid nadia salma; do
  echo "$p $(curl -s -o /dev/null -w '%{http_code}' -X POST "$BASE" -H "$JSON" --data @server/out/$p-transaction.json)"
done
```

<!-- check-output dir=. run="python3 examples/cql/pages/run_block.py worked-example.md 'for r in ValueSet-diabetes'" mask=" 20[01]$" -->
```text
...
ValueSet-diabetes 201
ValueSet-office-visit 201
ValueSet-palliative-care 201
Library-DiabetesCare 201
Library-DiabetesHbA1cPoorControl 201
Measure-diabetes-hba1c-poor-control 201
amina 200
tariq 200
purnima 200
zahid 200
nadia 200
salma 200
```

The first lines, trimmed here, are the files `server/build.py` writes. Each `PUT` line ends in `201` (created), or `200` when you run it again and it replaces what is there; each transaction answers `200`. The two requests of [Part 14](../cql-in-the-fhir-ecosystem/#evaluating-a-measure) work from now on, if you skipped them there. Then evaluate, for one patient and for everyone:

```bash
curl -s "$BASE/Measure/diabetes-hba1c-poor-control/\$evaluate-measure?periodStart=2026-01-01&periodEnd=2026-12-31&subject=Patient/amina-01"
curl -s "$BASE/Measure/diabetes-hba1c-poor-control/\$evaluate-measure?periodStart=2026-01-01&periodEnd=2026-12-31&reportType=population"
```

The answer is a **MeasureReport**, one for each request. Trimmed to the population report's main lines:

<!-- check-output dir=. run="python3 examples/cql/pages/run_block.py worked-example.md 'for r in ValueSet-diabetes' 'reportType=population'" -->
```text
...
  "status": "complete",
  "type": "summary",
  "measure": "http://example.org/fhir/Measure/diabetes-hba1c-poor-control|1.0.0",
...
  "period": {
    "start": "2026-01-01T00:00:00+00:00",
    "end": "2026-12-31T23:59:59+00:00"
  },
  "improvementNotation": {
...
      "code": "decrease"
...
      "id": "initial-population",
...
      "count": 4
    }, {
      "id": "denominator",
...
      "count": 4
    }, {
      "id": "denominator-exclusion",
...
      "count": 1
    }, {
      "id": "numerator",
...
      "count": 2
    } ],
    "measureScore": {
      "value": 0.33333333333333337
    },
    "stratifier": [ {
      "id": "age-group",
...
          "count": 0
...
```

The counts are what the local engine found in Step 4: 4 in the denominator, 1 excluded and 2 in the numerator. The score is not the 0.667 you might expect, and the stratifier is empty: see the next section.

The **measurement period** the server uses is not the library's default. HAPI builds it from `periodStart` and `periodEnd` as the closed interval from `2026-01-01T00:00:00` to `2026-12-31T23:59:59`, in the server's time zone (UTC here), as the report's `period` shows. The library's default is half-open, up to midnight on 1 January 2027, at the evaluator's local time. Results near midnight at the edges of the year can differ between the two, which is one of the time zone effects [Part 16](../testing-your-cql/) tests. `server/run.py` does all of this with checks, and CI runs it twice on every change. Step 8 adds two more operations.

## Step 8: what the measure needs, and who has a gap

A measure has a life after its first evaluation. Two more operations from the clinical reasoning module cover the common next questions.

**What data does it read?** Before a site can report a measure, its team must know which resources, codes and value sets the logic touches. `$data-requirements` works this out from the compiled logic. In the same shell as Step 7, which set `BASE` and `JSON`:

```bash
curl -s "$BASE/Measure/diabetes-hba1c-poor-control/\$data-requirements?periodStart=2026-01-01&periodEnd=2026-12-31"
```

<!-- check-output dir=. run="python3 examples/cql/pages/run_block.py worked-example.md 'for r in ValueSet-diabetes' 'data-requirements?periodStart'" -->
```text
...
      "code": "module-definition"
...
    "type": "Observation",
...
    "mustSupport": [ "code", "status", "effective", "value" ],
...
    "type": "Condition",
    "profile": [ "http://hl7.org/fhir/StructureDefinition/Condition" ],
    "mustSupport": [ "code", "clinicalStatus", "verificationStatus" ],
    "codeFilter": [ {
      "path": "code",
      "valueSet": "http://example.org/fhir/ValueSet/diabetes"
...
```

The answer is a Library of type `module-definition`, shown here trimmed to a few lines. Its `dataRequirement` list names Condition (filtered by the diabetes value set, reading `code`, `clinicalStatus` and `verificationStatus`), Encounter (office-visit value set), Observation (LOINC 4548-4, reading `code`, `status`, `effective` and `value`), Patient and Procedure (palliative-care value set). Its `relatedArtifact` list names every library, code system and value set the measure depends on, and `parameter` lists the populations and the measurement period. A data team can map that list to their own system before anything runs; the IG Publisher and measure tooling put the same content into published measures as an *effective data requirements* Library.

**Who has a gap?** A quality team wants a worklist more than a score: which patients still need action this year. The [Da Vinci DEQM](https://hl7.org/fhir/us/davinci-deqm/) IG (Data Exchange for Quality Measures, a US IG) defines `$care-gaps` for this, and HAPI implements it:

```bash
curl -s -X PUT "$BASE/Organization/default" -H "$JSON" --data '{"resourceType":"Organization","id":"default","name":"Example clinic"}'
curl -s "$BASE/Measure/\$care-gaps?periodStart=2026-01-01&periodEnd=2026-12-31&subject=Patient/amina-01&status=open-gap&status=closed-gap&measureId=diabetes-hba1c-poor-control"
```

<!-- check-output dir=. run="python3 examples/cql/pages/run_block.py worked-example.md 'for r in ValueSet-diabetes' 'Organization/default'" -->
```text
...
  "name": "Example clinic"
...
  "resourceType": "Parameters",
...
      "type": "document",
...
          "resourceType": "DetectedIssue",
...
                "code": "open-gap",
...
```

Trimmed to a few lines again: the first command prints the Organization it stored, the second the gaps report. The first line creates the Organization HAPI names as the report's author by default; without it the operation fails with `Resource Organization/default is not known`. The answer is a Parameters resource holding a gaps report: a document Bundle with a Composition, the patient's MeasureReport, the evidence resources, and a **DetectedIssue** whose gap status is `open-gap` or `closed-gap`. Because this measure's improvement notation is *decrease*, being in the numerator is the gap: Amina (HbA1c above 9%) and Zahid (no HbA1c test) get `open-gap`; Tariq (controlled) and Salma (excluded) get `closed-gap`. Purnima and Nadia are not in the initial population; DEQM calls that `not-applicable`, and with only the two statuses asked for they get no report. `server/run.py` checks all of this.

Beyond these, a measure is versioned and published like any IG content, and DEQM also defines how a reporter submits MeasureReports and data to a receiver. Those are exchange questions; the [HIE guide](../../hie/) covers exchange in general.

## Known limits of HAPI 9.0.0

Five things in HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`, checked on 26 and 27 December 2026) affect every guide on this site that runs CQL on it. This section is the one place they are recorded; when a newer release fixes them, the site moves to it.

**CQL fails against the server's own data.** With HAPI's default settings, `$evaluate-measure` on this measure gives every count as 0, and the report's contained OperationOutcome says, once per patient:

This output is from a run with HAPI's default settings on 24 December 2026; CI runs the server with the setting described below, so it does not reproduce it.

```text
Exception for subjectId: Patient/amina-01, Message: class ca.uhn.fhir.rest.param.CompositeParam cannot be cast to class ca.uhn.fhir.rest.param.DateParam ...
```

The CQL compiler's *date range optimisation* turns a date filter in a retrieve into a search parameter, and HAPI then fails to run that search. Turning the optimisation off, with the `SPRING_APPLICATION_JSON` setting in [Part 3](../first-library/#running-cql-on-a-local-fhir-server), makes the engine filter dates itself, and the counts come out right. The workbench sets it. The same error is what made `$apply` fail in an earlier version of the [CDS Hooks guide](../../cds-hooks/plandefinition-and-apply/#read-the-answer-carefully). Note that the failure is silent: the HTTP status is 200 and the report says 0. Always read a report's contained OperationOutcome.

**The score is inverted when lower is better.** For a proportion measure with `improvementNotation` *decrease*, HAPI 9.0.0 reports 1 minus the proportion: 0.333 here, not 2/3. With `improvementNotation` removed, the same evaluation reports 0.667. Before you publish or compare scores from any engine, compute the proportion from the counts yourself and check that the engine agrees.

**Stratifiers come back empty.** The report has the stratifier, but as one stratum with no value and every count 0, where the local tally above has three. The [SMART Guidelines guide](../../smart/indicators/) found the same with its indicators. Until a release fixes it, compute strata from per-patient results, as `tally.mjs` does, or with `reportType=subject` per patient.

**A value set it could not find stays missing.** If you evaluate the measure before loading a value set it uses, HAPI 9.0.0 reports `Unable to locate ValueSet ...`, and keeps reporting it after you load the value set, until the server restarts. Load every value set before the first evaluation; the commands above do.

**A question asked too early keeps its old answer for about a minute.** HAPI's JPA server reuses the result of an identical search for one minute by default, and the clinical reasoning operations read the data by searching. So if you ask `$cql` or `$evaluate-measure` before a patient is loaded, the answer stays the same for about a minute after that first question, even after the load succeeds, with HTTP status 200 and no error. In our runs `$cql` kept answering `unknown`, and a population report kept its old counts (1 patient where 2 were loaded), until 61 to 69 seconds after the first question. Load everything before the first evaluation, as the commands above do. If you asked too early, wait a little over a minute and ask again, or send the request with the header `Cache-Control: no-cache`: with it, both operations answered from the new data at once. `server/run.py` sends that header with every request.

## Population basis: counting encounters, not patients

Every population here is a Boolean, so the measure counts **patients**. Many real measures count something else: each emergency visit, say, for "visits where the patient was seen within an hour". Such a measure declares its population basis as `Encounter` (an extension on the Measure group), and each population definition returns a **list** of encounters instead of true or false:

```cql
define "Encounter Initial Population":
  [Encounter: "Office Visit"] E
    where E.status = 'finished' and E.period during "Measurement Period"
```

A patient with three qualifying visits then adds 3 to the count. The numerator and denominator must use the same basis, and are usually built from the initial population (`"Encounter Initial Population" E where ...`). Ratio measures go a step further, with a different basis on top and bottom, and continuous-variable measures add a *measure observation* function that turns each item into a number, such as the minutes a visit lasted. `libraries/MeasureShapes.cql` holds this example, compiled by `npm run verify`.

## What a real measure adds

- **More exclusions, and exceptions** (a reason the patient was not tested, which removes them from the denominator only if they are not in the numerator).
- **Supplemental data,** such as sex and ethnicity, reported for every population, beside the stratifiers.
- **Published value sets** with pinned versions.
- **A profile model** such as QI-Core, with its common libraries.
- **Hundreds of test cases,** reviewed by clinicians, and a written specification.

## Cleaning up

When you are done with this guide, these are safe to delete, in `examples/cql`; every lab writes them again:

- `node_modules/`: the translator and the engine, which `npm ci` installs again.
- `server/out/`: the resources `server/build.py` and Step 6 write.
- `tooling/elm/`: the ELM files `tooling/translate.mjs` writes.
- `vscode/`: the folder layout `vscode_layout.py` writes ([Part 16](../testing-your-cql/#the-folder-layout-igs-and-vs-code-use)).
- `~/my-cql/`, if you made it: your own libraries and copies of the test data.

Git ignores all of these. To stop the FHIR server and delete everything loaded into it, run `docker compose --profile cql down -v` in the repository's `workbench` folder, or, if you started the server with the `docker run` command of [Part 3](../first-library/#running-cql-on-a-local-fhir-server), `docker rm -f fhir-cr`.

## Things to try

1. Run `node tally.mjs`. Salma, born in March 1958, is 67 at the start of 2026 and in the 65-75 group, yet that group's score is `null`. Why?

   <details><summary>What you should see</summary>

   She is the group's only patient and she is excluded (palliative care in August), so its denominator after exclusions is 0, and 0/0 has no value. Small strata like this are also why published results suppress small groups.

   </details>

2. Ask `$care-gaps` about Purnima (`Patient/purnima-03`) with `status=not-applicable`. What comes back?

   <details><summary>What you should see</summary>

   A gaps report whose DetectedIssue has gap status `not-applicable`: Purnima is not in the initial population, so the measure does not apply to her. With only `open-gap` and `closed-gap` asked for, she gets no report.

   </details>

## Sources

- HL7, [FHIR R4 Measure operations](https://hl7.org/fhir/R4/measure-operations.html), including `$evaluate-measure` and `$data-requirements`.
- HL7, [Da Vinci DEQM](https://hl7.org/fhir/us/davinci-deqm/) IG, for `$care-gaps` and the gap status codes.
- HAPI FHIR, [JPA server configuration](https://hapifhir.io/hapi-fhir/docs/server_jpa/configuration.html), on search result caching (one minute by default, and `Cache-Control: no-cache`), read on 27 December 2026; measured on `hapiproject/hapi:v9.0.0-1` the same day.
- cqframework, [clinical-reasoning](https://github.com/cqframework/clinical-reasoning) source, for HAPI's operations and their defaults.
- `examples/cql/server/run.py` and the commands on this page, run against `hapiproject/hapi:v9.0.0-1` on 26 December 2026; `tally.mjs` with the workbench engine.
- HL7, [Quality Measure IG](https://hl7.org/fhir/us/cqfmeasures/measure-conformance.html), "Proportion measure scoring", for how the populations combine into the score.

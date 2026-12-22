---
title: "Worked example: a quality measure end to end"
description: "This part builds a complete proportion measure: “Adults aged 18 to 75 with diabetes whose most recent HbA1c in the year is above 9%, or who had no HbA1c test.” It covers the clinical definition, two C."
sidebar:
  order: 15
  label: "15. Worked example: a measure"
---

This part builds a complete proportion measure: “Adults aged 18 to 75 with diabetes whose most recent HbA1c in the year is above 9%, or who had no HbA1c test.” It covers the clinical definition, two CQL libraries, test patients with expected results, and the FHIR resources to run it on a server. Lower scores are better.

## Step 1: the clinical definition in words

| Population | Definition |
| --- | --- |
| Initial population | Patients aged 18 to 75 at the start of the year, with active diabetes and at least one finished office visit during the year |
| Denominator | Same as the initial population |
| Numerator | Patients whose most recent valid HbA1c in the year is above 9%, or who had no valid HbA1c in the year |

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

define "Numerator":
  DC."Most Recent HbA1c" is null
    or DC."Poor Control"
```

Notice how closely the definitions follow the words in Step 1. A clinician can review this file.

## Step 4: test patients and expected results

| Patient | Situation | Initial population | Numerator | Counted in numerator? |
| --- | --- | --- | --- | --- |
| Amina, 37 | Diabetes, two visits, latest valid HbA1c 9.4% | true | true | Yes |
| Karim, 51 | Diabetes, one visit, HbA1c 7.0% | true | false | No |
| Rina, 79 | Diabetes, HbA1c 10.2%, but over 75 | false | true | No: not in the denominator |
| Jamal, 35 | Diabetes, one visit, no HbA1c test | true | true | Yes: a missing test counts as poor control |
| Nadia, 30 | No diabetes, one visit | false | true | No: not in the denominator |

Ages are at 1 January 2026. Every row was run through the engine and matched expectations. The score is 2 out of 3 denominator patients: 66.7%.

Five patients show that the logic works for typical cases. They do not test the edges. [Part 16](../testing-your-cql/) writes tests for every phrase of the definition, and those found three bugs in the first version of these libraries: a birthday on the first day of the year gave no answer, refuted diagnoses counted, and an HbA1c with no result made the patient look well controlled. The libraries above are the fixed versions.

```mermaid
flowchart TD
  All["5 test patients"] --> IP["Initial population: 3<br/>Amina, Karim, Jamal"]
  All -. "Rina: aged 79" .-> Out1["Not in population"]
  All -. "Nadia: no diabetes" .-> Out1
  IP --> Den["Denominator: 3"]
  Den --> Num["Numerator: 2<br/>Amina (9.4%), Jamal (no test)"]
  Den --> NotNum["Not in numerator: 1<br/>Karim (7.0%)"]
  Num --> Score["Score: 2 / 3 = 66.7%<br/>(lower is better)"]
```

Rina and Nadia show something important. CQL evaluates each population definition independently, so `"Numerator"` is `true` for them. The **measure evaluator** applies the population rules afterwards: a patient counts in the numerator only if they are also in the denominator. You do not need to repeat `"Denominator" and ...` inside the numerator, although some authors do for clarity.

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
      { "system": "http://snomed.info/sct", "concept": [{ "code": "44054006", "display": "Diabetes mellitus type 2" }] },
      { "system": "http://hl7.org/fhir/sid/icd-10", "concept": [{ "code": "E11", "display": "Type 2 diabetes mellitus" }] }
    ]
  }
}
```

Create `office-visit` the same way, with SNOMED CT `185349003` (“Encounter for check up”). A real measure would use a published, much larger value set.

## Step 6: package the libraries

This small Python script turns a `.cql` file into a Library resource:

```python
import base64, json, sys

name, version, path, base = sys.argv[1:5]  # e.g. DiabetesCare 1.0.0 DiabetesCare.cql http://example.org/fhir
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
print(json.dumps(library, indent=2))
```

```bash
python3 make_library.py DiabetesCare 1.0.0 DiabetesCare.cql http://example.org/fhir > Library-DiabetesCare.json
python3 make_library.py DiabetesHbA1cPoorControl 1.0.0 DiabetesHbA1cPoorControl.cql http://example.org/fhir > Library-DiabetesHbA1cPoorControl.json
```

The HAPI clinical reasoning module translates CQL to ELM itself and ships FHIRHelpers built in, so these minimal Library resources are enough to start.

## Step 7: load and evaluate on HAPI

With the server from [Part 3](../first-library/) running at `http://localhost:8080/fhir`:

```bash
BASE=http://localhost:8080/fhir
JSON='Content-Type: application/fhir+json'

for r in ValueSet-diabetes ValueSet-office-visit Library-DiabetesCare Library-DiabetesHbA1cPoorControl Measure-diabetes-hba1c-poor-control; do
  type=${r%%-*}; id=${r#*-}
  curl -s -X PUT "$BASE/$type/$id" -H "$JSON" --data @"$r.json" > /dev/null
done

# Load the five test patients (transaction Bundles of their data)
for p in amina karim rina jamal nadia; do
  curl -s -X POST "$BASE" -H "$JSON" --data @"$p-transaction.json" > /dev/null
done

# One patient
curl -s "$BASE/Measure/diabetes-hba1c-poor-control/\$evaluate-measure?periodStart=2026-01-01&periodEnd=2026-12-31&subject=Patient/amina-01"

# Everyone
curl -s "$BASE/Measure/diabetes-hba1c-poor-control/\$evaluate-measure?periodStart=2026-01-01&periodEnd=2026-12-31&reportType=population"
```

Use the Measure JSON from [Part 14](../cql-in-the-fhir-ecosystem/), saved as `Measure-diabetes-hba1c-poor-control.json`. The population report should show 3 in the denominator, 2 in the numerator and a score of about 0.667. As noted in [Part 3](../first-library/), these server commands follow the HAPI documentation but were not run while preparing this guide. The CQL and its results were.

## What a real measure adds

- **Exclusions and exceptions,** such as patients in hospice or palliative care, using the denominator exclusion population.
- **Stratifiers,** such as age bands, and **supplemental data,** such as sex.
- **Published value sets** with pinned versions.
- **A profile model** such as QI-Core, with its common libraries.
- **Hundreds of test cases,** reviewed by clinicians, and a written specification.

library Exercises version '1.0.0'

// Answers to the "Things to try" exercises in the CQL guide, one block per part.
// Run: node run.mjs Exercises amina.json valuesets.json

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "LOINC": 'http://loinc.org'
codesystem "SNOMEDCT": 'http://snomed.info/sct'
codesystem "RxNorm": 'http://www.nlm.nih.gov/research/umls/rxnorm'
codesystem "ICD10": 'http://hl7.org/fhir/sid/icd-10'

valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'

code "HbA1c": '4548-4' from "LOINC"
code "Metformin 500 mg": '861007' from "RxNorm"
code "E11": 'E11' from "ICD10"

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

// Part 2
define "P2 Final Observations": Count([Observation] O where O.status = 'final')

// Part 3
define "P3 Encounter Count": Count([Encounter])

// Part 4
define function "Triple"(x Integer) returns Integer:
  x * 3

define "P4 Tripled": "Triple"(14)

// Part 5
define "P5 Null And False": null and false
define "P5 Null Or True": null or true
define "P5 Equal To Null": 1 = null
define "P5 Null Equivalent Null": (null as Integer) ~ (null as Integer)
define "P5 Coalesce": Coalesce(null, 3)

// Part 6
define "P6 Metformin Orders": Count([MedicationRequest: "Metformin 500 mg"])
define "P6 HbA1c Retrieved": Count([Observation: "HbA1c"])

// Part 7
define "P7 Unsorted Attempt":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
    return (O.value as Quantity).value
    sort desc

define "P7 Valid HbA1c Values Descending":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
    return (O.value as Quantity).value.value
    sort desc

define "P7 Valid HbA1c In Period":
  Count(
    [Observation: "HbA1c"] O
      where O.status in { 'final', 'amended', 'corrected' }
        and (O.effective as dateTime) during "Measurement Period"
  )

// Part 8
define "P8 Age At End Of 2026": years between @1988-04-12 and @2026-12-31
define "P8 October Test Within 3 Months":
  exists (
    [Observation: "HbA1c"] O
      where O.id = 'a1c-oct'
        and (O.effective as dateTime) 3 months or less before @2026-12-31T00:00:00.0+06:00
  )

// Part 9
define "P9 Values": "P7 Valid HbA1c Values Descending"
define "P9 Highest": Max("P9 Values")
define "P9 Lowest": Min("P9 Values")
define "P9 Average": Round(Avg("P9 Values"), 2)
define "P9 Empty Sum": Sum(List<Integer> { })
define "P9 Empty Count": Count(List<Integer> { })

// Part 10
define "P10 ICD10 E11 In Diabetes": "E11" in "Diabetes"

// Part 11
define "P11 Observations With A Period": Count([Observation] O where O.effective is Period)

// Part 12
define fluent function isValid(O Observation):
  O.status in { 'final', 'amended', 'corrected' }

define "P12 Valid HbA1c Count": Count([Observation: "HbA1c"] O where O.isValid())

// Part 19
define "P19 Divide By Zero": 1 / 0

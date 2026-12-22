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

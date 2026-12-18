library HbA1cReminder version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

codesystem "LOINC": 'http://loinc.org'
code "HbA1c": '4548-4' from "LOINC"

context Patient

define "Recent HbA1c":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) 6 months or less before Now()

define "Needs HbA1c":
  DC."Has Diabetes" and not exists "Recent HbA1c"

define "Recommendation":
  if "Needs HbA1c"
    then 'Order an HbA1c test: none recorded in the last 6 months.'
  else null

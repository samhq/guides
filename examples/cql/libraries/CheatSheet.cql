library CheatSheet version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
codesystem "LOINC": 'http://loinc.org'
code "HbA1c": '4548-4' from "LOINC"
context Patient
define "Q":
  [Observation: "HbA1c"] O
    let v: O.value as Quantity
    with [Encounter] E such that (O.effective as dateTime) same day as start of E.period
    where O.status in { 'final', 'amended', 'corrected' }
    return Tuple { id: O.id, value: v }
    sort by value desc
define "Q2":
  [Observation: "HbA1c"] O
    let v: (O.value as Quantity).value.value
    where O.status in { 'final', 'amended', 'corrected' }
    return Tuple { id: O.id.value, result: v }
    sort by result desc

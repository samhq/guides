library Queries version '1.0.0'

using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "LOINC": 'http://loinc.org'
code "HbA1c": '4548-4' from "LOINC"
valueset "Office Visit": 'http://example.org/fhir/ValueSet/office-visit'
valueset "Diabetes Medications": 'http://example.org/fhir/ValueSet/diabetes-meds'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

define "Visits":
  [Encounter: "Office Visit"] E
    where E.status = 'finished'
      and E.period during "Measurement Period"

define "Visits With HbA1c Same Day":
  "Visits" E
    with [Observation: "HbA1c"] O
      such that (O.effective as dateTime) same day as start of E.period

define "Visits Without HbA1c":
  "Visits" E
    without [Observation: "HbA1c"] O
      such that (O.effective as dateTime) same day as start of E.period

define "Visit Summaries":
  "Visits" E
    let visitMinutes: duration in minutes of E.period
    return Tuple { id: E.id, date: date from start of E.period, visitMinutes: visitMinutes }
    sort by date

define "Visit Dates":
  "Visits" E
    return date from start of E.period

define "Visit Count":
  Count("Visits")

define "Total Visit Minutes":
  "Visits" E
    aggregate total starting 0: total + duration in minutes of E.period

define "Visit And Med Pairs":
  from
    "Visits" E,
    [MedicationRequest: "Diabetes Medications"] M
  where M.authoredOn same day as start of E.period
  return Tuple { visit: E.id, medication: M.id }

define "On Diabetes Medication":
  exists ([MedicationRequest: "Diabetes Medications"] M where M.status = 'active')

define "Gender":
  Patient.gender

define "First Name":
  Patient.name.given.first()

define "With Ids": "Visits With HbA1c Same Day" V return V.id.value
define "Without Ids": "Visits Without HbA1c" V return V.id.value

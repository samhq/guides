/*
  Anatomy of a CQL library
*/
library Anatomy version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

codesystem "LOINC": 'http://loinc.org'
codesystem "SNOMEDCT": 'http://snomed.info/sct' version 'http://snomed.info/sct/900000000000207008/version/20250901'

valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'
valueset "Diabetes Pinned": 'http://example.org/fhir/ValueSet/diabetes' version '1.0.0'

code "HbA1c": '4548-4' from "LOINC" display 'Hemoglobin A1c/Hemoglobin.total in Blood'
code "Type 2 diabetes": '44054006' from "SNOMEDCT" display 'Diabetes mellitus type 2'

concept "HbA1c Tests": { "HbA1c" } display 'HbA1c'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)
parameter "Threshold" Decimal default 9.0
parameter "Site Name" String

context Patient

// A public expression (the default)
define "Has Diabetes":
  DC."Has Diabetes"

// A private expression, hidden from libraries that include this one
define private "Helper":
  "Threshold" + 0.0

define public "Threshold Used":
  "Helper"

define function "Double"(x Integer) returns Integer:
  x * 2

define "Doubled": "Double"(21)

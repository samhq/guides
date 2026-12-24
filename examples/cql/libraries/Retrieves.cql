library Retrieves version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
codesystem "LOINC": 'http://loinc.org'
codesystem "SNOMEDCT": 'http://snomed.info/sct'
valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'
code "HbA1c": '4548-4' from "LOINC"
code "Type 2 diabetes": '44054006' from "SNOMEDCT"
context Patient
define "All Conditions": [Condition]
define "By Value Set": [Condition: "Diabetes"]
define "By Code": [Condition: "Type 2 diabetes"]
define "Explicit Path In": [Condition: code in "Diabetes"]
define "Explicit Path Equiv": [Observation: code ~ "HbA1c"]
define "Count A": Count("By Value Set")
define "Count B": Count("By Code")
define "Count C": Count("Explicit Path In")
define "Count D": Count("Explicit Path Equiv")

// Part 6, "Retrieving in another context": a related-context retrieve. Here the related patient is the
// current one, so the result equals [Observation]; real uses point at another record, such as a mother's.
define "This Patient": [Patient]
define "Observations Via Related Context": ["This Patient" -> Observation]

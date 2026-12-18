library Terms version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
codesystem "SNOMEDCT": 'http://snomed.info/sct'
codesystem "ICD10": 'http://hl7.org/fhir/sid/icd-10'
valueset "Diabetes": 'http://example.org/fhir/ValueSet/diabetes'
code "Type 2 diabetes": '44054006' from "SNOMEDCT" display 'Diabetes mellitus type 2'
code "E11": 'E11' from "ICD10"
concept "T2DM": { "Type 2 diabetes", "E11" } display 'Type 2 diabetes'
context Patient
define "Code In VS": "Type 2 diabetes" in "Diabetes"
define "Concept In VS": "T2DM" in "Diabetes"
define "FHIR Concept In VS": exists ([Condition] C where C.code in "Diabetes")
define "FHIR Concept Equiv Code": exists ([Condition] C where C.code ~ "Type 2 diabetes")
define "Inline Code": Code '44054006' from "SNOMEDCT" ~ "Type 2 diabetes"

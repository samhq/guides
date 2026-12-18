library FirstPatient version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

context Patient

define "Birth Date":
  Patient.birthDate

define "Age On 18 Dec 2026":
  AgeInYearsAt(@2026-12-18)

define "Is Female":
  Patient.gender = 'female'

define "Observation Count":
  Count([Observation])

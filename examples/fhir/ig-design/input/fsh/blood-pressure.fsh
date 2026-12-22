Profile: ClinicBloodPressure
Parent: $bp
Id: clinic-blood-pressure
Title: "Clinic Blood Pressure"
Description: "A blood pressure reading taken at a clinic: the core FHIR blood pressure profile, plus who took it, for which clinic patient, and in what position."
* subject only Reference(ClinicPatient)
* subject MS
* effective[x] only dateTime
* performer 1..* MS
* extension contains MeasurementPosition named position 0..1 MS
* obeys clinic-bp-1
// The core blood pressure profile requires a LOINC coding through slices, but leaves
// each coding list at 0..*. The IG Publisher reports that as an error, so tighten it here.
* code.coding 1..*
* component[SystolicBP].code.coding 1..*
* component[DiastolicBP].code.coding 1..*

Invariant: clinic-bp-1
Description: "Systolic pressure must be higher than diastolic pressure."
Expression: "component.where(code.coding.exists(code = '8480-6')).value.ofType(Quantity).value > component.where(code.coding.exists(code = '8462-4')).value.ofType(Quantity).value"
Severity: #error

Extension: MeasurementPosition
Id: measurement-position
Title: "Measurement position"
Description: "The patient's position when the measurement was taken."
Context: Observation
* value[x] only CodeableConcept
* value[x] 1..1
* value[x] from MeasurementPositionVS (required)

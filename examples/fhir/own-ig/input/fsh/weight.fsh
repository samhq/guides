Alias: $loinc = http://loinc.org
Alias: $ucum = http://unitsofmeasure.org
Alias: $obs-category = http://terminology.hl7.org/CodeSystem/observation-category

Profile: ClinicBodyWeight
Parent: Observation
Id: clinic-body-weight
Title: "Clinic body weight"
Description: "A body weight measured at a clinic, in kilograms."
* status MS
* category 1..* MS
* category = $obs-category#vital-signs
* code = $loinc#29463-7
* subject 1..1 MS
* subject only Reference(Patient)
* effective[x] 1..1 MS
* effective[x] only dateTime
* value[x] 1..1 MS
* value[x] only Quantity
* valueQuantity = $ucum#kg
* valueQuantity.value 1..1
* obeys weight-1

Invariant: weight-1
Description: "A weight must be more than 0 and less than 500 kg."
Expression: "value.ofType(Quantity).value > 0 and value.ofType(Quantity).value < 500"
Severity: #error

Instance: weight-rina
InstanceOf: ClinicBodyWeight
Title: "Rina's weight"
Description: "Rina Akter weighed 58.4 kg at the clinic."
Usage: #example
* status = #final
* category = $obs-category#vital-signs
* code = $loinc#29463-7
* subject.display = "Rina Akter"
* effectiveDateTime = "2026-12-01T09:30:00+06:00"
* valueQuantity = 58.4 'kg' "kg"

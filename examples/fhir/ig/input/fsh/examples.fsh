Instance: patient-rina
InstanceOf: ClinicPatient
Title: "Rina, a clinic patient"
Description: "An example patient with a clinic number and a preferred script."
Usage: #example
* identifier[clinicNumber].value = "CN-000123"
* name.given = "Rina"
* name.family = "Akter"
* gender = #female
* birthDate = "1990-04-12"
* extension[preferredScript].valueCode = #Beng

Instance: practitioner-nurse
InstanceOf: Practitioner
Title: "A clinic nurse"
Description: "The nurse who took the reading."
Usage: #example
* name.given = "Selim"
* name.family = "Hossain"

Instance: bp-rina
InstanceOf: ClinicBloodPressure
Title: "Rina's blood pressure"
Description: "A seated blood pressure reading of 128/82 mmHg."
Usage: #example
* status = #final
* category[VSCat] = $obs-category#vital-signs
* code = $loinc#85354-9
* subject = Reference(patient-rina)
* effectiveDateTime = "2026-12-01T09:30:00+06:00"
* performer = Reference(practitioner-nurse)
* extension[position].valueCodeableConcept = MeasurementPositionCS#sitting
* component[SystolicBP].code = $loinc#8480-6
* component[SystolicBP].valueQuantity = 128 'mm[Hg]' "mmHg"
* component[DiastolicBP].code = $loinc#8462-4
* component[DiastolicBP].valueQuantity = 82 'mm[Hg]' "mmHg"

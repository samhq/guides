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

Instance: bp-rina-standing
InstanceOf: ClinicBloodPressure
Title: "Rina's standing blood pressure"
Description: "A standing reading taken at the next visit."
Usage: #example
* status = #final
* category[VSCat] = $obs-category#vital-signs
* code = $loinc#85354-9
* subject = Reference(patient-rina)
* effectiveDateTime = "2027-01-05T10:15:00+06:00"
* performer = Reference(practitioner-nurse)
* extension[position].valueCodeableConcept = MeasurementPositionCS#standing
* component[SystolicBP].code = $loinc#8480-6
* component[SystolicBP].valueQuantity = 142 'mm[Hg]' "mmHg"
* component[DiastolicBP].code = $loinc#8462-4
* component[DiastolicBP].valueQuantity = 92 'mm[Hg]' "mmHg"

Instance: hypertension-rina
InstanceOf: ClinicHypertension
Title: "Rina's hypertension diagnosis"
Description: "Essential hypertension, diagnosed at the visit of 5 January 2027."
Usage: #example
* clinicalStatus = $condition-clinical#active
* verificationStatus = $condition-ver-status#confirmed
* code = $sct#59621000 "Essential hypertension"
* subject = Reference(patient-rina)
* onsetDateTime = "2027-01-05"

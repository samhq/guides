// file: input/fsh/slicing.fsh
Alias: $loinc = http://loinc.org

// 1. A blood pressure profile written from Observation, without the core bp profile:
//    the components are sliced by their code.
Profile: BloodPressureFromScratch
Parent: Observation
Id: bp-from-scratch
Title: "Blood pressure, sliced by hand"
Description: "A blood pressure Observation with exactly one systolic and one diastolic component."
* code = $loinc#85354-9
* component ^slicing.discriminator.type = #pattern
* component ^slicing.discriminator.path = "code"
* component ^slicing.rules = #open
* component ^slicing.description = "One component for each pressure, told apart by its LOINC code"
* component contains systolic 1..1 and diastolic 1..1
* component[systolic].code = $loinc#8480-6
* component[systolic].value[x] only Quantity
* component[systolic].valueQuantity = http://unitsofmeasure.org#mm[Hg]
* component[diastolic].code = $loinc#8462-4
* component[diastolic].value[x] only Quantity
* component[diastolic].valueQuantity = http://unitsofmeasure.org#mm[Hg]

// 2. A patient with an optional national ID next to the required clinic number:
//    the identifiers are sliced by their system.
Profile: PatientWithNationalId
Parent: Patient
Id: patient-with-national-id
Title: "Patient with a national ID"
Description: "A clinic patient who may also have a national ID, but never more than one."
* identifier ^slicing.discriminator.type = #value
* identifier ^slicing.discriminator.path = "system"
* identifier ^slicing.rules = #open
* identifier contains clinicNumber 1..1 and nationalId 0..1
* identifier[clinicNumber].system = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
* identifier[clinicNumber].value 1..1
* identifier[nationalId].system = "https://healthdataguides.com/ig/clinic/sid/national-id"
* identifier[nationalId].value 1..1

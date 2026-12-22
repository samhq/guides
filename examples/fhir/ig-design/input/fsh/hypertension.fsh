Profile: ClinicHypertension
Parent: $ips-condition
Id: clinic-hypertension
Title: "Clinic Hypertension Diagnosis"
Description: "A diagnosis of hypertension, recorded when it is first made: an IPS condition, for a clinic patient, with a code from the hypertension value set and a date of onset."
* subject only Reference(ClinicPatient)
* code from HypertensionVS (required)
* clinicalStatus 1..1
* onset[x] 1..1
* onset[x] only dateTime

ValueSet: HypertensionVS
Id: hypertension
Title: "Hypertensive disorders"
Description: "SNOMED CT's hypertensive disorder of systemic arterial circulation, and every more specific kind of it."
* ^experimental = false
* include codes from system $sct where concept is-a #38341003 "Hypertensive disorder, systemic arterial"

Profile: ClinicPatient
Parent: $ips-patient
Id: clinic-patient
Title: "Clinic Patient"
Description: "A patient registered at a clinic in the example network: an IPS patient who also has a clinic number."
* identifier 1..* MS
* identifier ^slicing.discriminator.type = #value
* identifier ^slicing.discriminator.path = "system"
* identifier ^slicing.rules = #open
* identifier ^slicing.description = "Slice by identifier system"
* identifier contains clinicNumber 1..1 MS
* identifier[clinicNumber].system = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
* identifier[clinicNumber].value 1..1 MS
* name 1..* MS
* gender 1..1 MS
* birthDate MS
* extension contains PreferredScript named preferredScript 0..1 MS

Instance: clinic-number
InstanceOf: NamingSystem
Title: "Clinic number"
Description: "The numbering scheme for the clinic numbers given to patients at registration."
Usage: #definition
* name = "ClinicNumber"
* status = #draft
* kind = #identifier
* date = "2026-12-22"
* uniqueId.type = #uri
* uniqueId.value = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
* uniqueId.preferred = true

Extension: PreferredScript
Id: preferred-script
Title: "Preferred script"
Description: "The script the patient prefers for written material, as an ISO 15924 code such as Beng or Latn."
Context: Patient
* value[x] only code
* value[x] 1..1

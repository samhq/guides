Instance: district-server
InstanceOf: CapabilityStatement
Title: "District server"
Description: "What a district server must support so that clinic apps can send and review hypertension follow-up data."
Usage: #definition
* name = "DistrictServer"
* status = #draft
* date = "2026-12-22"
* kind = #requirements
* fhirVersion = #4.0.1
* format[+] = #json
* rest[+].mode = #server
* rest[=].documentation = "Clinic apps register patients, send readings and diagnoses, and review a patient's history."

// UC1: register a patient, or find the one already registered
* rest[=].resource[+].type = #Patient
* rest[=].resource[=].extension[+].url = $expectation
* rest[=].resource[=].extension[=].valueCode = #SHALL
* rest[=].resource[=].supportedProfile = Canonical(ClinicPatient)
* rest[=].resource[=].interaction[+].code = #read
* rest[=].resource[=].interaction[+].code = #create
* rest[=].resource[=].interaction[+].code = #search-type
* rest[=].resource[=].conditionalCreate = true
* rest[=].resource[=].searchParam[+].name = "identifier"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/Patient-identifier"
* rest[=].resource[=].searchParam[=].type = #token

// UC2 and UC3: send readings, and review a patient's readings over time
* rest[=].resource[+].type = #Observation
* rest[=].resource[=].extension[+].url = $expectation
* rest[=].resource[=].extension[=].valueCode = #SHALL
* rest[=].resource[=].supportedProfile = Canonical(ClinicBloodPressure)
* rest[=].resource[=].interaction[+].code = #create
* rest[=].resource[=].interaction[+].code = #search-type
* rest[=].resource[=].searchParam[+].name = "patient"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/clinical-patient"
* rest[=].resource[=].searchParam[=].type = #reference
* rest[=].resource[=].searchParam[+].name = "code"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/clinical-code"
* rest[=].resource[=].searchParam[=].type = #token
* rest[=].resource[=].searchParam[+].name = "date"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/clinical-date"
* rest[=].resource[=].searchParam[=].type = #date
* rest[=].resource[=].searchParam[+].name = "position"
* rest[=].resource[=].searchParam[=].definition = Canonical(observation-position)
* rest[=].resource[=].searchParam[=].type = #token

// UC2 and UC4: record a new diagnosis, and list patients with hypertension
* rest[=].resource[+].type = #Condition
* rest[=].resource[=].extension[+].url = $expectation
* rest[=].resource[=].extension[=].valueCode = #SHALL
* rest[=].resource[=].supportedProfile = Canonical(ClinicHypertension)
* rest[=].resource[=].interaction[+].code = #create
* rest[=].resource[=].interaction[+].code = #search-type
* rest[=].resource[=].searchParam[+].name = "patient"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/clinical-patient"
* rest[=].resource[=].searchParam[=].type = #reference
* rest[=].resource[=].searchParam[+].name = "code"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/clinical-code"
* rest[=].resource[=].searchParam[=].type = #token

Instance: observation-position
InstanceOf: SearchParameter
Title: "Search by measurement position"
Description: "Finds blood pressure readings by the patient's position, for example all standing readings."
Usage: #definition
* url = "https://healthdataguides.com/ig/clinic/SearchParameter/observation-position"
* name = "ObservationPosition"
* status = #draft
* description = "Search blood pressure readings by the patient's position when they were taken."
* code = #position
* base = #Observation
* type = #token
* expression = "Observation.extension('https://healthdataguides.com/ig/clinic/StructureDefinition/measurement-position').value"

library FhirWork version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
codesystem "LOINC": 'http://loinc.org'
code "Blood pressure panel": '85354-9' from "LOINC"
code "Systolic BP": '8480-6' from "LOINC"
valueset "Diabetes Medications": 'http://example.org/fhir/ValueSet/diabetes-meds'
parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)
context Patient

define function "Effective Interval"(obs Observation):
  case
    when obs.effective is dateTime
      then Interval[obs.effective as dateTime, obs.effective as dateTime]
    when obs.effective is Period
      then FHIRHelpers.ToInterval(obs.effective as Period)
    when obs.effective is instant
      then Interval[obs.effective as instant, obs.effective as instant]
    else null
  end

define "All Observations In Period":
  [Observation] O
    where "Effective Interval"(O) during "Measurement Period"

define "Count In Period": Count("All Observations In Period")

define "Effective Is Period": [Observation: "Blood pressure panel"] O return O.effective is Period

define "Systolic Values":
  [Observation: "Blood pressure panel"] BP
    return singleton from (
      BP.component C
        where C.code ~ "Systolic BP"
        return C.value as Quantity
    )

define "Birth Place City":
  Patient.extension E
    where E.url = 'http://hl7.org/fhir/StructureDefinition/patient-birthPlace'
    return (E.value as Address).city

define "BP With Encounter":
  from [Observation: "Blood pressure panel"] O, [Encounter] E
    where O.encounter.reference = 'Encounter/' + E.id
    return E.id

define "Id Is String": Patient.id is String

// Pitfall 4: medication[x] is a code or a reference to a Medication.
define "Orders By Code":
  [MedicationRequest: "Diabetes Medications"]

define "Orders By Reference":
  from [MedicationRequest] M, [Medication: "Diabetes Medications"] Med
    where M.medication is Reference
      and EndsWith((M.medication as Reference).reference.value, '/' + Med.id)
    return M

define "Diabetes Orders":
  "Orders By Code" union "Orders By Reference"

// Part 11, "Things that did not happen": a not-done Procedure names a value set, not a code
define "Retinal Exam Not Done":
  [Procedure] P
    where P.status = 'not-done'
      and exists (
        P.code.extension E
          where E.url = 'http://hl7.org/fhir/StructureDefinition/cqf-notDoneValueSet'
            and (E.value as FHIR.canonical).value = 'http://example.org/fhir/ValueSet/retinal-exam'
      )

define "Retinal Exam Refused": exists ("Retinal Exam Not Done" P where P.statusReason is not null)

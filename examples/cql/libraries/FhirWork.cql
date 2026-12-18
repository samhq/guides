library FhirWork version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
codesystem "LOINC": 'http://loinc.org'
code "Blood pressure panel": '85354-9' from "LOINC"
code "Systolic BP": '8480-6' from "LOINC"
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

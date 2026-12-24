library DiabetesHbA1cPoorControl version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

valueset "Office Visit": 'http://example.org/fhir/ValueSet/office-visit'
valueset "Palliative Care": 'http://example.org/fhir/ValueSet/palliative-care'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

define "Qualifying Visits":
  [Encounter: "Office Visit"] E
    where E.status = 'finished'
      and E.period during "Measurement Period"

define "Initial Population":
  AgeInYearsAt(date from start of "Measurement Period") between 18 and 75
    and DC."Has Diabetes"
    and exists "Qualifying Visits"

define "Denominator":
  "Initial Population"

// Patients receiving palliative care are taken out of the denominator: tight HbA1c control is
// not a goal of their care. A completed procedure in the period counts, whether it records a
// time or a period.
define "Denominator Exclusion":
  exists (
    [Procedure: "Palliative Care"] P
      where P.status = 'completed'
        and ((P.performed as dateTime) during "Measurement Period"
          or (P.performed as Period) overlaps "Measurement Period")
  )

define "Numerator":
  DC."Most Recent HbA1c" is null
    or DC."Poor Control"

// The stratifier: one group per age band, at the start of the period.
define "Age Group":
  case
    when AgeInYearsAt(date from start of "Measurement Period") < 45 then '18-44'
    when AgeInYearsAt(date from start of "Measurement Period") < 65 then '45-64'
    else '65-75'
  end

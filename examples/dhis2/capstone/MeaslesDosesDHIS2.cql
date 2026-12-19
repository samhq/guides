/*
 * Library: MeaslesDosesDHIS2
 * First measles doses (MCV1) given at a facility, split the way the DHIS2
 * data element "Measles doses given" (YtbsuPPo010) is split: by session type
 * (fixed or outreach) and by the child's age at the dose (<1y or >1y).
 *
 * The test for a valid dose follows WHO SMART Guidelines IMMZ.IND.12:
 * completed, not subpotent, a measles-containing vaccine, dose number 1,
 * given during the measurement period. Age and place follow DHIS2 instead:
 * age at the dose, and the facility where the dose was given.
 * See https://healthdataguides.com/dhis2/14-capstone/
 */
library MeaslesDosesDHIS2 version '1.0.0'

using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1'

codesystem "ActCode": 'http://terminology.hl7.org/CodeSystem/v3-ActCode'
valueset "Measles-containing vaccines": 'https://example.org/fhir/ValueSet/measles-containing-vaccines'

code "Ambulatory": 'AMB' from "ActCode"
code "Field": 'FLD' from "ActCode"

// Whole days, so that date-only records and the first and last day of the
// month are treated the same way on every machine.
parameter "Measurement Period" Interval<Date>
  default Interval[@2026-11-01, @2026-12-01)

context Patient

// Doses that count, as in IMMZ.IND.12.
define "MCV1 Doses In Period":
  [Immunization: "Measles-containing vaccines"] I
    where I.status = 'completed'
      and I.isSubpotent is not true
      and exists (I.protocolApplied P where "Dose Number"(P) = 1)
      and "Dose Date"(I) during "Measurement Period"

// One row per dose: where, which session, which age group.
// A null session or age group means the dose cannot be placed in a cell.
define "Dose Rows":
  "MCV1 Doses In Period" I
    return Tuple {
      immunization: I.id,
      facility: "Facility Code"(I),
      session: "Session"(I),
      ageInMonths: "Age In Months"(I),
      ageGroup: "Age Group"(I)
    }

// doseNumber is a choice: positiveInt or string.
define function "Dose Number"(P FHIR.Immunization.ProtocolApplied):
  Coalesce(
    (P.doseNumber as FHIR.positiveInt).value,
    ToInteger((P.doseNumber as FHIR.string).value)
  )

// The DHIS2 org unit code carried on the Location where the dose was given.
define function "Facility Code"(I FHIR.Immunization):
  First(
    [Location] L
      where EndsWith(I.location.reference.value, '/' + L.id.value)
      return First(L.identifier Id
        where Id.system.value = 'https://example.org/dhis2/orgunit-code'
        return Id.value.value)
  )

// Fixed or outreach, from the class of the encounter the dose belongs to.
define function "Session"(I FHIR.Immunization):
  First(
    [Encounter] E
      where EndsWith(I.encounter.reference.value, '/' + E.id.value)
      return
        case
          when E.class ~ "Ambulatory" then 'FIXED'
          when E.class ~ "Field" then 'OUTREACH'
          else null
        end
  )

// The calendar date of the dose, as written in the record (its own offset).
// A partial date such as '2026-11' has no day, gives null, and is not counted.
define function "Dose Date"(I FHIR.Immunization):
  "Full Date"(date from (I.occurrence as FHIR.dateTime))

define function "Full Date"(d Date):
  if day from d is not null then d else null

// Age in whole months on the day of the dose; under 12 months is <1y.
// A missing or partial birth date leaves the age unknown.
define function "Age In Months"(I FHIR.Immunization):
  if "Full Date"(Patient.birthDate.value) is null then null
  else AgeInMonthsAt("Dose Date"(I))

define function "Age Group"(I FHIR.Immunization):
  "Age Group From Months"("Age In Months"(I))

define function "Age Group From Months"(ageInMonths Integer):
  case
    when ageInMonths is null then null
    when ageInMonths < 12 then '<1y'
    else '>1y'
  end

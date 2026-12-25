// MCV1 coverage, the capstone's indicator, written in CQL (analytics guide, Part 6).
// The same definition as models/03_mcv1.sql, for one reference date:
//   denominator: children alive on the reference date, aged 12 to 23 months on it
//   numerator:   those with a completed measles-containing dose (CVX 03, 04, 05, 94)
//                given at or after 9 months of age and on or before the reference date
library MCV1Coverage version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "CVX": 'http://hl7.org/fhir/sid/cvx'

code "MMR": '03' from "CVX" display 'MMR'
code "M/R": '04' from "CVX" display 'M/R'
code "Measles": '05' from "CVX" display 'measles'
code "MMRV": '94' from "CVX" display 'MMRV'

parameter "Reference Date" Date default @2026-11-30

context Patient

define "Birth Date":
  Patient.birthDate

define "Died On Or Before Reference Date":
  date from (Patient.deceased as FHIR.dateTime) <= "Reference Date"

define "Initial Population":
  "Birth Date" + 12 months <= "Reference Date"
    and "Birth Date" + 24 months > "Reference Date"

define "Denominator":
  "Initial Population"
    and not IsTrue("Died On Or Before Reference Date")

define "Measles Doses":
  [Immunization] I
    where I.status = 'completed'
      and (I.vaccineCode ~ "MMR" or I.vaccineCode ~ "M/R" or I.vaccineCode ~ "Measles" or I.vaccineCode ~ "MMRV")

define "Numerator":
  "Denominator"
    and exists ("Measles Doses" D
      where date from (D.occurrence as FHIR.dateTime) >= "Birth Date" + 9 months
        and date from (D.occurrence as FHIR.dateTime) <= "Reference Date")

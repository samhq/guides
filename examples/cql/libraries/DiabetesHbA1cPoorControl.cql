library DiabetesHbA1cPoorControl version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

valueset "Office Visit": 'http://example.org/fhir/ValueSet/office-visit'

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

define "Numerator":
  DC."Most Recent HbA1c" is null
    or DC."Poor Control"

define fluent function latest(observations List<Observation>):
  Last(observations O sort by (effective as dateTime).value)

define "Latest HbA1c Via Fluent":
  DC."HbA1c Tests".latest()

define function "Is Above"(value System.Quantity, threshold System.Quantity):
  value > threshold

define "Above 9 Check":
  "Is Above"(DC."Most Recent HbA1c Value", 9 '%')

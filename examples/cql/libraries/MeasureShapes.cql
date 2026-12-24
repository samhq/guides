library MeasureShapes version '1.0.0'

// Part 15, "Population basis": a population that returns encounters instead of true or false.

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

valueset "Office Visit": 'http://example.org/fhir/ValueSet/office-visit'

parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

context Patient

define "Encounter Initial Population":
  [Encounter: "Office Visit"] E
    where E.status = 'finished' and E.period during "Measurement Period"

library Timing version '1.0.0'
using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1' called FHIRHelpers
parameter "Measurement Period" Interval<DateTime>
  default Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)
context Patient
define "A": [Encounter] E where E.period ends during day of "Measurement Period"
define "B": from [Encounter] E, [Observation] O where (O.effective as dateTime) 3 days or less after start of E.period return O.id
define "C": [Condition] C where (C.onset as dateTime) before end of "Measurement Period"
define "D": from [Encounter] E, [MedicationRequest] MR where MR.authoredOn same day as start of E.period return MR.id
define "E": Interval[@2026-01-05T00:00:00.0, @2026-02-01T00:00:00.0] starts 7 days or less after day of start of "Measurement Period"

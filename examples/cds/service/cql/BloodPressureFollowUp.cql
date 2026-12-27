library BloodPressureFollowUp version '1.0.1'

// The rule behind the bp-follow-up service (patient-view): raise a card when the last two
// blood pressure readings in the past year are both at or above the limit, and the patient
// has no active order for a blood pressure medicine. A teaching example, not clinical advice.

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "LOINC": 'http://loinc.org'

valueset "Antihypertensives": 'http://example.org/fhir/ValueSet/antihypertensives'

code "Blood pressure panel": '85354-9' from "LOINC"
code "Systolic": '8480-6' from "LOINC"
code "Diastolic": '8462-4' from "LOINC"

parameter "Systolic limit" Integer default 140
parameter "Diastolic limit" Integer default 90

context Patient

define "Readings":
  [Observation: "Blood pressure panel"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) during Interval[Now() - 1 year, Now()]
    sort by (effective as dateTime).value desc

// The newest two, newest first.
define "Last two readings":
  Take("Readings", 2)

define function "Systolic of"(O Observation):
  singleton from (O.component C where C.code ~ "Systolic" return (C.value as Quantity).value)

define function "Diastolic of"(O Observation):
  singleton from (O.component C where C.code ~ "Diastolic" return (C.value as Quantity).value)

define function "Is raised"(O Observation):
  "Systolic of"(O) >= "Systolic limit" or "Diastolic of"(O) >= "Diastolic limit"

define "Raised twice":
  Count("Last two readings") = 2
    and AllTrue("Last two readings" O return "Is raised"(O))

// Any active request counts as treatment: an order in any of its forms, or a plan, which is how
// some EHRs record medicines the patient reports taking (US Core, for example). A request with
// doNotPerform true says the medicine must not be given, so it is not treatment. The service
// copies the code in from a Medication that a request names by reference, and reports a request
// whose Medication it cannot find, so the rule reads medicines by their inline code (Part 6 of
// the CDS Hooks guide says why).
define "Active antihypertensive orders":
  [MedicationRequest: "Antihypertensives"] M
    where M.status = 'active'
      and M.intent in { 'order', 'original-order', 'reflex-order', 'filler-order', 'instance-order', 'plan' }
      and M.doNotPerform is not true

define "On treatment":
  exists "Active antihypertensive orders"

define "Needs follow-up":
  "Raised twice" and not "On treatment"

// The two readings, newest first, for the card's text. The service formats them.
define "Reading values":
  "Last two readings" O
    return Tuple {
      date: date from (O.effective as dateTime),
      systolic: "Systolic of"(O),
      diastolic: "Diastolic of"(O)
    }

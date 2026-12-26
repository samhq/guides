library PotassiumAceInhibitor version '1.0.0'

// The rule behind the potassium-ace service (order-sign), the answer to the CDS Hooks guide's
// Part 12 exercise: warn when an ACE inhibitor order is being signed and the latest potassium
// result in the past three months is above 5.5 mmol/L. A teaching example, not clinical advice.

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

codesystem "LOINC": 'http://loinc.org'

valueset "ACE inhibitors": 'http://example.org/fhir/ValueSet/ace-inhibitors'

code "Potassium": '2823-3' from "LOINC"

parameter "Potassium limit" Decimal default 5.5

context Patient

// As in NsaidKidneyCheck: the draft orders arrive with the rest of the data.
define "ACE inhibitor orders being signed":
  [MedicationRequest: "ACE inhibitors"] M
    where M.status = 'draft'
      and M.doNotPerform is not true

define "Latest potassium":
  Last(
    [Observation: "Potassium"] O
      where O.status in { 'final', 'amended', 'corrected' }
        and (O.effective as dateTime) during Interval[Now() - 3 months, Now()]
        and O.value is not null
      sort by (effective as dateTime).value
  )

define "Latest potassium value":
  ("Latest potassium".value as Quantity).value

define "Latest potassium date":
  date from ("Latest potassium".effective as dateTime)

// "Above 5.5": 5.5 itself does not count.
define "Potassium high":
  exists "ACE inhibitor orders being signed"
    and "Latest potassium value" > "Potassium limit"

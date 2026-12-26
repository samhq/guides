library NsaidKidneyCheck version '1.0.1'

// The rule behind the nsaid-kidney service (order-sign): warn when an order being signed is
// for an NSAID and the patient's latest eGFR in the past year is low. Below 30 the card is
// critical; from 30 to under 60 it is a warning. A teaching example, not clinical advice.

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers

valueset "NSAIDs": 'http://example.org/fhir/ValueSet/nsaids'
valueset "eGFR": 'http://example.org/fhir/ValueSet/egfr'

context Patient

// The draft orders arrive in the same data as everything else; a draft has status 'draft'.
// A draft with doNotPerform true is an order not to give the medicine, so it does not count.
define "NSAID orders being signed":
  [MedicationRequest: "NSAIDs"] M
    where M.status = 'draft'
      and M.doNotPerform is not true

define "Latest eGFR":
  Last(
    [Observation: "eGFR"] O
      where O.status in { 'final', 'amended', 'corrected' }
        and (O.effective as dateTime) during Interval[Now() - 1 year, Now()]
        and O.value is not null
      sort by (effective as dateTime).value
  )

define "Latest eGFR value":
  ("Latest eGFR".value as Quantity).value

define "Severity":
  if not exists "NSAID orders being signed" or "Latest eGFR value" is null then null
  else if "Latest eGFR value" < 30 then 'critical'
  else if "Latest eGFR value" < 60 then 'warning'
  else null

define "Latest eGFR date":
  date from ("Latest eGFR".effective as dateTime)

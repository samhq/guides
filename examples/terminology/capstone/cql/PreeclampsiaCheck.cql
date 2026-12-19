library PreeclampsiaCheck version '1.0.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1'

valueset "Pre-eclampsia": 'https://healthdataguides.com/terminology/ValueSet/preeclampsia-conditions'

context Patient

define "Has pre-eclampsia":
  exists [Condition: "Pre-eclampsia"]

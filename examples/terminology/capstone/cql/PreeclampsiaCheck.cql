library PreeclampsiaCheck version '1.1.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1'

valueset "Pre-eclampsia": 'https://healthdataguides.com/terminology/ValueSet/preeclampsia-conditions'

codesystem "ConditionVerificationStatus": 'http://terminology.hl7.org/CodeSystem/condition-ver-status'
code "refuted": 'refuted' from "ConditionVerificationStatus"
code "entered-in-error": 'entered-in-error' from "ConditionVerificationStatus"

context Patient

// The code says what the condition is; verificationStatus says whether it is true. A diagnosis
// that was ruled out, or recorded by mistake, has a pre-eclampsia code and must not count.
define "Has pre-eclampsia":
  exists ([Condition: "Pre-eclampsia"] C
    where not (C.verificationStatus ~ "refuted" or C.verificationStatus ~ "entered-in-error"))

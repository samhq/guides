// What a health worker's app does with a decision, from the WHO SMART Guidelines guide (Part 12):
// ask, show, act, record, ask again. It uses apply.mjs as its decision engine, on WHO's test
// patient Measles12.3 (15 months old, one dose of MCV) on 2025-11-12.
//
//   node fetch.mjs && node app.mjs
import { testBundles } from "./who.mjs";
import { apply, out } from "./apply.mjs";

const TODAY = "2025-11-12";
const PD = "IMMZD2DTMeaslesOngoingTransmission";
const bundle = testBundles().find((b) => b.entry.some((e) => e.resource.id === "Measles12.3"));
const patientId = "Measles12.3";

/** 1. Ask: run the decision for this one patient, as the app does when the record is opened. */
async function decide() {
  const plans = await apply(PD, [bundle], TODAY);
  return plans[patientId];
}

/** 2. Show: turn the CarePlan into what the health worker sees. */
function show(plan) {
  const requests = plan.contained.slice(1);
  const guidance = requests.find((r) => r.resourceType === "CommunicationRequest")?.payload?.[0]?.contentString;
  const proposal = requests.find((r) => r.resourceType === "MedicationRequest");
  out(`  Guidance: ${guidance?.split("\n")[0]}\n`);
  out(`  Proposed: ${proposal ? proposal.medicationCodeableConcept.text ?? proposal.medicationCodeableConcept.coding[0].display : "nothing"}\n`);
  return proposal;
}

out(`Opening ${patientId}'s record on ${TODAY}\n`);
let plan = await decide();
const proposal = show(plan);
if (!proposal) throw new Error("expected a measles vaccination to be proposed");

// 3. Act and 4. record. The proposal names a vaccine type (WHO's code DE9, "Measles-containing
// vaccines"); the record must name the product actually given, here an MMR vaccine (ICD-11
// XM8TF3), with its place in the series, so the decision logic can count it.
out(`Health worker gives MMR and records it\n`);
bundle.entry.push({
  resource: {
    resourceType: "Immunization",
    id: "measles2-Measles12.3",
    status: "completed",
    vaccineCode: { coding: [{ system: "http://id.who.int/icd/release/11/mms", code: "XM8TF3",
      display: "Measles, combinations with mumps and rubella, live attenuated" }] },
    patient: { reference: `Patient/${patientId}` },
    occurrenceDateTime: TODAY,
    protocolApplied: [{ series: "Primary series", doseNumberString: "2", seriesDosesString: "2" }],
  },
});

// 5. Ask again: the same decision, with the new record.
out(`Asking again\n`);
plan = await decide();
const after = show(plan);
const complete = plan.contained.some((r) => r.payload?.[0]?.contentString?.startsWith("Measles primary series is complete"));
out(after || !complete ? "FAIL the second decision should say the series is complete\n" : "ok   the series is now complete, and nothing more is proposed\n");
process.exit(after || !complete ? 1 : 0);

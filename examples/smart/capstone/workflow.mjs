// One visit, three decision tables (WHO SMART Guidelines guide, Part 13, "Beyond one table").
// WHO's immunizations workflow runs several decision tables in turn: D2 decides which vaccines
// are due, D5 checks each one for contraindications, and D18 holds the schedule. The tables
// hand over through the record: D2's proposal is saved as a draft MedicationRequest, and D5
// reads that draft back.
//
//   node workflow.mjs          # after node fetch.mjs; exits 1 if a check fails
//
// Patient Measles09.3 (9 months, no measles doses) on 2025-11-12, first as WHO's test bundle,
// then with "severely immunosuppressed" recorded as a potential contraindication.
import { apply, out } from "./apply.mjs";
import { testBundles } from "./who.mjs";

const TODAY = "2025-11-12";
const ID = "Measles09.3";
const IMMZD = "http://smart.who.int/immunizations/CodeSystem/IMMZ.D";
let failures = 0;
const check = (ok, text) => {
  out(`${ok ? "ok  " : "FAIL"} ${text}\n`);
  if (!ok) failures++;
};

const base = testBundles().find((b) => b.entry.some((e) => e.resource.resourceType === "Patient" && e.resource.id === ID));
const withEntries = (bundle, ...resources) => ({ ...bundle, entry: [...bundle.entry, ...resources.map((resource) => ({ resource }))] });
const requests = (plan) => plan.contained.slice(1);
const show = (r) =>
  r.resourceType === "MedicationRequest"
    ? `MedicationRequest(${r.medicationCodeableConcept.coding[0].code}${r.doNotPerform ? ", do not perform" : ""}, id ${r.id})`
    : `CommunicationRequest("${r.payload[0].contentString.replace(/\s*\n\s*/g, " ")}")`; // the whole guidance
async function run(planId, bundle, label) {
  const plan = (await apply(planId, [bundle], TODAY))[ID];
  out(`\n${label}\n  ${planId}: ${requests(plan).map(show).join(",\n    ") || "(no requests)"}\n`);
  return requests(plan);
}

// 1. D2: is a measles dose due?
const d2 = await run("IMMZD2DTMeaslesOngoingTransmission", base, "1. Which measles doses are due (D2)");
const draft = d2.find((r) => r.resourceType === "MedicationRequest");
check(draft?.medicationCodeableConcept.coding[0].code === "DE9", "D2 proposes a measles-containing vaccine (MCV1)");

// 2. The app saves D2's proposal in the record as a draft, as a real system would.
const saved = { ...draft, id: "mcv1-draft", authoredOn: TODAY };
const record = withEntries(base, saved);

// 3. D5 with no contraindication recorded: nothing to stop the dose.
const d5 = await run("IMMZD5DTMeaslesContraindications", record, "2. Any contraindications (D5), none recorded");
check(d5.length === 0, "D5 returns no requests: the draft MCV1 stands");

// 4. D5 with "severely immunosuppressed" recorded, as WHO's data dictionary models it:
//    an Observation "Potential contraindications" (DE161) with the value DE165.
const contraindication = {
  resourceType: "Observation",
  id: "ci-immunosuppressed",
  status: "final",
  code: { coding: [{ system: IMMZD, code: "DE161", display: "Potential contraindications" }] },
  subject: { reference: `Patient/${ID}` },
  effectiveDateTime: TODAY,
  valueCodeableConcept: { coding: [{ system: IMMZD, code: "DE165", display: "Severely immunosuppressed" }] },
};
const d5ci = await run("IMMZD5DTMeaslesContraindications", withEntries(record, contraindication),
  "3. Any contraindications (D5), severely immunosuppressed");
const stop = d5ci.find((r) => r.resourceType === "MedicationRequest");
check(stop?.doNotPerform === true && stop.id === "mcv1-draft",
  "D5 returns a do-not-perform MedicationRequest with the draft's id, to replace it");
check(d5ci.some((r) => r.payload?.[0].contentString.includes("contraindicated for severely immunosuppressed")),
  "D5's guidance says why");

// 5. D18: the schedule, for the next visit.
const d18 = await run("IMMZD18SMeaslesOngoingTransmission", base, "4. The schedule (D18)");
check(d18.some((r) => r.payload?.[0].contentString.startsWith("The client is due for MCV1 if the client is at least 9 month")),
  "D18 describes when MCV1 is due");

out(`\n${failures ? `${failures} check(s) failed` : "All workflow checks pass."}\n`);
process.exit(failures ? 1 : 0);

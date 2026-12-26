// Checks the capstone against WHO's own expectations:
//   1. $apply on each measles test patient gives what the IG's Karate test expects
//      (number of contained resources, the exact guidance text, the vaccine proposed);
//   2. the IMMZ.IND.12 MeasureReport matches expected/measurereport-IMMZIND12-2025.json.
//
// Usage: node fetch.mjs && node verify.mjs
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { WHO, testBundles } from "./who.mjs";
import { apply, out } from "./apply.mjs";
import { evaluateMeasure } from "./indicator.mjs";

const TODAY = "2025-11-12"; // the date the IG's test file sets
let failures = 0;
const check = (ok, label) => {
  out(`${ok ? "ok  " : "FAIL"} ${label}\n`);
  if (!ok) failures++;
};

// 1. Expectations from WHO's Karate test for this decision table.
const feature = readFileSync(join(WHO, "tests", "IMMZD2DTMeaslesOngoingTransmission.feature"), "utf8");
const scenarios = feature.split(/\n\s*@patient=/).slice(1).map((block) => ({
  patient: block.split(/\s/)[0],
  text: JSON.parse(block.match(/payload\.contentString = (".*")/)[1]),
  // safety-ok: a count of contained resources from WHO's test file, not a value from health data
  contained: Number(block.match(/response\.contained == '#\[(\d+)\]'/)[1]),
  medication: /resultWithMedication/.test(block),
}));
const medicationCode = feature.match(/medicationCodeableConcept\.coding\.code = "(\w+)"/)[1];

const plans = await apply("IMMZD2DTMeaslesOngoingTransmission", testBundles(), TODAY);
for (const s of scenarios) {
  const plan = plans[s.patient];
  const cr = plan.contained.find((r) => r.resourceType === "CommunicationRequest");
  const mr = plan.contained.find((r) => r.resourceType === "MedicationRequest");
  const ok =
    plan.contained.length === s.contained &&
    cr?.payload?.[0]?.contentString === s.text &&
    (s.medication ? mr?.medicationCodeableConcept?.coding?.[0]?.code === medicationCode && mr.doNotPerform === false : !mr);
  check(ok, `${s.patient}: ${s.contained} contained${s.medication ? `, proposes ${medicationCode}` : ""}, guidance as expected`);
}

// 2. The indicator, against the recorded report.
const expected = JSON.parse(readFileSync(new URL("./expected/measurereport-IMMZIND12-2025.json", import.meta.url), "utf8"));
const report = await evaluateMeasure("IMMZIND12", testBundles(), "2025-01-01", "2025-12-31");
check(JSON.stringify(report) === JSON.stringify(expected), "IMMZ.IND.12 MeasureReport for 2025 matches expected");

out(failures ? `\n${failures} failure(s)\n` : "\nAll checks pass: the capstone reproduces WHO's expected results.\n");
process.exit(failures ? 1 : 0);

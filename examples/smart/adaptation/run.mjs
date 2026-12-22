// The national adaptation from the WHO SMART Guidelines guide (Part 14): runs WHO's measles
// decision and the national one on the same test patients, and checks the national results
// against tests/expected.json.
//
//   (cd ../../cql && npm ci) && (cd ../capstone && node fetch.mjs)   # once
//   (cd ig && sushi .)                                               # compile the national IG
//   node run.mjs
//
// WHO's test bundles stay under WHO's licence and are not copied here: the two national test
// patients are made at run time from WHO's Measles12.3 and Measles13.3, 3 months older.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { addResourceDir, addCqlDir, testBundles } from "../capstone/who.mjs";
import { apply, out } from "../capstone/apply.mjs";

const here = dirname(fileURLToPath(import.meta.url));
addResourceDir(join(here, "ig", "fsh-generated", "resources"));
addCqlDir(join(here, "ig", "input", "cql"));

const TODAY = "2025-11-12";
const expected = JSON.parse(readFileSync(join(here, "tests", "expected.json"), "utf8"));

/** A copy of a WHO test bundle for a new patient id, born `months` earlier. */
function olderCopy(bundle, newId, months) {
  const text = JSON.stringify(bundle).replaceAll(bundle.entry.find((e) => e.resource.resourceType === "Patient").resource.id, newId);
  const copy = JSON.parse(text);
  const patient = copy.entry.find((e) => e.resource.resourceType === "Patient").resource;
  const d = new Date(patient.birthDate + "T00:00:00Z");
  d.setUTCMonth(d.getUTCMonth() - months);
  patient.birthDate = d.toISOString().slice(0, 10);
  return copy;
}
const who = testBundles();
const find = (id) => who.find((b) => b.entry.some((e) => e.resource.id === id));
const bundles = [...who, olderCopy(find("Measles12.3"), "NAT18.1", 3), olderCopy(find("Measles13.3"), "NAT18.2", 3)];

const summary = (plan) => {
  const cr = plan.contained.find((r) => r.resourceType === "CommunicationRequest");
  const mcv = plan.contained.some((r) => r.resourceType === "MedicationRequest");
  return { guidance: cr?.payload?.[0]?.contentString.split("\n")[0] ?? "", mcv };
};

const whoPlans = await apply("IMMZD2DTMeaslesOngoingTransmission", bundles, TODAY);
const natPlans = await apply("NATD2DTMeasles", bundles, TODAY);

let failures = 0;
for (const id of Object.keys(expected).filter((k) => !k.startsWith("_"))) {
  const w = summary(whoPlans[id]);
  const n = summary(natPlans[id]);
  const e = expected[id];
  const ok = n.guidance === e.guidance && n.mcv === e.mcv;
  failures += !ok;
  const changed = w.guidance !== n.guidance || w.mcv !== n.mcv;
  out(`${ok ? "ok  " : "FAIL"} ${id.padEnd(12)} ${changed ? "CHANGED" : "same   "}  WHO: ${w.mcv ? "MCV, " : ""}${w.guidance.slice(0, 70)}\n`);
  out(`                           national: ${n.mcv ? "MCV, " : ""}${n.guidance.slice(0, 70)}\n`);
}
out(failures ? `\n${failures} failure(s)\n` : "\nAll national expectations pass.\n");
process.exit(failures ? 1 : 0);

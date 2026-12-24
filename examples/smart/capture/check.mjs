// Part of the data-capture lab (WHO SMART Guidelines guide, Part 9): reads the two Bundles that
// run.sh extracted, shows what the map made, and runs the measles decision on each.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const { apply, out } = await import("../capstone/apply.mjs");
const TODAY = "2021-11-01";   // the example dose was given on 2021-04-01
// WHO's example response names Patient/IMMZ.C.Patient.1 but has no birth date; this one makes
// the child 9 months old at the dose and 16 months old today, so MCV2 is due if the dose counts.
const patient = { resourceType: "Patient", id: "IMMZ.C.Patient.1", birthDate: "2020-07-01" };

let failures = 0;
const check = (name, ok, detail = "") => {
  failures += !ok;
  out(`${ok ? "ok  " : "FAIL"} ${name}${detail ? ": " + detail : ""}\n`);
};

const results = {};
for (const name of ["response", "response-no-display"]) {
  const bundle = JSON.parse(readFileSync(join(here, "out", `${name}-bundle.json`), "utf8"));
  const imm = bundle.entry.map((e) => e.resource).find((r) => r.resourceType === "Immunization");
  const others = bundle.entry.map((e) => e.resource.resourceType).filter((t) => t !== "Immunization");
  out(`\n${name}.json became a ${bundle.type} Bundle: 1 Immunization and ${others.length} ${[...new Set(others)].join(", ")}\n`);
  out(`  Immunization.vaccineCode: ${JSON.stringify(imm.vaccineCode)}\n`);
  out(`  Immunization.protocolApplied: ${JSON.stringify(imm.protocolApplied)}\n`);
  const decide = async (resources) => {
    const plans = await apply("IMMZD2DTMeaslesOngoingTransmission",
      [{ resourceType: "Bundle", type: "collection", entry: [{ resource: patient }, ...resources.map((r) => ({ resource: r }))] }],
      TODAY);
    return plans[patient.id].contained.find((r) => r.resourceType === "CommunicationRequest")?.payload?.[0]?.contentString.split("\n")[0] ?? "";
  };
  const resources = bundle.entry.map((e) => e.resource);
  const asExtracted = await decide(resources);
  out(`  decision on ${TODAY}, as extracted: ${asExtracted}\n`);
  // The map copies a Coding into vaccineCode, which FHIR defines as a CodeableConcept. Wrapped
  // the way FHIR expects, the engine can read the code:
  const wrapped = resources.map((r) => r.resourceType === "Immunization" && !r.vaccineCode.coding
    ? { ...r, vaccineCode: { coding: [r.vaccineCode] } } : r);
  const fixed = await decide(wrapped);
  out(`  decision on ${TODAY}, vaccineCode wrapped as a CodeableConcept: ${fixed}\n`);
  results[name] = { series: imm.protocolApplied?.[0]?.series, coding: !imm.vaccineCode.coding, asExtracted, fixed };
}

out("\n");
const r = results.response, n = results["response-no-display"];
check("the map writes vaccineCode as a bare Coding, not a CodeableConcept", r.coding && n.coding);
check("so, as extracted, the engine does not see the dose: MCV1 is proposed", r.asExtracted.includes("with MCV1 as no measles doses"), r.asExtracted.slice(0, 60));
check("with the display, the series is \"Primary series\", and once wrapped the dose counts: MCV2 is due",
  r.series === "Primary series" && r.fixed.includes("with MCV2"), r.fixed.slice(0, 60));
check("without the display, the series is the code \"DE259\", and even wrapped the dose does not count: MCV1 again",
  n.series === "DE259" && n.fixed.includes("with MCV1 as no measles doses"), n.fixed.slice(0, 60));
process.exit(failures ? 1 : 0);

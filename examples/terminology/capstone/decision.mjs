// Step 5: use a value set in decision support, with the CQL tooling from the CQL guide.
//
//   node decision.mjs               # value set codes from expected/codes.json (no network)
//   node decision.mjs --expansion   # value set codes from the server's expansion in out/ (run expand.py first)
//
// Needs Node.js 22+ and `npm ci` in ../../cql. The CQL library is cql/PreeclampsiaCheck.cql.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { addLibraryDir, evaluate } from "../../cql/cql.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const VS = "https://healthdataguides.com/terminology/ValueSet/preeclampsia-conditions";
const fromExpansion = process.argv.includes("--expansion");

let codes;
if (fromExpansion) {
  const contains = JSON.parse(readFileSync(join(here, "out/preeclampsia-conditions.json"), "utf8")).expansion.contains;
  codes = contains.map((c) => ({ system: c.system, code: c.code }));
} else {
  const lists = JSON.parse(readFileSync(join(here, "expected/codes.json"), "utf8"))["preeclampsia-conditions"];
  codes = Object.entries(lists).flatMap(([system, cs]) => cs.map((code) => ({ system, code })));
}

const VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status";
const patient = (id, system, code, note, expected, verification) => ({
  note,
  bundle: { resourceType: "Bundle", type: "collection", entry: [
    { resource: { resourceType: "Patient", id } },
    { resource: { resourceType: "Condition", id: `${id}-condition`, subject: { reference: `Patient/${id}` },
                  code: { coding: [{ system, code }] },
                  ...(verification ? { verificationStatus: { coding: [{ system: VER, code: verification }] } } : {}) } },
  ] },
  expected,
  code: `${{ sct: "SNOMED CT", "icd-10": "ICD-10", mms: "ICD-11" }[system.split("/").pop()]} ${code}`,
});

const patients = {
  "pt-1": patient("pt-1", "http://snomed.info/sct", "46764007", "Severe pre-eclampsia, SNOMED CT", true),
  "pt-2": patient("pt-2", "http://hl7.org/fhir/sid/icd-10", "O14.1", "Severe pre-eclampsia, ICD-10", true),
  "pt-3": patient("pt-3", "http://id.who.int/icd/release/11/mms", "JA24.1", "Severe pre-eclampsia, ICD-11 short code", true),
  "pt-4": patient("pt-4", "http://snomed.info/sct", "15938005", "Eclampsia", false),
  "pt-5": patient("pt-5", "http://snomed.info/sct", "46764007", "Severe pre-eclampsia, ruled out (refuted)", false, "refuted"),
};

addLibraryDir(join(here, "cql"));
const result = await evaluate("PreeclampsiaCheck", {
  bundles: Object.values(patients).map((p) => p.bundle),
  valueSets: { [VS]: { "": codes } },
});

console.log(`value set codes from ${fromExpansion ? "out/preeclampsia-conditions.json (the server's expansion)" : "expected/codes.json"}\n`);
let differ = 0;
for (const [id, p] of Object.entries(patients)) {
  const got = result.patients[id]["Has pre-eclampsia"];
  if (got !== p.expected) differ++;
  console.log(`${id}  ${p.code.padEnd(20)} Has pre-eclampsia: ${String(got).padEnd(5)}  ${p.note}`);
}
if (differ) {
  console.log(`\n${differ} patient(s) did not get the expected answer.`);
  process.exit(1);
}

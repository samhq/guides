// Step 5: use a value set in decision support, with the CQL tooling from the CQL guide.
//
//   node decision.mjs               # value set codes from expected/codes.json (no network)
//   node decision.mjs --expansion   # value set codes from the server's expansion in out/ (run expand.py first)
//
// expected/codes.json holds no SNOMED CT lists (they come from SNOMED CT's hierarchy, outside the free
// Global Patient Set), so the first form does not decide for patients whose code is SNOMED CT: it says
// "not checked offline" instead of answering false.
//
// Needs Node.js 22+ and `npm ci` in ../../cql. The CQL library is cql/PreeclampsiaCheck.cql.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { addLibraryDir, evaluate } from "../../cql/cql.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const VS = "https://healthdataguides.com/terminology/ValueSet/preeclampsia-conditions";
const fromExpansion = process.argv.includes("--expansion");

const SNOMED = "http://snomed.info/sct";
const NOT_CHECKED = "not checked offline (SNOMED CT: run online)";

let codes;
if (fromExpansion) {
  const contains = JSON.parse(readFileSync(join(here, "out/preeclampsia-conditions.json"), "utf8")).expansion.contains;
  codes = contains.map((c) => ({ system: c.system, code: c.code }));
} else {
  // Each ICD-11 entry is {code, entity, title, uri}: the engine gets both forms of the code.
  const lists = JSON.parse(readFileSync(join(here, "expected/codes.json"), "utf8"))["preeclampsia-conditions"];
  codes = Object.entries(lists).flatMap(([system, entries]) => entries.flatMap((e) =>
    typeof e === "string" ? [{ system, code: e }] : [{ system, code: e.code }, { system, code: e.entity }]));
}

const VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status";
const patient = (id, system, code, note, expected, verification, display) => ({
  note,
  bundle: { resourceType: "Bundle", type: "collection", entry: [
    { resource: { resourceType: "Patient", id } },
    { resource: { resourceType: "Condition", id: `${id}-condition`, subject: { reference: `Patient/${id}` },
                  code: { coding: [{ system, code, ...(display ? { display } : {}) }] },
                  ...(verification ? { verificationStatus: { coding: [{ system: VER, code: verification }] } } : {}) } },
  ] },
  expected,
  code: `${{ sct: "SNOMED CT", "icd-10": "ICD-10", mms: "ICD-11" }[system.split("/").pop()]} ${code}`,
});

const patients = {
  "pt-1": patient("pt-1", "http://snomed.info/sct", "46764007", "Severe pre-eclampsia, SNOMED CT", true),
  "pt-2": patient("pt-2", "http://hl7.org/fhir/sid/icd-10", "O14.1", "Severe pre-eclampsia, ICD-10", true),
  "pt-3": patient("pt-3", "http://id.who.int/icd/release/11/mms", "JA24.1", "Severe pre-eclampsia, ICD-11 short code", true,
                  undefined, "Severe pre-eclampsia"),
  "pt-4": patient("pt-4", "http://snomed.info/sct", "15938005", "Eclampsia", false),
  "pt-5": patient("pt-5", "http://hl7.org/fhir/sid/icd-10", "O14.1", "Severe pre-eclampsia, ICD-10, ruled out (refuted)", false, "refuted"),
};

// Offline, patients coded in SNOMED CT are not given to the engine at all: there is no list to test them against.
const unchecked = (p) => !fromExpansion && p.bundle.entry[1].resource.code.coding[0].system === SNOMED;
addLibraryDir(join(here, "cql"));
const result = await evaluate("PreeclampsiaCheck", {
  bundles: Object.values(patients).filter((p) => !unchecked(p)).map((p) => p.bundle),
  valueSets: { [VS]: { "": codes } },
});

console.log(`value set codes from ${fromExpansion ? "out/preeclampsia-conditions.json (the server's expansion)" : "expected/codes.json"}\n`);
let differ = 0;
let notChecked = 0;
for (const [id, p] of Object.entries(patients)) {
  if (unchecked(p)) {
    notChecked++;
    console.log(`${id}  ${p.code.padEnd(20)} ${NOT_CHECKED}  ${p.note}`);
    continue;
  }
  const got = result.patients[id]["Has pre-eclampsia"];
  if (got !== p.expected) differ++;
  console.log(`${id}  ${p.code.padEnd(20)} Has pre-eclampsia: ${String(got).padEnd(5)}  ${p.note}`);
}
if (notChecked) {
  console.log(`\n${notChecked} patient(s) not checked: run expand.py, then node decision.mjs --expansion.`);
}
if (differ) {
  console.log(`\n${differ} patient(s) did not get the expected answer.`);
  process.exit(1);
}

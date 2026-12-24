// Part 20: tries each CQL 2.0 feature the page shows in the translator this guide uses (5.9.0),
// and checks the page's table, which says none of them is accepted yet. When a newer translator
// accepts one, this fails, and the table must change.
//   node cql2.mjs
import { mkdtempSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { addLibraryDir, translate } from "./cql.mjs";

const dir = mkdtempSync(join(tmpdir(), "cql2-"));
addLibraryDir(dir, true);
const features = {
  "Directives": "#DefaultComparisonPrecision: minutes\ndefine \"X\": 1",
  "define type": "define type Thing { name String }\ndefine \"X\": 1",
  "Parameter binding": "using FHIR version '4.0.1'\ninclude FHIRHelpers version '4.0.1' called FHIRHelpers bind { X: 1 }\ndefine \"X\": 1",
  "~in": "define \"X\": 'a' ~in { 'A', 'B' }",
  "~contains": "define \"X\": { 'A', 'B' } ~contains 'a'",
  "Round on a quantity": "define \"X\": Round(2.54 'cm')",
  "MatchesFull": "define \"X\": MatchesFull('abc', 'ab')",
  "Slice": "define \"X\": Slice({ 1, 2, 3, 4, 5 }, 1, 3)",
};
let surprises = 0;
Object.entries(features).forEach(([feature, body], i) => {
  const name = `Cql2Feature${i}`;
  writeFileSync(join(dir, `${name}.cql`), `library ${name} version '1.0.0'\n${body}\n`);
  const { errors } = translate(name);
  const accepted = errors.length === 0;
  surprises += accepted;
  console.log(`${accepted ? "ACCEPTED" : "not yet "}  ${feature}${accepted ? "" : ": " + errors[0].replace(`${name} `, "")}`);
});
if (surprises) { console.error(`\n${surprises} feature(s) now accepted: update Part 20's table`); process.exit(1); }
console.log("\nAs Part 20 says: translator 5.9.0 accepts none of these yet.");

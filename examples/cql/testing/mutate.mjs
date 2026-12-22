// Mutation testing, by hand: make one small, plausible mistake in a library, run the
// tests, and see whether any test fails. A mistake no test notices is a gap in the tests.
//
//   node testing/mutate.mjs
//
// Exits with status 1 if any mutant survives.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const libraries = join(here, "..", "libraries");
const testFile = join(here, "DiabetesHbA1cPoorControl.test.mjs");

const mutants = [
  ["DiabetesCare", `> 9 '%'`, `>= 9 '%'`, "the threshold includes 9%"],
  ["DiabetesCare", `Last(`, `First(`, "the earliest result instead of the latest"],
  ["DiabetesCare", `where O.status in { 'final', 'amended', 'corrected' }`, `where true`, "no status filter on results"],
  ["DiabetesCare", `\n      and (O.value as Quantity) is not null`, ``, "results with no value count"],
  ["DiabetesCare", `\n      and not (C.verificationStatus ~ "Refuted" or C.verificationStatus ~ "Entered in Error")`, ``, "refuted diagnoses count"],
  ["DiabetesCare", ` or C.clinicalStatus ~ "Recurrence" or C.clinicalStatus ~ "Relapse"`, ``, "only active, not recurrence or relapse"],
  ["DiabetesHbA1cPoorControl", `between 18 and 75`, `between 18 and 76`, "the upper age limit is 76"],
  ["DiabetesHbA1cPoorControl", `AgeInYearsAt(date from start of`, `AgeInYearsAt(start of`, "age at a DateTime, not a Date"],
  ["DiabetesHbA1cPoorControl", `E.status = 'finished'`, `E.status != 'cancelled'`, "any visit not cancelled"],
  ["DiabetesHbA1cPoorControl", `E.period during "Measurement Period"`, `E.period overlaps "Measurement Period"`, "visits that overlap the year"],
  ["DiabetesHbA1cPoorControl", `is null\n    or DC."Poor Control"`, `is null\n    and DC."Poor Control"`, "or becomes and in the numerator"],
];

let survivors = 0;
for (const [library, find, replace, what] of mutants) {
  const source = readFileSync(join(libraries, `${library}.cql`), "utf8");
  if (!source.includes(find)) throw new Error(`${library}.cql no longer contains: ${find}`);
  const dir = mkdtempSync(join(tmpdir(), "mutant-"));
  writeFileSync(join(dir, `${library}.cql`), source.replace(find, replace));
  const run = spawnSync(process.execPath, ["--test", "--test-reporter=spec", testFile],
                        { env: { ...process.env, CQL_LIBRARY_PATH: dir }, encoding: "utf8" });
  rmSync(dir, { recursive: true });
  const failed = (run.stdout.match(/^ {2}✖ (.+?) \(\d/gm) ?? []).map((l) => l.replace(/^ {2}✖ (.+?) \(\d.*$/, "$1"));
  if (run.status === 0) {
    survivors++;
    console.log(`SURVIVED  ${library}: ${what}`);
  } else {
    console.log(`killed    ${library}: ${what}\n            by: ${failed.slice(0, 2).join("; ")}${failed.length > 2 ? `; and ${failed.length - 2} more` : ""}`);
  }
}
console.log(survivors ? `\n${survivors} mutant(s) survived: the tests miss these mistakes.` : `\nAll ${mutants.length} mutants killed.`);
process.exit(survivors ? 1 : 0);

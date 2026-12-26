// Counts Part 15's measure the way a measure engine does, from the per-patient results of the
// reference JavaScript engine: populations, the score, and the same counts per stratum.
//   node tally.mjs
import { evaluate, plain, readJson } from "./cql.mjs";

const files = ["amina", "tariq", "purnima", "zahid", "nadia", "salma"];
const { patients } = await evaluate("DiabetesHbA1cPoorControl", {
  bundles: files.map((f) => readJson(`data/${f}.json`)), valueSets: readJson("data/valuesets.json"),
});
const count = (rows) => {
  const ip = rows.filter((r) => r["Initial Population"]);
  const denominator = ip.filter((r) => r["Denominator"]);
  const excluded = denominator.filter((r) => r["Denominator Exclusion"]);
  const numerator = denominator.filter((r) => !r["Denominator Exclusion"] && r["Numerator"]);
  const eligible = denominator.length - excluded.length;
  return { ip: ip.length, denominator: denominator.length, exclusion: excluded.length, numerator: numerator.length,
           score: eligible ? +(numerator.length / eligible).toFixed(3) : null };
};
const rows = Object.values(patients).map((r) => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, plain(v)])));
console.log("all patients ", JSON.stringify(count(rows)));
for (const group of ["18-44", "45-64", "65-75"]) {
  console.log(`age ${group}`.padEnd(14), JSON.stringify(count(rows.filter((r) => r["Initial Population"] && r["Age Group"] === group))));
}

// The answer Part 15 shows; CI checks it.
const expected = { ip: 4, denominator: 4, exclusion: 1, numerator: 2, score: 0.667 };
if (JSON.stringify(count(rows)) !== JSON.stringify(expected)) { console.error("FAIL: not the counts Part 15 shows"); process.exit(1); }

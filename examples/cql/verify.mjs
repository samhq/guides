// Compiles every library in libraries/, runs each test case, and compares the
// results with snapshots/. Run with --update to rewrite the snapshots.
import { readdirSync, writeFileSync, existsSync, readFileSync, mkdirSync } from "node:fs";
import { translate, evaluate, plain, readJson } from "./cql.mjs";

const update = process.argv.includes("--update");
let failures = 0;

// 1. Every library must compile without errors.
for (const f of readdirSync(new URL("./libraries", import.meta.url)).filter((f) => f.endsWith(".cql"))) {
  const name = f.replace(/\.cql$/, "").replace(/-4\.0\.1$/, "");
  const { errors } = translate(name);
  if (errors.length) { failures++; console.error(`FAIL compile ${name}\n  ${errors.join("\n  ")}`); }
  else console.log(`ok   compile ${name}`);
}

// 2. Run each case and compare with its snapshot.
const cases = readJson("cases.json");
mkdirSync(new URL("./snapshots", import.meta.url), { recursive: true });
for (const c of cases) {
  const bundles = (c.data ?? []).map((f) => readJson(`data/${f}`));
  const valueSets = c.valueSets ? readJson(`data/${c.valueSets}`) : {};
  const { patients, unfiltered } = await evaluate(c.library, { bundles, valueSets });
  const result = { unfiltered: plain(unfiltered), patients: {} };
  for (const [id, r] of Object.entries(patients)) {
    result.patients[id] = {};
    for (const [k, v] of Object.entries(r)) if (k !== "Patient") result.patients[id][k] = plain(v);
  }
  const file = new URL(`./snapshots/${c.library}.json`, import.meta.url);
  const text = JSON.stringify(result, null, 2) + "\n";
  if (update || !existsSync(file)) { writeFileSync(file, text); console.log(`wrote snapshot ${c.library}`); continue; }
  if (readFileSync(file, "utf8") !== text) { failures++; console.error(`FAIL results ${c.library} differ from snapshots/${c.library}.json`); }
  else console.log(`ok   results ${c.library}`);
}

if (failures) { console.error(`\n${failures} failure(s)`); process.exit(1); }
console.log("\nAll CQL examples compile and produce the expected results.");

// Usage: node run.mjs <Library> [data files, comma-separated] [value set file]
// Example: node run.mjs DiabetesCare amina.json valuesets.json
import { evaluate, plain, readJson } from "./cql.mjs";

const [name, data = "empty.json", vs] = process.argv.slice(2);
if (!name) { console.error("Usage: node run.mjs <Library> [data.json,...] [valuesets.json]"); process.exit(1); }
const bundles = data.split(",").map((f) => readJson(`data/${f}`));
const { patients, unfiltered } = await evaluate(name, { bundles, valueSets: vs ? readJson(`data/${vs}`) : {} });
for (const [k, v] of Object.entries(unfiltered)) console.log(`${k} → ${JSON.stringify(plain(v))}`);
for (const [id, r] of Object.entries(patients)) {
  console.log(`\nPatient ${id}`);
  for (const [k, v] of Object.entries(r)) if (k !== "Patient") console.log(`  ${k} → ${JSON.stringify(plain(v)).slice(0, 200)}`);
}

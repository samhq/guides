// Usage: node run.mjs <Library or path/to/Library.cql> [data files, comma-separated] [value set file]
// Examples: node run.mjs DiabetesCare amina.json valuesets.json
//           node run.mjs ~/my-cql/Scratch.cql amina.json      (a library of your own, anywhere)
import { basename, dirname, resolve } from "node:path";
import { addLibraryDir, evaluate, plain, readJson } from "./cql.mjs";

let [name, data = "empty.json", vs] = process.argv.slice(2);
if (name && name.endsWith(".cql")) {            // a file: look for libraries next to it first
  addLibraryDir(dirname(resolve(name)), true);
  name = basename(name, ".cql");
}
if (!name) { console.error("Usage: node run.mjs <Library> [data.json,...] [valuesets.json]"); process.exit(1); }
const bundles = data.split(",").map((f) => readJson(`data/${f}`));
let result;
try {
  result = await evaluate(name, { bundles, valueSets: vs ? readJson(`data/${vs}`) : {} });
} catch (error) {
  console.error(error.message);                 // translator errors, with line:column
  process.exit(1);
}
const { patients, unfiltered } = result;
for (const [k, v] of Object.entries(unfiltered)) console.log(`${k} → ${JSON.stringify(plain(v))}`);
for (const [id, r] of Object.entries(patients)) {
  console.log(`\nPatient ${id}`);
  for (const [k, v] of Object.entries(r)) if (k !== "Patient") console.log(`  ${k} → ${JSON.stringify(plain(v)).slice(0, 200)}`);
}

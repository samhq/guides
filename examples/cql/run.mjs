// Usage: node run.mjs <Library or path/to/Library.cql> [data files, comma-separated] [value set file]
// A data or value set file named without a "/" is read from data/; with a "/", it is a path
// (a leading ~/ means your home folder, also after a comma, where the shell does not expand it).
// Examples: node run.mjs DiabetesCare amina.json valuesets.json
//           node run.mjs ~/my-cql/Scratch.cql amina.json      (a library of your own, anywhere)
//           node run.mjs FhirWork ~/my-cql/faisal.json valuesets.json   (a patient file of your own)
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { addLibraryDir, evaluate, plain } from "./cql.mjs";

let [name, data = "empty.json", vs] = process.argv.slice(2);
if (name && name.endsWith(".cql")) {            // a file: look for libraries next to it first
  addLibraryDir(dirname(resolve(name)), true);
  name = basename(name, ".cql");
}
if (!name) { console.error("Usage: node run.mjs <Library> [data.json,...] [valuesets.json]"); process.exit(1); }

const here = dirname(fileURLToPath(import.meta.url));
const load = (f) => {
  if (f.startsWith("~/")) f = resolve(homedir(), f.slice(2));
  const shown = f.includes("/") ? f : `data/${f}`;
  const file = f.includes("/") ? resolve(f) : resolve(here, "data", f);
  if (!existsSync(file)) { console.error(`run.mjs: no such file: ${shown}`); process.exit(1); }
  try { return JSON.parse(readFileSync(file, "utf8")); }
  catch (error) { console.error(`run.mjs: not valid JSON: ${shown} (${error.message})`); process.exit(1); }
};
const bundles = data.split(",").map(load);
const valueSets = vs ? load(vs) : {};
let result;
try {
  result = await evaluate(name, { bundles, valueSets });
} catch (error) {
  console.error(error.message);                 // translator errors, with line:column
  process.exit(1);
}
// A long result is cut at 200 characters, and ends in "..." when it is.
const show = (v) => { const s = JSON.stringify(plain(v)); return s.length > 200 ? `${s.slice(0, 200)}...` : s; };
const { patients, unfiltered } = result;
for (const [k, v] of Object.entries(unfiltered)) console.log(`${k} → ${JSON.stringify(plain(v))}`);
for (const [id, r] of Object.entries(patients)) {
  console.log(`\nPatient ${id}`);
  for (const [k, v] of Object.entries(r)) if (k !== "Patient") console.log(`  ${k} → ${show(v)}`);
}

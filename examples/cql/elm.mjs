// Prints the ELM, the compiled form of a library (CQL guide, Part 17).
// Usage: node elm.mjs <Library or path/to/Library.cql> [define name]
import { basename, dirname, resolve } from "node:path";
import { addLibraryDir, translate } from "./cql.mjs";

let [name, define] = process.argv.slice(2);
if (!name) { console.error("Usage: node elm.mjs <Library or path/to/Library.cql> [define name]"); process.exit(1); }
if (name.endsWith(".cql")) { addLibraryDir(dirname(resolve(name)), true); name = basename(name, ".cql"); }
const { elm, errors } = translate(name);
if (!elm) { console.error(errors.join("\n")); process.exit(1); }
const out = define ? elm.library.statements.def.find((d) => d.name === define) : elm;
if (!out) { console.error(`No define "${define}" in ${name}`); process.exit(1); }
console.log(JSON.stringify(out, null, 2));

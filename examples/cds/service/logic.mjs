// Runs the services' CQL libraries with the same engine the CQL guide uses
// (examples/cql/cql.mjs), against the resources a hook call brings or the service fetches.
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { addLibraryDir, evaluate, plain, translate } from "../../cql/cql.mjs";
import { DataMissing } from "./data.mjs";

const here = dirname(fileURLToPath(import.meta.url));
addLibraryDir(join(here, "cql"));

/** The value sets in ../terminology, in the shape cql-execution wants: { url: { version: [codes] } }. */
export function loadValueSets(dir = join(here, "..", "terminology")) {
  const out = {};
  for (const f of readdirSync(dir).filter((f) => f.endsWith(".json"))) {
    const vs = JSON.parse(readFileSync(join(dir, f), "utf8"));
    out[vs.url] = { "": vs.expansion.contains.map(({ system, code }) => ({ system, code })) };
  }
  return out;
}

const valueSets = loadValueSets();

/** Fail early, at start-up, if a library does not compile. */
export function checkLibraries(...names) {
  for (const name of names) {
    const { errors } = translate(name);
    if (errors.length) throw new Error(errors.join("\n"));
  }
}

/**
 * Evaluate a library for one patient. resources: the Patient and everything else about them,
 * as plain FHIR resources. Returns { definition: value } as plain JSON.
 */
export async function run(library, resources, { parameters = {}, now = new Date().toISOString() } = {}) {
  // Without the patient there is nothing to decide about (the read found nothing, or the
  // patient was deleted): say the data is missing (412) rather than fail inside the engine.
  if (!resources.some((r) => r.resourceType === "Patient")) throw new DataMissing("No Patient resource for this call");
  const bundle = { resourceType: "Bundle", type: "collection", entry: resources.map((resource) => ({ resource })) };
  const { patients } = await evaluate(library, { bundles: [bundle], valueSets, parameters, now });
  const [results] = Object.values(patients);
  if (!results) throw new Error("No Patient among the resources");
  const out = {};
  for (const [name, value] of Object.entries(results)) if (name !== "Patient") out[name] = plain(value);
  return out;
}

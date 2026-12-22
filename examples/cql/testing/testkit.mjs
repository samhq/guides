// A small kit for testing CQL libraries with Node's built-in test runner (node --test).
import assert from "node:assert/strict";
import cql from "cql-execution";
import { evaluate, plain, readJson, translate } from "../cql.mjs";

const valueSets = readJson("data/valuesets.json");
const checked = new Map(); // library -> names of definitions a test has asserted

/** The measurement period as a CQL value, for passing as a parameter. */
export function period(start, end) {
  return new cql.Interval(cql.DateTime.parse(start), cql.DateTime.parse(end), true, false);
}

/** Run a library for one test patient. Returns { definition: value } as plain JSON. */
export async function run(library, bundle, { parameters = {}, now } = {}) {
  const { patients } = await evaluate(library, { bundles: [bundle], valueSets, parameters, ...(now && { now }) });
  const [results] = Object.values(patients);
  const out = {};
  for (const [name, value] of Object.entries(results)) if (name !== "Patient") out[name] = plain(value);
  return out;
}

/** Assert some definitions' values, and record that they were tested. */
export function expectResults(library, results, expected) {
  if (!checked.has(library)) checked.set(library, new Set());
  for (const name of Object.keys(expected)) {
    assert.ok(name in results, `${library} has no definition "${name}"`);
    checked.get(library).add(name);
  }
  const actual = Object.fromEntries(Object.keys(expected).map((name) => [name, results[name]]));
  assert.deepEqual(actual, expected);
}

/** The definitions in a library (expressions, not functions) that no test has asserted. */
export function untested(library) {
  const defs = translate(library).elm.library.statements.def
    .filter((d) => d.type !== "FunctionDef" && d.name !== "Patient")
    .map((d) => d.name);
  const seen = checked.get(library) ?? new Set();
  return defs.filter((name) => !seen.has(name));
}

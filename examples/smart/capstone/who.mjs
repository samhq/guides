// Loads what the capstone needs from the downloaded immunizations package (./who/package):
// the CQL libraries, the value set expansions, and the knowledge resources.
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
export const WHO = join(here, "who");
const PKG = join(WHO, "package");

const index = () => JSON.parse(readFileSync(join(PKG, ".index.json"), "utf8")).files;
export const resource = (type, id) =>
  JSON.parse(readFileSync(join(PKG, `${type}-${id}.json`), "utf8"));

/** Resolve a canonical URL (with or without |version) to a resource in the package. */
export function byCanonical(canonical) {
  const url = canonical.split("|")[0];
  const f = index().find((x) => x.url === url);
  if (!f) throw new Error(`not in the package: ${canonical}`);
  return JSON.parse(readFileSync(join(PKG, f.filename), "utf8"));
}

/** Write the CQL text of every Library in the package to ./who/cql, and return that folder. */
export function extractCql() {
  const dir = join(WHO, "cql");
  mkdirSync(dir, { recursive: true });
  for (const f of index().filter((x) => x.resourceType === "Library")) {
    const lib = JSON.parse(readFileSync(join(PKG, f.filename), "utf8"));
    const cql = (lib.content ?? []).find((c) => c.contentType === "text/cql");
    if (cql) writeFileSync(join(dir, `${lib.name}.cql`), Buffer.from(cql.data, "base64").toString("utf8"));
  }
  return dir;
}

/** Value set expansions in the form cql-execution's CodeService expects. */
export function valueSets() {
  const out = {};
  for (const f of index().filter((x) => x.resourceType === "ValueSet")) {
    const vs = JSON.parse(readFileSync(join(PKG, f.filename), "utf8"));
    const codes = (vs.expansion?.contains ?? []).map((c) => ({ system: c.system, code: c.code }));
    if (codes.length) out[vs.url] = { "": codes };
  }
  return out;
}

/** The IG's test bundles for the measles decision table, as collections for the engine. */
export function testBundles() {
  const dir = join(WHO, "tests");
  return readdirSync(dir)
    .filter((f) => f.startsWith("tests-") && f.endsWith(".json"))
    .sort()
    .map((f) => ({ ...JSON.parse(readFileSync(join(dir, f), "utf8")), type: "collection" }));
}

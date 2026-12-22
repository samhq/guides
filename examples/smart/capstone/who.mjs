// Loads what the capstone needs from the downloaded immunizations package (./who/package):
// the CQL libraries, the value set expansions, and the knowledge resources.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
export const WHO = join(here, "who");
const PKG = join(WHO, "package");

const index = () => JSON.parse(readFileSync(join(PKG, ".index.json"), "utf8")).files;

// Other folders of FHIR resources and CQL, such as a national adaptation's (examples/smart/adaptation),
// searched before WHO's package.
const EXTRA_RESOURCES = [];
const EXTRA_CQL = [];
export function addResourceDir(dir) { EXTRA_RESOURCES.push(dir); }
export function addCqlDir(dir) { EXTRA_CQL.push(dir); }
const extraFiles = () => EXTRA_RESOURCES.flatMap((d) =>
  readdirSync(d).filter((f) => f.endsWith(".json")).map((f) => join(d, f)));

export function resource(type, id) {
  const extra = extraFiles().find((f) => f.endsWith(`/${type}-${id}.json`));
  return JSON.parse(readFileSync(extra ?? join(PKG, `${type}-${id}.json`), "utf8"));
}

/** Resolve a canonical URL (with or without |version) to a resource in the package. */
export function byCanonical(canonical) {
  const url = canonical.split("|")[0];
  for (const f of extraFiles()) {
    const r = JSON.parse(readFileSync(f, "utf8"));
    if (r.url === url) return r;
  }
  const f = index().find((x) => x.url === url);
  if (!f) throw new Error(`not in the package: ${canonical}`);
  return JSON.parse(readFileSync(join(PKG, f.filename), "utf8"));
}

/** The CQL file for a library: from an added folder if it has one, otherwise from WHO's package. */
export function cqlFile(name) {
  for (const d of EXTRA_CQL) if (existsSync(join(d, `${name}.cql`))) return join(d, `${name}.cql`);
  return join(extractCql(), `${name}.cql`);
}
export const cqlDirs = () => [...EXTRA_CQL];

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

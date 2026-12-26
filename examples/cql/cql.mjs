// Helpers to translate CQL to ELM with the reference translator (@cqframework/cql)
// and evaluate ELM with cql-execution + cql-exec-fhir.
import { createRequire } from "node:module";
globalThis.require = createRequire(import.meta.url); // works around a kotlinx-io issue in Node
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import ucum from "@lhncbc/ucum-lhc";
import cql from "cql-execution";
import cqlfhir from "cql-exec-fhir";

const { NamespaceManager } = await import("@cqframework/cql/cql");
const {
  createUcumService, createModelInfoProvider, createLibrarySourceProvider, stringAsSource,
  ModelManager, LibraryManager, CqlTranslator, CqlCompilerOptions,
} = await import("@cqframework/cql/cql-to-elm");

const here = dirname(fileURLToPath(import.meta.url));
const MODELS = join(here, "models");
// CQL_LIBRARY_PATH, if set, is searched first: testing/mutate.mjs uses it to swap in changed copies.
const LIB_DIRS = [...(process.env.CQL_LIBRARY_PATH ? [process.env.CQL_LIBRARY_PATH] : []), join(here, "libraries")];

/** Let another example folder (such as examples/dhis2/capstone) supply its own libraries. */
export function addLibraryDir(dir, first = false) {
  if (!LIB_DIRS.includes(dir)) first ? LIB_DIRS.unshift(dir) : LIB_DIRS.push(dir);
}

function findLibrary(id, version) {
  for (const d of LIB_DIRS) {
    for (const f of [join(d, `${id}-${version}.cql`), join(d, `${id}.cql`)]) if (existsSync(f)) return f;
  }
  return null;
}

function makeLibraryManager() {
  const modelManager = new ModelManager(new NamespaceManager());
  modelManager.modelInfoLoader.registerModelInfoProvider(
    createModelInfoProvider((id, system, version) => {
      const f = id === "System" ? join(MODELS, "system-modelinfo.xml") : join(MODELS, `${id.toLowerCase()}-modelinfo-${version}.xml`);
      return existsSync(f) ? stringAsSource(readFileSync(f, "utf8")) : null;
    }),
  );
  const utils = ucum.UcumLhcUtils.getInstance();
  const unsupported = () => { throw new Error("not supported"); };
  const ucumService = createUcumService(
    unsupported,
    (unit) => { const r = utils.validateUnitString(unit); return r.status === "valid" ? null : r.msg[0]; },
    unsupported, unsupported,
  );
  const libraryManager = new LibraryManager(modelManager, CqlCompilerOptions.defaultOptions(), null, ucumService);
  libraryManager.librarySourceLoader.registerProvider(
    createLibrarySourceProvider((id, system, version) => {
      const f = findLibrary(id, version);
      return f ? stringAsSource(readFileSync(f, "utf8")) : null;
    }),
  );
  return libraryManager;
}

const libraryManager = makeLibraryManager();
const elmCache = new Map();

/** Translate a library by name. Returns { elm, errors, warnings }. */
export function translate(name) {
  if (elmCache.has(name)) return elmCache.get(name);
  const file = findLibrary(name, "4.0.1");
  if (!file) throw new Error(`No library ${name}: looked for ${name}.cql in ${LIB_DIRS.join(", ")}`);
  const t = CqlTranslator.fromText(readFileSync(file, "utf8"), libraryManager);
  const list = (x) => Array.from(x.asJsReadonlyArrayView ? x.asJsReadonlyArrayView() : x);
  const fmt = (e) => `${name}: ${e.message}`;
  // The ELM, even when there are errors, lists each error with its line and column.
  let annotated = [];
  try {
    annotated = (JSON.parse(t.toJson()).library.annotation ?? []).filter((a) => a.type === "CqlToElmError" && a.errorSeverity === "error");
  } catch { /* no ELM at all */ }
  const located = annotated.length === list(t.errors).length
    ? annotated.map((a) => `${name} ${a.startLine}:${a.startChar}: ${a.message}`) : null;
  const result = {
    errors: located ?? list(t.errors).map(fmt),
    warnings: list(t.warnings).map(fmt),
    elm: list(t.errors).length ? null : JSON.parse(t.toJson()),
  };
  elmCache.set(name, result);
  return result;
}

/** Find the libraries a library includes (by name), from its ELM. */
function includesOf(elm) {
  return (elm.library.includes?.def ?? []).map((d) => d.path);
}

/** Evaluate a library against FHIR Bundles. Returns { patients: {id: {expr: value}}, unfiltered: {...} }. */
export async function evaluate(name, { bundles = [], valueSets = {}, parameters = {}, now = "2026-12-18T00:00:00.0+06:00" } = {}) {
  const repoLibs = {};
  const collect = (n) => {
    const { elm, errors } = translate(n);
    if (!elm) throw new Error(errors.join("\n"));
    for (const inc of includesOf(elm)) {
      if (!repoLibs[inc]) { repoLibs[inc] = translate(inc).elm; collect(inc); }
    }
    return elm;
  };
  const main = collect(name);
  const library = new cql.Library(main, new cql.Repository(repoLibs));
  // Message() calls are reported on stderr, so they never mix with the results.
  const messages = { onMessage: (_source, code, severity, message) => console.error(`${severity}: [${code}] ${message}`) };
  const executor = new cql.Executor(library, new cql.CodeService(valueSets), parameters, messages);
  const patientSource = cqlfhir.PatientSource.FHIRv401();
  patientSource.loadBundles(bundles);
  const results = await executor.exec(patientSource, cql.DateTime.parse(now));
  return { patients: results.patientResults, unfiltered: results.unfilteredResults ?? {} };
}

/** Turn engine values into plain JSON, unwrapping FHIR primitives ({ value: x } -> x). */
export function plain(v) {
  if (v === null || v === undefined) return null;
  if (typeof v !== "object") return v;
  if (v.isDateTime || v.isDate || v.isTime) return v.toString();
  if (typeof v.toJSON === "function" && !Array.isArray(v) && v.constructor?.name !== "Object") {
    const j = v.toJSON(); if (j !== v) return plain(j);
  }
  if (Array.isArray(v)) return v.map(plain);
  if (v.constructor && v.constructor.name === "Quantity") return { value: v.value, unit: v.unit };
  if (v.constructor && v.constructor.name === "Interval") return { low: plain(v.low), high: plain(v.high), lowClosed: v.lowClosed, highClosed: v.highClosed };
  if ("_json" in v) return plain(v._json);
  const keys = Object.keys(v);
  if (keys.length === 1 && keys[0] === "value") return plain(v.value);
  const out = {};
  for (const k of keys) if (!k.startsWith("_")) out[k] = plain(v[k]);
  return out;
}

/** The engine itself, for scripts elsewhere that need its types (Interval, Code, DateTime). */
export { cql };

export const readJson = (f) => JSON.parse(readFileSync(join(here, f), "utf8"));

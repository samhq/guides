// Part 18, Route 2, step 1: translate CQL to ELM with the reference translator in Node.
// From examples/cql:  node tooling/translate.mjs DiabetesCare      (writes tooling/elm/DiabetesCare.json,
// and the ELM of every library it includes)
import { createRequire } from "node:module";
globalThis.require = createRequire(import.meta.url);      // works around a kotlinx-io issue in Node
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import ucum from "@lhncbc/ucum-lhc";

const { NamespaceManager } = await import("@cqframework/cql/cql");
const {
  createModelInfoProvider, createLibrarySourceProvider, createUcumService, stringAsSource,
  ModelManager, LibraryManager, CqlTranslator, CqlCompilerOptions,
} = await import("@cqframework/cql/cql-to-elm");

// The FHIR model: where the translator finds the model info files.
const modelManager = new ModelManager(new NamespaceManager());
modelManager.modelInfoLoader.registerModelInfoProvider(
  createModelInfoProvider((id, system, version) => {
    const f = id === "System" ? "models/system-modelinfo.xml" : `models/${id.toLowerCase()}-modelinfo-${version}.xml`;
    return existsSync(f) ? stringAsSource(readFileSync(f, "utf8")) : null;
  }),
);
// UCUM: needed to check units such as 9 '%'. Without it the ELM holds a hidden error.
const utils = ucum.UcumLhcUtils.getInstance();
const unsupported = () => { throw new Error("not supported"); };
const ucumService = createUcumService(
  unsupported, (unit) => { const r = utils.validateUnitString(unit); return r.status === "valid" ? null : r.msg[0]; },
  unsupported, unsupported,
);
// Where included libraries are found.
const libraryManager = new LibraryManager(modelManager, CqlCompilerOptions.defaultOptions(), null, ucumService);
libraryManager.librarySourceLoader.registerProvider(
  createLibrarySourceProvider((id, system, version) => {
    for (const f of [`libraries/${id}-${version}.cql`, `libraries/${id}.cql`]) if (existsSync(f)) return stringAsSource(readFileSync(f, "utf8"));
    return null;
  }),
);

mkdirSync("tooling/elm", { recursive: true });
const done = new Set();
function translate(name) {
  if (done.has(name)) return;
  done.add(name);
  const file = existsSync(`libraries/${name}.cql`) ? `libraries/${name}.cql` : `libraries/${name}-4.0.1.cql`;
  const translator = CqlTranslator.fromText(readFileSync(file, "utf8"), libraryManager);
  const errors = Array.from(translator.errors.asJsReadonlyArrayView());
  if (errors.length) {                                        // always look at the errors
    console.error(errors.map((e) => `${name}: ${e.message}`).join("\n"));
    process.exit(1);
  }
  const elm = JSON.parse(translator.toJson());
  writeFileSync(`tooling/elm/${name}.json`, JSON.stringify(elm));   // a file, not stdout: the translator logs there
  console.error(`wrote tooling/elm/${name}.json`);
  for (const inc of elm.library.includes?.def ?? []) translate(inc.path);
}
translate(process.argv[2] || "DiabetesCare");

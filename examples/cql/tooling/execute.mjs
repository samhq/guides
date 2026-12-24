// Part 18, Route 2, step 2: run the ELM with cql-execution on Amina's record.
// From examples/cql, after translate.mjs:  node tooling/execute.mjs
import { readFileSync } from "node:fs";
import cql from "cql-execution";
import cqlfhir from "cql-exec-fhir";

const elm = (name) => JSON.parse(readFileSync(`tooling/elm/${name}.json`, "utf8"));
const library = new cql.Library(elm("DiabetesCare"), new cql.Repository({ FHIRHelpers: elm("FHIRHelpers") }));

const codeService = new cql.CodeService({
  "http://example.org/fhir/ValueSet/diabetes": { "": [{ code: "44054006", system: "http://snomed.info/sct" }] },
});
const executor = new cql.Executor(library, codeService);
const patients = cqlfhir.PatientSource.FHIRv401();
patients.loadBundles([JSON.parse(readFileSync("data/amina.json", "utf8"))]);

const results = await executor.exec(patients, cql.DateTime.parse("2026-12-18T00:00:00.0+06:00"));
const amina = results.patientResults["amina-01"];
console.log("Has Diabetes:", amina["Has Diabetes"]);
console.log("Poor Control:", amina["Poor Control"]);

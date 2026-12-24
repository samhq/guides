// The national adaptation on a real engine (WHO SMART Guidelines guide, Part 14, Step 6):
// loads WHO's knowledge and the compiled national IG into a HAPI FHIR server, then calls
// $apply on the national PlanDefinition and checks that HAPI makes the same decisions as
// apply.mjs for every patient.
//
//   (cd ../capstone && node fetch.mjs) && (cd ig && sushi .)    # once
//   node hapi.mjs [base]     # default http://localhost:8080/fhir; the smart profile's server
//
// Exits 1 if HAPI and apply.mjs disagree for any patient.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { WHO, addResourceDir, addCqlDir, testBundles } from "../capstone/who.mjs";
import { apply, out } from "../capstone/apply.mjs";
import { olderCopy } from "./patients.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const [BASE = "http://localhost:8080/fhir"] = process.argv.slice(2);
const TODAY = "2025-11-12";
const PLAN = "NATD2DTMeasles";
const PKG = join(WHO, "package");
const GEN = join(here, "ig", "fsh-generated", "resources");

async function fhir(method, path, body) {
  const res = await fetch(`${BASE}/${path}`, {
    method,
    headers: { "Content-Type": "application/fhir+json", Accept: "application/fhir+json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const json = await res.json();
  if (!res.ok) throw new Error(`${method} ${path}: HTTP ${res.status}\n${JSON.stringify(json, null, 2).slice(0, 2000)}`);
  return json;
}
const put = (resources) => ({
  resourceType: "Bundle",
  type: "transaction",
  entry: resources.map((r) => ({ resource: r, request: { method: "PUT", url: `${r.resourceType}/${r.id}` } })),
});

// 1. WHO's knowledge: every Library, ValueSet, CodeSystem and ActivityDefinition.
const index = JSON.parse(readFileSync(join(PKG, ".index.json"), "utf8")).files;
const knowledge = index
  .filter((f) => ["Library", "ValueSet", "CodeSystem", "ActivityDefinition"].includes(f.resourceType))
  .map((f) => JSON.parse(readFileSync(join(PKG, f.filename), "utf8")));
for (let i = 0; i < knowledge.length; i += 100) await fhir("POST", "", put(knowledge.slice(i, i + 100)));

// 2. The national IG, as SUSHI compiled it. The IG Publisher would put the CQL into the
//    Library; SUSHI leaves a placeholder, so this step does the same job: attach the CQL text.
const library = JSON.parse(readFileSync(join(GEN, "Library-NATD2DTMeaslesLogic.json"), "utf8"));
const cql = readFileSync(join(here, "ig", "input", "cql", "NATD2DTMeaslesLogic.cql"));
library.content = [{ contentType: "text/cql", data: cql.toString("base64") }];
const plan = JSON.parse(readFileSync(join(GEN, `PlanDefinition-${PLAN}.json`), "utf8"));
await fhir("POST", "", put([library, plan]));
out(`loaded ${knowledge.length} WHO knowledge resources and the national Library and PlanDefinition\n`);

// 3. The patients: WHO's seven and the two national ones (Step 5).
const who = testBundles();
const find = (id) => who.find((b) => b.entry.some((e) => e.resource.id === id));
const bundles = [...who, olderCopy(find("Measles12.3"), "NAT18.1", 3), olderCopy(find("Measles13.3"), "NAT18.2", 3)];
for (const b of bundles) await fhir("POST", "", { ...b, type: "transaction" });

// 4. $apply on HAPI, compared with apply.mjs.
addResourceDir(GEN);
addCqlDir(join(here, "ig", "input", "cql"));
const local = await apply(PLAN, bundles, TODAY);
const summary = (requests) => requests
  .filter((r) => r.resourceType !== "RequestGroup")
  .map((r) => r.resourceType === "MedicationRequest"
    ? `MedicationRequest(${r.medicationCodeableConcept?.coding?.[0]?.code}, ${r.status})`
    : `CommunicationRequest(${r.status}, "${r.payload[0].contentString.split("\n")[0].slice(0, 50)}…")`)
  .join(", ");

let failures = 0;
for (const id of Object.keys(local).sort()) {
  const params = {
    resourceType: "Parameters",
    parameter: [
      { name: "subject", valueString: `Patient/${id}` },
      { name: "parameters", resource: { resourceType: "Parameters", parameter: [{ name: "Today", valueDate: TODAY }] } },
    ],
  };
  const carePlan = await fhir("POST", `PlanDefinition/${PLAN}/$apply`, params);
  const hapi = summary(carePlan.contained ?? []);
  const mine = summary(local[id].contained);
  const ok = hapi === mine;
  failures += !ok;
  out(`${ok ? "ok  " : "FAIL"} ${id.padEnd(12)} ${hapi}\n`);
  if (!ok) out(`     apply.mjs:   ${mine}\n`);
}
out(failures ? `\n${failures} difference(s) between HAPI and apply.mjs\n`
  : "\nHAPI makes the same national decisions as apply.mjs, with the same request statuses.\n");

// Remove the two national patients again, so the server holds only WHO's seven and the
// capstone's indicator check (Part 13) still counts seven children.
const extra = bundles.slice(who.length).flatMap((b) => b.entry.map((e) => e.resource)).reverse();
await fhir("POST", "", {
  resourceType: "Bundle",
  type: "transaction",
  entry: extra.map((r) => ({ request: { method: "DELETE", url: `${r.resourceType}/${r.id}` } })),
});
process.exit(failures ? 1 : 0);

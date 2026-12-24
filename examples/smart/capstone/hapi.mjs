// Optional: run the same measles decision on a real clinical reasoning engine, a HAPI FHIR
// server with its clinical reasoning module, and compare with apply.mjs.
//
// Start the server first (Docker):
//   docker run -d --name hapi -p 127.0.0.1:8080:8080 -e HAPI_FHIR_CR_ENABLED=true \
//     -e SPRING_APPLICATION_JSON='{"hapi":{"fhir":{"cr":{"cql":{"compiler":{"enable_date_range_optimization":false}}}}}}' \
//     hapiproject/hapi:v9.0.0-1
// Then: node fetch.mjs && node hapi.mjs [base] [PatientId]
//   defaults: http://localhost:8080/fhir, all seven measles test patients
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { WHO, testBundles } from "./who.mjs";

const [BASE = "http://localhost:8080/fhir", ONLY] = process.argv.slice(2);
const TODAY = "2025-11-12";
const PKG = join(WHO, "package");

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

// 1. Load the knowledge: every Library, ValueSet and CodeSystem, plus the measles
//    PlanDefinition, its ActivityDefinitions and the IMMZ.IND.12 Measure.
const index = JSON.parse(readFileSync(join(PKG, ".index.json"), "utf8")).files;
const wanted = (f) =>
  ["Library", "ValueSet", "CodeSystem", "ActivityDefinition"].includes(f.resourceType) ||
  (f.resourceType === "PlanDefinition" && f.id === "IMMZD2DTMeaslesOngoingTransmission") ||
  (f.resourceType === "Measure" && f.id === "IMMZIND12");
const knowledge = index.filter(wanted).map((f) => JSON.parse(readFileSync(join(PKG, f.filename), "utf8")));
for (let i = 0; i < knowledge.length; i += 100) await fhir("POST", "", put(knowledge.slice(i, i + 100)));
console.log(`loaded ${knowledge.length} knowledge resources`);

// 2. Load the test patients.
for (const b of testBundles()) await fhir("POST", "", { ...b, type: "transaction" });
console.log("loaded the measles test patients");

// 3. $apply (R4: returns a CarePlan) and $r5.apply (returns a Bundle), for each patient.
const patients = testBundles()
  .flatMap((b) => b.entry.map((e) => e.resource))
  .filter((r) => r.resourceType === "Patient" && (!ONLY || r.id === ONLY))
  .map((r) => r.id)
  .sort();
for (const op of ["$apply", "$r5.apply"]) {
  console.log(`\n${op}:`);
  for (const id of patients) {
    const params = {
      resourceType: "Parameters",
      parameter: [
        { name: "subject", valueString: `Patient/${id}` },
        { name: "parameters", resource: { resourceType: "Parameters", parameter: [{ name: "Today", valueDate: TODAY }] } },
      ],
    };
    let result = await fhir("POST", `PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/${op}`, params);
    let shape = result.resourceType;
    if (result.resourceType === "Parameters") { // $r5.apply wraps its Bundle in Parameters
      result = result.parameter.find((p) => p.name === "return").resource;
      shape = `Parameters(${result.resourceType})`;
    }
    const requests = (result.contained ?? (result.entry ?? []).map((e) => e.resource))
      .filter((r) => r.resourceType !== "RequestGroup")
      .map((r) => r.resourceType === "MedicationRequest"
        ? `MedicationRequest(${r.medicationCodeableConcept?.coding?.[0]?.code})`
        : `CommunicationRequest("${r.payload[0].contentString.split("\n")[0].slice(0, 40)}…")`);
    console.log(`  ${id}: ${shape} with RequestGroup, ${requests.join(", ")}`);
  }
}

// 4. $evaluate-measure for IMMZ.IND.12 over 2025.
const report = await fhir("GET", "Measure/IMMZIND12/$evaluate-measure?periodStart=2025-01-01&periodEnd=2025-12-31");
const counts = (pops) => pops.map((p) => `${p.code.coding[0].code} ${p.count}`).join(", ");
const group = report.group[0];
console.log(`\n$evaluate-measure IMMZIND12, 2025: ${counts(group.population)}, score ${group.measureScore?.value}`);
for (const st of group.stratifier ?? []) {
  const code = st.code?.[0]?.coding?.[0]?.code ?? st.code?.[0]?.text ?? "?";
  for (const s of st.stratum ?? []) {
    const value = s.value?.coding?.[0]?.code ?? s.value?.text ?? "(no value)";
    console.log(`  stratifier ${code}: ${value}: ${counts(s.population ?? [])}`);
  }
}

// A minimal, readable PlanDefinition $apply, for learning. It follows the FHIR R4
// definition: the result is a CarePlan whose activity is a RequestGroup, with the
// created requests contained. Real systems use an engine such as HAPI FHIR's clinical
// reasoning module or the Android FHIR SDK's Workflow library (see Part 12).
//
// Usage: node apply.mjs [PlanDefinitionId] [YYYY-MM-DD] [PatientId]
//   defaults: IMMZD2DTMeaslesOngoingTransmission, 2025-11-12, all test patients
import { mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { WHO, resource, byCanonical, extractCql, valueSets, testBundles, cqlFile, cqlDirs } from "./who.mjs";

// The CQL translator writes a start-up line to stdout; keep stdout for our output.
const stdoutWrite = process.stdout.write.bind(process.stdout);
process.stdout.write = (chunk, ...rest) => process.stderr.write(chunk, ...rest);
const { addLibraryDir, evaluate } = await import("../../cql/cql.mjs");
export const out = (s) => stdoutWrite(s);

/** Turn an engine value into its FHIR form for a given element. */
function toFhir(v) {
  if (v === null || v === undefined) return undefined;
  if (v.isConcept) {
    return { coding: v.codes.map(toFhir), ...(v.display ? { text: v.display } : {}) };
  }
  if (v.isCode) {
    return { system: v.system, code: v.code, ...(v.display ? { display: v.display } : {}) };
  }
  if (typeof v === "object" && "value" in v) return v.value; // FHIR primitive from a retrieve
  return v.toString ? (typeof v === "string" ? v : v.toString()) : v;
}

/** Set a dynamicValue path on a request. Only the paths the immunizations IG uses. */
function setPath(req, path, value) {
  switch (path) {
    case "medication": // MedicationRequest.medication[x], here a CodeableConcept
      req.medicationCodeableConcept = value;
      break;
    case "payload.contentString":
      req.payload = [{ contentString: value }];
      break;
    case "category.coding":
      req.category = [{ coding: [value] }];
      break;
    case "id": // D5: the do-not-perform request replaces the draft one, so it takes its id
      req.id = value;
      break;
    case "priority":
    case "status":
    case "intent":
      req[path] = typeof value === "object" ? value.code : value;
      break;
    default:
      throw new Error(`dynamicValue path not handled in this example: ${path}`);
  }
}

/**
 * Apply a PlanDefinition to every patient in the bundles.
 * Returns { patientId: CarePlan }.
 */
export async function apply(planDefinitionId, bundles, today) {
  const pd = resource("PlanDefinition", planDefinitionId);
  const logic = byCanonical(pd.library[0]);

  // Inline expressions (text/cql-expression) are evaluated in the context of the plan's
  // library. To do that with a plain CQL engine, we append them as named expressions to a
  // copy of that library, so unqualified references still resolve.
  const inline = [];
  const name = (expr) => {
    if (expr.language === "text/cql-identifier") return expr.expression;
    if (expr.language !== "text/cql-expression") throw new Error(`unsupported language ${expr.language}`);
    inline.push(expr.expression);
    return `Inline ${inline.length}`;
  };
  const actions = pd.action.map((a) => ({
    action: a,
    conditions: (a.condition ?? []).filter((c) => c.kind === "applicability").map((c) => name(c.expression)),
    dynamic: (a.dynamicValue ?? []).map((dv) => ({ path: dv.path, expr: name(dv.expression) })),
  }));

  const cqlDir = extractCql();
  const applyDir = join(WHO, "apply");
  mkdirSync(applyDir, { recursive: true });
  const source = readFileSync(cqlFile(logic.name), "utf8")
    .replace(new RegExp(`library\\s+${logic.name}\\b`), `library ${logic.name}Apply`);
  const extra = inline.map((e, i) => `\ndefine "Inline ${i + 1}":\n  ${e}\n`).join("");
  writeFileSync(join(applyDir, `${logic.name}Apply.cql`), source + "\n" + extra);
  addLibraryDir(cqlDir);
  for (const d of cqlDirs()) addLibraryDir(d);
  addLibraryDir(applyDir);

  const { patients } = await evaluate(`${logic.name}Apply`, {
    bundles,
    valueSets: valueSets(),
    now: `${today}T12:00:00.0+00:00`,
  });

  const result = {};
  for (const [patientId, values] of Object.entries(patients)) {
    const subject = { reference: `Patient/${patientId}` };
    const requests = [];
    const rgActions = [];
    for (const { action, conditions, dynamic } of actions) {
      if (!conditions.every((c) => values[c] === true)) continue; // null counts as false
      const ad = byCanonical(action.definitionCanonical);
      const id = `${ad.kind}-${requests.length + 1}`;
      const req = {
        resourceType: ad.kind,
        id,
        meta: { profile: [ad.profile] },
        status: "draft",
        intent: ad.intent,
        doNotPerform: ad.doNotPerform,
        subject,
      };
      if (ad.kind === "MedicationRequest" && ad.productCodeableConcept) {
        req.medicationCodeableConcept = ad.productCodeableConcept;
      }
      for (const { path, expr } of dynamic) {
        const v = toFhir(values[expr]);
        if (v !== undefined) setPath(req, path, v);
      }
      requests.push(req);
      rgActions.push({ title: action.title, resource: { reference: `#${req.id}` } });
    }
    const rg = {
      resourceType: "RequestGroup",
      id: "request-group",
      instantiatesCanonical: [pd.url],
      status: "draft",
      intent: "proposal",
      subject,
      action: rgActions,
    };
    result[patientId] = {
      resourceType: "CarePlan",
      instantiatesCanonical: [pd.url],
      status: "draft",
      intent: "proposal",
      subject,
      contained: [rg, ...requests],
      activity: [{ reference: { reference: "#request-group" } }],
    };
  }
  return result;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [pdId = "IMMZD2DTMeaslesOngoingTransmission", today = "2025-11-12", only] = process.argv.slice(2);
  const plans = await apply(pdId, testBundles(), today);
  if (only) {
    out(JSON.stringify(plans[only], null, 2) + "\n");
  } else {
    for (const [id, plan] of Object.entries(plans)) {
      const parts = plan.contained.slice(1).map((r) =>
        r.resourceType === "MedicationRequest"
          ? `MedicationRequest(${r.medicationCodeableConcept.coding[0].code})`
          : `CommunicationRequest("${r.payload[0].contentString.split("\n")[0].slice(0, 60)}…")`);
      out(`${id}: ${parts.join(", ")}\n`);
    }
  }
}

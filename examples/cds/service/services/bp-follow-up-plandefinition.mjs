// patient-view: the same blood pressure rule, kept on a FHIR server as a PlanDefinition and
// its CQL Library, and run there with PlanDefinition/$apply. This service only passes the
// data across and turns the result (a CarePlan holding a RequestGroup) into cards.
import { card } from "../cards.mjs";
import { definition as cqlVersion } from "./bp-follow-up.mjs";

export const definition = {
  hook: "patient-view",
  id: "bp-follow-up-plandefinition",
  title: "Blood pressure follow-up (PlanDefinition)",
  description: "The bp-follow-up rule, run from a PlanDefinition on a FHIR knowledge server.",
  prefetch: cqlVersion.prefetch,
  usageRequirements: cqlVersion.usageRequirements,
};

const RESULT = "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-action-condition-result";

/**
 * True if every applicability condition has a result, and the result is true. A condition
 * with no result at all is treated like an unknown one: an answer the service cannot fully
 * interpret is no answer, so the action is dropped (it fails closed).
 */
export function conditionsTrue(action) {
  return (action.condition ?? [])
    .filter((c) => c.kind === "applicability")
    .every((c) => (c.extension ?? []).find((e) => e.url === RESULT)?.valueBoolean === true);
}

// RequestGroup.action.priority to card indicator.
const INDICATOR = { routine: "info", urgent: "warning", asap: "critical", stat: "critical" };

export async function handle(request, { resources, knowledgeServer, planDefinitionId = "bp-follow-up" }) {
  const patientId = request.context.patientId;
  const body = {
    resourceType: "Parameters",
    parameter: [
      { name: "subject", valueString: `Patient/${patientId}` },
      // The prefetch goes in as the data to evaluate, so the knowledge server needs no copy
      // of the patient's record and does not look in its own.
      { name: "data", resource: { resourceType: "Bundle", type: "collection", entry: resources.map((resource) => ({ resource })) } },
      { name: "useServerData", valueBoolean: false },
    ],
  };
  const response = await fetch(`${knowledgeServer}/PlanDefinition/${planDefinitionId}/$apply`, {
    method: "POST",
    // $apply compiles and runs CQL, and its first call after a restart can take seconds; past
    // this the service gives up and the client carries on without its card.
    signal: AbortSignal.timeout(Number(process.env.APPLY_TIMEOUT_MS ?? 5000)),  // safety-ok: a setting, not a value from health data
    headers: { "Content-Type": "application/fhir+json", Accept: "application/fhir+json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`$apply answered ${response.status}: ${(await response.text()).slice(0, 300)}`);
  const carePlan = await response.json();
  const contained = carePlan.contained ?? [];

  // $apply reports problems in a contained OperationOutcome and still answers 200. A failed
  // condition does not drop its action: it is kept, with its result marked unknown. So check
  // for errors, and keep only actions whose conditions came out true.
  const errors = contained
    .filter((r) => r.resourceType === "OperationOutcome")
    .flatMap((o) => o.issue ?? [])
    .filter((i) => i.severity === "error" || i.severity === "fatal");
  if (errors.length) throw new Error(`$apply reported: ${errors.map((i) => i.diagnostics).join("; ")}`);

  const groups = contained.filter((r) => r.resourceType === "RequestGroup");
  const actions = groups.flatMap((g) => g.action ?? []).filter(conditionsTrue);
  return {
    cards: actions.map((action) => card({
      summary: action.title,
      indicator: INDICATOR[action.priority] ?? "info",
      detail: action.description,
      links: (action.documentation ?? [])
        .filter((d) => d.url)
        .map((d) => ({ label: d.display ?? d.url, url: d.url, type: "absolute" })),
    })),
  };
}

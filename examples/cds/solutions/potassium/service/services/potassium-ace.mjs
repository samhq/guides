// order-sign: an ACE inhibitor being signed for a patient whose latest potassium is high.
// The answer to the CDS Hooks guide's Part 12 exercise, "Add a service of your own".
import { run } from "../logic.mjs";
import { card, reason, remove, suggestion } from "../cards.mjs";

export const definition = {
  hook: "order-sign",
  id: "potassium-ace",
  title: "Potassium and ACE inhibitors",
  description: "Warns when an ACE inhibitor order is being signed for a patient whose latest potassium in the past three months is above 5.5 mmol/L.",
  prefetch: {
    patient: "Patient/{{context.patientId}}",
    potassium: "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|2823-3&status=final,amended,corrected&_sort=-date&_count=5",
  },
  usageRequirements: "Send the prefetch, or a FHIR server the service can read with the token you send.",
};

export const LIBRARY = "PotassiumAceInhibitor";

const topic = { system: "http://example.org/fhir/CodeSystem/cds-topics", code: "potassium-ace", display: "Potassium and ACE inhibitors" };

/** The draft orders in context, as resources the CQL can read alongside the prefetch. */
export function contextResources(request) {
  return (request.context.draftOrders?.entry ?? []).map((e) => e.resource).filter(Boolean);
}

export async function handle(request, { resources, now }) {
  const result = await run(LIBRARY, resources, { now });
  if (!result["Potassium high"]) return { cards: [] };

  const orders = result["ACE inhibitor orders being signed"];
  const nameOf = (o) => o.medicationCodeableConcept?.coding?.[0]?.display ?? "an ACE inhibitor";
  const names = [...new Set(orders.map(nameOf))].join(", ");
  const potassium = result["Latest potassium value"];
  const date = result["Latest potassium date"];
  const removeAll = orders.map((o) => remove(`Remove the draft order for ${nameOf(o)}`, `MedicationRequest/${o.id}`));

  return {
    cards: [card({
      summary: `Caution with ${names}: latest potassium is ${potassium} mmol/L, above 5.5`,
      indicator: "warning",
      detail: `The latest potassium (${potassium} mmol/L, ${date}) is above 5.5. ACE inhibitors can raise potassium further; check it again before starting, or choose another medicine.`,
      topic,
      suggestions: [suggestion(`Remove ${names}`, removeAll)],
      selectionBehavior: "at-most-one",
      overrideReasons: [
        reason("specialist-advised", "Specialist advised this medicine"),
        reason("potassium-out-of-date", "The potassium result is out of date"),
      ],
    })],
  };
}

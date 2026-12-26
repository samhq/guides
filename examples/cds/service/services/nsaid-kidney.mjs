// order-sign: an NSAID being signed for a patient whose kidney function is low.
import { run } from "../logic.mjs";
import { card, create, medication, reason, remove, requester, suggestion } from "../cards.mjs";

export const definition = {
  hook: "order-sign",
  id: "nsaid-kidney",
  title: "NSAIDs and kidney function",
  description: "Warns when an NSAID order is being signed for a patient whose latest eGFR is below 60, and strongly when it is below 30.",
  prefetch: {
    patient: "Patient/{{context.patientId}}",
    egfr: "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|98979-8,http://loinc.org|62238-1&status=final,amended,corrected&_sort=-date&_count=5",
  },
  usageRequirements: "Send the prefetch, or a FHIR server the service can read with the token you send.",
};

export const LIBRARY = "NsaidKidneyCheck";

const topic = { system: "http://example.org/fhir/CodeSystem/cds-topics", code: "nsaid-kidney", display: "NSAIDs and kidney function" };

/** The draft orders in context, as resources the CQL can read alongside the prefetch. */
export function contextResources(request) {
  return (request.context.draftOrders?.entry ?? []).map((e) => e.resource).filter(Boolean);
}

export async function handle(request, { resources, now }) {
  const result = await run(LIBRARY, resources, { now });
  const severity = result.Severity;
  if (!severity) return { cards: [] };

  const { patientId, userId } = request.context;
  const orders = result["NSAID orders being signed"];
  const names = [...new Set(orders.map((o) => o.medicationCodeableConcept?.coding?.[0]?.display ?? "an NSAID"))].join(", ");
  const egfr = Math.round(result["Latest eGFR value"]);
  const egfrDate = result["Latest eGFR date"];
  const nameOf = (o) => o.medicationCodeableConcept?.coding?.[0]?.display ?? "an NSAID";
  const removeAll = orders.map((o) => remove(`Remove the draft order for ${nameOf(o)}`, `MedicationRequest/${o.id}`));

  const paracetamol = create("Draft a paracetamol order for you to review and sign", {
    resourceType: "MedicationRequest",
    status: "draft",
    intent: "order",
    medicationCodeableConcept: medication("198440", "acetaminophen 500 MG Oral Tablet"),
    subject: { reference: `Patient/${patientId}` },
    // No dose filled in: with kidney function this low the prescriber sets it for this patient.
    dosageInstruction: [{ text: "Dose to be chosen by the prescriber, for this patient's kidney function" }],
    ...(requester(userId) && { requester: requester(userId) }),
  });

  const critical = severity === "critical";
  const response = {
    cards: [card({
      summary: critical
        ? `Avoid ${names}: latest eGFR is ${egfr}, below 30`
        : `Caution with ${names}: latest eGFR is ${egfr}, below 60`,
      indicator: severity,
      detail: critical
        ? `The latest eGFR (${egfr} mL/min/1.73 m², ${egfrDate}) is below 30. NSAIDs can make kidney function worse; avoid them if you can.`
        : `The latest eGFR (${egfr} mL/min/1.73 m², ${egfrDate}) is below 60. If an NSAID is needed, use the lowest dose for the shortest time and check kidney function again.`,
      topic,
      suggestions: critical
        ? [
            suggestion("Replace with paracetamol", [...removeAll, paracetamol], { isRecommended: true }),
            suggestion(`Remove ${names}`, removeAll),
          ]
        : [suggestion(`Remove ${names}`, removeAll)],
      selectionBehavior: "at-most-one",
      overrideReasons: [
        reason("specialist-advised", "Specialist advised this medicine"),
        reason("short-course", "Short course; benefit outweighs the risk"),
        reason("egfr-out-of-date", "The eGFR result is out of date"),
      ],
    })],
  };

  // A system action is applied by the client without showing it. Here: record the issue
  // as a DetectedIssue, so the chart keeps a note of what was flagged and why. It is sent on
  // every call, so a clinician who tries to sign twice gets two records (Part 8).
  if (critical) {
    response.systemActions = [create("Record the detected issue", {
      resourceType: "DetectedIssue",
      status: "preliminary",
      code: { text: "NSAID ordered with eGFR below 30" },
      severity: "high",
      patient: { reference: `Patient/${patientId}` },
      identifiedDateTime: now,
      detail: `eGFR ${egfr} on ${egfrDate}; ${names} ordered.`,
      // The draft orders have no id on the FHIR server yet, so the issue points at the result.
      ...(result["Latest eGFR"]?.id && { implicated: [{ reference: `Observation/${result["Latest eGFR"].id}` }] }),
    })];
  }
  return response;
}

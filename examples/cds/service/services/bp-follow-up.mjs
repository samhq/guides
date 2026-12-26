// patient-view: blood pressure raised at the last two readings, and no blood pressure medicine.
import { run } from "../logic.mjs";
import { card, create, medication, reason, requester, suggestion } from "../cards.mjs";

export const definition = {
  hook: "patient-view",
  id: "bp-follow-up",
  title: "Blood pressure follow-up",
  description: "Flags a patient whose last two blood pressure readings were at or above 140/90 and who has no active order for a blood pressure medicine.",
  prefetch: {
    patient: "Patient/{{context.patientId}}",
    bloodPressure: "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|85354-9&status=final,amended,corrected&_sort=-date&_count=10",
    medications: "MedicationRequest?subject=Patient/{{context.patientId}}&status=active&_include=MedicationRequest:medication",
  },
  usageRequirements: "Send the prefetch, or a FHIR server the service can read with the token you send.",
};

export const LIBRARY = "BloodPressureFollowUp";

const topic = { system: "http://example.org/fhir/CodeSystem/cds-topics", code: "hypertension-follow-up", display: "Hypertension follow-up" };

/** Build the response for one call. resources: what gather() collected. */
export async function handle(request, { resources, now, appLaunchUrl }) {
  const result = await run(LIBRARY, resources, { now });
  if (!result["Needs follow-up"]) return { cards: [] };

  const { patientId, userId } = request.context;
  const readings = result["Reading values"]
    .map((r) => `**${r.systolic}/${r.diastolic}** on ${r.date}`)
    .join(" and ");
  const inTwoWeeks = new Date(Date.parse(now) + 14 * 86400000).toISOString().slice(0, 10);

  return {
    cards: [card({
      summary: "Blood pressure at or above 140/90 at the last two readings, with no treatment",
      indicator: "warning",
      detail: `The last two readings were ${readings}. There is no active order for a blood pressure medicine.`,
      topic,
      suggestions: [
        suggestion("Book a blood pressure review in two weeks", [
          create("Draft a blood pressure review order for you to sign", {
            resourceType: "ServiceRequest",
            status: "draft",
            intent: "order",
            code: { coding: [{ system: "http://snomed.info/sct", code: "46973005", display: "Blood pressure taking" }] },
            subject: { reference: `Patient/${patientId}` },
            occurrenceDateTime: inTwoWeeks,
            ...(requester(userId) && { requester: requester(userId) }),
          }),
        ], { isRecommended: true }),
        suggestion("Start amlodipine 5 mg once a day", [
          create("Draft an amlodipine order for you to review and sign", {
            resourceType: "MedicationRequest",
            status: "draft",
            intent: "order",
            medicationCodeableConcept: medication("197361", "amlodipine 5 MG Oral Tablet"),
            subject: { reference: `Patient/${patientId}` },
            dosageInstruction: [{ text: "5 mg by mouth once a day" }],
            ...(requester(userId) && { requester: requester(userId) }),
          }),
        ]),
      ],
      selectionBehavior: "at-most-one",
      overrideReasons: [
        reason("home-readings-normal", "Home readings are normal"),
        reason("already-addressed", "Already addressed at this visit"),
        reason("patient-declined", "Patient declined"),
      ],
      links: [
        { label: "Hypertension in adults (NICE guideline NG136)", url: "https://www.nice.org.uk/guidance/ng136", type: "absolute" },
        { label: "Open the blood pressure app", url: appLaunchUrl, type: "smart", appContext: JSON.stringify({ view: "blood-pressure" }) },
      ],
    })],
  };
}

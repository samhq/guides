// Builders for test data. Each takes only what a test cares about.
const LOINC = "http://loinc.org";
const RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm";
let next = 0;
const id = (prefix) => `${prefix}-${++next}`;

export const NOW = "2026-12-18T09:00:00Z";
/** An ISO date-time a number of days before NOW. */
export const daysAgo = (n) => new Date(Date.parse(NOW) - n * 86400000).toISOString();

export const patient = (pid = "p1") => ({ resourceType: "Patient", id: pid });

export function bp(days, systolic, diastolic, { status = "final", pid = "p1" } = {}) {
  const part = (code, value) => ({
    code: { coding: [{ system: LOINC, code }] },
    valueQuantity: { value, unit: "mmHg", system: "http://unitsofmeasure.org", code: "mm[Hg]" },
  });
  return {
    resourceType: "Observation", id: id("bp"), status, subject: { reference: `Patient/${pid}` },
    code: { coding: [{ system: LOINC, code: "85354-9" }] }, effectiveDateTime: daysAgo(days),
    component: [part("8480-6", systolic), part("8462-4", diastolic)],
  };
}

export function egfr(days, value, { status = "final", code = "98979-8", pid = "p1" } = {}) {
  return {
    resourceType: "Observation", id: id("egfr"), status, subject: { reference: `Patient/${pid}` },
    code: { coding: [{ system: LOINC, code }] }, effectiveDateTime: daysAgo(days),
    valueQuantity: { value, unit: "mL/min/1.73m2", system: "http://unitsofmeasure.org", code: "mL/min/{1.73_m2}" },
  };
}

export const MEDICINES = {
  amlodipine: ["197361", "amlodipine 5 MG Oral Tablet"],
  lisinopril: ["314076", "lisinopril 10 MG Oral Tablet"],
  naproxen: ["198014", "naproxen 500 MG Oral Tablet"],
  paracetamol: ["198440", "acetaminophen 500 MG Oral Tablet"],
};

export function order(name, { status = "active", intent = "order", pid = "p1" } = {}) {
  const [code, display] = MEDICINES[name];
  return {
    resourceType: "MedicationRequest", id: id("mr"), status, intent, subject: { reference: `Patient/${pid}` },
    medicationCodeableConcept: { coding: [{ system: RXNORM, code, display }] },
  };
}

/** A hook request with everything a service needs in prefetch. */
export function request(hook, { pid = "p1", prefetch = {}, draftOrders = [], ...rest } = {}) {
  const context = { userId: "Practitioner/dr", patientId: pid };
  if (hook === "order-sign") {
    context.draftOrders = { resourceType: "Bundle", type: "collection", entry: draftOrders.map((resource) => ({ resource })) };
  }
  return { hook, hookInstance: "11111111-2222-3333-4444-555555555555", context, prefetch, ...rest };
}

export const bundle = (...resources) => ({ resourceType: "Bundle", type: "searchset", entry: resources.map((resource) => ({ resource })) });

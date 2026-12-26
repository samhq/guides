// Builders for test patients. Each takes only what a test cares about and fills in
// the rest with ordinary values, so a test reads as its scenario.
let next = 0;
const id = (prefix) => `${prefix}-${++next}`;
const ref = (patientId) => ({ reference: `Patient/${patientId}` });

/** A test patient, and the resources that belong to it, as one FHIR Bundle. */
export function patient(birthDate, ...build) {
  const pid = id("p");
  const resources = build.map((make) => make(pid));
  return {
    resourceType: "Bundle", type: "collection",
    entry: [{ resource: { resourceType: "Patient", id: pid, birthDate, gender: "female" } },
            ...resources.map((resource) => ({ resource }))],
  };
}

/** A diabetes diagnosis. */
export const diabetes = ({ clinical = "active", verification = "confirmed", code = "44054006" } = {}) => (pid) => ({
  resourceType: "Condition", id: id("dm"), subject: ref(pid),
  code: { coding: [{ system: "http://snomed.info/sct", code }] },
  ...(clinical && { clinicalStatus: { coding: [{ system: "http://terminology.hl7.org/CodeSystem/condition-clinical", code: clinical }] } }),
  ...(verification && { verificationStatus: { coding: [{ system: "http://terminology.hl7.org/CodeSystem/condition-ver-status", code: verification }] } }),
});

/** An office visit. With one date, it lasts half an hour from 10:00 local time. */
export const visit = (start, { end, status = "finished", code = "185349003" } = {}) => (pid) => {
  const from = start.includes("T") ? start : `${start}T10:00:00+06:00`;
  const to = end === undefined ? (start.includes("T") ? start : `${start}T10:30:00+06:00`) : end;
  return {
    resourceType: "Encounter", id: id("enc"), status, subject: ref(pid),
    class: { system: "http://terminology.hl7.org/CodeSystem/v3-ActCode", code: "AMB" },
    type: [{ coding: [{ system: "http://snomed.info/sct", code }] }],
    period: { start: from, ...(to !== null && { end: to }) },
  };
};

/** An HbA1c result. value: a number in %, or null for a result with no value.
 *  unit: the UCUM code; label: the unit text people read, the code unless given. */
export const hba1c = (when, value, { status = "final", unit = "%", label = unit } = {}) => (pid) => ({
  resourceType: "Observation", id: id("a1c"), status, subject: ref(pid),
  code: { coding: [{ system: "http://loinc.org", code: "4548-4" }] },
  effectiveDateTime: when.includes("T") ? when : `${when}T09:00:00+06:00`,
  ...(value === null
    ? { dataAbsentReason: { coding: [{ system: "http://terminology.hl7.org/CodeSystem/data-absent-reason", code: "error" }] } }
    : { valueQuantity: { value, unit: label, system: "http://unitsofmeasure.org", code: unit } }),
});

/** A palliative care procedure: performed at a time (performedDateTime) or over a period. */
export const palliative = (when, { status = "completed", end } = {}) => (pid) => ({
  resourceType: "Procedure", id: id("proc"), status, subject: ref(pid),
  code: { coding: [{ system: "http://snomed.info/sct", code: "103735009" }] },
  ...(end ? { performedPeriod: { start: when, end } } : { performedDateTime: when }),
});

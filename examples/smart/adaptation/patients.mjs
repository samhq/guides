// The two national test patients (WHO SMART Guidelines guide, Part 14, Step 5). WHO's test
// bundles stay under WHO's licence and are not copied into this repository: the national
// patients are made at run time from WHO's, born some months earlier.

/** A copy of a WHO test bundle for a new patient id, born `months` earlier. */
export function olderCopy(bundle, newId, months) {
  const text = JSON.stringify(bundle).replaceAll(bundle.entry.find((e) => e.resource.resourceType === "Patient").resource.id, newId);
  const copy = JSON.parse(text);
  const patient = copy.entry.find((e) => e.resource.resourceType === "Patient").resource;
  const d = new Date(patient.birthDate + "T00:00:00Z");
  d.setUTCMonth(d.getUTCMonth() - months);
  patient.birthDate = d.toISOString().slice(0, 10);
  return copy;
}

/** A copy of a WHO test bundle for a new patient id, with an exact birth date. */
export function bornOn(bundle, newId, birthDate) {
  const copy = olderCopy(bundle, newId, 0);
  copy.entry.find((e) => e.resource.resourceType === "Patient").resource.birthDate = birthDate;
  return copy;
}

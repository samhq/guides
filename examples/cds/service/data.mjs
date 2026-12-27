// Gets the FHIR data a service needs for one call: from the prefetch the client sent, and,
// for any template the client did not fill, from the client's FHIR server. A Medication that
// a medicine order names by reference, and that the data lacks, is read from there too.

/** Thrown when the service cannot get data it needs; the server answers 412. */
export class DataMissing extends Error {}

const FHIR_TIMEOUT_MS = Number(process.env.FHIR_TIMEOUT_MS ?? 3000);  // safety-ok: a setting, not a value from health data
// At most this many Medications are read for one call. A call naming more is not checked in full,
// and says so: one request must not be able to make the service send hundreds of reads.
const MAX_MEDICATION_READS = 20;

/**
 * Fill in a prefetch template's tokens. CDS Hooks 2.0 allows {{context.<name>}} for a
 * context field that holds a simple value, and {{userPractitionerId}} and its siblings,
 * which come from context.userId ("Practitioner/123" gives userPractitionerId = "123").
 */
export function render(template, context) {
  const user = /^(Practitioner|PractitionerRole|Patient|RelatedPerson)\/(.+)$/.exec(context.userId ?? "");
  const tokens = {
    userPractitionerId: user?.[1] === "Practitioner" ? user[2] : undefined,
    userPractitionerRoleId: user?.[1] === "PractitionerRole" ? user[2] : undefined,
    userPatientId: user?.[1] === "Patient" ? user[2] : undefined,
    userRelatedPersonId: user?.[1] === "RelatedPerson" ? user[2] : undefined,
  };
  return template.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (whole, name) => {
    const value = name.startsWith("context.") ? context[name.slice(8)] : tokens[name];
    if (value === undefined || value === null || typeof value === "object") {
      throw new DataMissing(`Cannot fill ${whole} from this call`);
    }
    return encodeURIComponent(String(value));
  });
}

/** True for an OperationOutcome, or a Bundle holding only OperationOutcomes: the client's query failed. */
function isError(value) {
  if (value?.resourceType === "OperationOutcome") return true;
  const entries = value?.resourceType === "Bundle" ? value.entry ?? [] : [];
  return entries.length > 0 && entries.every((e) => e?.resource?.resourceType === "OperationOutcome");
}

/** A resource, or each resource in a Bundle (searchset or otherwise). */
function resourcesIn(value) {
  if (!value) return [];
  // A search Bundle can also hold OperationOutcomes (warnings); they are not patient data.
  if (value.resourceType === "Bundle") {
    const entries = Array.isArray(value.entry) ? value.entry : [];
    return entries.map((e) => e?.resource).filter((r) => r && typeof r === "object" && r.resourceType !== "OperationOutcome");
  }
  return typeof value === "object" ? [value] : [];
}

async function fhirGet(url, authorization) {
  const headers = { Accept: "application/fhir+json", "Cache-Control": "no-cache" };
  if (authorization) headers.Authorization = `${authorization.token_type ?? "Bearer"} ${authorization.access_token}`;
  // A slow FHIR server must not hold the clinician up: give up after a few seconds.
  let response;
  try {
    // redirect "manual": a redirect is not followed. Only fhirServer, checked against the client's
    // list, decides where the service reads from, and a redirect could point anywhere.
    response = await fetch(url, { headers, redirect: "manual", signal: AbortSignal.timeout(FHIR_TIMEOUT_MS) });
  } catch (error) {
    // Unreachable, or too slow: the service cannot get the data, which is a 412, not a crash.
    throw new DataMissing(`Could not read ${new URL(url).origin}: ${error.name === "TimeoutError" ? "timed out" : error.message}`);
  }
  if (response.status === 404) return null;
  if (response.status >= 300 && response.status < 400) throw new DataMissing(`FHIR server answered ${response.status} (a redirect, not followed) for ${url}`);
  if (!response.ok) throw new DataMissing(`FHIR server answered ${response.status} for ${url}`);
  return response.json();
}

/**
 * Is url on the FHIR server the client named? Same scheme, host and port, and a path under its
 * base. A paging link is a URL found inside the data: the token must never follow one elsewhere.
 */
export function onServer(url, fhirServer) {
  let target, base;
  try { target = new URL(url); base = new URL(fhirServer); } catch { return false; }
  const basePath = base.pathname.replace(/\/$/, "");
  return target.origin === base.origin &&
    (target.pathname === basePath || target.pathname.startsWith(`${basePath}/`) || target.pathname.startsWith(`${basePath}?`));
}

/** Fetch a query from the client's FHIR server, following "next" links for a few pages. */
async function fetchQuery(fhirServer, query, authorization, maxPages = 5) {
  // Templates write token searches as system|code; some servers want the bar encoded.
  const url = `${fhirServer.replace(/\/$/, "")}/${query.replaceAll("|", "%7C")}`;
  const first = await fhirGet(url, authorization);
  if (first?.resourceType !== "Bundle") return first;
  let page = first;
  const entry = [...(first.entry ?? [])];
  for (let n = 1; n < maxPages; n++) {
    const next = page.link?.find((l) => l.relation === "next")?.url;
    if (!next) break;
    // Refuse rather than stop: a partial result could hide the record that should raise a card.
    if (!onServer(next, fhirServer)) throw new DataMissing(`Refusing to follow a "next" link off ${fhirServer}: ${next}`);
    page = await fhirGet(next, authorization);
    entry.push(...(page?.entry ?? []));
  }
  return { ...first, entry, link: undefined };
}

/**
 * Resources for one call. templates: the service's prefetch templates. request: the hook
 * request. extra: resources from the context itself (such as draftOrders). Returns
 * { resources, fetched, unresolved }: resources is what the rules see (every resource except
 * Medications, whose codes are copied into the orders), fetched lists the keys the service had to
 * get itself, and unresolved the medicine orders whose medicine it could not find (see withMedicationCode).
 */
export async function gather(templates, request, extra = []) {
  const sent = request.prefetch ?? {};
  const fetched = [];
  const values = {};
  for (const [key, template] of Object.entries(templates ?? {})) {
    // A key with null means the client looked and there is no data. A missing key means it
    // did not fill the template; an OperationOutcome means it tried and failed. Fetch those.
    if (sent[key] === null) { values[key] = null; continue; }
    if (sent[key] !== undefined && !isError(sent[key])) { values[key] = sent[key]; continue; }
    if (!request.fhirServer) throw new DataMissing(`No prefetch for "${key}" and no FHIR server to fetch it from`);
    values[key] = await fetchQuery(request.fhirServer, render(template, request.context), request.fhirAuthorization);
    fetched.push(key);
  }
  // One copy of each resource, even if two templates returned it. A resource with no id cannot
  // be matched with another, so it gets a key of its own: it must never replace a different one.
  const byId = new Map();
  for (const r of [...Object.values(values).flatMap(resourcesIn), ...extra]) {
    byId.set(r.id ? `${r.resourceType}/${r.id}` : Symbol("no id"), r);
  }
  const read = await readMedications([...byId.values()], byId, request);
  const resources = [];
  const unresolved = [];
  for (const r of byId.values()) {
    // A Medication has done its job once its code is copied into the orders that name it, and the
    // rules never read one. It is left out of the rules' data: given a Medication beside an order
    // that now carries the code inline, the CQL engine (cql-exec-fhir) tries to follow the order's
    // medication as a reference and prints "Failed to locate element for CodeableConcept.reference".
    if (r.resourceType === "Medication") continue;
    const { resource, problem } = withMedicationCode(r, byId, read, request.fhirServer);
    resources.push(resource);
    if (problem) {
      unresolved.push({ resource: `MedicationRequest/${r.id ?? "(no id)"}`, reference: r.medicationReference?.reference, problem });
    }
  }
  return { resources, fetched, unresolved };
}

/**
 * The key a Medication reference has in the gathered data, "Medication/<id>", or null. A full URL
 * counts only if it is on the client's FHIR server: the same id on another server is another
 * medicine, so it must not be matched with a Medication that came from this one.
 */
function medicationKey(ref, fhirServer) {
  if (/^Medication\/[^/]+$/.test(ref)) return ref;
  const url = typeof fhirServer === "string" ? medicationUrl(ref, fhirServer) : null;
  return url ? url.replace(/^.*\/(Medication\/[^/]+)$/, "$1") : null;
}

/**
 * The URL to read a referenced Medication from, or null. Only a plain read of one Medication
 * (Medication/<id>, relative or absolute) on the FHIR server the client named: the token goes
 * with the read, so a reference anywhere else is never followed.
 */
export function medicationUrl(ref, fhirServer) {
  const id = "[A-Za-z0-9\\-.]{1,64}";   // a FHIR id
  const base = fhirServer.replace(/\/$/, "");
  const url = new RegExp(`^Medication/${id}$`).test(ref) ? `${base}/${ref}` : ref;
  if (!onServer(url, fhirServer)) return null;
  const target = new URL(url);
  const rest = target.pathname.slice(new URL(base).pathname.replace(/\/$/, "").length);
  // Checked after the URL is parsed, so "Medication/.." cannot climb out of the base.
  return !target.search && !target.hash && new RegExp(`^/Medication/${id}$`).test(rest) ? target.href : null;
}

/**
 * Read from the client's FHIR server each Medication that a MedicationRequest names by
 * reference and that is not in the data already. Same server and same token as the prefetch.
 * Returns a Map from reference to { medication } or { problem }.
 */
async function readMedications(resources, byId, { fhirServer, fhirAuthorization }) {
  const wanted = new Set();
  for (const r of resources) {
    const ref = r.resourceType === "MedicationRequest" && !r.medicationCodeableConcept && r.medicationReference?.reference;
    if (typeof ref === "string" && !ref.startsWith("#") && !byId.has(medicationKey(ref, fhirServer))) wanted.add(ref);
  }
  const read = new Map();
  const refs = [...wanted];
  for (const ref of refs.slice(MAX_MEDICATION_READS)) {
    read.set(ref, { problem: `more than ${MAX_MEDICATION_READS} Medications to read for one call; not read` });
  }
  await Promise.all(refs.slice(0, MAX_MEDICATION_READS).map(async (ref) => {
    if (!fhirServer) return read.set(ref, { problem: "no FHIR server to read it from" });
    const url = medicationUrl(ref, fhirServer);
    if (!url) return read.set(ref, { problem: "not on the FHIR server, or not a plain Medication reference; not read" });
    try {
      const medication = await fhirGet(url, fhirAuthorization);
      read.set(ref, medication?.resourceType === "Medication"
        ? { medication }
        : { problem: medication ? `${url} is not a Medication` : `${url} was not found` });
    } catch (error) {
      read.set(ref, { problem: error.message });
    }
  }));
  return read;
}

/**
 * A MedicationRequest names its medicine either inline (medicationCodeableConcept) or by
 * reference to a Medication resource (medicationReference), which many EHRs use. The rules'
 * retrieves match the inline code; translator 5.9.0 also matches a reference whose last part is
 * the id of a Medication in the data, but not a contained or versioned one, and it matches a full
 * URL on any server by that id alone. So copy the code in, and let the rules read each order by
 * its inline code: from a Medication contained in the request, one in the same data (the
 * template asks for _include=MedicationRequest:medication), or one read from the FHIR server
 * (readMedications). Returns { resource }, or { resource, problem } when the medicine cannot be
 * found, or its code has no coding with a system and a code: then
 * the rule cannot see it, and the server says so.
 */
export function withMedicationCode(resource, byId, read = new Map(), fhirServer = undefined) {
  if (resource.resourceType !== "MedicationRequest" || resource.medicationCodeableConcept) return { resource };
  const ref = resource.medicationReference?.reference;
  if (typeof ref !== "string") return { resource, problem: "the order names no medicine" };
  const medication = ref.startsWith("#")
    ? (resource.contained ?? []).find((c) => c.resourceType === "Medication" && c.id === ref.slice(1))
    : byId.get(medicationKey(ref, fhirServer)) ?? read.get(ref)?.medication;
  if (!medication) {
    return { resource, problem: read.get(ref)?.problem ?? (ref.startsWith("#") ? "no contained Medication with that id" : "not in the data") };
  }
  // A code with only text, or a coding with no system, is one no value set can match: the rule
  // would not see the medicine, so it counts as not found.
  if (!medication.code?.coding?.some((c) => c?.system && c?.code)) return { resource, problem: "the Medication's code has no coding" };
  // medication[x] is a choice: one form or the other, never both.
  const { medicationReference, ...rest } = resource;
  return { resource: { ...rest, medicationCodeableConcept: medication.code } };
}

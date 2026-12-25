// Gets the FHIR data a service needs for one call: from the prefetch the client sent, and,
// for any template the client did not fill, from the client's FHIR server.

/** Thrown when the service cannot get data it needs; the server answers 412. */
export class DataMissing extends Error {}

const FHIR_TIMEOUT_MS = Number(process.env.FHIR_TIMEOUT_MS ?? 3000);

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
  return entries.length > 0 && entries.every((e) => e.resource?.resourceType === "OperationOutcome");
}

/** A resource, or each resource in a Bundle (searchset or otherwise). */
function resourcesIn(value) {
  if (!value) return [];
  // A search Bundle can also hold OperationOutcomes (warnings); they are not patient data.
  if (value.resourceType === "Bundle") {
    return (value.entry ?? []).map((e) => e.resource).filter((r) => r && r.resourceType !== "OperationOutcome");
  }
  return [value];
}

async function fhirGet(url, authorization) {
  const headers = { Accept: "application/fhir+json", "Cache-Control": "no-cache" };
  if (authorization) headers.Authorization = `${authorization.token_type ?? "Bearer"} ${authorization.access_token}`;
  // A slow FHIR server must not hold the clinician up: give up after a few seconds.
  let response;
  try {
    response = await fetch(url, { headers, signal: AbortSignal.timeout(FHIR_TIMEOUT_MS) });
  } catch (error) {
    // Unreachable, or too slow: the service cannot get the data, which is a 412, not a crash.
    throw new DataMissing(`Could not read ${new URL(url).origin}: ${error.name === "TimeoutError" ? "timed out" : error.message}`);
  }
  if (response.status === 404) return null;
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
 * { resources, fetched } where fetched lists the keys the service had to get itself.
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
  // One copy of each resource, even if two templates returned it.
  const byId = new Map();
  for (const r of [...Object.values(values).flatMap(resourcesIn), ...extra]) {
    byId.set(`${r.resourceType}/${r.id}`, r);
  }
  return { resources: [...byId.values()].map((r) => withMedicationCode(r, byId)), fetched };
}

/**
 * A MedicationRequest names its medicine either inline (medicationCodeableConcept) or by
 * reference to a Medication resource (medicationReference), which many EHRs use. The rules
 * look for the code inline, so copy it in from the Medication: one included in the same
 * data (the template asks for _include=MedicationRequest:medication) or contained in the
 * request, in place of the reference. A reference that cannot be resolved stays as it is,
 * with no code, and the rule cannot see the medicine.
 */
export function withMedicationCode(resource, byId) {
  if (resource.resourceType !== "MedicationRequest" || resource.medicationCodeableConcept) return resource;
  const ref = resource.medicationReference?.reference;
  if (!ref) return resource;
  const medication = ref.startsWith("#")
    ? (resource.contained ?? []).find((c) => c.resourceType === "Medication" && c.id === ref.slice(1))
    : byId.get(ref.replace(/^.*\/(Medication\/[^/]+)$/, "$1"));
  if (!medication?.code) return resource;
  // medication[x] is a choice: one form or the other, never both.
  const { medicationReference, ...rest } = resource;
  return { ...rest, medicationCodeableConcept: medication.code };
}

---
title: "Prefetch"
description: "How a service asks for data ahead of each call, the tokens a template may use, what the client may and may not fill, and what the service does with the gaps: fetch it, or answer 412."
sidebar:
  order: 6
  label: "6. Prefetch"
---

A service almost always needs more than the context: the patient's readings, results, medicines. It can read them from the client's FHIR server during the call, but that takes time and needs an access token. **Prefetch** lets the service ask, in discovery, for the data it will need, so the client can send it with each call. The client often has the data at hand already, because the clinician is looking at it.

## Templates

A service lists its prefetch as named **templates**: FHIR read or search URLs, relative to the FHIR server, with placeholders.

```json
"prefetch": {
  "patient": "Patient/{{context.patientId}}",
  "bloodPressure": "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|85354-9&_sort=-date&_count=10",
  "medications": "MedicationRequest?subject=Patient/{{context.patientId}}&status=active"
}
```

The client replaces each placeholder, runs the query against its FHIR server, and sends the result under the same name: a resource for a read, a `Bundle` for a search.

```json
"prefetch": {
  "patient": { "resourceType": "Patient", "id": "cds-amina", "...": "..." },
  "bloodPressure": { "resourceType": "Bundle", "type": "searchset", "entry": ["..."] },
  "medications": { "resourceType": "Bundle", "type": "searchset", "total": 0 }
}
```

## The tokens

CDS Hooks 2.0 allows two kinds of placeholder:

| Token | Filled with |
|---|---|
| `{{context.<name>}}` | a context field that holds a single value, such as `{{context.patientId}}` or `{{context.encounterId}}` |
| `{{userPractitionerId}}` | the id part of `userId`, when the user is a `Practitioner` |
| `{{userPractitionerRoleId}}` | the same, for a `PractitionerRole` |
| `{{userPatientId}}` | the same, for a `Patient` |
| `{{userRelatedPersonId}}` | the same, for a `RelatedPerson` |

A context field can be used only if the hook's definition marks it as a prefetch token. `draftOrders` is not one: it is a Bundle, not a single value, and paths into it (`{{context.draftOrders.entry...}}`) are not allowed. CDS Hooks 3.0 adds a limited FHIRPath for such paths; until then, a service that needs, say, the medicines in the draft orders reads them from the context itself.

`userId: "Practitioner/cds-dr-lee"` gives `userPractitionerId` = `cds-dr-lee`, and leaves the other three user tokens empty. A template that uses an empty token cannot be filled.

## What the client may do

The client may fill **all, some or none** of the templates. It might skip one because the query is too slow, because its FHIR server does not support a search parameter, or because the user is not allowed to see the data. The specification gives each outcome its own form:

| What happened | What the client sends under that key |
|---|---|
| it ran the query and got data | the resource, or the search `Bundle` |
| it ran the query and there is no data | `null` for a read; a search `Bundle` with no entries for a search |
| it chose not to fill the template, or could not | nothing: the key is left out |
| the query failed with an error | an `OperationOutcome` describing the error, or the key left out |

The difference between `null` and a missing key matters. `null` says "I looked, and there is nothing": the service should not look again. A missing key says "I did not look": the service must get the data some other way.

The client must not send data the user could not see. Prefetch is a shortcut for the service, not a way around the user's access rights.

## What the service does with the gaps

It is the service's job to check what arrived against its templates. For each template the client did not fill, or filled with an error, the service has two choices:

1. **Fetch it itself**, from `fhirServer`, using the token in `fhirAuthorization` if one was sent.
2. If there is no FHIR server to ask, answer **412 Precondition Failed**: the service cannot get the data it needs.

The guide's service does this in `examples/cds/service/data.mjs`:

```js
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
  // ... then every resource, from every key, goes into one list for the CQL
}
```

`render` fills the tokens, the same way the client does. It refuses a token it cannot fill, rather than sending a query with a hole in it:

```js
export function render(template, context) {
  const user = /^(Practitioner|PractitionerRole|Patient|RelatedPerson)\/(.+)$/.exec(context.userId ?? "");
  const tokens = {
    userPractitionerId: user?.[1] === "Practitioner" ? user[2] : undefined,
    // ... the other three
  };
  return template.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (whole, name) => {
    const value = name.startsWith("context.") ? context[name.slice(8)] : tokens[name];
    if (value === undefined || value === null || typeof value === "object") {
      throw new DataMissing(`Cannot fill ${whole} from this call`);
    }
    return encodeURIComponent(String(value));
  });
}
```

A search `Bundle` may also hold `OperationOutcome` entries with warnings about the search; the service drops those before the CQL sees the data. `fetchQuery` follows a search result's `next` links for a few pages, because a server may split a search across pages. A `next` link is a URL found inside the data, so it follows one only if it is on the same FHIR server, under the same base; otherwise it refuses the call rather than send the client's token elsewhere ([Part 10](../security/#the-fhir-access-token)). A client that prefetches a search should do the same, and CDS Hooks 3.0 adds an example of it.

## See it work

The service logs which keys it had to fetch. Send Amina's request from [Part 5](../hooks-and-context/#patient-view) with no prefetch: the log shows `fetched=[patient,bloodPressure,medications]`. Now let the guide's client fill the prefetch. It is a Python script; [Part 13](../building-the-client/) explains it.

```bash
cd examples/cds/client
python3 ehr.py view cds-amina
```

The service's log now shows `fetched=[]`: the client sent everything. Add `--no-prefetch`, and it fetches all three again. (The client signs its calls with a token, which the service checks even while it accepts calls without one; [Part 10](../security/) explains the token.)

Remove `fhirServer` from `amina.json` and send it with `curl`, with no prefetch either:

```json
{"resourceType":"OperationOutcome","issue":[{"severity":"error","code":"incomplete","diagnostics":"No prefetch for \"patient\" and no FHIR server to fetch it from"}]}
```

The status is 412.

## Designing templates

- **Ask for what you need, and no more.** Every template costs the client a query on every call, and every resource you receive is patient data you must protect. The blood pressure rule needs two readings; it asks for ten, newest first, to leave room for readings it will discard (entered in error, or older than a year), and no more.
- **Filter on the server.** `status=active` on the medication search keeps stopped orders out of the response. The rule checks status again anyway, because a client may fill a template from its own cache, and the CQL must be right whatever it is given.
- **Expect the search to be imperfect.** Not every FHIR server supports every search parameter or `_sort`. The rules in this guide do their own filtering and sorting, and work whatever order the data arrives in.
- **One template per kind of data.** If a client cannot run one query, the others still arrive.

## Try it

1. In `amina.json`, add a `prefetch` with only the `patient` key (copy the patient from `curl -s http://localhost:8080/fhir/Patient/cds-amina`). Which keys does the service fetch now?
2. Add a template to `bp-follow-up.mjs` that uses `{{userPractitionerId}}` to read the clinician's `Practitioner` resource. What happens when `userId` is a `PractitionerRole`?

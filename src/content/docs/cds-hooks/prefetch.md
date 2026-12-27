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
  "bloodPressure": "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|85354-9&status=final,amended,corrected&_sort=-date&_count=10",
  "medications": "MedicationRequest?subject=Patient/{{context.patientId}}&status=active&_include=MedicationRequest:medication"
}
```

The client replaces each placeholder, runs the query against its FHIR server, and sends the result under the same name: a resource for a read, a `Bundle` for a search.

```json
"prefetch": {
  "patient": { "resourceType": "Patient", "id": "cds-asha", "...": "..." },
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

A context field can be used only if the hook's definition marks it as a prefetch token. `draftOrders` is not one: it is a Bundle, not a single value, and paths into it (`{{context.draftOrders.entry...}}`) are not allowed. The CDS Hooks 3.0 ballot adds a limited subset of FHIRPath (FHIR's path language for picking values out of resources) for such paths; until then, a service that needs, say, the medicines in the draft orders reads them from the context itself.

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

A search `Bundle` may also hold `OperationOutcome` entries with warnings about the search; the service drops those before the CQL sees the data. `fetchQuery` follows a search result's `next` links for a few pages, because a server may split a search across pages. A `next` link is a URL found inside the data, so it follows one only if it is on the same FHIR server, under the same base; otherwise it refuses the call rather than send the client's token elsewhere ([Part 10](../security/#the-fhir-access-token)). The guide's client does the same when it fills the prefetch, up to five pages, so a template gives the same data whoever runs it; the CDS Hooks 3.0 ballot adds an example of such paging.

Two things about search that a template's author should know. `_count` is a **page size**, not a limit: `_count=10` asks for pages of ten, and both the client and the service here follow `next` links, so up to fifty readings can arrive. And a server may ignore `_sort`, so the first page is not guaranteed to hold the newest readings; that is why the rule sorts the readings itself.

## See it work

The service logs which keys it had to fetch. Send Asha's request from [Part 5](../hooks-and-context/#patient-view) with no prefetch: the log shows `fetched=[patient,bloodPressure,medications]`. Now let the guide's client fill the prefetch. It is a Python script; [Part 13](../building-the-client/) explains it. From the root of the repository:

```bash
cd examples/cds/client
python3 ehr.py view cds-asha
```

The service's log now shows `fetched=[]`: the client sent everything. Add `--no-prefetch`, and it fetches all three again. (The client signs its calls with a token, which the service checks even while it accepts calls without one; [Part 10](../security/) explains the token.)

Now send Asha's request with neither a prefetch nor a `fhirServer`. As in [Part 5](../hooks-and-context/#patient-view), `sed` removes the `fhirServer` line on the way, so the saved file stays as it is; `-w` adds the status after the body:

```bash
sed '/"fhirServer"/d' /tmp/cds/asha.json | curl -s -X POST http://localhost:3300/cds-services/bp-follow-up \
  -H "Content-Type: application/json" -d @- -w '\n%{http_code}\n'
```

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; sed "/\"fhirServer\"/d" /tmp/cds/asha.json | curl -s -X POST http://localhost:3300/cds-services/bp-follow-up -H "Content-Type: application/json" -d @- -w "\n%{http_code}\n"' -->
```text
{"resourceType":"OperationOutcome","issue":[{"severity":"error","code":"incomplete","diagnostics":"No prefetch for \"patient\" and no FHIR server to fetch it from"}]}
412
```

The status is 412: the service cannot get the data it needs.

## Designing templates

- **Ask for what you need, and no more.** Every template costs the client a query on every call, and every resource you receive is patient data you must protect. The blood pressure rule needs two readings; it asks for pages of ten, newest first, to leave room for readings it will discard (older than a year, or with no usable values).
- **Filter on the server.** `status=active` on the medication search keeps stopped orders out of the response, and `status=final,amended,corrected` on the readings keeps out results entered in error or not yet final. The rules check status again anyway, because a client may fill a template from its own cache, and the CQL must be right whatever it is given.
- **Expect the search to be imperfect.** Not every FHIR server supports every search parameter or `_sort`. The rules in this guide do their own filtering and sorting, and work whatever order the data arrives in. The specification recommends that templates keep to a small subset of FHIR search (reads; searches by reference; token parameters by equality, optionally with `:in`; date parameters with `eq`, `lt`, `gt`, `ge` and `le`; `_count`; `_sort`), and `_include` is outside it. So some clients will not fill the medication template; the service then fetches it, or reads the `Medication` itself.
- **One template per kind of data.** If a client cannot run one query, the others still arrive.

## Medicines in real records

The medication template carries `_include=MedicationRequest:medication`, and the reason is the commonest cause of wrong cards in real integrations. A `MedicationRequest` names its medicine in one of two ways (`medication[x]` is a choice):

- **inline**, as `medicationCodeableConcept` with the code, as the guide's example orders do; or
- **by reference**, as `medicationReference` pointing at a `Medication` resource, which holds the code. Many EHRs record orders this way. The `Medication` may be a separate resource, which `_include` brings into the same Bundle, or `contained` inside the request.

What does a CQL retrieve such as `[MedicationRequest: "Antihypertensives"]` see of an order by reference? The CQL translator the service uses, 5.9.0, writes it as a union of two lists: the orders whose inline code is in the value set, and the orders whose reference, after its last `/`, is the id of a `Medication` in the data whose code is in the value set (the ELM is in the [CQL guide, Part 11](../../cql/working-with-fhir-data/#pitfall-4-a-medicine-can-be-a-code-or-a-reference)). Given Fay's order with her `Medication` beside it, and nothing copied, the blood pressure rule sees the order. The same runs show where the union stops (`test/medicines.test.mjs` checks each case):

- a **contained** `Medication` (`#m1`) is not matched;
- a **versioned** reference (`Medication/<id>/_history/1`) is not matched, because its last part is the version;
- an order whose `Medication` is **not in the data** is not matched;
- a full URL on **another server** is matched with a `Medication` in the data that has the same id, though it is another server's medicine.

In the first three cases the blood pressure rule would see "no treatment" for a treated patient, and the NSAID rule would stay silent for an NSAID order: a missed safety alert. In the last, the rule would decide on a medicine the order does not name. And another translator, or another version, may not write the union at all. So before the rule runs, `gather()` in `data.mjs` copies the code into each `MedicationRequest` from the `Medication` it names, and leaves the `Medication` resources out of the rules' data, so that the rules see a medicine only by an inline code, whatever the translator does with references. It looks for that `Medication` in one of three places:

- **contained** in the request, for a reference such as `#m1`;
- **in the same data**: brought by the template's `_include`, or sent in the prefetch;
- **on `fhirServer`**, for a reference `Medication/<id>`, or the same as a full URL under `fhirServer`'s base. The service reads it from there with the same token as the prefetch, at most 20 for one call. This is how an `order-sign` draft order that points at a server `Medication` gets checked, because the NSAID service's prefetch has no medicine template.

A full URL counts as a match for a `Medication` in the data only if it is under `fhirServer`'s base: the same id on another server is another medicine. The service does not read a reference to another server, or one that is not a plain `Medication/<id>`, and reads nothing when the request has no `fhirServer`: the token goes only to `fhirServer` ([Part 10](../security/#the-fhir-access-token)). When it cannot find the medicine (for those reasons, because the read fails or times out, because the call names more than 20 to read, or because the `Medication`'s code has no `coding` with a `system` and a `code`, as when it holds only `text`), it does not stay silent. It adds an `info` card saying it could not check the medicine, and logs a line naming the order, the reference and the reason, each written as a JSON string so that a line break in the data cannot start a false log line. It does not answer 412 here: that would drop the whole answer, and to the clinician no answer looks the same as no problem.

Patient `cds-fay` is on lisinopril recorded by reference, with the `Medication` on the server; open her chart and there is no card.

Draft orders have one more rule. The service refuses, with 400, an `order-sign` call whose draft orders have no `id`, or two with the same one: a suggestion names the draft it removes, and two drafts must never be taken for one.

Four more things to check against the records you will really get:

- **`intent`.** An order can be `order`, `original-order`, `filler-order`, `instance-order` and more, and some EHRs record medicines the patient reports taking with intent `plan` (US Core, the US baseline set of FHIR profiles, does). The blood pressure rule counts all of these as treatment; a `proposal` does not count. A request with `doNotPerform` set to `true` is an order *not* to give the medicine, so both rules leave it out.
- **`effectivePeriod`.** A reading can carry its time as a period (`effectivePeriod`, a start and an end) instead of a moment (`effectiveDateTime`). Both rules read only `effectiveDateTime`, so they drop such readings without a word: two raised readings recorded with periods give no card. Find out which form your sources use.
- **Other resources.** Some systems record current medicines as `MedicationStatement`, which neither rule reads.
- **Value sets at the right level.** The example value sets list one product code each (a strength of one tablet). A real rule needs every product containing the ingredient, which is what an ingredient-level value set from a terminology service gives ([terminologies guide](../../terminology/)).

## Things to try

1. In a copy of `/tmp/cds/asha.json`, add a `prefetch` with only the `patient` key (copy the patient from `curl -s http://localhost:8080/fhir/Patient/cds-asha`), and send it. Which keys does the service fetch?

   <details><summary>What you should see</summary>

   The log shows `fetched=[bloodPressure,medications]`: it used the patient it was sent and fetched the two keys that were missing.

   </details>

2. Search Fay's active medicines with and without the include: `curl -s "http://localhost:8080/fhir/MedicationRequest?subject=Patient/cds-fay&status=active"`, then the same with `&_include=MedicationRequest:medication`. Which resources does each return?

   <details><summary>What you should see</summary>

   Without the include, one `MedicationRequest`, which names no code, only `Medication/cds-lisinopril-10`. With it, the `MedicationRequest` and the `Medication`. Without the `Medication` in the data, the service has to read it from `fhirServer`, one more request. If it cannot, the blood pressure rule wrongly sees Fay as untreated, and the service adds an `info` card saying it could not check her medicine.

   </details>

3. In `examples/cds/service/services/bp-follow-up.mjs`, add a template to `prefetch` that uses `{{userPractitionerId}}` to read the clinician's `Practitioner` resource: `practitioner: "Practitioner/{{userPractitionerId}}",`. Restart the service, then send Asha's request with `userId` changed to a `PractitionerRole`, again with `sed` so the saved file stays as it is:

   ```bash
   sed 's|Practitioner/cds-dr-lee|PractitionerRole/cds-dr-lee|' /tmp/cds/asha.json | curl -s -X POST http://localhost:3300/cds-services/bp-follow-up \
     -H "Content-Type: application/json" -d @-
   ```

   What happens? Afterwards, in `examples/cds/service`, undo the change with `git checkout services/bp-follow-up.mjs` and restart the service.

   <details><summary>What you should see</summary>

   The whole call fails with 412 and `"diagnostics":"Cannot fill {{userPractitionerId}} from this call"`. The token is empty for a `PractitionerRole`, so the template cannot be filled, and the service cannot fetch it either. One template the service does not strictly need breaks every call from such users: give a template only for data the rule needs.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- HL7, [CDS Hooks 3.0.0-ballot](https://cds-hooks.hl7.org/2026Jan/en/changes.html) ("R3 Normative Ballot", generated 15 December 2025), its change log, checked 26 December 2026.
- HL7, [FHIR R4 search](https://hl7.org/fhir/R4/search.html): `_count`, `_sort`, `_include` and paging links.
- HL7, [US Core MedicationRequest](https://hl7.org/fhir/us/core/StructureDefinition-us-core-medicationrequest.html), for `intent` values such as `plan`.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

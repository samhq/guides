---
title: "Building the service in Node.js"
description: "A tour of the guide's CDS service: how a request flows through it, how each rule is a small module, how CQL runs inside it against the call's data, and how to add a service of your own."
sidebar:
  order: 12
  label: "12. Building the service"
---

Parts 4 to 10 used pieces of `examples/cds/service`. This part puts them together: how a request flows through the service, how a rule is written, and how to add one. The service uses Node.js 22 and its built-in modules only, plus the CQL engine from the CQL guide, so there is no framework to learn first.

## The files

| File | What it does |
|---|---|
| `server.mjs` | the HTTP server: discovery, service calls, feedback, CORS, errors |
| `jwt.mjs` | checks the client's token ([Part 10](../security/#how-the-service-checks-a-token)) |
| `data.mjs` | fills prefetch tokens, and fetches what the client did not send ([Part 6](../prefetch/)) |
| `logic.mjs` | runs a CQL library for one patient |
| `cards.mjs` | builds cards, suggestions and actions ([Part 7](../cards/#building-cards-in-code)) |
| `services/*.mjs` | one module per service: its definition and its logic |
| `cql/*.cql` | the rules, in CQL |
| `trusted-clients.json` | the clients allowed to call |

## How a request flows

```mermaid
flowchart TD
    A[POST /cds-services/bp-follow-up] --> B{known service?}
    B -- no --> E404[404]
    B -- yes --> C{token valid<br>for this URL?}
    C -- no --> E401[401]
    C -- yes --> D{request valid<br>for this hook?}
    D -- no --> E400[400]
    D -- yes --> F[gather data:<br>prefetch, then fetch the gaps]
    F -- cannot --> E412[412]
    F --> G[run the rule's CQL]
    G --> H[build cards]
    H --> I[remember card ids<br>for feedback]
    I --> J[200 with cards]
```

In `server.mjs`, that is one function per step, and the request handler calls them in order:

```js
const audience = `${BASE}${path}`;
const client = await authorize(req, audience);    // jwt.mjs
const body = await readJson(req);
...
const { response, fetched } = await callService(service, body, client);
```

```js
async function callService(service, request, client) {
  checkRequest(service, request);                 // hook, hookInstance, context, fhirServer, draft orders
  // ... the fhirServer must be one this client may name
  const extra = service.contextResources?.(request) ?? [];
  const { resources, fetched, unresolved } = await gather(service.definition.prefetch, request, extra);
  const now = new Date().toISOString();
  const response = await service.handle(request, { resources, now, appLaunchUrl: APP_LAUNCH_URL, knowledgeServer: KNOWLEDGE_SERVER });
  // ... a medicine gather() could not find gets a log line and an info card
  // ... remember each card's uuid, suggestions and override reasons for feedback
  return { response, fetched };
}
```

Errors are classes, and one `catch` turns each into its status code: `AuthError` into 401, `BadRequest` into 400, `DataMissing` into 412, anything else into 500 with nothing but "see the log". The client never sees a stack trace.

The server reads a few settings from the environment:

| Variable | Default | What it is |
|---|---|---|
| `PORT` | `3300` | the port |
| `CDS_BASE_URL` | `http://localhost:3300` | the URL clients use; tokens must name it as their audience |
| `TRUSTED_CLIENTS` | `trusted-clients.json` | the clients allowed to call |
| `REQUIRE_AUTH` | on | `false` to accept calls without a token |
| `TRUST_SANDBOX` | off | `on` to accept the CDS Hooks sandbox ([Part 16](../capstone/#optional-the-cds-hooks-sandbox)) |
| `PLANDEFINITION` | off | `on` to offer the PlanDefinition service ([Part 15](../plandefinition-and-apply/)) |
| `KNOWLEDGE_SERVER` | `http://localhost:8080/fhir` | where the PlanDefinition lives |
| `APP_LAUNCH_URL` | `http://localhost:8000/launch` | the SMART app the blood pressure card links to |
| `FEEDBACK_LOG` | `feedback.jsonl` | where feedback is written |

`CDS_BASE_URL` matters behind a proxy. If clients reach the service as `https://cds.example.org` while it listens on `localhost:3300`, the tokens say `https://cds.example.org/...`, and the service must check them against that.

## A service is a module

Each service is a module in `services/` with a `definition` (what discovery shows) and a `handle` function (what a call returns). The server knows nothing about blood pressure or kidneys. The blood pressure service, shortened:

```js
export const definition = {
  hook: "patient-view",
  id: "bp-follow-up",
  title: "Blood pressure follow-up",
  description: "Flags a patient whose last two blood pressure readings were at or above 140/90 ...",
  prefetch: {
    patient: "Patient/{{context.patientId}}",
    bloodPressure: "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|85354-9&status=final,amended,corrected&_sort=-date&_count=10",
    medications: "MedicationRequest?subject=Patient/{{context.patientId}}&status=active&_include=MedicationRequest:medication",
  },
};

export const LIBRARY = "BloodPressureFollowUp";

export async function handle(request, { resources, now, appLaunchUrl }) {
  const result = await run(LIBRARY, resources, { now });
  if (!result["Needs follow-up"]) return { cards: [] };

  const readings = result["Reading values"]
    .map((r) => `**${r.systolic}/${r.diastolic}** on ${r.date}`)
    .join(" and ");
  return {
    cards: [card({
      summary: "Blood pressure at or above 140/90 at the last two readings, with no treatment",
      indicator: "warning",
      detail: `The last two readings were ${readings}. There is no active order for a blood pressure medicine.`,
      suggestions: [ /* book a review; start amlodipine */ ],
      overrideReasons: [ /* three reasons */ ],
      links: [ /* the guideline; the SMART app */ ],
    })],
  };
}
```

The split is deliberate. **The CQL decides** whether there is something to say, and returns the facts. **The JavaScript speaks**: it turns those facts into a card's words, suggestions and links. Clinical reviewers can read the CQL without reading JavaScript, and the card's wording can change without touching the logic.

`now` is passed in rather than read inside, so that tests can fix the date ([Part 14](../testing-a-service/)).

## Running CQL inside the service

`logic.mjs` runs a library with the CQL guide's engine, `examples/cql/cql.mjs`, which translates CQL to ELM (Expression Logical Model, the compiled JSON form of CQL that engines run) with the HL7 reference translator and runs the ELM with `cql-execution`:

```js
import { addLibraryDir, evaluate, plain, translate } from "../../cql/cql.mjs";

addLibraryDir(join(here, "cql"));      // look for libraries in service/cql too
const valueSets = loadValueSets();     // from examples/cds/terminology/*.json

export async function run(library, resources, { parameters = {}, now = new Date().toISOString() } = {}) {
  // Without the patient there is nothing to decide about: say the data is missing (412).
  if (!resources.some((r) => r.resourceType === "Patient")) throw new DataMissing("No Patient resource for this call");
  const bundle = { resourceType: "Bundle", type: "collection", entry: resources.map((resource) => ({ resource })) };
  const { patients } = await evaluate(library, { bundles: [bundle], valueSets, parameters, now });
  const [results] = Object.values(patients);
  if (!results) throw new Error("No Patient among the resources");
  const out = {};
  for (const [name, value] of Object.entries(results)) if (name !== "Patient") out[name] = plain(value);
  return out;
}
```

Three things to notice:

- **The data is only what the call brought.** The library's retrieves (`[Observation: "Blood pressure panel"]`) search the resources gathered for this call, not a database. That is why the prefetch templates must cover everything the CQL retrieves.
- **The value sets are loaded from the same FHIR `ValueSet` files** that [Part 15](../plandefinition-and-apply/) loads into the FHIR server, so both engines use the same lists.
- **Translation happens once.** The engine caches each library's translation, and the server translates both at start-up (`checkLibraries`), so a library that does not compile stops the server from starting, instead of failing on the first call.

The NSAID rule shows how draft orders reach the CQL. Its module adds the context's draft orders to the data:

```js
export function contextResources(request) {
  return (request.context.draftOrders?.entry ?? []).map((e) => e.resource).filter(Boolean);
}
```

and its library finds them by their status:

```cql
define "NSAID orders being signed":
  [MedicationRequest: "NSAIDs"] M
    where M.status = 'draft'

define "Severity":
  if not exists "NSAID orders being signed" or "Latest eGFR value" is null then null
  else if "Latest eGFR value" < 30 then 'critical'
  else if "Latest eGFR value" < 60 then 'warning'
  else null
```

The CQL returns a severity, and the JavaScript chooses the card's words and suggestions for each.

## Add a service of your own

Try adding a third service: **potassium and ACE inhibitors** (`order-sign`). ACE inhibitors are a group of blood pressure medicines, such as lisinopril, that can raise the level of potassium in the blood. When a clinician signs an order for lisinopril, warn if the latest potassium result in the past three months is above 5.5 mmol/L.

This exercise changes the example's own files. The parts after it, [Part 14](../testing-a-service/) and the [capstone](../capstone/), expect the example as it ships: with a fourth service, `run.py` fails its "three services are listed" check, and `npm test` and `seed.py` print different counts. So step 6 puts the example back; copy your new files somewhere outside the repository first if you want to keep them.

1. **Write the CQL**, in `cql/PotassiumAceInhibitor.cql`. Start from `NsaidKidneyCheck.cql`. Potassium's LOINC code is `2823-3`; `NsaidKidneyCheck.cql` finds its results by value set and declares no single code, so declare it as `BloodPressureFollowUp.cql` declares its LOINC codes: a `codesystem "LOINC"` line, then `code "Potassium": '2823-3' from "LOINC"`. Add an `ace-inhibitors` value set to `examples/cds/terminology/`, with lisinopril (`314076`): copy `nsaids.json`, and change both its `compose` and its `expansion`, because the service reads the codes from `expansion.contains`.
2. **Write the module**, `services/potassium-ace.mjs`, with a `definition` (hook `order-sign`, a prefetch for potassium results), `LIBRARY`, `contextResources` and `handle`.
3. **Register it** in `server.mjs`: import it, add it to `SERVICES`, and add its library to `checkLibraries`.
4. **Test it**, as [Part 14](../testing-a-service/) shows (read it first, or come back to this step after it): a patient with potassium 5.6, one with 5.5, one with an old result, and one with no lisinopril among the drafts.
5. **Try it**: load a patient with a high potassium, and run `python3 ehr.py order <patient> amlodipine`. Nothing. Add `lisinopril` to `ORDERABLE` in `ehr.py`, and order that. To load a patient, `PUT` a `Patient` and `POST` an `Observation` to the FHIR server:

   ```bash
   curl -s -X PUT http://localhost:8080/fhir/Patient/lc-kay -H "Content-Type: application/fhir+json" \
     -d '{"resourceType":"Patient","id":"lc-kay","name":[{"family":"Kay","given":["Lin"]}]}'
   curl -s -X POST http://localhost:8080/fhir/Observation -H "Content-Type: application/fhir+json" \
     -d '{"resourceType":"Observation","status":"final","subject":{"reference":"Patient/lc-kay"},
          "code":{"coding":[{"system":"http://loinc.org","code":"2823-3"}]},
          "effectiveDateTime":"2026-12-20T09:00:00Z",
          "valueQuantity":{"value":5.8,"unit":"mmol/L","system":"http://unitsofmeasure.org","code":"mmol/L"}}'
   ```

   Use a date within the past three months of today.
6. **Put the example back.** Stop the service. From the root of the repository, `git checkout examples/cds` restores the files you changed (`server.mjs`, `ehr.py`), and `git clean -n examples/cds` lists the files you added; run it again with `-f` instead of `-n` to delete them. Neither touches the gitignored files (the client's key, the feedback log). Then start the service again as before. `lc-kay` and the `ace-inhibitors` value set stay on the FHIR server; they change nothing in the later parts.

The clinical content is for practice only. A real rule would come from your clinicians and a guideline, and go through the review in [Part 11](../designing-safe-cards/#governance).

## Things to try

1. Follow a request for Asha through `server.mjs`: which functions does it pass through, in order, before the CQL runs?

   <details><summary>What you should see</summary>

   `authorize` (the token), `readJson` (the body), `callService`, which calls `checkRequest` (hook, `hookInstance`, required context), checks `fhirServer` against the client's list, then `gather` (prefetch, or fetching what is missing, and resolving medicine references), and finally the service's `handle`, which runs the CQL.

   </details>

2. Do [Add a service of your own](#add-a-service-of-your-own). What should you see at the end?

   <details><summary>What you should see</summary>

   Your new tests pass with `npm test` (four of them, if you test the four cases the step lists), discovery lists the new service, and `python3 ehr.py order <your patient> lisinopril` shows its card for a patient whose latest potassium is high, and no card otherwise. One answer is in `examples/cds/solutions/potassium/`, with the files where they would go and the change to `server.mjs` as a diff. Its `check.sh` runs the guide's tests and five of its own on a scratch copy of the service, and CI runs it on every change.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The [CQL guide](../../cql/) on this site, and the engine it uses (`@cqframework/cql` 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0).
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

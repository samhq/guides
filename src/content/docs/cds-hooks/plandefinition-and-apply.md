---
title: "Rules as FHIR content: PlanDefinition and $apply"
description: "Keep a rule on a FHIR server as a PlanDefinition and a CQL Library, run it with $apply, and turn the result into cards: the same CQL in a second engine, and how to read its answer safely."
sidebar:
  order: 15
  label: "15. PlanDefinition and $apply"
---

In Parts 12 to 14, the rules live inside the service, as CQL files beside its code. FHIR offers another home for them: as **content** on a FHIR server, in a `PlanDefinition` and a `Library`, run by the server's `$apply` operation. This is how computable guidelines are published, such as the [WHO SMART Guidelines](../../smart/decision-support/), and how a rule can be shared between organisations without sharing code.

This part puts the blood pressure rule on the FHIR server, unchanged, and adds a third service that runs it there.

:::note[FHIR you need for this part]
- A **canonical URL** is the permanent identifier of a piece of FHIR content, such as `http://example.org/fhir/Library/BloodPressureFollowUp`. A reference to content often adds a bar and a version: `...BloodPressureFollowUp|1.0.1`.
- A **contained** resource lives inside another one, with no id of its own on the server; the outer resource refers to it as `#id`.
- An **extension** adds data that the base resource has no element for. It has a `url` saying what it means and a value; an extension can hold further extensions.
- **`Parameters`** is the resource used to pass inputs to, and results from, an operation.
- An **operation** is a named action on the server, called with `POST` to a URL with `$` in it, such as `PlanDefinition/bp-follow-up/$apply`.
- A **`CarePlan`** holds a plan of care; `$apply` returns one, with a `RequestGroup` of proposed actions contained in it.
:::

## The pieces

**FHIR's clinical reasoning module** defines resources for knowledge:

| Resource | What it holds |
|---|---|
| `Library` | logic, such as a CQL library, as an attachment; and the value sets and other libraries it depends on |
| `PlanDefinition` | what to do when: actions, each with conditions written as expressions in a `Library` |
| `ValueSet` | the code lists the logic uses |

A PlanDefinition of type `eca-rule` ("event, condition, action") is exactly a decision support rule. Here is the blood pressure rule's, from `examples/cds/plandefinition/bp-follow-up.json`:

```json
{
  "resourceType": "PlanDefinition",
  "id": "bp-follow-up",
  "url": "http://example.org/fhir/PlanDefinition/bp-follow-up",
  "version": "1.0.1",
  "status": "active",
  "type": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/plan-definition-type", "code": "eca-rule" }] },
  "library": ["http://example.org/fhir/Library/BloodPressureFollowUp|1.0.1"],
  "action": [
    {
      "title": "Blood pressure at or above 140/90 at the last two readings, with no treatment",
      "description": "The last two readings were at or above 140/90 and there is no active order for a blood pressure medicine.",
      "priority": "urgent",
      "documentation": [
        { "type": "documentation", "display": "Hypertension in adults (NICE guideline NG136)", "url": "https://www.nice.org.uk/guidance/ng136" }
      ],
      "trigger": [{ "type": "named-event", "name": "patient-view" }],
      "condition": [
        { "kind": "applicability", "expression": { "language": "text/cql-identifier", "expression": "Needs follow-up" } }
      ]
    }
  ]
}
```

- `library` points at the CQL, by its canonical URL and version.
- `trigger` names the event, here the CDS hook. It documents when the rule is meant to run; the service decides when to actually call it.
- `condition` says when the action applies: when the library's definition `"Needs follow-up"` is true.
- `title`, `description`, `priority` and `documentation` become the card.

`seed.py` loads it, the three value sets, and a `Library` holding the **same** `BloodPressureFollowUp.cql` file the Node service runs, Base64-encoded:

```json
{
  "resourceType": "Library",
  "id": "BloodPressureFollowUp",
  "url": "http://example.org/fhir/Library/BloodPressureFollowUp",
  "version": "1.0.1",
  "status": "active",
  "type": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/library-type", "code": "logic-library" }] },
  "content": [{ "contentType": "text/cql", "data": "bGlicmFyeSBCbG9vZFByZXNzdXJl..." }]
}
```

## Running it with $apply

`PlanDefinition/$apply` runs the rule for one subject and returns what should happen, as a `CarePlan` holding a `RequestGroup` with the actions that apply. HAPI FHIR supports it when clinical reasoning is switched on, which is why the example's FHIR server starts with `HAPI_FHIR_CR_ENABLED=true`.

The service sends the call's data with the request, in the `data` parameter, and tells the server to use only that:

```json
{
  "resourceType": "Parameters",
  "parameter": [
    { "name": "subject", "valueString": "Patient/cds-asha" },
    { "name": "data", "resource": { "resourceType": "Bundle", "type": "collection", "entry": ["... the prefetch ..."] } },
    { "name": "useServerData", "valueBoolean": false }
  ]
}
```

The answer, shortened:

```json
{
  "resourceType": "CarePlan",
  "contained": [
    {
      "resourceType": "RequestGroup",
      "status": "active",
      "intent": "proposal",
      "subject": { "reference": "Patient/cds-asha" },
      "action": [
        {
          "title": "Blood pressure at or above 140/90 at the last two readings, with no treatment",
          "description": "The last two readings were at or above 140/90 and there is no active order for a blood pressure medicine.",
          "priority": "urgent",
          "documentation": [{ "type": "documentation", "display": "Hypertension in adults (NICE guideline NG136)", "url": "https://www.nice.org.uk/guidance/ng136" }],
          "condition": [
            {
              "extension": [{ "url": "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-action-condition-result", "valueBoolean": true }],
              "kind": "applicability",
              "expression": { "language": "text/cql-identifier", "expression": "Needs follow-up" }
            }
          ]
        }
      ]
    }
  ]
}
```

For Ben, the `RequestGroup` has no actions: the condition was false.

Sending the data, rather than letting the knowledge server read its own copy, keeps the knowledge server separate from the patient record. In this example they happen to be the same HAPI server, but they need not be: a knowledge server could be run by a guideline publisher, and never hold a patient record at all.

## The service

`services/bp-follow-up-plandefinition.mjs` is a thin bridge. It has the same prefetch as the CQL version, calls `$apply`, and turns each action into a card:

```js
const INDICATOR = { routine: "info", urgent: "warning", asap: "critical", stat: "critical" };

return {
  cards: actions.map((action) => card({
    summary: action.title,
    indicator: INDICATOR[action.priority] ?? "info",
    detail: action.description,
    links: (action.documentation ?? [])
      .filter((d) => d.url)
      .map((d) => ({ label: d.display ?? d.url, url: d.url, type: "absolute" })),
  })),
};
```

Start the service with it switched on, and open Asha's chart. Stop the service you have running first; then, from the root of the repository:

```bash
cd examples/cds/service
PLANDEFINITION=on node server.mjs
# in a second terminal:
cd examples/cds/client && python3 ehr.py view cds-asha
```

You get two cards with the same summary, one from each service: the same CQL, run by the JavaScript engine in the Node service and by the Java engine inside HAPI. In practice you would offer one or the other, not both.

## Read the answer carefully

`$apply` reports problems in a contained `OperationOutcome` and still answers 200. And when a condition cannot be worked out, the action is **not** dropped: it stays in the result, with its condition's result marked unknown.

You can see both in HAPI 9.0.0 with its default settings, because of a bug: it cannot run this library against its own database ([CQL guide, Part 15](../../cql/worked-example/#known-limits-of-hapi-900) records it, and the setting that avoids it). The workbench's server has that setting, so there, asking it to run the rule against its own copy of Ben's record gives the right answer, a RequestGroup with no action:

```bash
curl -s -X POST "http://localhost:8080/fhir/PlanDefinition/bp-follow-up/\$apply" \
  -H "Content-Type: application/fhir+json" \
  -d '{"resourceType":"Parameters","parameter":[{"name":"subject","valueString":"Patient/cds-ben"}]}' \
  | python3 -m json.tool
```

On a HAPI 9.0.0 server started without that setting (a plain `docker run -e HAPI_FHIR_CR_ENABLED=true hapiproject/hapi:v9.0.0-1`), the same request, tested in December 2026, gave a very different answer. It contained the blood pressure action, for Ben, who is on treatment, with no result for its condition:

```json
"condition": [
  {
    "extension": [
      {
        "url": "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-action-condition-result",
        "extension": [{ "url": "http://hl7.org/fhir/StructureDefinition/data-absent-reason", "valueCode": "asked-unknown" }]
      }
    ],
    "kind": "applicability",
    "expression": { "language": "text/cql-identifier", "expression": "Needs follow-up" }
  }
]
```

and beside it the reason:

```json
{
  "resourceType": "OperationOutcome",
  "issue": [
    {
      "severity": "error",
      "code": "exception",
      "diagnostics": "Condition expression 'Needs follow-up' encountered exception: class ca.uhn.fhir.rest.param.CompositeParam cannot be cast to class ca.uhn.fhir.rest.param.DateParam ..."
    }
  ]
}
```

With that bug, Asha, Ben, Eli and every other patient got the action. A service that turned every action into a card would have shown a warning to every patient, on the strength of an error. So the bridge checks:

```js
const errors = contained
  .filter((r) => r.resourceType === "OperationOutcome")
  .flatMap((o) => o.issue ?? [])
  .filter((i) => i.severity === "error" || i.severity === "fatal");
if (errors.length) throw new Error(`$apply reported: ${errors.map((i) => i.diagnostics).join("; ")}`);

const actions = groups.flatMap((g) => g.action ?? []).filter(conditionsTrue);
```

An error fails the call (the client carries on without this service), and an action is kept only if every applicability condition has a result and the result is true. A condition with no result extension at all is treated like an unknown one, and its action is dropped: the bridge fails closed. HAPI writes the result for a true condition, as Asha's answer above shows, so nothing is lost. `test/plandefinition.test.mjs` checks all three cases, with a stand-in knowledge server.

Why does the SMART Guidelines guide's capstone run `$apply` against HAPI's own data without trouble, when this library trips the bug? It depends on the retrieves. The bug is in how HAPI turns a retrieve with both a code filter and a date filter into a FHIR search: `[Observation: "Blood pressure panel"] O where (O.effective as dateTime) during Interval[...]` can be optimised into one search with a date parameter, and that is where the cast error comes from. Libraries whose retrieves filter by code only, and do the date logic afterwards, do not meet it.

The lesson is broader than HAPI: **any engine you did not write can fail in ways you did not expect.** Test the service against the engine and version you run, and treat an answer you cannot fully interpret as no answer.

## Which home for the rules?

| | Rules in the service (Part 12) | Rules as FHIR content (this part) |
|---|---|---|
| Who can change them | the service's developers | anyone who can publish a PlanDefinition and Library |
| Sharing | share the code | publish the content; any FHIR clinical reasoning engine can run it |
| Card wording | written in code: full control, suggestions, override reasons | limited to what the action holds: title, description, documentation |
| Suggestions | any | expressed as action resources and `dynamicValue`s, which the service must map |
| Moving parts | one | two: the service and a knowledge server with a CQL engine |
| Testing | fast, in-process | needs the engine and its version |

Many real systems mix the two: guideline logic as shared content, with a service around it that adds what the content cannot express, such as override reasons and links to local apps.

## The standards around this

- **HL7 Clinical Practice Guidelines** (CPG), an implementation guide on how to write computable guidelines with these resources, including the condition result extension seen above. The [WHO SMART Guidelines guide](../../smart/decision-support/) shows it at scale: its capstone runs WHO's measles immunization PlanDefinitions with `$apply`, against a server's own data.
- **The CDS Hooks profile of PlanDefinition** and the `cqf-cdsHooksEndpoint` extension, which say which PlanDefinition a CDS service runs.
- **"Using FHIR Clinical Reasoning with CDS Hooks"**, a draft HL7 implementation guide (1.0.0-draft, dated 4 November 2025) on using CDS Hooks with FHIR. Its home page says it describes logical models of CDS Hooks requests, responses and discovery, mappings from them to FHIR resources, and how CDS Hooks can surface FHIR clinical reasoning services, as this part's service does.

HAPI FHIR also has a built-in CDS Hooks module that serves PlanDefinitions as CDS services directly. In the `hapiproject/hapi:v9.0.0-1` image this guide uses, switching it on (`HAPI_FHIR_CDSHOOKS_ENABLED=true`) stops the server from starting, so the guide builds the bridge itself. That is also the better way to learn what such a module does.

## A changed library and the server's cache

The FHIR server compiles a Library the first time it runs it and keeps the result. If you change the CQL and run `seed.py`, the server stores the new Library but may go on running the one it compiled, and a definition that exists only in the new text is "not found". Either restart the FHIR server (its data is lost, so run `seed.py` again), or raise the version: change `version '1.0.1'` on the first line of `BloodPressureFollowUp.cql` (`seed.py` gives the Library the version it finds there) and the `|1.0.1` at the end of the `library` reference in `examples/cds/plandefinition/bp-follow-up.json`, together. Raising the version is what a real knowledge server's users would do anyway, and what the guide does: the rule is at 1.0.1 because it changed after 1.0.0.

## Things to try

1. Change `"priority": "urgent"` to `"routine"` in `examples/cds/plandefinition/bp-follow-up.json`, run `seed.py`, and open Asha's chart. Afterwards, in `examples/cds/client`, undo the change with `git checkout ../plandefinition/bp-follow-up.json` and run `seed.py` again.

   <details><summary>What you should see</summary>

   The PlanDefinition service's card becomes `[i ]` INFO instead of `[! ]` WARNING; the other blood pressure card does not change. The bridge maps `routine` to `info` and `urgent` to `warning`.

   </details>

2. Run the `curl` [above](#read-the-answer-carefully) for Asha. Is the action there, and why is it not, by itself, evidence that her blood pressure is high?

   <details><summary>What you should see</summary>

   On the workbench's server the action is there, with a condition result of `true`. But an action can also be present with an unknown result, as Ben's was on the misconfigured server; the presence of an action means nothing until you check its condition result and the `OperationOutcome`s.

   </details>

3. Add an `action.dynamicValue` that sets the action's description from a CQL definition, so the card shows the readings: `{"path": "description", "expression": {"language": "text/cql-identifier", "expression": "Card detail"}}`, with a definition `"Card detail"` in the CQL that returns text. Raise the library's version as [above](#a-changed-library-and-the-servers-cache), run `seed.py`, and open Asha's chart. Afterwards, in `examples/cds/client`, undo both files with `git checkout ../service/cql/BloodPressureFollowUp.cql ../plandefinition/bp-follow-up.json` and run `seed.py` again.

   <details><summary>What you should see</summary>

   The PlanDefinition card's detail now reads like "The last two readings were 148/91 on 2026-12-13 and 152/94 on 2026-11-13." (your dates differ). One definition that does it, using `"Reading values"`, which the library already has, and `Combine`, which joins a list of strings ([CQL Part 5](../../cql/types-and-null/) covers building strings):

   ```cql
   define "Card detail":
     'The last two readings were '
       + Combine("Reading values" R
           return ToString(R.systolic) + '/' + ToString(R.diastolic) + ' on ' + ToString(R.date), ' and ')
       + '.'
   ```

   Without the version change, the server may run the library it compiled before. `ehr.py` then shows only that the PlanDefinition service did not answer (`answered 500: ... "The service failed; see its log"`); the reason is in the service's log, in an error that starts `$apply reported:` and names the definition it could not find.

   </details>

## Sources

- HL7, [FHIR R4 clinical reasoning module](https://hl7.org/fhir/R4/clinicalreasoning-module.html): PlanDefinition, `$apply`, Library, RequestGroup.
- HL7, [Clinical Practice Guidelines 2.0.0](https://hl7.org/fhir/uv/cpg/), for `cpg-action-condition-result`.
- HL7, [Using FHIR Clinical Reasoning with CDS Hooks](https://build.fhir.org/ig/HL7/cds-hooks-clinical-reasoning/en/index.html), 1.0.0-draft (draft as of 4 November 2025), home page checked 26 December 2026.
- [HAPI FHIR clinical reasoning documentation](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/overview.html), and the behaviour of `hapiproject/hapi:v9.0.0-1` observed in December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

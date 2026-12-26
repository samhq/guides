---
title: "Suggestions, actions and links"
description: "Suggestions a clinician accepts in one click, what create, update and delete mean for draft orders and saved records, links to a web page or SMART app, and system actions."
sidebar:
  order: 8
  label: "8. Suggestions, actions and links"
---

A card that only says something leaves the clinician to go and do it. A card with a **suggestion** lets them do it with one click, and a card with a **link** takes them to the place where they can do or learn more. The less work acting on a card takes, the more often it is acted on.

## Suggestions

A suggestion is a labelled set of changes:

| Field | Required | What it is |
|---|---|---|
| `label` | yes | What accepting it does, in a few words: the button's text. |
| `uuid` | no | An id, sent back in feedback when the clinician accepts it. |
| `isRecommended` | no | `true` for the suggestion the service recommends among several. |
| `actions` | no | The changes to make. |

The NSAID card for Chen has two suggestions:

```json
"suggestions": [
  {
    "label": "Replace with paracetamol",
    "isRecommended": true,
    "actions": [
      { "type": "delete", "description": "Remove the draft order for naproxen 500 MG Oral Tablet",
        "resourceId": "MedicationRequest/draft-1" },
      { "type": "create", "description": "Draft a paracetamol order for you to review and sign",
        "resource": { "resourceType": "MedicationRequest", "status": "draft", "intent": "order",
                      "medicationCodeableConcept": { "coding": [{ "system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "198440" }] },
                      "...": "..." } }
    ]
  },
  {
    "label": "Remove naproxen 500 MG Oral Tablet",
    "actions": [
      { "type": "delete", "description": "Remove the draft order for naproxen 500 MG Oral Tablet",
        "resourceId": "MedicationRequest/draft-1" }
    ]
  }
],
"selectionBehavior": "at-most-one"
```

The first suggestion has two actions, and the client must apply both or neither: removing the naproxen without drafting the paracetamol would leave the patient without pain relief.

## Actions

Each action has a `type`, a `description` for the clinician, and the resource it acts on:

| `type` | Carries | Means |
|---|---|---|
| `create` | `resource`: the new resource | add this resource |
| `update` | `resource`: the whole resource, changed | replace the resource that has this id |
| `delete` | `resourceId`: a relative reference, such as `MedicationRequest/draft-1` | remove this resource |

What "add" and "remove" mean depends on where the resource lives, and the client decides:

- **Draft orders** live in the EHR's ordering session, not on the FHIR server. Deleting `MedicationRequest/draft-1` takes it off the list of orders being signed; creating a `MedicationRequest` or `ServiceRequest` with status `draft` adds one to the list. Nothing reaches the FHIR server until the clinician signs.
- **Other resources**, such as a `DetectedIssue`, are saved as the client normally saves them.

A careful client goes further than the specification asks. It treats any order a suggestion creates as a draft, whatever status the suggestion gives it, and it refuses to `update` or `delete` anything that is not a draft in the current session. The guide's client does both.

The rule that follows: **suggest drafts, not finished orders.** Both of the blood pressure card's suggestions create drafts: the review is a `ServiceRequest` with status `draft`, the amlodipine a `MedicationRequest` with status `draft`. The clinician reviews and signs each like any other order, and signing fires `order-sign`, so the other services see it too. A service should never be able to place an order on its own. A real EHR puts such drafts on the clinician's list of unsigned orders.

Two more rules of thumb:

- A `delete` should name something that exists in this call, such as a draft order from the context. A service that deletes records it read from the FHIR server is asking for trouble; prefer `update` with a changed status (for example, a medicine `stopped`), which keeps the history.
- Give created resources no `id`, or a temporary one. The client or the FHIR server assigns the real id.

### How the guide's client applies them

`examples/cds/client/cds_client.py` keeps the draft orders in memory, as an EHR would. An order is any resource type in `ORDER_TYPES`, the guide's own list of FHIR R4 request resources that order care. (The `order-sign` hook says only that `draftOrders` holds "FHIR request resources with a draft status"; for R4 it names `MedicationRequest` and `ServiceRequest`, and says its list is not complete.) A `resourceType` must also be one of FHIR R4's resource types (`FHIR_R4_TYPES`), because it becomes part of a URL on the FHIR server. The client checks every action first, and `apply` then holds each new order as a draft, writing only other new records to the FHIR server:

```python
ORDER_TYPES = {"MedicationRequest", "ServiceRequest", "DeviceRequest", "NutritionOrder", "VisionPrescription",
               "SupplyRequest", "CommunicationRequest"}

def check(self, action, *, system: bool = False, drafts: dict | None = None) -> None:
    ...
    if kind in ("create", "update"):
        if not isinstance(resource, dict) or resource.get("resourceType") not in FHIR_R4_TYPES:
            raise Refused(f"a {kind} whose resourceType is not a FHIR R4 resource type")
    ...
    elif kind == "update":
        current = drafts.get(resource.get("id")) if isinstance(resource.get("id"), str) else None
        if current is None or current["resourceType"] != resource["resourceType"]:
            raise Refused(f"update of {resource['resourceType']}/{resource.get('id')}, which is not a draft")
    elif kind == "delete":
        ...
            raise Refused(f"delete of {target}, which is not a draft")
    ...

def apply(self, action: dict, *, system: bool = False) -> str:
    self.check(action, system=system)
    kind = action["type"]
    if kind == "create":
        resource = action["resource"]
        if self._is_draft_create(action, system):   # an order, or (from a suggestion) anything marked draft
            return f"drafted {resource['resourceType']}/{self.draft(resource)['id']}"
        r = requests.post(f"{self.client.fhir_server}/{resource['resourceType']}", json=resource, ...)
        ...
```

`Chart.accept` checks a suggestion's actions in order against a copy of the drafts, each as the actions before it would leave them, and applies none if any is refused: a suggestion that removes a draft and then updates it is refused before the draft is touched. Try it, with the service still running. From the root of the repository:

```bash
cd examples/cds/client
python3 ehr.py order cds-chen naproxen --accept 1 --sign
```

The draft ids, the `DetectedIssue`'s id and the date change from run to run:

<!-- check-output dir=examples/cds/client run='. ../pages/service.sh REQUIRE_AUTH=false; python3 ehr.py order cds-chen naproxen --accept 1 --sign' mask="draft-[0-9a-f]{8}" mask="DetectedIssue/\d+" mask="\d{4}-\d{2}-\d{2}" -->
```text
Signing an order for naproxen for cds-chen ...

  [!!] Avoid naproxen 500 MG Oral Tablet: latest eGFR is 24, below 30
       CRITICAL from Riverside Clinic decision support (example) (service nsaid-kidney, card 1)
       The latest eGFR (24 mL/min/1.73 m², 2026-11-25) is below 30. NSAIDs can make kidney function worse; avoid them if you can.
       1. Replace with paracetamol (recommended)
       2. Remove naproxen 500 MG Oral Tablet
       Dismiss reasons: Specialist advised this medicine; Short course; benefit outweighs the risk; The eGFR result is out of date
  system action: created DetectedIssue/1021

  Accepted: Replace with paracetamol
    removed draft draft-c0bab0d5
    drafted MedicationRequest/draft-d364891a
  Feedback sent: 200

  Signed: MedicationRequest
```

The order that reached the FHIR server is the paracetamol, and the naproxen never did:

```bash
curl -s -H "Cache-Control: no-cache" "http://localhost:8080/fhir/MedicationRequest?subject=Patient/cds-chen" \
  | python3 -c "import json,sys; [print(e['resource']['status'], e['resource']['medicationCodeableConcept']['text']) for e in json.load(sys.stdin).get('entry', [])]"
```

<!-- check-output dir=examples/cds/client run='curl -s -H "Cache-Control: no-cache" "http://localhost:8080/fhir/MedicationRequest?subject=Patient/cds-chen" | python3 -c "import json,sys; [print(e[\"resource\"][\"status\"], e[\"resource\"][\"medicationCodeableConcept\"][\"text\"]) for e in json.load(sys.stdin).get(\"entry\", [])]"' -->
```text
active acetaminophen 500 MG Oral Tablet
```

## Selection behaviour

A card with suggestions must say how many the clinician may accept:

- `at-most-one`: pick one, or none. Use it when the suggestions are alternatives, as both of the guide's cards are: book a review *or* start a medicine; replace the naproxen *or* remove it.
- `any`: pick any number. Use it when the suggestions are independent, such as "order a potassium test" and "order a kidney function test".

`isRecommended` marks the suggestion the service would choose. The client may show it first, or highlight it. Use it only when one is clearly better; it is a nudge, and nudges are powerful.

## Links

A link takes the clinician somewhere else:

| Field | Required | What it is |
|---|---|---|
| `label` | yes | The link's text. |
| `url` | yes | Where it goes. |
| `type` | yes | `absolute` for a web page, or `smart` for a SMART app. |
| `appContext` | no | For `smart` links only: a string passed to the app when it launches. |
| `autolaunchable` | no | `true` to let the client open the app without a click, if it allows that. |

The blood pressure card has one of each:

```json
"links": [
  { "label": "Hypertension in adults (NICE guideline NG136)", "url": "https://www.nice.org.uk/guidance/ng136", "type": "absolute" },
  { "label": "Open the blood pressure app", "url": "http://localhost:8000/launch", "type": "smart", "appContext": "{\"view\":\"blood-pressure\"}" }
]
```

An `absolute` link is an ordinary web page: the guideline the rule follows, or a patient leaflet.

A `smart` link is the launch URL of a SMART app. The client does not just open the URL: it performs a **SMART EHR launch**, giving the app a launch id, its FHIR server and, after authorisation, an access token for this patient. [FHIR Part 22](../../fhir/smart-app-launch/) builds exactly such an app, and its launch URL is the one in this link. `appContext` is passed through to the app untouched, in the token response; here it tells the app to open its blood pressure view. The app must treat it as a hint, not a command, since anything in a card could be wrong.

Links are the way to offer something that does not fit in a card: a chart of readings, a dose calculator, a shared decision-making tool.

## System actions

CDS Hooks 2.0 added `systemActions`: actions in the response, beside `cards`, that the client may apply **without showing them to anyone**. They use the same action format.

The NSAID service sends one with its critical card, to record what it found. Print the `systemActions` of Chen's answer:

```bash
curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney \
  -H "Content-Type: application/json" -d @/tmp/cds/chen.json \
  | python3 -c "import json,sys; print(json.dumps(json.load(sys.stdin)['systemActions'], indent=2))"
```

The times and dates change from run to run:

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s -X POST http://localhost:3300/cds-services/nsaid-kidney -H "Content-Type: application/json" -d @/tmp/cds/chen.json | python3 -c "import json,sys; print(json.dumps(json.load(sys.stdin)[\"systemActions\"], indent=2))"' mask="\d{4}-\d{2}-\d{2}(T[0-9:.]+Z)?" -->
```json
[
  {
    "type": "create",
    "description": "Record the detected issue",
    "resource": {
      "resourceType": "DetectedIssue",
      "status": "preliminary",
      "code": {
        "text": "NSAID ordered with eGFR below 30"
      },
      "severity": "high",
      "patient": {
        "reference": "Patient/cds-chen"
      },
      "identifiedDateTime": "2026-12-25T18:34:05.532Z",
      "detail": "eGFR 24 on 2026-11-25; naproxen 500 MG Oral Tablet ordered.",
      "implicated": [
        {
          "reference": "Observation/cds-chen-egfr"
        }
      ]
    }
  }
]
```

`DetectedIssue` is FHIR's resource for a clinical problem found with an action, such as a drug interaction or a contraindication (a reason not to give a treatment). Saving one keeps a record in the chart that the issue was flagged, whatever the clinician then did. `implicated` points at the eGFR result: the draft order has no id on the FHIR server yet, so the result is what the record can name.

System actions repeat. The NSAID service sends its system action with every critical answer, and nothing tells it whether an earlier one was applied, so trying to sign the same naproxen twice records two `DetectedIssue`s for one problem. A service that sends one must make it harmless to repeat, for example by first looking for its own record, or the client must drop repeats.

The client decides whether to apply system actions at all, and which ones. A real EHR would apply them only for services it trusts to do so, and only for kinds of change it has agreed to, because nobody reviews them. Real uses include adding coverage information to a draft order (the Da Vinci prior authorisation work does this) and recording that a check was done. A system action should never change clinical care: no orders, no stopped medicines. The guide's client applies only one kind: creating a `DetectedIssue`. It refuses any other system action and prints why.

## Things to try

1. Run `python3 ehr.py view cds-asha --accept 2`. Why does nothing reach the FHIR server? Then run it again with `--sign`.

   <details><summary>What you should see</summary>

   The suggestion creates a `MedicationRequest` with status `draft`, which joins the EHR's drafts and goes no further; `ehr.py` exits and the draft is gone. With `--sign`, it fires `order-sign` (no cards: amlodipine is not an NSAID) and prints `Signed: MedicationRequest`. Run `seed.py` afterwards, because Asha is now treated and her card is gone.

   </details>

2. Run `python3 ehr.py view cds-asha --accept 1 --sign`, then find the review order with `curl -s -H "Cache-Control: no-cache" "http://localhost:8080/fhir/ServiceRequest?subject=Patient/cds-asha"`. Open the chart again: why does the card still appear?

   <details><summary>What you should see</summary>

   One `ServiceRequest`, status `active`. (The `Cache-Control: no-cache` header matters: this FHIR server reuses a search's results for about a minute unless asked not to, so without it you may see the old answer.) The card still appears because the rule looks only at blood pressure medicines; a booked review is invisible to it. Making it notice needs a prefetch template for her `ServiceRequest`s and a change to the CQL: a capstone project.

   </details>

3. Add a third suggestion to the NSAID card: "Reduce to naproxen 250 mg twice a day for three days". Which actions does it need, and which of them does the guide's client support?

   <details><summary>What you should see</summary>

   Either a `delete` of the 500 mg draft and a `create` of a new draft, or one `update` that replaces the draft with a changed copy (same id, new medicine and dose). The client supports both: `Chart.apply` handles `update` for drafts. Use a made-up code for the 250 mg tablet; the guide's value sets do not list one. The two-action form is the more widely supported.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

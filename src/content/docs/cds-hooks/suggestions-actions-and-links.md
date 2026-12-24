---
title: "Suggestions, actions and links"
description: "How a card offers changes the clinician can accept in one click, what create, update and delete mean for draft orders and saved records, how links open a web page or a SMART app, and how system actions change things without a card."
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

- **Draft orders** live in the EHR's ordering session, not on the FHIR server. Deleting `MedicationRequest/draft-1` takes it off the list of orders being signed; creating a `MedicationRequest` with status `draft` adds one to the list. Nothing reaches the FHIR server until the clinician signs.
- **Other resources**, such as the blood pressure card's `ServiceRequest`, are saved as the client normally saves them.

The rule that follows: **suggest drafts, not finished orders.** The amlodipine suggestion creates a `MedicationRequest` with status `draft`, so the clinician reviews and signs it like any other order. A service should never be able to place an order on its own.

Two more rules of thumb:

- A `delete` should name something that exists in this call, such as a draft order from the context. A service that deletes records it read from the FHIR server is asking for trouble; prefer `update` with a changed status (for example, a medicine `stopped`), which keeps the history.
- Give created resources no `id`, or a temporary one. The client or the FHIR server assigns the real id.

### How the guide's client applies them

`examples/cds/client/cds_client.py` keeps the draft orders in memory, as an EHR would, and writes everything else to the FHIR server:

```python
def apply(self, action: dict) -> str:
    kind = action["type"]
    fhir = self.client.fhir_server
    if kind == "create":
        resource = action["resource"]
        if resource.get("status") == "draft":
            return f"drafted {resource['resourceType']}/{self.draft(resource)['id']}"
        r = requests.post(f"{fhir}/{resource['resourceType']}", json=resource, ...)
        ...
    if kind == "delete":
        resource_type, _, resource_id = action["resourceId"].partition("/")
        if resource_id in self.drafts:
            del self.drafts[resource_id]
            return f"removed draft {resource_id}"
        ...
```

Try it, with the service still running:

```bash
cd examples/cds/client
python3 ehr.py order cds-chen naproxen --accept 1 --sign
```

```text
Signing an order for naproxen for cds-chen ...

  [!!] Avoid naproxen 500 MG Oral Tablet: latest eGFR is 24, below 30
       CRITICAL from Riverside Clinic decision support (example) (service nsaid-kidney, card 1)
       The latest eGFR (24 mL/min/1.73 m², 2026-11-22) is below 30. NSAIDs can make kidney function worse; avoid them if you can.
       1. Replace with paracetamol (recommended)
       2. Remove naproxen 500 MG Oral Tablet
       Dismiss reasons: Specialist advised this medicine; Short course; benefit outweighs the risk; The eGFR result is out of date
  system action: created DetectedIssue/1023

  Accepted: Replace with paracetamol
    removed draft draft-4a19caa6
    drafted MedicationRequest/draft-bd2a30f5
  Feedback sent: 200

  Signed: MedicationRequest
```

The order that reached the FHIR server is the paracetamol, and the naproxen never did:

```bash
curl -s -H "Cache-Control: no-cache" "http://localhost:8080/fhir/MedicationRequest?subject=Patient/cds-chen" \
  | python3 -c "import json,sys; [print(e['resource']['status'], e['resource']['medicationCodeableConcept']['text']) for e in json.load(sys.stdin).get('entry', [])]"
```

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

The NSAID service sends one with its critical card, to record what it found:

```json
"systemActions": [
  {
    "type": "create",
    "description": "Record the detected issue",
    "resource": {
      "resourceType": "DetectedIssue",
      "status": "preliminary",
      "code": { "text": "NSAID ordered with eGFR below 30" },
      "severity": "high",
      "patient": { "reference": "Patient/cds-chen" },
      "identifiedDateTime": "2026-12-22T19:20:33.143Z",
      "detail": "eGFR 24 on 2026-11-22; naproxen 500 MG Oral Tablet ordered."
    }
  }
]
```

`DetectedIssue` is FHIR's resource for a clinical problem found with an action, such as a drug interaction or a contraindication. Saving one keeps a record in the chart that the issue was flagged, whatever the clinician then did.

The client decides whether to apply system actions at all, and which ones. A real EHR would apply them only for services it trusts to do so, and only for kinds of change it has agreed to, because nobody reviews them. Real uses include adding coverage information to a draft order (the Da Vinci prior authorisation work does this) and recording that a check was done. A system action should never change clinical care: no orders, no stopped medicines.

## Try it

1. `python3 ehr.py view cds-amina --accept 2` drafts amlodipine. Why does nothing reach the FHIR server?
2. `python3 ehr.py view cds-amina --accept 1` creates a `ServiceRequest`. Find it with `curl`. Then open the chart again: why does the card still appear? What would you change so that it does not, once a review is booked?
3. Add a third suggestion to the NSAID card, with `selectionBehavior` still `at-most-one`: "Reduce to naproxen 250 mg twice a day for three days". Which actions does it need?

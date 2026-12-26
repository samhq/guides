---
title: "Cards"
description: "Every field of a card and what the EHR does with it: summary, indicator, detail, source and topic, and the uuid that ties feedback to a card. With the blood pressure card in full."
sidebar:
  order: 7
  label: "7. Cards"
---

A service answers every call with an object holding a `cards` array, which may be empty. It may also hold `systemActions` ([Part 8](../suggestions-actions-and-links/#system-actions)). Nothing else is defined.

```json
{ "cards": [] }
```

An empty array is the most common answer of all, and the right one whenever the service has nothing worth saying.

## The fields

| Field | Required | What it is |
|---|---|---|
| `summary` | yes | One sentence, **under 140 characters**, for the clinician to take in at a glance. |
| `indicator` | yes | How urgent: `info`, `warning` or `critical`. |
| `source` | yes | Who is speaking: a `label`, and optionally a `url`, an `icon` and a `topic`. |
| `uuid` | no | An id for this card, which the client sends back with feedback. |
| `detail` | no | More text, in GitHub Flavored Markdown, shown when the clinician wants more. |
| `suggestions` | no | Changes the clinician can accept. [Part 8](../suggestions-actions-and-links/). |
| `selectionBehavior` | if `suggestions` | `at-most-one` or `any`. [Part 8](../suggestions-actions-and-links/#selection-behaviour). |
| `overrideReasons` | no | Reasons the clinician can pick when dismissing the card. [Part 9](../feedback-and-override-reasons/). |
| `links` | no | Links to a web page or a SMART app. [Part 8](../suggestions-actions-and-links/#links). |

## The blood pressure card

Call the blood pressure service for Asha, as in [Part 5](../hooks-and-context/#patient-view), and read the whole answer:

```bash
curl -s -X POST http://localhost:3300/cds-services/bp-follow-up \
  -H "Content-Type: application/json" -d @/tmp/cds/asha.json | python3 -m json.tool
```

The `uuid`s are new on every call, and the dates are relative to the day you ran `seed.py`:

<!-- check-output dir=examples/cds/service run='. ../pages/service.sh REQUIRE_AUTH=false; curl -s -X POST http://localhost:3300/cds-services/bp-follow-up -H "Content-Type: application/json" -d @/tmp/cds/asha.json | python3 -m json.tool' mask="[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" mask="\d{4}-\d{2}-\d{2}" -->
```json
{
    "cards": [
        {
            "uuid": "e95e1591-4900-431e-8369-1d8c6c20b685",
            "summary": "Blood pressure at or above 140/90 at the last two readings, with no treatment",
            "indicator": "warning",
            "detail": "The last two readings were **148/91** on 2026-12-15 and **152/94** on 2026-11-15. There is no active order for a blood pressure medicine.",
            "source": {
                "label": "Riverside Clinic decision support (example)",
                "url": "https://healthdataguides.com/cds-hooks/",
                "topic": {
                    "system": "http://example.org/fhir/CodeSystem/cds-topics",
                    "code": "hypertension-follow-up",
                    "display": "Hypertension follow-up"
                }
            },
            "suggestions": [
                {
                    "label": "Book a blood pressure review in two weeks",
                    "uuid": "242cb233-4291-44a0-ba7d-4f670bd538e8",
                    "isRecommended": true,
                    "actions": [
                        {
                            "type": "create",
                            "description": "Draft a blood pressure review order for you to sign",
                            "resource": {
                                "resourceType": "ServiceRequest",
                                "status": "draft",
                                "intent": "order",
                                "code": {
                                    "coding": [
                                        {
                                            "system": "http://snomed.info/sct",
                                            "code": "46973005",
                                            "display": "Blood pressure taking"
                                        }
                                    ]
                                },
                                "subject": {
                                    "reference": "Patient/cds-asha"
                                },
                                "occurrenceDateTime": "2027-01-08",
                                "requester": {
                                    "reference": "Practitioner/cds-dr-lee"
                                }
                            }
                        }
                    ]
                },
                {
                    "label": "Start amlodipine 5 mg once a day",
                    "uuid": "23e972e5-7e6b-4784-8c99-e0231f3b01f5",
                    "actions": [
                        {
                            "type": "create",
                            "description": "Draft an amlodipine order for you to review and sign",
                            "resource": {
                                "resourceType": "MedicationRequest",
                                "status": "draft",
                                "intent": "order",
                                "medicationCodeableConcept": {
                                    "coding": [
                                        {
                                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                                            "code": "197361",
                                            "display": "amlodipine 5 MG Oral Tablet"
                                        }
                                    ],
                                    "text": "amlodipine 5 MG Oral Tablet"
                                },
                                "subject": {
                                    "reference": "Patient/cds-asha"
                                },
                                "dosageInstruction": [
                                    {
                                        "text": "5 mg by mouth once a day"
                                    }
                                ],
                                "requester": {
                                    "reference": "Practitioner/cds-dr-lee"
                                }
                            }
                        }
                    ]
                }
            ],
            "selectionBehavior": "at-most-one",
            "overrideReasons": [
                {
                    "system": "http://example.org/fhir/CodeSystem/cds-override-reasons",
                    "code": "home-readings-normal",
                    "display": "Home readings are normal"
                },
                {
                    "system": "http://example.org/fhir/CodeSystem/cds-override-reasons",
                    "code": "already-addressed",
                    "display": "Already addressed at this visit"
                },
                {
                    "system": "http://example.org/fhir/CodeSystem/cds-override-reasons",
                    "code": "patient-declined",
                    "display": "Patient declined"
                }
            ],
            "links": [
                {
                    "label": "Hypertension in adults (NICE guideline NG136)",
                    "url": "https://www.nice.org.uk/guidance/ng136",
                    "type": "absolute"
                },
                {
                    "label": "Open the blood pressure app",
                    "url": "http://localhost:8000/launch",
                    "type": "smart",
                    "appContext": "{\"view\":\"blood-pressure\"}"
                }
            ]
        }
    ]
}
```

The rest of this part covers the fields every card has. Parts 8 and 9 cover the rest.

## summary

The `summary` is often all the clinician reads. Write it so that it can stand alone:

- **Say the finding and why it matters.** "Blood pressure at or above 140/90 at the last two readings, with no treatment" says what was found and why it is worth acting on. "Hypertension alert" says neither.
- **Keep it under 140 characters.** The limit is in the specification, and EHRs cut longer ones. The guide's card builder, in `examples/cds/service/cards.mjs`, refuses to build a card that breaks it, so the mistake shows up in tests rather than on a clinician's screen.
- **Put the numbers in, when they are the point.** "Avoid naproxen 500 MG Oral Tablet: latest eGFR is 24, below 30" gives the clinician the fact to judge for themselves.

## indicator

`info`, `warning` and `critical`, in increasing urgency. The EHR decides what each looks like, and many EHRs show a `critical` card in a way that interrupts the clinician: a dialog that must be answered before they can go on.

That makes `critical` expensive. If clinicians see it often, they learn to dismiss it without reading. Keep it for harm that is likely, serious and preventable right now. The guide uses it once, for an NSAID with an eGFR below 30. Kidney function between 30 and 60 is a `warning`, and the blood pressure follow-up is a `warning` too: important, but nothing bad happens in the next minute. [Part 11](../designing-safe-cards/) has more.

A client that shows several cards usually puts the most urgent first.

## detail

`detail` is Markdown, shown when the clinician opens the card. Give the evidence and what to do: the readings and their dates, the threshold, what the guideline says. Keep it short; the clinician has a patient in front of them.

Write Markdown that degrades well. Some EHRs show it as plain text, so `**148/91**` should still read well with the asterisks showing. Avoid tables and images.

## source

`source.label` names who is speaking, and clinicians use it to decide how much to trust the card. Name the organisation and the service, not just the software.

The optional fields:

- `url`: a page about the source, such as how the rules were chosen and who reviews them. It is not for the card's content; that belongs in `links`.
- `icon`: the absolute URL of a 100 by 100 pixel PNG, for the EHR to show beside the card.
- `topic`: a code that says what the card is about. CDS Hooks 2.0 added it so that EHRs and analysts can group cards: for example, to show all medication safety cards together, or to count how often each topic is overridden. Use a code system you control, as the guide does, until a shared one exists for your purpose.

## uuid

`uuid` is optional in the specification, but give every card one. The client sends it back with feedback, and it is the only way to tie a clinician's response to the card you sent. The guide's service makes a new random UUID for every card, and remembers it (with the card's suggestions and override reasons) so that it can check feedback in [Part 9](../feedback-and-override-reasons/).

## Building cards in code

The guide's service builds every card with one function, in `cards.mjs`:

```js
export function card({ summary, indicator, detail, topic, suggestions, selectionBehavior, overrideReasons, links }) {
  if (summary.length >= 140) throw new Error(`Card summary is ${summary.length} characters; keep it under 140`);
  if (!["info", "warning", "critical"].includes(indicator)) throw new Error(`Bad indicator ${indicator}`);
  return {
    uuid: randomUUID(),
    summary,
    indicator,
    ...(detail && { detail }),
    source: { ...SOURCE, ...(topic && { topic }) },
    ...(suggestions?.length && { suggestions, selectionBehavior: selectionBehavior ?? "at-most-one" }),
    ...(overrideReasons?.length && { overrideReasons }),
    ...(links?.length && { links }),
  };
}
```

A builder like this keeps the rules of the specification in one place: every card gets a `uuid` and the same `source`, and a card with suggestions always gets a `selectionBehavior`. Optional fields are left out when empty rather than sent as empty arrays.

## Things to try

1. Send Asha's request and count the summary's characters: pipe it through `python3 -c "import json,sys; c=json.load(sys.stdin)['cards'][0]; print(len(c['summary']))"`.

   <details><summary>What you should see</summary>

   77, well under the 140 the specification asks for.

   </details>

2. In `services/bp-follow-up.mjs`, lengthen the summary past 140 characters and run `npm test` in `examples/cds/service`. Afterwards, still in `examples/cds/service`, undo the change with `git checkout services/bp-follow-up.mjs`.

   <details><summary>What you should see</summary>

   Every test that builds the blood pressure card fails with `Card summary is 143 characters; keep it under 140` (the number depends on your text). The `card()` builder in `cards.mjs` refuses it, so a too-long summary cannot leave the service at all. Left in place, the change would also break the later parts' labs.

   </details>

3. Why does each card carry a `uuid`, when the response already says which service sent it?

   <details><summary>What you should see</summary>

   Feedback names the card by its `uuid` ([Part 9](../feedback-and-override-reasons/)), and one response can hold several cards. Without it, the service could not tell which card a clinician accepted or dismissed.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

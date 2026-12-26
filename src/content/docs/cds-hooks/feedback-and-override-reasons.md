---
title: "Feedback and override reasons"
description: "How the client reports what happened to each card, how override reasons say why a card was dismissed, how the service checks and stores feedback without patient data, and what to measure."
sidebar:
  order: 9
  label: "9. Feedback and override reasons"
---

A service that cannot see what happens to its cards cannot tell whether it helps. CDS Hooks 2.0 added **feedback**: after the clinician deals with a card, the client tells the service whether a suggestion was accepted, or the card dismissed, and why.

## Override reasons

A card can list the reasons a clinician may give for dismissing it, as FHIR `Coding`s. Each must have a `display`, the text the clinician sees:

```json
"overrideReasons": [
  { "system": "http://example.org/fhir/CodeSystem/cds-override-reasons", "code": "home-readings-normal", "display": "Home readings are normal" },
  { "system": "http://example.org/fhir/CodeSystem/cds-override-reasons", "code": "already-addressed", "display": "Already addressed at this visit" },
  { "system": "http://example.org/fhir/CodeSystem/cds-override-reasons", "code": "patient-declined", "display": "Patient declined" }
]
```

Good reasons are the ones you would act on. "Home readings are normal" tells the service's owners that clinic readings alone may not be enough to fire the rule. "Patient declined" says the rule was right and the patient chose otherwise. "Not relevant", with nothing else, tells you nothing.

Keep the list short, three or four, so the clinician can pick one in a second. The CDS Hooks 3.0 ballot adds an example value set and code system of common override reasons that services can share.

## The feedback request

The client posts to the service's own URL with `/feedback` on the end:

```text
POST {baseUrl}/cds-services/{id}/feedback
```

The body holds a `feedback` array, one item per card:

| Field | Required | What it is |
|---|---|---|
| `card` | yes | The card's `uuid`. |
| `outcome` | yes | `accepted` or `overridden`. |
| `acceptedSuggestions` | if accepted | The suggestions accepted, each as `{ "id": "<the suggestion's uuid>" }`. |
| `overrideReason` | no | `reason`, one of the card's override reasons, and `userComment`, free text. |
| `outcomeTimestamp` | yes | When the clinician acted: an ISO 8601 date and time in UTC. |

Accepting the paracetamol suggestion sends:

```json
{
  "feedback": [
    {
      "card": "1cb79f73-79ab-45f2-9504-3858f7367071",
      "outcome": "accepted",
      "acceptedSuggestions": [{ "id": "4c059f63-9957-4658-a934-0ab656c01c71" }],
      "outcomeTimestamp": "2026-12-22T19:14:12+00:00"
    }
  ]
}
```

Dismissing a card with a reason and a comment sends:

```json
{
  "feedback": [
    {
      "card": "f2770b77-d2f3-4a71-abff-ed4b4d307220",
      "outcome": "overridden",
      "overrideReason": {
        "reason": { "system": "http://example.org/fhir/CodeSystem/cds-override-reasons", "code": "short-course", "display": "Short course; benefit outweighs the risk" },
        "userComment": "Three days only"
      },
      "outcomeTimestamp": "2026-12-22T19:14:12+00:00"
    }
  ]
}
```

The service answers 200 with an empty body. Feedback is signed with a token like any other call, with the feedback URL as its audience ([Part 10](../security/)).

A card the clinician never acts on, because they closed the chart, produces no feedback. That silence is information too: compare the number of cards sent with the number of feedback items.

## See it work

Run `seed.py` first: it empties the feedback log, so you see only these two lines. Then dismiss Dara's card with a reason, accept Asha's first suggestion, and read the log. From the root of the repository:

```bash
cd examples/cds/client
python3 seed.py
python3 ehr.py order cds-dara naproxen --dismiss short-course
python3 ehr.py view cds-asha --accept 1
cat ../service/feedback.jsonl
```

The last two lines are the log; the ids and times are new on every run:

<!-- check-output dir=examples/cds/client run='. ../pages/service.sh REQUIRE_AUTH=false; python3 seed.py; python3 ehr.py order cds-dara naproxen --dismiss short-course; python3 ehr.py view cds-asha --accept 1; cat ../service/feedback.jsonl' mask="[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" mask="\d{4}-\d{2}-\d{2}T[0-9:]+\+00:00" -->
```json
...
{"service":"nsaid-kidney","client":"http://localhost:8093","card":"51fae2a5-518a-4ccd-8106-832c3c20127a","outcome":"overridden","acceptedSuggestions":[],"overrideReason":"short-course","comment":false,"at":"2026-12-25T18:35:00+00:00"}
{"service":"bp-follow-up","client":"http://localhost:8093","card":"c3bb75b8-0bc9-473c-8726-ead717a66666","outcome":"accepted","acceptedSuggestions":["96c14eda-2991-406d-8abe-19634d2824d9"],"overrideReason":null,"comment":false,"at":"2026-12-25T18:35:01+00:00"}
```

## Checking feedback

The service checks feedback before storing it, because bad data here gives wrong answers later. In `server.mjs`, it remembers every card it sends, with its suggestions and override reasons, and refuses feedback that does not match:

```js
for (const item of body.feedback) {
  if (!item || typeof item !== "object") throw new BadRequest("Each feedback item must be an object");
  const card = issued.get(item.card);
  // Only the client the card was sent to may report on it.
  if (!card || card.service !== service.definition.id || card.iss !== client.iss) throw new BadRequest(`Unknown card ${item.card}`);
  // Checked, not stored as sent: the log must hold a time here, never whatever the client put in.
  if (!isUtcInstant(item.outcomeTimestamp)) throw new BadRequest("outcomeTimestamp is required, as a date and time in UTC");
  if (item.outcome === "accepted") {
    if (!item.acceptedSuggestions?.length) throw new BadRequest("acceptedSuggestions is required when accepted");
    for (const s of item.acceptedSuggestions) if (!card.suggestions.has(s.id)) throw new BadRequest(`Unknown suggestion ${s.id}`);
  } else if (item.outcome === "overridden") {
    // A reason is one of the card's own: the same code from the same code system.
    const reason = item.overrideReason?.reason;
    if (reason && !card.reasons.some((r) => r.code === reason.code && r.system === reason.system)) {
      throw new BadRequest(`Unknown override reason ${reason.system}|${reason.code}`);
    }
  } else {
    throw new BadRequest(`outcome must be accepted or overridden, not ${item.outcome}`);
  }
}
```

`isUtcInstant` accepts only a date and time in UTC, such as `2026-12-18T09:00:00Z` or `...+00:00`: anything else, a date without a time, another time zone or an object, would otherwise go into the log as it came. It keeps the cards in memory, for a day, and forgets older ones so the list does not grow for ever; feedback for a card sent before the service restarted, or more than a day ago, is refused. It also checks that the feedback comes from the client the card was sent to, so one trusted client cannot report on another's cards. A production service would keep the cards in a shared database, for as long as feedback may arrive.

## Keep ids, not patients

Feedback is for measuring the service, not a second copy of the record. The guide's service stores only ids, codes and times: which card, which suggestion, which reason, when. It does not store the patient's id, the card's text or the clinician's comment, only whether there was a comment:

```js
appendFileSync(FEEDBACK_LOG, JSON.stringify({
  service: service.definition.id, client: client.iss, card: item.card, outcome: item.outcome,
  acceptedSuggestions: item.acceptedSuggestions?.map((s) => s.id) ?? [],
  overrideReason: item.overrideReason?.reason?.code ?? null,
  comment: Boolean(item.overrideReason?.userComment),
  at: item.outcomeTimestamp,
}) + "\n");
```

Free-text comments are the most useful feedback and the most dangerous to keep: clinicians write patient details in them. If you keep them, treat the store as patient data, with the access controls, retention limits and agreements that requires. The [analytics and privacy guide](../../analytics/privacy-principles/) covers this.

## What to measure

With feedback and a count of cards sent, the service's owners can answer the questions that decide whether a rule stays:

- **Acceptance rate**: of the cards sent, how many led to an accepted suggestion? A low rate means the suggestions are wrong, or the card fires when it should not.
- **Override reasons**: which reasons come up most? A reason that dominates often points at a fix to the rule.
- **Silence**: how many cards got no feedback at all? Many silent cards means clinicians are not reading them.
- **By topic and by site**: a rule that works in one clinic and is ignored in another may be fitting one way of working.

Look at these regularly with the clinicians who receive the cards. [Part 11](../designing-safe-cards/#watch-it-after-launch) returns to this.

## Things to try

1. Dismiss Dara's card with a reason the card does not offer: `python3 ehr.py order cds-dara naproxen --dismiss made-up`.

   <details><summary>What you should see</summary>

   `made-up is not one of this card's reasons`: the client refuses before sending anything. If a client sent it anyway, the service would answer 400 (`Unknown override reason`), as the end-to-end check tries.

   </details>

2. Count the overrides in the log by reason, with Python: `python3 -c "import json,collections; print(collections.Counter(json.loads(l)['overrideReason'] for l in open('../service/feedback.jsonl')))"`.

   <details><summary>What you should see</summary>

   After the run above: `Counter({'short-course': 1, None: 1})`. `None` is the accepted card, which has no override reason. Count by service as well when there is more than one.

   </details>

3. Why does the feedback log keep the card's id but not the patient's?

   <details><summary>What you should see</summary>

   To measure the service, you need to know what happened to its cards, not who they were about. Keeping patient ids would turn the log into another copy of the health record, with all the protection that needs ([Keep ids, not patients](#keep-ids-not-patients)).

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- HL7, [CDS Hooks 3.0.0-ballot](https://cds-hooks.hl7.org/2026Jan/en/changes.html) ("R3 Normative Ballot", generated 15 December 2025), its change log, checked 26 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

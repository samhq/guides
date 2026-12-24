---
title: "In production"
description: "What changes when the district is a country: choosing a client registry, running OpenHIM reliably, merges and unmerges in the shared record, facilities that go offline, governance of identity, testing facility systems, and rolling out one workflow at a time."
sidebar:
  order: 18
  label: "18. In production"
---

The Northbrook exchange runs on one computer, for 2,000 people and four facilities, and resets with one command. A national exchange serves millions of people and hundreds of facilities, runs for years, and cannot be reset. The ideas are the same; this part covers what changes.

## Choosing a client registry

The client registry is the hardest component to replace later, because everything else stores its IDs. When choosing one, test these on your own data, not on a demonstration:

| Question | Why it matters |
|---|---|
| How is matching configured, and can you measure it? | Your names, your birth-date habits, your identifiers. Ask for precision and recall on a reviewed sample of your records, as in [Part 6](../patient-identity/). |
| Does it weigh evidence, or only check rules? | HAPI's rules check boxes ([Part 9](../the-client-registry/)). Purpose-built registries such as OpenCR and SanteMPI offer more configurable matching; check exactly how each scores and thresholds. Weighing evidence usually leaves fewer cases for review at the same precision. |
| What does the steward get? | A work queue, side-by-side comparison, a reason for each score, merge and unmerge, an audit of every decision. Stewards will spend their working days in it. |
| How are merges and unmerges told to others? | Facilities and the shared record hold EUIDs. PMIR-style notifications, or at least a feed of changes. |
| Standards | PIXm, PDQm, and ideally PMIR, so facility systems do not need custom code. |
| Scale and speed | Matching time per registration at your expected size, and how candidate searches behave with common names. |
| Who supports it, and for how long? | A national registry runs for decades. |

HAPI's MDM was right for this guide: small, readable, a FHIR server you already know. For a national registry, evaluate it against the purpose-built ones.

## Running OpenHIM reliably

- **More than one of everything.** Run several OpenHIM core instances behind a load balancer, and MongoDB as a replica set. The mediator is stateless ([Part 5](../mediators/)), so run several copies of it too.
- **The log grows.** Every transaction is stored, with bodies if the channel keeps them. Decide retention per channel, let OpenHIM remove old bodies, and archive or delete old transactions. Size MongoDB's disk for the retention you chose, not for the first month.
- **Watch it.** OpenHIM's metrics give each channel's volume, errors and response times; alerts email or text when failures pass a threshold; the console shows mediators that stopped sending heartbeats. Watch certificate expiry dates as well: an expired certificate stops every facility at once.
- **Upgrades.** Test each new version of OpenHIM, the FHIR servers and the mediator against the same checks as `run.py`, on a copy of production configuration, before upgrading.

## Merges, unmerges and the shared record

In this guide the shared record stores `Patient/<EUID>` in every clinical resource ([Part 11](../the-shared-health-record/)). When the steward merges two golden records, one EUID becomes a `REDIRECT` to the other, and the clinical records under the old EUID are now under a person who no longer exists. Two common answers:

- **Rewrite on merge.** A job watches the client registry's merges and moves the affected resources in the shared record to the surviving EUID (and copies the person's new details to its Patient). Reads stay simple. An unmerge needs the reverse, which means knowing which resources came from which source record: one reason to keep the source facility's identifier on every resource, as the source tag does here.
- **Resolve at read time.** The shared record keeps references to the facility's own patient record, and the mediator collects all of a person's source records when reading. Merges and unmerges then need no data changes, at the cost of more work on every read.

Either way, a merge is a clinical safety event when it is wrong: someone's results appear on another person's chart. Unmerging must be possible, tested, and fast.

## Facilities that go offline

Clinics lose connectivity, and some work for days without it. Facility systems need to keep working offline and send their records when the connection returns: **store and forward**. The exchange's part is to make that safe:

- Every write is **idempotent**, so a record sent twice (because the first answer was lost) is stored once: conditional creates on the record's own identifier, as in this guide.
- **Order is not guaranteed.** A result may arrive before the patient's registration. The exchange can refuse (`409`, try later, as the mediator does for identities under review) or accept and resolve later.
- The facility needs a way to know what was accepted: the response to each request, or a search afterwards.

## Governance

Most of what makes an exchange work is not software:

- **Who owns each registry**, who may change it, and how disputes are settled ("that is not my record").
- **The legal basis** for sharing, the policy on consent, and the rules for sensitive categories, set by law and by the ministry, and written into the mediator's rules rather than invented by engineers ([Part 16](../consent/)).
- **Data protection**: a record of what is processed and why, an assessment of the risks, agreements with every facility and supplier, retention periods, and how patients exercise their rights to see and correct their records and to see who accessed them.
- **Terminology**: which code systems and value sets facilities must use, who maintains them, and the terminology service that serves them (the [terminologies guide](../../terminology/)).
- **Support**: who facilities call when something fails, and the transaction log that lets that person see what happened.

## Testing facility systems

Every facility's software must talk to the exchange correctly before it goes live. A national exchange usually runs a **test environment** with synthetic patients (generated as in this guide), publishes the exact profiles and examples facility systems must follow, and tests each system before connecting it: automated checks like `run.py` for each workflow, plus a review of its error handling. IHE's Connectathons, where vendors test against each other, and its test tools follow the same idea at international scale.

## Rolling out

An exchange that tries to do everything on day one usually does nothing well. A common order:

1. **One workflow that people need now**, with few systems: often laboratory results back to the clinics that ordered them ([Part 14](../orders-and-referrals/)). It needs only the facility registry, a little patient identity, and the laboratory.
2. **The client registry**, once enough systems send registrations to make matching worth it, with stewards trained before go-live.
3. **The shared record and patient summaries**, once identity is reliable, starting with the few things every clinician needs: problems, medicines, allergies.
4. **Documents, referrals, notifications, consent**, as the uses appear.

Measure each step: transactions per day, failures, time to settle a doubtful identity, how often clinicians open a summary. Those numbers decide the next step better than any architecture diagram.

This is the end of the guide's parts. The reference pages follow: a [cheat sheet](../cheat-sheet/), a [glossary](../glossary/), [where to learn more](../where-to-learn-more/), and the [sources](../sources/) for every claim.

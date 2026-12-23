---
title: "Designing safe, useful cards"
description: "Why most alerts are ignored, the five rights of decision support, how to decide when a card should appear and how loud it should be, failing safely, governance, the regulations to know about, and how to watch a service once it is live."
sidebar:
  order: 11
  label: "11. Designing safe cards"
---

[Part 10](../security/) was about one kind of safety: that the right parties are talking. This part is about the other kind: that what the service says helps the patient. A protocol-perfect service can still do harm, by being wrong, by being ignored, or by being so noisy that it hides the card that matters.

## Most alerts are ignored

Decision support has a long record of failing in one particular way. A 2006 review of 17 studies found that clinicians overrode drug safety alerts in **49% to 96%** of cases, and many later studies have found the same. Much of that overriding is justified: the alert was wrong for that patient, or the clinician already knew. But the effect is **alert fatigue**. A clinician who has dismissed fifty useless alerts this week dismisses the fifty-first without reading it, even when it is the one that matters.

Every card a service sends spends some of the clinician's attention, and attention is shared with every other service and every other alert in the EHR. A card that fires when it should not is not harmless: it makes the next card less likely to be read.

## The five rights

A widely used framework from the decision support literature says an intervention works when it delivers:

| The right... | Meaning | For a CDS Hooks service |
|---|---|---|
| the **right information** | evidence-based, and enough to act on | the rule follows a guideline; the card says what was found and what to do |
| to the **right person** | whoever can act | the right hook, and the client shows it to the right role |
| in the **right format** | a card, an order set, a dashboard | is a card even the right tool? |
| through the **right channel** | the EHR, a patient portal, a phone | the client decides where cards appear |
| at the **right time** in the workflow | when the decision is being made | the hook: [Part 5](../hooks-and-context/#choosing-the-hook) |

The format question is the one most often skipped. Many problems are better solved without an interruptive card: a default in an order set, a column in a patient list, a monthly report of patients overdue for a test. CDS Hooks is the right tool when the information matters *at this moment, for this patient*, and the clinician would not otherwise have it.

## When should the card appear?

Write down the rule's exact conditions, and then ask, for each one, "what happens if this is wrong?"

- **Fire only when there is something to do.** The blood pressure rule does not fire for Ben, whose readings are high but who is already on treatment: he is being looked after. It does not fire for Eli, who has one high reading: one reading is not a diagnosis.
- **Use recent, trustworthy data.** Both rules ignore results older than a year, and readings entered in error. The NSAID card shows the eGFR's date, so the clinician can judge whether it is out of date, and offers "the eGFR result is out of date" as a reason to dismiss it.
- **Do not repeat yourself.** The blood pressure card appears every time Amina's chart is opened, until something changes. That is a weakness of the example: [Part 8](../suggestions-actions-and-links/#try-it) asks how to stop it once a review is booked. Real services suppress a card for a while after it was dismissed, or after its suggestion was accepted.
- **Count before you launch.** Run the rule over a copy of last month's data. If it would fire for a quarter of all patients, it is not decision support, it is noise.

## How loud?

Match the indicator to the harm, and keep `critical` rare ([Part 7](../cards/#indicator)). The guide's NSAID rule has two levels for exactly this reason. An eGFR below 30 with an NSAID is a real risk of harm, worth stopping the signing for. Between 30 and 60, the risk is smaller and the clinician may have good reasons: a warning they can read and move past is enough.

## Make the right thing the easy thing

- **Offer the alternative, not just the warning.** "Replace with paracetamol" turns "you cannot do that" into "do this instead", in one click.
- **Draft, do not decide.** Suggestions create draft orders that the clinician signs ([Part 8](../suggestions-actions-and-links/#actions)). The clinician stays responsible, and stays in charge.
- **Show the basis.** The card's detail gives the numbers, dates and thresholds, and a link to the guideline. A clinician who can see *why* can catch the cases where the rule is wrong, and is more likely to trust it when it is right.
- **Make dismissing easy, and informative.** A short list of override reasons ([Part 9](../feedback-and-override-reasons/)) costs the clinician one click and tells you what to fix.

## Fail safely

A CDS service is called in the middle of clinical work. When it fails, the work must go on.

- **The client must not wait forever.** The specification asks services to answer in about 500 milliseconds. Clients set a timeout and carry on without the cards if it passes. The guide's client calls each service separately, and one failing does not stop the others.
- **No card is not the same as "all clear".** Clinicians should never be taught that silence means safety. If a service is down, the EHR cannot show that a check was missed. That is a reason to keep the most important safety checks in more than one place.
- **When unsure, say nothing, or say less.** A service that cannot get the data it needs answers 412 rather than guessing ([Part 6](../prefetch/)). A rule missing a value returns no card rather than a card based on half the facts.
- **Log for operations, not for surveillance.** Log ids, counts and timings, so you can see failures and slow calls; never tokens, and no more patient data than you need.

## Governance

A rule that reaches clinicians' screens is a clinical intervention. Treat it like one:

- **Clinical ownership.** Every rule has a named clinician who answers for its content, and a review date.
- **A record of the evidence.** Which guideline, which version, and what the rule leaves out. The `source.url` of a card can point at this.
- **Change control.** A change to the rule is reviewed, tested ([Part 14](../testing-a-service/)), and released with a version ([Part 17](../in-production/#versions)).
- **A way to switch it off.** Fast, and without a release, for the day a rule turns out to be wrong.

Hospitals usually have a committee for this, often the same one that looks after order sets and the drug formulary. A service sold to many hospitals needs its own process too, and each hospital will still want to review it.

## Regulation

Decision support software can be a medical device. Whether a particular service is one depends on what it does and where it is used, and this guide cannot tell you. Two starting points:

- In the **United States**, the 21st Century Cures Act excludes some clinical decision support software from the definition of a device, if it meets four criteria. One of them is that the clinician can independently review the basis of the recommendation, which is one more reason to show it. The FDA's guidance on how it reads those criteria was revised in January 2026.
- In the **European Union and the United Kingdom**, software intended to support diagnosis or treatment decisions can fall under medical device regulation, where risk classes decide what is required.

If you build a service for real patients, find out early which rules apply to it, and get advice.

## Watch it after launch

A service that worked in testing can still fail in practice. Watch, from the start:

- **How often it fires**, per day and per clinic, against what you expected.
- **What happens to its cards**: accepted, overridden, or ignored ([Part 9](../feedback-and-override-reasons/#what-to-measure)).
- **The override reasons**, and the comments if you keep them.
- **Whether the outcome changes.** The point of the blood pressure rule is fewer patients with untreated high blood pressure. Count that, not cards.
- **How fast it answers**, and how often it fails.

Then act on what you find: tighten a rule that fires too often, fix a suggestion nobody takes, retire a rule that does not change anything. Removing a card that does not help is one of the most useful things a decision support team can do.

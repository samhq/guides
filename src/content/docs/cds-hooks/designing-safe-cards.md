---
title: "Designing safe, useful cards"
description: "Why most alerts are ignored, the five rights of decision support, when a card should appear and how loud, failing safely, governance, regulation, and watching a live service."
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
| in the **right format** | a card, an order set (a ready-made group of orders for one situation), a dashboard | is a card even the right tool? |
| through the **right channel** | the EHR, a patient portal, a phone | the client decides where cards appear |
| at the **right time** in the workflow | when the decision is being made | the hook: [Part 5](../hooks-and-context/#choosing-the-hook) |

The format question is the one most often skipped. Many problems are better solved without an interruptive card: a default in an order set, a column in a patient list, a monthly report of patients overdue for a test. CDS Hooks is the right tool when the information matters *at this moment, for this patient*, and the clinician would not otherwise have it.

## When should the card appear?

Write down the rule's exact conditions, and then ask, for each one, "what happens if this is wrong?"

- **Fire only when there is something to do.** The blood pressure rule does not fire for Ben, whose readings are high but who is already on treatment: he is being looked after. It does not fire for Eli, who has one high reading: one reading is not a diagnosis.
- **Use recent, trustworthy data.** Both rules ignore results older than a year, and readings entered in error. The NSAID card shows the eGFR's date, so the clinician can judge whether it is out of date, and offers "the eGFR result is out of date" as a reason to dismiss it.
- **Do not repeat yourself.** The blood pressure card appears every time Asha's chart is opened, until something changes. That is a weakness of the example: [Part 8](../suggestions-actions-and-links/#things-to-try) asks how to stop it once a review is booked. Real services suppress a card for a while after it was dismissed, or after its suggestion was accepted. Two ways to do it without the service keeping patient data:
  - **Read the answer from the record.** If accepting the card creates something (a review order, a note), the rule can look for it and stay quiet while it exists. This keeps the state in the EHR, where it belongs, and is the approach to prefer.
  - **Keep a short-lived note keyed on ids.** For a dismissal, which leaves nothing in the record, the service can store the service id, a hash of the patient id and the card's topic, with an expiry date, in a store shared by its instances, and check it before answering. Hash the patient id with a key, as the [analytics guide](../../analytics/de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt) explains, so the store holds nothing that identifies anyone.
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
- **A model's score is not a finding.** A card that shows a prediction model's output says so, uses the `info` indicator, avoids false precision ("over 95%", not "99.9%") and names the model and its version. The analytics guide's [machine learning part](../../analytics/machine-learning/#9-getting-a-prediction-to-a-clinician) builds such a card and the model card behind it.
- **Know which data your rule can see.** A rule that looks for medicine orders by code can miss an order that names its medicine by reference to a `Medication` resource. The translator the guide uses matches such an order only when the `Medication` is in the data under the id the reference ends with: not when it is contained, missing or named with a version, and a full URL on another server is matched by that id alone. A missed order means the blood pressure rule warns about a treated patient, and the NSAID rule stays silent. So the service first finds the `Medication` the reference names (contained, in the prefetch, or read from `fhirServer`) and copies its code into the order, so the rules see a medicine only by an inline code; when it cannot find the `Medication`, it adds an `info` card saying the medicine was not checked instead of staying silent ([Part 6](../prefetch/#medicines-in-real-records)). Test patient Fay's order uses a reference.
- **Log for operations, not for surveillance.** Log ids, counts and timings, so you can see failures and slow calls; never tokens, and no more patient data than you need.

## Governance

A rule that reaches clinicians' screens is a clinical intervention. Treat it like one. (Governance of the data itself, who may use which records and for what, is in the analytics guide's [privacy principles](../../analytics/privacy-principles/#governance) and, for an exchange, the HIE guide's [in production](../../hie/in-production/#governance) part.)

- **Clinical ownership.** Every rule has a named clinician who answers for its content, and a review date.
- **A record of the evidence.** Which guideline, which version, and what the rule leaves out. The `source.url` of a card can point at this.
- **Change control.** A change to the rule is reviewed, tested ([Part 14](../testing-a-service/)), and released with a version ([Part 17](../in-production/#versions)).
- **A way to switch it off.** Fast, and without a release, for the day a rule turns out to be wrong.

Hospitals usually have a committee for this, often the same one that looks after order sets and the drug formulary (the list of medicines the hospital stocks and recommends). A service sold to many hospitals needs its own process too, and each hospital will still want to review it.

## When the reader is a patient

`userId` can be a `Patient` or a `RelatedPerson`, when a patient or someone acting for them opens their own record in a portal. Then the reader of a card is not a clinician, and much of this part changes. Write the summary and detail in plain words, without abbreviations or doses. Do not offer suggestions that create orders; link to booking or to information instead. Think about what a card says to someone reading alone, at home, at night: "Your kidney function is below 30" needs a next step and a way to ask someone. A service that was designed for clinicians should check `userId` and answer patients with different cards, or none. (The FDA's 2026 guidance, below, covers only software for health care professionals.)

## Regulation

Decision support software can be a medical device. Whether a particular service is one depends on what it does and where it is used, and this guide cannot tell you. This is not legal advice. Three starting points, checked in December 2026:

- In the **United States**, the 21st Century Cures Act excludes some clinical decision support software from the definition of a device, if it meets four criteria. One of them is that the clinician can independently review the basis of the recommendation, which is one more reason to show it. The FDA's guidance on how it reads those criteria was revised on 6 January 2026. One change bears directly on card design: the FDA now says it will use enforcement discretion for software that gives a single recommendation, where only one recommendation is clinically appropriate and the other criteria are met. A card with one suggestion is no longer, by that fact alone, a sign of a regulated device; whether only one recommendation is "clinically appropriate" is a judgement the guidance leaves open.
- In the **European Union**, Regulation (EU) 2017/745 on medical devices (2017) covers software intended for a medical purpose. Under Rule 11 of its Annex VIII, software that provides information used to take decisions for diagnosis or therapy is in class IIa, or in class IIb or III if such a decision could cause a serious deterioration of health, surgery, death or irreversible harm. The class decides what the maker must do before the software may be used.
- In the **United Kingdom**, the Medical Devices Regulations 2002 (SI 2002/618) set the rules, including how general medical devices are classified.

If you build a service for real patients, find out early which rules apply to it, and get advice.

## Watch it after launch

A service that worked in testing can still fail in practice. Watch, from the start:

- **How often it fires**, per day and per clinic, against what you expected.
- **What happens to its cards**: accepted, overridden, or ignored ([Part 9](../feedback-and-override-reasons/#what-to-measure)).
- **The override reasons**, and the comments if you keep them.
- **Whether the outcome changes.** The point of the blood pressure rule is fewer patients with untreated high blood pressure. Count that, not cards.
- **How fast it answers**, and how often it fails.

Then act on what you find: tighten a rule that fires too often, fix a suggestion nobody takes, retire a rule that does not change anything. Removing a card that does not help is one of the most useful things a decision support team can do.

## Things to try

1. Open each of the six patients' charts with `ehr.py view` (with the service started with `PLANDEFINITION=on`). How many get a card, and why only those?

   <details><summary>What you should see</summary>

   Only Asha, with two cards, one from each blood pressure service. Ben and Fay are treated, and Chen, Dara and Eli have only one recent reading. A rule that fires for one patient in six on this data could fire far more often in a real clinic: count before launch.

   </details>

2. Of the NSAID card's three override reasons, which would you watch first after launch, and why?

   <details><summary>What you should see</summary>

   `egfr-out-of-date` ("The eGFR result is out of date"). If clinicians pick it often, the rule's one-year window is too long, or results are not reaching the record: it points at a fault in the rule or the data, which the service's owners can fix. The other two record clinical judgement.

   </details>

3. Rewrite the NSAID card's critical summary for a patient reading their own record in a portal.

   <details><summary>What you should see</summary>

   Something like "Your kidney test suggests this medicine may not be safe for you. Please talk to your doctor before taking it.": plain words, no eGFR number or drug class, a next step, and no suggestion that creates an order ([When the reader is a patient](#when-the-reader-is-a-patient)). There is no single right answer; check yours has those four things.

   </details>

## Sources

- van der Sijs H, Aarts J, Vulto A, Berg M. *Overriding of drug safety alerts in computerized physician order entry.* J Am Med Inform Assoc 2006;13(2):138–147 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/16357358/)).
- Osheroff JA, Teich JM, Levick D, et al. *Improving Outcomes with Clinical Decision Support: An Implementer's Guide.* 2nd edition, HIMSS, 2012.
- Bates DW, Kuperman GJ, Wang S, et al. *Ten commandments for effective clinical decision support.* J Am Med Inform Assoc 2003;10(6):523–530.
- Regulation (EU) 2017/745 of 5 April 2017 on medical devices, [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32017R0745), Annex VIII, Rule 11; and [The Medical Devices Regulations 2002](https://www.legislation.gov.uk/uksi/2002/618/contents) (SI 2002/618), legislation.gov.uk; both checked 26 December 2026.
- US FDA, [*Clinical Decision Support Software*](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software), 6 January 2026; Covington, [5 key takeaways from FDA's revised CDS software guidance](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance), January 2026, on the single-recommendation enforcement discretion.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

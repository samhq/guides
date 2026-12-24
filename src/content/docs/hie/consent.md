---
title: "Consent"
description: "Enforce patients' consent at the exchange: a default policy, a FHIR Consent that widens and narrows it, sensitive records labelled PSY, summaries with withheld sections, breaking the glass with an AuditEvent, and a mediator setting changed from OpenHIM."
sidebar:
  order: 16
  label: "16. Consent"
---

The shared record makes a patient's history visible to every facility that treats them. Usually that is what the patient wants. Sometimes it is not: a mental-health diagnosis they want kept to the clinic they trust, a facility they do not want to see anything. An exchange needs a policy for what is shared by default, a way for each patient to change it, and a way through it in an emergency.

FHIR's **Consent** resource records the patient's choices, and FHIR [Part 30](../../fhir/consent-and-provenance/) explains it in detail. What FHIR does not do is enforce it: a FHIR server stores a Consent and goes on answering every search. Enforcement belongs to whoever answers requests on the server's behalf, and in this exchange that is the mediator, in `consent.py`.

## The exchange's default policy

Before a patient has said anything, the Northbrook exchange applies a policy:

1. **A facility always sees what it wrote itself.** The source tag from [Part 11](../the-shared-health-record/) says who that is.
2. **The directory and demographics are shared.** Organisations, locations, services and patients' details are there to be found.
3. **A record must name its patient to be shared.** The mediator looks for the patient in `subject`, `patient`, `for` (a Task), `beneficiary`, `securityContext` (a Binary, such as a document's PDF) and an AuditEvent's entities. A record whose patient it cannot find, someone else's Subscription, and someone else's Consent are shown only to the facility that wrote them. Failing closed matters here: a rule that only looked at `subject` would hand every Task and every document to anyone who asked.
4. **Everything else is shared for care, except sensitive records.** A record is sensitive if it carries one of these security labels from HL7's ActCode system: `PSY` (psychiatry disorder information), `HIV` (HIV/AIDS information), `ETH` (substance abuse information) or `SUD` (substance use disorder information). Sensitive records from other facilities are shared only if the patient's Consent allows it.

The labels go in `meta.security`, and the facility that writes the record sets them:

```python
"meta": {"security": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY",
                       "display": "psychiatry disorder information sensitivity"}]}
```

Real policies are set by law and by the ministry, not by engineers, and they differ a lot between countries: some share by default and let patients opt out ("opt-out"), others share nothing without agreement ("opt-in"); some protect particular categories by law. The code here shows the mechanics; the rules are an example.

## Nasrin's consent

Nasrin agrees, at Riverside Clinic, to two changes: Riverside may see her mental-health records, and Southfield General Hospital may see nothing at all. As a Consent:

```python
{"resourceType": "Consent", "status": "active",
 "scope": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/consentscope", "code": "patient-privacy"}]},
 "patient": {"identifier": {"system": CLINIC_NUMBER, "value": "CN-000512"}},
 "policyRule": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "OPTIN"}]},
 "provision": {"type": "permit", "provision": [
     {"type": "permit", "actor": [{"role": IRCP, "reference": org("RIVERSIDE")}],
      "securityLabel": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY"}]},
     {"type": "deny", "actor": [{"role": IRCP, "reference": org("SOUTHFIELD-GH")}]}]}}
```

The top provision keeps the default ("permit", with sensitive records still protected). The two nested provisions are exceptions, and each applies only to the actors it names; `IRCP` is HL7's code for an information recipient. Facilities are named by the identifiers the facility registry defines ([Part 10](../the-facility-registry/)).

`consent.py` decides each resource in four lines of logic: the facility's own records are always visible; with no Consent, the default policy; with one, start from the top provision and let the most specific nested provision that applies have the last word. A patient can have more than one active Consent, recorded at different facilities; then a record is shown only if **every** one of them allows it, so that a facility cannot widen what it sees by recording a Consent of its own.

```python
decision = consent["provision"].get("type", "permit") == "permit" and not labels(resource) & SENSITIVE
for inner in consent["provision"].get("provision", []):
    if applies(inner, org, resource):
        decision = inner.get("type") == "permit"
```

It runs on every read through the exchange: searches lose the entries the facility may not see, and their `total`, which would count what is hidden; a single resource becomes `403` with an OperationOutcome; and a patient summary keeps its sections but replaces their contents. Reads that enforcement could not check are refused before they reach the shared record: `_format` asking for anything but JSON, and `_elements`, `_summary` and `_contained`, which can drop the security labels that consent depends on. Searches drop entries without saying so; many policies want the answer to say that something was withheld, without saying what, so that a clinician does not take a partial list for a complete one. FHIR [Part 30](../../fhir/consent-and-provenance/#enforcing-it) discusses it, and the mediator could add an OperationOutcome entry to the search Bundle to do it.

## Run it

```bash
python3 privacy.py
```

```text
Northbrook DH records a depressive disorder, labelled PSY: HTTP 201

no consent on file: the exchange's default policy
  Riverside sees     ['Essential hypertension', 'Hypertensive disorder']
  Northbrook DH sees ['Depressive disorder', 'Essential hypertension', 'Hypertensive disorder']

Nasrin consents at Riverside (HTTP 200): Riverside may see PSY records; Southfield may see nothing
  Riverside sees     ['Depressive disorder', 'Essential hypertension', 'Hypertensive disorder']
  Southfield sees    []
  her summary, asked for by Southfield: 4 entries; sections withheld: Allergies and Intolerances, Medication List, Problem List, Diagnostic Results, Vital Signs

Southfield's emergency department breaks the glass:
  Southfield sees    ['Depressive disorder', 'Essential hypertension', 'Hypertensive disorder']
  AuditEvent 2761: southfield-gh read her record at 2026-12-23T18:23:31, purpose ETREAT: Unconscious on arrival at the emergency department

consent enforcement switched off in OpenHIM: Southfield sees ['Depressive disorder', 'Essential hypertension', 'Hypertensive disorder']
and on again: Southfield sees []

Nasrin withdraws her consent: Riverside sees ['Essential hypertension', 'Hypertensive disorder']
```

Step by step:

- **The default.** The hospital recorded a depressive disorder labelled `PSY`. The hospital sees it, because it wrote it. Riverside does not, because it is sensitive and from someone else.
- **Her consent.** Riverside now sees the diagnosis. Southfield sees none of her conditions: not even the hypertension, which the default would have shared.
- **Her summary, from Southfield.** The International Patient Summary is a document whose first entry, a Composition, lists the entries in each section and has a readable narrative for each. Removing withheld entries is not enough: the narrative still describes them. So the mediator removes the Composition's references to withheld entries, replaces each affected section's narrative with a short note, and marks emptied sections with the reason code `withheld`.
- **Breaking the glass.** Southfield's emergency department has an unconscious patient. It sends the same request with `X-Purpose-Of-Use: ETREAT` (HL7's code for emergency treatment) and a reason. The mediator shows everything, and writes an AuditEvent saying who looked, when, why, and which OpenHIM transaction it was. Riverside, or Nasrin herself, can find that record later. Emergency access is allowed and always visible.
- **The mediator's setting.** `enforceConsent` was declared when the mediator registered ([Part 5](../mediators/)). The script changes it through OpenHIM's API, exactly as an administrator would in the console; the mediator hears of it at its next heartbeat, within ten seconds, and Southfield sees everything until it is switched back on.
- **Withdrawal.** Nasrin withdraws her consent (the Consent becomes `inactive`), and the default policy applies again.

## A minute-old answer

A first version of this lab failed in a way worth knowing about. Nasrin's consent became active, and Riverside still could not see the diagnosis, for about a minute.

HAPI FHIR **caches search results**: by default it reuses a search's results for up to a minute when the same search is repeated. The mediator's question, "what is this patient's active Consent?", was the same search as a few seconds earlier, so it got the earlier answer: none. For most searches a minute's delay is harmless. For a consent decision it is a privacy bug: a withdrawn consent would keep sharing for a minute.

The fix is one header on every call the mediator makes, `Cache-Control: no-cache`, which tells HAPI to run the search again ([Part 5](../mediators/) showed it). The lesson is general: anything that makes an access decision must know how fresh its information is.

## Trying to get around it

`python3 enforcement.py` plays Southfield after Nasrin's consent denies it everything, and tries the ways around enforcement that a review found in an earlier version of this mediator. Every one now fails:

```text
Nasrin's consent, recorded at Riverside, denies Southfield everything. Southfield tries:

reading around enforcement
  ok    a batch Bundle that reads (GET entries) is refused: HTTP 403
  ok    asking for XML, which enforcement cannot read, is refused: HTTP 400
  ok    _summary=count, which would count her records, is refused: HTTP 400
  ok    a search shows none of her records and no total: 0 entries, total None
  ok    her orders and referrals (Tasks name her in 'for') are withheld: 0 entries
  ok    the discharge letter itself (a Binary) is withheld: Binary/...: HTTP 403
  ok    the consent she gave at Riverside, which would say what exists, is withheld: 0 entries
  ok    other facilities' subscriptions are withheld: 0 entries

writing around enforcement
  ok    a Consent Southfield records for itself does not widen what it sees: recorded: HTTP 201; Southfield sees 0 of her conditions
  ok    Southfield cannot record a Consent in Riverside's name: HTTP 403
  ok    nor overwrite the Consent Riverside recorded: HTTP 403
  ok    removing a sensitivity label ($meta-delete) is refused: HTTP 403
  ok    overwriting the hospital's record is refused: HTTP 403
  ok    deleting the hospital's record is refused: HTTP 403
  ok    deleting the record of its own emergency access (AuditEvent) is refused: HTTP 403
  ok    adding to the facility registry inside a transaction is refused: HTTP 403

every attempt failed, as it should; Nasrin's consent is withdrawn again
```

Run again, Southfield's own Consent from the first run already exists, so it is updated (`HTTP 200`) rather than created.

The write rules are in `mediator/policy.py` ([Part 15](../security/#authorisation-in-three-places) lists them). Two lessons carry over to any exchange. **Check what a request does, not only what it looks like**: a transaction Bundle can carry reads, deletes and registry changes inside an ordinary-looking POST. And **fail closed**: a rule that allows whatever it does not recognise will be bypassed by the first thing it did not think of.

## What enforcement at the exchange cannot do

- **It trusts the facility that records a consent.** The exchange cannot tell whether Nasrin really agreed. Real exchanges record consent at registration, with the patient's signature or another proof (`Consent.sourceAttachment`), keep every version, and let patients see their consents and who looked at their record.
- **Copies are copies.** Once Riverside has seen a record, it is in Riverside's system. Withdrawal stops future sharing, not what was already shared.
- **Notifications with a payload skip the check.** A subscription that sends the resource itself goes straight from the shared record to the subscriber ([Part 13](../notifications/)). Where consent applies, send empty notifications and let the subscriber read through the exchange.
- **The labels must be right.** If the hospital forgets the `PSY` label, nothing is protected. Some exchanges label automatically from codes (any diagnosis in a mental-health code range is `PSY`), which needs the terminology work in the [terminologies guide](../../terminology/value-set-design/).
- **Direct access defeats it.** Anyone who can reach the shared record's server directly bypasses the mediator. That is the network design from [Part 15](../security/), not an option.

[Part 17](../capstone/) runs the whole exchange, end to end.

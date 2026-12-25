---
title: "Consent"
description: "Enforce consent at the exchange: a default policy, a Consent that changes it, PSY labels, withheld summary sections, signed user tokens, breaking the glass with an AuditEvent."
sidebar:
  order: 16
  label: "16. Consent"
---

The shared record makes a patient's history visible to every facility that treats them. Usually that is what the patient wants. Sometimes it is not: a mental-health diagnosis they want kept to the clinic they trust, a facility they do not want to see anything. An exchange needs a policy for what is shared by default, a way for each patient to change it, and a way through it in an emergency.

FHIR's **Consent** resource records the patient's choices, and FHIR [Part 30](../../fhir/consent-and-provenance/) explains it in detail. What FHIR does not do is enforce it: a FHIR server stores a Consent and goes on answering every search. Enforcement belongs to whoever answers requests on the server's behalf, and in this exchange that is the mediator, in `consent.py`.

## The exchange's default policy

Before a patient has said anything, the Northbrook exchange applies a policy:

1. **A facility always sees what it wrote itself.** The source tag from [Part 11](../the-shared-health-record/) says who that is.
2. **The directory and demographics are shared.** Organisations, locations, services and patients' details are there to be found. This is a policy choice, and it has a cost: PIXm and PDQm give every facility a patient's identifiers, including the national ID and which facilities she attends, even a facility her consent denies everything. An exchange that treats where a person gets care as sensitive (attending a clinic for HIV or mental health says a lot) has to apply consent to identity queries too.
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

## Who is asking: signed user tokens

So far the exchange knows which **facility** is asking, from OpenHIM's client ID, and nothing about which **person** there. That is enough for consent rules written about facilities, but not for an emergency: "Southfield's emergency department may see everything" must not mean "anyone at Southfield, or any program with Southfield's password, may see everything if it says so".

In a real exchange the person signs in to their facility's system, which obtains a token from an **identity provider** and sends it with each request. IHE's **IUA** profile (Internet User Authorization) describes this with OAuth 2.0 access tokens, and adds claims to them: the user's name, their role, their organisation, and the **purpose of use**, such as treatment or emergency treatment. The exchange checks the token's signature and claims, and can then log and decide by person and role.

The labs have a small stand-in for all of that, `userauth.py`. It plays the identity provider: `setup.py` gave it a signing key in `out/idp/`, and `issue()` signs a short-lived **JSON Web Token** (JWT, a signed, base64-encoded set of claims) with ES256, with claims in IUA's form:

```json
{"iss": "https://idp.northbrook.example", "sub": "sg-dr-farhan", "aud": "urn:northbrook-hie",
 "client_id": "southfield-gh", "iat": 1798160000, "exp": 1798160300, "jti": "9f2c1e7a0b3d4c5e",
 "extensions": {"ihe_iua": {
     "subject_name": "Dr Farhan Kabir", "subject_organization_id": "southfield-gh",
     "subject_role": {"system": "https://healthdataguides.com/hie/CodeSystem/user-role", "code": "doctor"},
     "purpose_of_use": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "ETREAT"}}}}
```

The facility sends it in an `X-User-Token` header. (IUA puts the token in `Authorization: Bearer`; here OpenHIM already uses `Authorization` for the facility's own password, so the token needs a header of its own.) The mediator checks it with only the identity provider's public key, and refuses it with `401` unless every one of these holds: signed by the identity provider (`iss`), meant for this exchange (`aud`), not expired (`exp`, with 30 seconds' allowance for clocks), issued to the facility that sent it (`client_id` equals OpenHIM's client ID, so a token stolen from Riverside's system is useless to Southfield's), and naming a user and a role.

A purpose of use counts only inside a valid token. A request that sends an `X-Purpose-Of-Use` header of its own, without a token that says the same, is refused with `403`.

## Breaking the glass

In an emergency, a clinician can **break the glass**: see everything about one patient, whatever the consent says, on the understanding that the access is recorded and reviewed. In this exchange that takes all of these:

- a valid user token whose purpose of use is `ETREAT` (HL7's code for emergency treatment);
- a role allowed to break the glass: here only `doctor` (`BREAK_GLASS_ROLES` in `consent.py`);
- a request for one patient's records: a search with a patient parameter, a read of one resource, or `Patient/<id>/...`. A search across all patients is refused, so breaking the glass cannot become a way to browse the district.

Then the mediator shows that patient's records in full, and writes an AuditEvent naming the user, their role, the facility, the reason (from an `X-Purpose-Reason` header), the patient and the OpenHIM transaction. The patient's own facility, or the patient, can find it later.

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
  her summary, asked for by Southfield: 3 entries; sections withheld: Allergies and Intolerances, Medication List, Problem List, Diagnostic Results, Vital Signs, Advance Directives

Southfield's emergency department breaks the glass:
  with a header only: HTTP 403, A purpose of use counts only inside a signed user token (X-User-Token), not as a header of its own.
  with Dr Farhan Kabir's token (doctor, ETREAT): Southfield sees ['Depressive disorder', 'Essential hypertension', 'Hypertensive disorder']
  AuditEvent 2761: Dr Farhan Kabir (doctor) at southfield-gh read her record at 2026-12-24T21:14:47,
    purpose ETREAT: Unconscious on arrival at the emergency department

consent enforcement switched off in OpenHIM: Southfield sees ['Depressive disorder', 'Essential hypertension', 'Hypertensive disorder']
and on again: Southfield sees []

Nasrin withdraws her consent: Riverside sees ['Essential hypertension', 'Hypertensive disorder']
```

Step by step:

- **The default.** The hospital recorded a depressive disorder labelled `PSY`. The hospital sees it, because it wrote it. Riverside does not, because it is sensitive and from someone else.
- **Her consent.** Riverside now sees the diagnosis. Southfield sees none of her conditions: not even the hypertension, which the default would have shared.
- **Her summary, from Southfield.** The International Patient Summary is a document whose first entry, a Composition, lists the entries in each section and has a readable narrative for each. Removing withheld entries is not enough: the narrative still describes them. So the mediator removes the Composition's references to withheld entries, replaces each affected section's narrative with a short note, and marks emptied sections with the reason code `withheld`. One section is new: HAPI puts the patient's Consent in the summary's **Advance Directives** section, and a Consent is shown only to the facilities that recorded it, so Southfield gets that section withheld too.
- **Breaking the glass.** Southfield's emergency department has an unconscious patient. A request with only an `X-Purpose-Of-Use: ETREAT` header is refused. With Dr Farhan Kabir's token (a doctor, purpose `ETREAT`) and a reason, the mediator shows everything, and writes an AuditEvent saying who looked, in what role, from which facility, when, why, and which OpenHIM transaction it was. Riverside, or Nasrin herself, can find that record later. Emergency access is allowed, limited, and always visible.
- **The mediator's setting.** `enforceConsent` was declared when the mediator registered ([Part 5](../mediators/)). The script changes it through OpenHIM's API, exactly as an administrator would in the console; the mediator hears of it at its next heartbeat, within ten seconds, and Southfield sees everything until it is switched back on. The switch is here to show how a mediator takes settings from OpenHIM. A real mediator would not offer a setting that turns patients' privacy off: anyone with OpenHIM's root password could use it, and it would leave no trace in the shared record.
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
  ok    the discharge letter itself (a Binary) is withheld: Binary/2750: HTTP 403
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

breaking the glass without the right to
  ok    an X-Purpose-Of-Use header without a signed user token is refused: HTTP 403
  ok    a nurse's token may not break the glass: HTTP 403
  ok    a token issued to another facility's system is refused: HTTP 401
  ok    an expired token is refused: HTTP 401
  ok    a token signed by anyone but the identity provider is refused: HTTP 401
  ok    a token for another service is refused: HTTP 401
  ok    a doctor breaking the glass on a search across every patient is refused: HTTP 403

every attempt failed, as it should; Nasrin's consent is withdrawn again
```

Run again, Southfield's own Consent from the first run already exists, so it is updated (`HTTP 200`) rather than created.

The write rules are in `mediator/policy.py` ([Part 15](../security/#authorisation-in-three-places) lists them). Two lessons carry over to any exchange. **Check what a request does, not only what it looks like**: a transaction Bundle can carry reads, deletes and registry changes inside an ordinary-looking POST. And **fail closed**: a rule that allows whatever it does not recognise will be bypassed by the first thing it did not think of.

## What enforcement at the exchange cannot do

- **Breaking the glass is checked, not supervised.** This exchange checks the token, the role and the scope, and records the access. It does not limit how long an emergency lasts (each request needs a fresh, five-minute token, but a doctor can ask for one after another), it does not alert anyone (the patient's facility, a privacy officer) at the moment it happens, and nobody reviews the AuditEvents. A real exchange would do all three, and would grant emergency access for a set time, per patient.
- **The identity provider is a stand-in.** `userauth.py` signs whatever the lab asks for; there is no sign-in, no revocation, no token refresh, and nothing ties a token to the connection it arrives on. In production the tokens come from a real identity provider, the exchange fetches its public keys from a published address (a JWKS), and the profile that says how is IUA.
- **It trusts the facility that records a consent.** The exchange cannot tell whether Nasrin really agreed. Real exchanges record consent at registration, with the patient's signature or another proof (`Consent.sourceAttachment`), keep every version, and let patients see their consents and who looked at their record.
- **Copies are copies.** Once Riverside has seen a record, it is in Riverside's system. Withdrawal stops future sharing, not what was already shared.
- **Notifications with a payload skip the check.** A subscription that sends the resource itself goes straight from the shared record to the subscriber ([Part 13](../notifications/)). Where consent applies, send empty notifications and let the subscriber read through the exchange.
- **The labels must be right.** If the hospital forgets the `PSY` label, nothing is protected. Some exchanges label automatically from codes (any diagnosis in a mental-health code range is `PSY`), which needs the terminology work in the [terminologies guide](../../terminology/value-set-design/).
- **Direct access defeats it.** Anyone who can reach the shared record's server directly bypasses the mediator. That is the network design from [Part 15](../security/), not an option.

[Part 17](../capstone/) runs the whole exchange, end to end.

## Things to try

1. Write a few lines that issue a token for Moni Das, Riverside's nurse practitioner, with the default purpose `TREAT` (`issue("rv-nurse-moni", "Moni Das", "riverside-clinic", "nurse")`), and ask for Nasrin's conditions with it, then without it. Is there any difference, and why?

   <details><summary>What you should see</summary>

   For example:

```python
from common import CLINIC_NUMBER, HIM, client
from userauth import issue

clinic = client("riverside-clinic")
nasrin = {"patient.identifier": f"{CLINIC_NUMBER}|CN-000512"}
token = issue("rv-nurse-moni", "Moni Das", "riverside-clinic", "nurse")
for headers in ({"X-User-Token": token}, {}):
    r = clinic.get(f"{HIM}/fhir/Condition", params=nasrin, headers=headers)
    print(sorted(e["resource"]["code"]["coding"][0]["display"] for e in r.json().get("entry", [])))
```

```text
['Essential hypertension', 'Hypertensive disorder']
['Essential hypertension', 'Hypertensive disorder']
```

No difference. Consent here is decided per facility, and a `TREAT` token changes nothing about what Riverside may see; the token adds who asked to OpenHIM's log (the mediator records the user in the transaction's properties). A policy that varied by role, such as "only doctors see mental-health records", would be the next step, and would need every facility's system to send tokens.

   </details>

2. Find every emergency access to Nasrin's record: search, as Riverside, for AuditEvents about her with the purpose `ETREAT`, and print who looked, from where, and when.

   <details><summary>What you should see</summary>

   For example:

```python
euid = clinic.get(f"{HIM}/fhir/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000512"}
                  ).json()["entry"][0]["resource"]["id"]
events = clinic.get(f"{HIM}/fhir/AuditEvent", params={"entity": f"Patient/{euid}", "_sort": "-date"}).json()
for e in events.get("entry", []):
    ev = e["resource"]
    if ev["purposeOfEvent"][0]["coding"][0]["code"] == "ETREAT":
        print(ev["agent"][0]["who"]["display"], ev["agent"][1]["altId"], ev["recorded"][:19])
```

```text
Dr Farhan Kabir southfield-gh 2026-12-24T20:45:07
```

One line for each time the glass was broken: one per run of `privacy.py`. The refused attempts in `enforcement.py` wrote none, because they never got as far as showing anything. Riverside may read these AuditEvents because they are about its patient and carry no sensitivity label; that is how the patient's own facility, or the patient, learns of an emergency access.

   </details>

3. Nasrin also consents, at the district hospital, to share everything with everyone. Does Southfield now see her records? Predict, then try it with a Consent recorded by the hospital (remember to withdraw both afterwards).

   <details><summary>What you should see</summary>

   No. With both consents active, Southfield still sees nothing: a record is shown only if every active consent allows it, and Riverside's still denies Southfield. Something else changes too: Riverside loses the depressive disorder, because the hospital's plain "permit" keeps the default protection of sensitive records, and that consent does not name Riverside for `PSY`. When Riverside's consent is withdrawn and only the hospital's is left, Southfield sees the two hypertension diagnoses, and still not the `PSY` one. So a patient cannot widen sharing by consenting at a second facility, only narrow it, which is the safe way round, and also why an exchange should show staff every consent a patient has, not only their own.

   </details>

## Sources

- HL7, [FHIR R4 Consent](https://hl7.org/fhir/R4/consent.html), [ActCode security labels](https://terminology.hl7.org/CodeSystem-v3-ActCode.html) and [ActReason](https://terminology.hl7.org/CodeSystem-v3-ActReason.html) (`ETREAT`), checked 24 December 2026.
- IHE ITI, [IUA](https://profiles.ihe.net/ITI/IUA/) (the JWT `ihe_iua` extension), [PCF 1.1.0](https://profiles.ihe.net/ITI/PCF/) and [BALP 1.1.4](https://profiles.ihe.net/ITI/BALP/), checked 24 December 2026.
- IETF, [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519) (JSON Web Token) and [RFC 7518](https://www.rfc-editor.org/rfc/rfc7518) (ES256), checked 25 December 2026.
- The guide's own runs of `examples/hie/privacy.py` and `enforcement.py`, 25 December 2026.

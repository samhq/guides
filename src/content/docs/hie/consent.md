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
 "organization": [org("RIVERSIDE")],
 "policyRule": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "OPTIN"}]},
 "provision": {"type": "permit", "provision": [
     {"type": "permit", "actor": [{"role": IRCP, "reference": org("RIVERSIDE")}],
      "securityLabel": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY"}]},
     {"type": "deny", "actor": [{"role": IRCP, "reference": org("SOUTHFIELD-GH")}]}]}}
```

Here `org(code)` is `{"identifier": {"system": ORG_SYSTEM, "value": code}}`, and `IRCP` the role coding below; `privacy.py` also gives the Consent an identifier, a category and a date. `organization` says who recorded it, and the exchange refuses a Consent that does not name the facility sending it. The top provision keeps the default ("permit", with sensitive records still protected). The two nested provisions are exceptions, and each applies only to the actors it names; `IRCP` is HL7's code for an information recipient. Facilities are named by the identifiers the facility registry defines ([Part 10](../the-facility-registry/)).

`consent.py` decides each resource in a few steps: the facility's own records are always visible; with no Consent, the default policy; with one, start from the top provision and let the nested provisions that apply have the last word. Two rules keep it on the safe side. A permit opens a sensitive record only if it names the record's label, which is why the plain "permit" at the top keeps `PSY` records protected. And when two nested provisions apply side by side, say a permit for `PSY` and a deny for the same facility, the deny wins. A patient can have more than one active Consent, recorded at different facilities; then a record is shown only if **every** one of them allows it, so a Consent a facility records for itself cannot undo another facility's deny. A facility may record a Consent only in its own name (its facility code in `Consent.organization`) and only for a patient it has registered: one of the person's records in the client registry must be its own. Within that, it can still open a patient's sensitive records to itself when no other Consent says no, because the exchange takes the recording facility's word for what the patient agreed ([What enforcement at the exchange cannot do](#what-enforcement-at-the-exchange-cannot-do)). After a steward merges two people, the mediator reads the Consents recorded under every EUID the person has had ([Part 9](../the-client-registry/#after-a-merge)).

```python
def outcome(provision, org, resource, names):
    """True (shown) or False (withheld) if the provision applies, None if it does not."""
    ...                                                # a provision that is not even a dict: False
    kind = provision.get("type")
    try:
        if kind not in ("permit", "deny"):
            raise Unclear(f"a provision of type {kind}")
        if not applies(provision, org, resource, names):
            return None
    except Unclear:
        if kind != "permit":
            return False                               # deny on doubt
        # An unclear permit opens nothing, but every deny nested under it still counts.
        nested = [outcome(p, org, resource, names) for p in provision.get("provision", [])]
        return False if False in nested else None
    named = {s.get("code") for s in provision.get("securityLabel", [])}
    decision = kind == "permit" and not (labels(resource) & SENSITIVE) - named
    inner = [o for o in (outcome(p, org, resource, names) for p in provision.get("provision", [])) if o is not None]
    return all(inner) if inner else decision           # nested provisions that apply have the last word
```

`applies` checks the provision's period, its actors, its security labels and its resource types (`class`), and raises `Unclear` when it meets anything it cannot evaluate; [the next section](#deny-on-doubt) says what that is.

It runs on every read through the exchange: searches lose the entries the facility may not see, and their `total`, which would count what is hidden; a single resource becomes `403` with an OperationOutcome; and a patient summary keeps its sections but replaces their contents. Reads that enforcement could not check are refused before they reach the shared record: `_format`, whatever it asks for (the exchange always answers in JSON, the one format it can check), and `_elements`, `_summary` and `_contained`, which can drop the security labels that consent depends on. Searches drop entries without saying so; many policies want the answer to say that something was withheld, without saying what, so that a clinician does not take a partial list for a complete one. FHIR [Part 30](../../fhir/consent-and-provenance/#enforcing-it) discusses it, and the mediator could add an OperationOutcome entry to the search Bundle to do it.

## Deny on doubt

A Consent can say much more than this evaluator understands: for which purposes, which actions, which kinds of data, under which policy. An evaluator that skips what it does not understand fails open. One that ignores periods and purposes lets a permit that ended in 2020, or one limited to research, open a record for care; one that recognises an actor only by its identifier reads a provision naming Riverside as `{"reference": "Organization/12"}` as naming nobody, so it applies to every facility.

This evaluator reads only what it can evaluate, and denies on doubt:

- **A Consent it can read** has the scope `patient-privacy` and no other coding, the policy rule `OPTIN` (alone) or none, no policy documents (`Consent.policy`), no implicit rules (`implicitRules`) and no modifier extensions. Any other Consent withholds every record of that patient that the facility did not write itself. The exchange also refuses to record a Consent with any other scope (`422`), so the facility hears of it at once.
- **In a provision** it reads the type, the period, the actors, the security labels, the resource types (`class`) and the nested provisions. An actor must have only a role, `IRCP` and no other coding, and a reference, and name an Organization that the facility registry has, by its facility code or by a literal reference; the mediator looks up both. A code with a typo, or in the wrong case (`SOUTHFIELD_GH`, `southfield-gh`), names nobody, so its provision is unclear: a deny naming it applies to everyone. A provision with anything else (a purpose, an action, a code, data, an actor it cannot find, a date it cannot read) is **unclear**. An unclear deny applies. An unclear permit opens nothing, but the provisions nested under it are still read, and any deny among them applies: a top-level permit "for treatment" (a purpose) with a deny for Southfield under it still keeps Southfield out.
- **A period is honoured**: a provision outside its period does not apply. A date without a time means the whole day, in UTC, so a provision that ends on `2020-12-31` applies until the end of that day.
- **A client with no facility code**, such as a new hospital given an OpenHIM client but not added to `ORG_OF_CLIENT` in `consent.py`, gets `403` for every read and write of the shared record. The exchange cannot tell what it may see, or whose name to put on what it writes.

The cost is that some wishes are applied more strictly than they were written: a deny "for research only" applies to care too. That is the right way to be wrong. The fix is to teach the evaluator the element, with a test, not to let it guess.

`consent_tests.py` runs the evaluator on made-up records and Consents, with no servers, and checks each case. From `examples/hie`:

```bash
python3 consent_tests.py
```

<!-- check-output dir=examples/hie run="python3 consent_tests.py" -->
```text
still shown, as before
  ok    Nasrin's consent (privacy.py): Riverside sees her PSY record, Southfield sees nothing
  ok    a permit naming Riverside by a literal reference (Organization/12) opens PSY to Riverside
  ok    a permit within its period applies
  ok    a deny whose period ended in 2020 no longer applies
  ok    a facility sees what it wrote itself, whatever the Consent

actors
  ok    the permit naming Riverside by a literal reference opens PSY to nobody else
  ok    a permit naming an Organization the registry does not know applies to nobody
  ok    a deny naming an Organization the registry does not know applies to everyone
  ok    an actor named by an identifier in another system is not trusted
  ok    an actor in a role other than information recipient (IRCP) makes a permit unclear
  ok    an actor with a modifier extension makes a permit unclear
  ok    an actor role with a second coding (IRCP and CST) makes a permit unclear
  ok    an actor whose reference says it is a Practitioner makes a permit unclear
  ok    a deny naming a facility code the registry does not have (SOUTHFIELD_GH) applies to everyone
  ok    so does a deny naming a code in the wrong case (southfield-gh)

periods
  ok    a permit whose period ended in 2020 does not apply
  ok    a permit that starts in 2099 does not apply yet
  ok    a period it cannot read makes a permit unclear

what the evaluator does not read
  ok    an unclear permit at the top (a purpose) still keeps the deny nested under it
  ok    so does a top permit with a period it cannot read (no time zone)
  ok    a permit nested under an unclear permit (an action) opens nothing
  ok    a permit limited to research (purpose HRESCH) does not open records for care
  ok    a deny limited to research still applies (deny on doubt)
  ok    a Consent with another scope (research) is not read: the record is withheld
  ok    a Consent with a policy rule other than OPTIN is not read: the record is withheld
  ok    a scope with a second coding (patient-privacy and research) is not read
  ok    nor is a policy rule with a second coding (OPTIN and OPTOUT)
  ok    nor is a Consent with implicit rules (a modifier element)
  ok    a provision of an unknown type counts as a deny

sensitive records and conflicts
  ok    a permit that does not name PSY does not open a PSY record
  ok    a permit and a deny side by side, in either order: the deny wins
  ok    with two active Consents, a record is shown only if both allow it: Southfield's own permit does not undo Riverside's deny, in either order, and opens PSY to it when it is the only one

reading the consents
  ok    a patient with more Consents than one page holds is refused, not judged on the first page: HTTP 502

breaking the glass
  ok    a doctor breaking the glass sees nothing if the AuditEvent cannot be stored: HTTP 503

clients
  ok    a client with no facility code is refused, not shown everything: HTTP 403

every case denied or shown as it should be
```

`enforcement.py`, [below](#trying-to-get-around-it), records five such Consents through the exchange and checks what each facility then sees; it also tries one with another scope, which is refused, and one more that is not about the evaluator (the recorder named in another code system).

### What this example does not do

- **No purposes of use, actions, codes, data or data periods in provisions.** They make a provision unclear, so a patient's "share for research only" is not honoured as written: a permit is ignored and a deny applies to everything.
- **One kind of Consent**: `patient-privacy`, with the policy rule `OPTIN` or none. No policy documents, and no research or treatment consents.
- **Decisions per facility, not per person.** A user's role matters only for breaking the glass ([Things to try](#things-to-try) 1 shows it).
- **Actors are facilities only**, named by code or by an Organization in this exchange's own facility registry. No practitioners, care teams or groups, and a reference to another server is never followed.
- **No proof that the patient agreed**, no list of a patient's consents shown to them, and no alert to other facilities when a new Consent changes what they see ([What enforcement at the exchange cannot do](#what-enforcement-at-the-exchange-cannot-do)).
- **Demographics are shared whatever the consent says** (point 2 of the default policy).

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
- a request for one patient's records: a search whose patient parameter names one person, a read of one resource by its id, or `Patient/<EUID>/$summary`, and everything that comes back must be about that one person. A search across all patients is refused, even one that asks for one record at a time, so breaking the glass cannot become a way to browse the district.

Then the mediator writes an AuditEvent naming the user, their role, the facility, the reason (from an `X-Purpose-Reason` header), the patient and the OpenHIM transaction, and shows that patient's records in full. If the shared record does not store the AuditEvent, the mediator shows nothing and answers `503`: an access that cannot be recorded is not allowed (`consent_tests.py` checks it). The patient's own facility, or the patient, can find the record later.

## Run it

```bash
python3 privacy.py
```

<!-- check-output dir=examples/hie run="python3 privacy.py" mask="labelled PSY: HTTP 20[01]" mask="AuditEvent \d+" mask="\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}" -->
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
  AuditEvent 2761: Dr Farhan Kabir (doctor) at southfield-gh read her record at 2026-12-25T18:22:53,
    purpose ETREAT: Unconscious on arrival at the emergency department

Nasrin withdraws her consent: Riverside sees ['Essential hypertension', 'Hypertensive disorder']
```

The AuditEvent's id and time differ on your run; run again, the hospital's diagnosis is updated (`HTTP 200`) rather than created.

Step by step:

- **The default.** The hospital recorded a depressive disorder labelled `PSY`. The hospital sees it, because it wrote it. Riverside does not, because it is sensitive and from someone else.
- **Her consent.** Riverside now sees the diagnosis. Southfield sees none of her conditions: not even the hypertension, which the default would have shared.
- **Her summary, from Southfield.** The International Patient Summary is a document whose first entry, a Composition, lists the entries in each section and has a readable narrative for each. Removing withheld entries is not enough: the narrative still describes them. So the mediator removes the Composition's references to withheld entries, replaces each affected section's narrative with a short note, and marks emptied sections with the reason code `withheld`. One section is new: HAPI puts the patient's Consent in the summary's **Advance Directives** section, and a Consent is shown only to the facilities that recorded it, so Southfield gets that section withheld too.
- **Breaking the glass.** Southfield's emergency department has an unconscious patient. A request with only an `X-Purpose-Of-Use: ETREAT` header is refused. With Dr Farhan Kabir's token (a doctor, purpose `ETREAT`) and a reason, the mediator shows everything, and writes an AuditEvent saying who looked, in what role, from which facility, when, why, and which OpenHIM transaction it was. Riverside, or Nasrin herself, can find that record later. Emergency access is allowed, limited, and always visible.
- **Withdrawal.** Nasrin withdraws her consent (the Consent becomes `inactive`), and the default policy applies again.

## A minute-old answer

Without one header, this lab fails in a way worth knowing about: Nasrin's consent becomes active, and Riverside still cannot see the diagnosis, for about a minute.

HAPI FHIR **caches search results**: by default it reuses a search's results for up to a minute when the same search is repeated. The mediator's question, "what is this patient's active Consent?", is the same search as a few seconds earlier, so it gets the earlier answer: none. For most searches a minute's delay is harmless. For a consent decision it is a privacy bug: a withdrawn consent would keep sharing for a minute.

The fix is one header on every call the mediator makes, `Cache-Control: no-cache`, which tells HAPI to run the search again ([Part 5](../mediators/) showed it). The lesson is general: anything that makes an access decision must know how fresh its information is.

## What the exchange forwards

A mediator that refuses a list of known-bad requests always misses one: FHIR has many ways to ask the same question, and [the attempts below](#trying-to-get-around-it) show several. So this mediator works the other way round. It forwards only the requests that the labs and exercises in this guide make, in the forms they make them, and refuses everything else with `400` (`403` where a rule about who may do what is broken). `mediator/policy.py` holds the list; here it is in full.

| Channel, and who may use it | Requests | Parameters, and their forms |
|---|---|---|
| Client registry: patients (facilities, laboratory, steward) | `PUT Patient?identifier=<system>\|<value>`, `POST Patient`, `GET Patient?...`, `GET Patient/<EUID>`, `GET Patient/$ihe-pix`, `POST Patient/$match` | Searches: `identifier` (`<system>\|<value>`), `family`, `given`, `name` and `address-city` (whole names of three characters or more, matched exactly), `birthdate` (a real date, no prefix), `gender`, `telecom` or `phone` (digits, sent in `+880` form), `_count` (1 to 20), each at most once, no commas, nothing blank or padded; and narrow enough to look for one person: an `identifier`, a given and a family name, or one name with the birth date or the phone (`name` never with `given` or `family`). `$match`: `count` 1 to 10, and a Patient with at most one name (a family name, up to two given names), a birth date, a sex, one city, two phones and two identifiers. PIXm: `sourceIdentifier` and `targetSystem` ([Part 9](../the-client-registry/)) |
| Client registry: data steward (steward) | `GET` and `POST` on `/registry/...`, straight to the client registry | HAPI's MDM operations ([Part 9](../the-client-registry/)) |
| Facility registry: read (facilities, laboratory, steward) | `GET <registry type>`, `GET <registry type>/<id>`, and their `_history` | `identifier`, `name`, `type`, `service-type`, `partof`, `location.partof`, `organization`, `near`; `_include` only `HealthcareService:organization`, `HealthcareService:location`, `PractitionerRole:practitioner` and `Organization:endpoint`; `_summary=count`, `_count` (1 to 999), `_since` (a full instant with a time zone, such as `2026-12-25T09:00:00Z`) |
| Facility registry: changes (steward) | `POST`, `PUT` and `DELETE` on `<registry type>` or `<registry type>/<id>`, straight to the server | |
| Shared health record: reads (facilities, laboratory) | `GET <type>`, `GET <type>/<id>`, `GET Patient/<EUID>/$summary` | `patient` and `subject` (`Patient/<id>`); `patient.identifier`, `subject.identifier` and `code` (`<system>\|<value>`); `identifier`; `_lastUpdated` (`gt<date>` and the like); `_sort` by `_lastUpdated`, by `date` on AuditEvent, DiagnosticReport and Observation, by `authored-on` on Task (with or without `-`); `_count` (1 to 100); `status` on DiagnosticReport, DocumentReference, Observation and Task; `owner` and `_include=Task:focus` on Task, `entity` on AuditEvent, `url` on Subscription. Each at most once. A parameter the type has no search parameter for gets HAPI's own `400` |
| Shared health record: writes (facilities, laboratory) | `POST /fhir` (a transaction or batch Bundle), `POST <type>`, `PUT <type>?identifier=<system>\|<value>`, `PUT <type>/<id>`, `DELETE <type>/<id>` | Bundle entries: the same `POST` and `PUT` shapes, and `ifNoneExist` only as `identifier=<system>\|<value>`. A reference with a `?` in it only as `Patient?identifier=<system>\|<value>`, which the mediator resolves itself. A Subscription only with `POST`, its criteria one clinical type, one patient and, if the type has one, a `status`. No `If-None-Exist`, `If-Match`, `If-None-Match` or `If-Modified-Since` header (the mediator would drop it, so it refuses it) |
| Notifications (the shared record's notifier) | `POST` and `PUT` on `/notify/<facility>/...`, to that facility's inbox | ([Part 13](../notifications/)) |

Here `<type>` is one of the clinical types the exchange stores, Consent, Subscription or AuditEvent, and an identifier's system and value contain no comma, `%`, `+`, `&` or `=`, so that they read the same however many times they are decoded. Before a conditional write, the mediator looks the identifier up with exactly the search HAPI will run, and refuses the write if that lookup fails or does not fit on one page. A request the guide does not make is refused even when it would be harmless: adding one to the list is a change to the code, with a test.

## Trying to get around it

`python3 enforcement.py` plays Southfield after Nasrin's consent denies it everything, and tries ways around enforcement that work against a mediator built on a list of refusals: reading round it, listing people through the client registry's channel, subscribing, registering and writing round it, and breaking the glass without the right to. Then Riverside tries seven Consents: five that an evaluator which guessed would read too generously, which are recorded and withhold what they should, and two that are refused, one with another scope and one that names its recorder by a code in another system. Last, the steward merges two test patients after one of them has a record and a Consent from the hospital that denies Southfield, and the Consent must still apply. Every attempt fails:

<!-- check-output dir=examples/hie run="python3 enforcement.py" mask="Binary/\d+" -->
```text
Nasrin's consent, recorded at Riverside, denies Southfield everything. Southfield tries:

reading around enforcement
  ok    a batch Bundle that reads (GET entries) is refused: HTTP 403
  ok    asking for XML, which enforcement cannot read, is refused: HTTP 400
  ok    _summary=count, which would count her records, is refused: HTTP 400
  ok    _security, which would ask whether she has a record labelled PSY, is refused: HTTP 400
  ok    _has, which would find the visits where she was diagnosed with depression, is refused: HTTP 400
  ok    a chained parameter on her conditions is refused: HTTP 400
  ok    _include on her conditions, which could return the visit of a withheld diagnosis, is refused: HTTP 400
  ok    a search shows none of her records and no total: 0 entries, total None
  ok    her orders and referrals (Tasks name her in 'for') are withheld: 0 entries
  ok    the discharge letter itself (a Binary) is withheld: Binary/2750: HTTP 403
  ok    the consent she gave at Riverside, which would say what exists, is withheld: 0 entries
  ok    other facilities' subscriptions are withheld: 0 entries
  ok    a search sent as POST Condition/_search, which HAPI answers like a GET, is refused: HTTP 400, 0 entries
  ok    so is POST Subscription/_search, which would show the notifier's password: HTTP 400, 0 entries
  ok    a form-encoded POST is a bad request (400), not a mediator error: HTTP 400

listing people through the client registry's channel
  ok    a search for every woman, a thousand at a time, is refused: HTTP 400, 0 people
  ok    a search with no parameters is refused: HTTP 400, 0 people
  ok    a family name alone, which matches hundreds of Akters, is refused: HTTP 400, 0 people
  ok    a name search asking for more than 20 answers is refused: HTTP 400, 0 people
  ok    a given name sent twice, to widen the search, is refused: HTTP 400, 0 people
  ok    one-letter names, to walk the registry letter by letter, are refused: HTTP 400, 0 people
  ok    a family name sent again as name, to pass for two name parts, is refused: HTTP 400, 0 people
  ok    a family name with a blank phone, which the registry would ignore, is refused: HTTP 400, 0 people
  ok    the starts of names find nobody: names are matched whole: HTTP 200, 0 people
  ok    $match asking for a thousand candidates is refused: HTTP 400
  ok    $match with lists of given names and villages, each matching anyone, is refused: HTTP 400

reading through the facility registry's channel
  ok    _revinclude, which would bring back the orders and reports that point at a facility, is refused: HTTP 403, 0 records from outside the registry
  ok    _revinclude=* with _include:iterate, which would add the results, is refused: HTTP 403, 0 records from outside the registry
  ok    _has, which would say which facilities hold her orders, is refused: HTTP 403
  ok    a chained parameter that leaves the registry is refused: HTTP 403
  ok    _include of anything but a registry resource is refused: HTTP 403
  ok    a search sent as POST .../_search on the registry's change channel (the steward's) does not reach her records: HTTP 401, 0 records from outside the registry
  ok    the same _has with a percent-encoded letter in the path (%4Frganization) is refused: HTTP 400, 0 organisations
  ok    and with an encoded .. that climbs out of another type is refused: HTTP 400, 0 organisations
  ok    a registry path with ../ in it, sent as is, shows none of her records: HTTP 400, 0 records from outside the registry

subscribing around enforcement
  ok    a subscription to everyone's depression diagnoses (no patient in the criteria) is refused: HTTP 403
  ok    a subscription to her depression diagnosis (a code in the criteria) is refused: HTTP 403
  ok    a subscription to her Consents, which are not clinical records, is refused: HTTP 403
  ok    a subscription to her conditions is stored without the payload it asked for, so no record travels with a notification: HTTP 201, payload stored: None
  ok    a subscription deleted the moment it is made stays deleted (five times): HAPI's activation does not bring it back: 0 came back

writing around enforcement
  ok    registering a patient that also carries Riverside's number for Nasrin (CN-000512) is refused: HTTP 422
  ok    an If-None-Exist header on a single POST, which the mediator would drop, is refused rather than ignored: HTTP 400; copies stored: 1
  ok    Southfield cannot record a Consent for her, a patient it has not registered: HTTP 403; Southfield sees 0 of her conditions
  ok    Southfield cannot record a Consent in Riverside's name: HTTP 403
  ok    nor overwrite the Consent Riverside recorded: HTTP 403
  ok    nor overwrite it with a conditional URL that has &_count=0 added: HTTP 400; Southfield then sees 0 of her conditions
  ok    removing a sensitivity label ($meta-delete) is refused: HTTP 403
  ok    overwriting the hospital's record is refused: HTTP 403
  ok    deleting the hospital's record is refused: HTTP 403
  ok    deleting the record of its own emergency access (AuditEvent) is refused: HTTP 403
  ok    a conditional create that matches the hospital's record, asking for the result back, is refused: HTTP 403; shown []
  ok    a conditional update of the hospital's record with &_count=0 added is refused: HTTP 400; version 1 -> 1
  ok    a conditional update that names the identifier twice is refused: HTTP 400; version 1 -> 1
  ok    a Bundle entry that updates the record by a version URL (_history/1) is refused: HTTP 400; version 1 -> 1
  ok    a Bundle entry that updates it by id with a query that matches nothing is refused: HTTP 400; version 1 -> 1
  ok    so is a conditional create with &_count=0 added: HTTP 400
  ok    a conditional reference that asks whether she has a diagnosis is refused: HTTP 400
  ok    the laboratory, updating Riverside's Task inside a transaction, leaves Riverside its writer, so cannot then delete it: source ['RIVERSIDE']; delete: HTTP 403
  ok    adding to the facility registry inside a transaction is refused: HTTP 403

breaking the glass without the right to
  ok    an X-Purpose-Of-Use header without a signed user token is refused: HTTP 403
  ok    a nurse's token may not break the glass: HTTP 403
  ok    a token issued to another facility's system is refused: HTTP 401
  ok    an expired token is refused: HTTP 401
  ok    a token signed by anyone but the identity provider is refused: HTTP 401
  ok    a token for another service is refused: HTTP 401
  ok    a doctor breaking the glass on a search across every patient is refused: HTTP 403
  ok    nor one record at a time (subject:missing, _count=1): HTTP 400
  ok    nor through a type's history: HTTP 400, 0 entries

consents the evaluator must not read too generously (recorded by Riverside)
  ok    a permit naming Riverside by a literal reference opens her PSY record to Riverside only: Riverside sees it: True; Southfield: False
  ok    a permit for Southfield that ended in 2020 opens nothing now: Southfield sees it: False
  ok    a permit for Southfield limited to research opens nothing for care: Southfield sees it: False
  ok    an unclear permit at the top (a purpose) keeps the deny for Southfield nested under it: Southfield sees 0 of her conditions
  ok    a deny naming a facility code the registry does not have (SOUTHFIELD_GH) applies to everyone: Southfield sees 0 of her conditions
  ok    a Consent with another scope than patient-privacy is refused: HTTP 422
  ok    a Consent that names its recorder by a code in another system is refused: HTTP 403

after the steward merges two people (two test patients, Southfield denied by the hospital)
  ok    the hospital's Consent, recorded under the EUID that was merged away, still keeps Southfield out: Southfield sees 0 of her conditions
  ok    a search for the person finds the records written under both EUIDs: Riverside sees 2 of her 2 conditions
  ok    and an emergency access recorded before the merge is found by the surviving EUID: 1 AuditEvents

every attempt failed, as it should; Nasrin's consent is withdrawn again
```

The Binary's id depends on the server.

The registry group is about the facility registry, which shares a server with the shared record. FHIR searches follow references: `_revinclude=Task:owner` on Organization adds every Task whose owner is one of the organisations found, and `_include:iterate=DiagnosticReport:result` then adds each report's results. On a read channel that goes straight to that server, with Nasrin's consent denying it everything, Southfield receives five of her records (two ServiceRequests, two Tasks and a DiagnosticReport) and, with the second search, her creatinine result too, with no consent check. **Reverse chaining** (`_has`) and chained parameters answer questions about her records without returning them: `Organization?_has:Task:owner:patient=Patient/<her EUID>` lists the organisations that hold her orders, and a chain ending in `_has` does the same for their Locations. And a change channel that goes straight to the server answers a search sent as `POST /fhir/Organization/_search`. So registry reads go through the mediator ([Part 4](../the-interoperability-layer/#the-northbrook-channels)), which refuses `_revinclude`, `_has`, and chains and `_include` that leave the registry, and refuses any answer that holds a resource from outside it; the change channel takes only `/fhir/<type>` and `/fhir/<type>/<id>`. A path with `../` in it does not get through: OpenHIM passes it on as written, and HAPI refuses it with `400`. An encoded path can: OpenHIM passes `/fhir/%4Frganization?_has:...` on undecoded, it matches no registry channel, and `requests` decodes it to `/fhir/Organization` on the way from the mediator to HAPI, so a mediator that checked the path it received would let the `_has` above answer again. This mediator refuses any path with a percent-encoded character or a `.` or `..` segment, rather than decoding it: what it checks is exactly what it forwards.

Two more ways round are in the write path. HAPI answers `POST /fhir/Condition/_search` as a search, so a mediator that passes on any POST whose body is a writable resource, and returns HAPI's answer as it comes, hands Southfield three of Nasrin's conditions, the `PSY` one included, despite her consent; with `POST /fhir/Subscription/_search` it hands over another facility's subscription with the notifier's password in it. And a conditional create in a transaction (`ifNoneExist`) that matches an existing record makes HAPI answer with that record, if the request says `Prefer: return=representation`: the hospital's depressive disorder, for Southfield. This mediator writes only the shapes in [the table above](#what-the-exchange-forwards), refuses a write whose answer is a search result, never asks HAPI to return resources for a Bundle, and lets a conditional create match only the sender's own records. A body that is not JSON gets `400`.

The subtlest hole is a check that asks HAPI a different question from the one HAPI then answers. `PUT /fhir/Consent?identifier=<Riverside's Consent>&_count=0` from Southfield: a mediator whose lookup passes `_count=0` on asks for no results, sees none, and lets the write through, while HAPI ignores `_count`, finds Riverside's Consent and replaces it with Southfield's, which then reads all of Nasrin's records. The identifier given twice, and Bundle entries addressed as `Condition/<id>/_history/1` or `Condition/<id>?identifier=<anything>`, do the same. `&_count=0` also gets a conditional create past such a check, a conditional reference such as `Condition?subject=...&code=...` in a transaction answers whether she has a diagnosis, and a doctor breaking the glass can read other patients one record at a time with `subject:missing=false&_count=1`. That is why this mediator forwards only [the requests in the table above](#what-the-exchange-forwards), and a conditional write can name nothing but one identifier.

The write rules are in `mediator/policy.py` ([Part 15](../security/#authorisation-in-three-places) lists them). Three lessons carry over to any exchange. **Allow what you need, rather than forbid what you fear**: list the requests the exchange serves, and refuse the rest. **Check what a request does, not only what it looks like**: a transaction Bundle can carry reads, deletes and registry changes inside an ordinary-looking POST. And **fail closed**: a rule that allows whatever it does not recognise will be bypassed by the first thing it did not think of.

## What enforcement at the exchange cannot do

- **Breaking the glass is checked, not supervised.** This exchange checks the token, the role and the scope, and records the access. It does not limit how long an emergency lasts (each request needs a fresh, five-minute token, but a doctor can ask for one after another), it does not alert anyone (the patient's facility, a privacy officer) at the moment it happens, and nobody reviews the AuditEvents. A real exchange would do all three, and would grant emergency access for a set time, per patient.
- **The identity provider is a stand-in.** `userauth.py` signs whatever the lab asks for; there is no sign-in, no revocation, no token refresh, and nothing ties a token to the connection it arrives on. In production the tokens come from a real identity provider, the exchange fetches its public keys from a published address (a JWKS), and the profile that says how is IUA.
- **A deny is safe for privacy, not for care.** Any facility that has registered a patient can record a Consent that hides her records from every other facility, and one deny outweighs every permit. A hospital that cannot see an allergy, or a medicine, is a risk to the patient, and a careless or hostile facility could do this to many patients. This exchange limits it to facilities that have registered the patient; it does not tell the other facilities that what they see has changed, which a real exchange should.
- **It trusts the facility that records a consent.** The exchange cannot tell whether Nasrin really agreed. That includes a Consent a facility records for itself, for a patient it has registered: a permit naming that facility opens the patient's sensitive records to it, unless another facility's active Consent says no. And "has registered" is itself only the facility's claim: demographics are shared, so a facility can copy a patient's name, birth date and phone from PDQm, register her under a number of its own and, once the client registry links the record, record a Consent for her. The registration rule, and the rule that a facility registers only under its own numbers, make misuse harder and visible in the log; they do not prove a care relationship. In the same way, any facility can put a patient's national ID on a registration of someone else, and from then on that national ID no longer names one person, so the exchange refuses to resolve it (`409`); facilities' own numbers are not affected. Real exchanges record consent at registration, with the patient's signature or another proof (`Consent.sourceAttachment`), keep every version, and let patients see their consents and who looked at their record.
- **Copies are copies.** Once Riverside has seen a record, it is in Riverside's system. Withdrawal stops future sharing, not what was already shared.
- **Notifications go round the check.** A notification goes straight from the shared record to the subscriber ([Part 13](../notifications/)), not through the mediator. So this exchange drops the payload, and the subscriber reads what changed through the exchange. An empty notification still says that something matching the criteria happened, which is why criteria may name only one patient, one clinical type and a status, never a code. Even so, a facility denied everything still hears when a new record of that type is stored for her, which says a little: that she was seen, and when.
- **The labels must be right.** If the hospital forgets the `PSY` label, nothing is protected. Some exchanges label automatically from codes (any diagnosis in a mental-health code range is `PSY`), which needs the terminology work in the [terminologies guide](../../terminology/value-set-design/).
- **Searches can tell what they do not show.** Consent filters what a search returns, after the shared record has run it. A search whose parameters ask about the records themselves (`_security=PSY`, `_has`, a chain) or that brings back the records they point at (`_include`) can reveal a withheld record without returning it: `Condition?patient=<her>&_security=PSY&_include=Condition:encounter` would return the visit at which a withheld diagnosis was made. This exchange refuses those parameters on every clinical type (`enforcement.py` tries four). What is left still says a little: a page that comes back shorter than `_count`, with a link to the next page, shows that entries were removed.
- **Refusals still say something.** A conditional write that matches another facility's record is refused with `403`, which tells the sender that a record with that identifier exists. Such answers can be made uniform, at the cost of clearer errors.
- **Searches can be repeated.** Demographics are shared, so the client registry's channel answers searches for people: narrow ones, at most 20 people each. That bounds one request, not a facility that searches for one person after another, by common names or by guessing patient numbers. OpenHIM's log shows it; a real exchange adds a rate limit per client and an alert on search volume.
- **The list is this guide's.** Only the requests the labs make are forwarded. A real exchange serves more, and every request it adds to the list needs the same care and a test.
- **Direct access defeats it.** Anyone who can reach the shared record's server directly bypasses the mediator. That is the network design from [Part 15](../security/), not an option.
- **A channel that shares a server with protected data is a way in.** Enforcement covers only what passes through it. Here the facility registry lives on the shared record's server, and FHIR searches follow references, so any channel that reaches that server without the mediator can reach clinical records: a `_revinclude` on a registry channel straight to the server returns them, which is why registry reads go through the mediator. Every channel to such a server needs the same checks, and the simplest design gives protected data a server of its own.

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

<!-- check-output dir=examples/hie run="python3 exercises.py consent 1" -->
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
from common import CLINIC_NUMBER, HIM, client

clinic = client("riverside-clinic")
euid = clinic.get(f"{HIM}/fhir/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000512"}
                  ).json()["entry"][0]["resource"]["id"]
events = clinic.get(f"{HIM}/fhir/AuditEvent", params={"entity": f"Patient/{euid}", "_sort": "-date"}).json()
for e in events.get("entry", []):
    ev = e["resource"]
    if ev["purposeOfEvent"][0]["coding"][0]["code"] == "ETREAT":
        print(ev["agent"][0]["who"]["display"], ev["agent"][1]["altId"], ev["recorded"][:19])
```

<!-- check-output dir=examples/hie run="python3 exercises.py consent 2" mask="\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}" -->
```text
Dr Farhan Kabir southfield-gh 2026-12-25T17:59:47
...
```

One line for each time the glass was broken: one per run of `privacy.py`. The refused attempts in `enforcement.py` wrote none, because they never got as far as showing anything. Riverside may read these AuditEvents because they are about its patient and carry no sensitivity label; that is how the patient's own facility, or the patient, learns of an emergency access.

   </details>

3. Nasrin also consents, at the district hospital, to share everything with everyone. Does Southfield now see her records? Predict, then try it with a Consent recorded by the hospital (remember to withdraw both afterwards).

   <details><summary>What you should see</summary>

   For example, with `privacy.py`'s own Consent and helpers:

```python
from common import DH_MRN, HIM, ORG_SYSTEM, client
from privacy import JSON, RECORD, conditions, consent

clinic, hospital, southfield = client("riverside-clinic"), client("northbrook-dh"), client("southfield-gh")
everything = {**consent("active"), "identifier": [{"system": RECORD, "value": "dh-consent-nasrin"}],
              "patient": {"identifier": {"system": DH_MRN, "value": "DH-80431"}},
              "organization": [{"identifier": {"system": ORG_SYSTEM, "value": "NORTHBROOK-DH"}}],
              "provision": {"type": "permit"}}

def record(s, key, c):
    s.put(f"{HIM}/fhir/Consent", params={"identifier": f"{RECORD}|{key}"}, json=c, headers=JSON)

record(clinic, "rv-consent-nasrin", consent("active"))
record(hospital, "dh-consent-nasrin", everything)
print("both active:      Southfield", conditions(southfield), "Riverside", conditions(clinic))
record(clinic, "rv-consent-nasrin", consent("inactive"))
print("hospital's only:  Southfield", conditions(southfield), "Riverside", conditions(clinic))
record(hospital, "dh-consent-nasrin", {**everything, "status": "inactive"})
```

<!-- check-output dir=examples/hie run="python3 exercises.py consent 3" -->
```text
both active:      Southfield [] Riverside ['Essential hypertension', 'Hypertensive disorder']
hospital's only:  Southfield ['Essential hypertension', 'Hypertensive disorder'] Riverside ['Essential hypertension', 'Hypertensive disorder']
```

   No. With both consents active, Southfield still sees nothing: a record is shown only if every active consent allows it, and Riverside's still denies Southfield. Something else changes too: Riverside loses the depressive disorder, because the hospital's plain "permit" keeps the default protection of sensitive records, and that consent does not name Riverside for `PSY`. When Riverside's consent is withdrawn and only the hospital's is left, Southfield sees the two hypertension diagnoses, and still not the `PSY` one. So a second facility's Consent cannot undo the first one's deny, only narrow what it allows. That is safe for privacy, but not for care: Riverside lost a diagnosis it had been allowed to see, without being told, and a clinician who cannot see a record may treat the patient without it. It is also why an exchange should show staff every consent a patient has, not only their own.

   </details>

## Sources

- HL7, [FHIR R4 Consent](https://hl7.org/fhir/R4/consent.html), [ActCode security labels](https://terminology.hl7.org/CodeSystem-v3-ActCode.html) and [ActReason](https://terminology.hl7.org/CodeSystem-v3-ActReason.html) (`ETREAT`), checked 24 December 2026.
- IHE ITI, [IUA](https://profiles.ihe.net/ITI/IUA/) (the JWT `ihe_iua` extension), [PCF 1.1.0](https://profiles.ihe.net/ITI/PCF/) and [BALP 1.1.4](https://profiles.ihe.net/ITI/BALP/), checked 24 December 2026.
- IETF, [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519) (JSON Web Token) and [RFC 7518](https://www.rfc-editor.org/rfc/rfc7518) (ES256), checked 25 December 2026.
- The guide's own runs of `examples/hie/privacy.py`, `enforcement.py` and `consent_tests.py`, 25 December 2026.

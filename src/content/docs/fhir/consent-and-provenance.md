---
title: "Consent and Provenance"
description: "Record a patient's consent to share data with Consent: provisions, actors, purposes, periods and security labels. Who enforces it and with what, break-the-glass access with an AuditEvent, and withdrawal. Then record where data came from and who changed it, with Provenance."
sidebar:
  order: 30
  label: "30. Consent and Provenance"
---

Two questions follow data around once it is shared. **May this person see it?** A patient has agreed to some uses of her record and not others, and the law usually says what needs her agreement. **Where did it come from?** A reading on a screen is only as good as what you know about who recorded it, when, from what, and whether anyone changed it since. FHIR has a resource for each: **Consent** and **Provenance**.

This part shows a patient's consent to share her record with the district hospital, explains who enforces it and with which tools, since FHIR itself does not, and then shows how to record where a reading came from.

The patient, Nasima Begum, has hypertension and depression. Her depression diagnosis carries a **security label**, `PSY` (psychiatric information), in `meta.security`. Labels like this mark data that the law or local policy treats more carefully.

## Consent

A Consent records what a person agreed to, as data a computer can act on. Nasima agrees that the district hospital may see her record for treatment, for one year, but never her psychiatric information:

```json
{
  "resourceType": "Consent",
  "status": "active",
  "scope": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/consentscope", "code": "patient-privacy" }] },
  "category": [{ "coding": [{ "system": "http://loinc.org", "code": "59284-0", "display": "Consent Document" }] }],
  "patient": { "reference": "Patient/2782" },
  "dateTime": "2026-12-24T11:52:07+00:00",
  "performer": [{ "reference": "Patient/2782" }],
  "organization": [{ "reference": "Organization/2758" }],
  "policyRule": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "OPTIN" }] },
  "provision": {
    "period": { "start": "2026-12-24", "end": "2027-12-24" },
    "provision": [
      { "type": "permit",
        "actor": [{ "role": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "IRCP" }] },
                    "reference": { "reference": "Organization/2759" } }],
        "action": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/consentaction", "code": "access" }] }],
        "purpose": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "TREAT" }] },
      { "type": "deny", "securityLabel": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY" }] }
    ]
  }
}
```

The parts:

| Element | Here | Means |
|---|---|---|
| `scope` | `patient-privacy` | a consent about sharing data (others: treatment, research, advance directives) |
| `patient`, `performer`, `organization` | Nasima; Nasima; the clinic | whose data, who agreed, who manages the consent |
| `policyRule` | `OPTIN` | the patient's choice: `OPTIN` is her assent to the terms offered, `OPTOUT` her dissent (HL7's v3 ActCode definitions) |
| `provision` | a period, and two rules | when the consent applies, and what is permitted and denied |
| `actor` (in a rule) | the district hospital, in the role `IRCP` | who the rule is about, and in what role: `IRCP` is *information recipient*, from HL7's v3 ParticipationType codes |
| `sourceAttachment`, `sourceReference` | (none here) | the signed form or document the consent came from |

**Provisions** are the heart of it. A provision has conditions: `actor` (who), `action` (access, collect, use, disclose, correct), `purpose` (treatment, payment, research, emergency treatment…), `period`, `class` (resource types), `code`, `securityLabel`, `dataPeriod` and `data` (specific resources), and it applies only when all of them match. Nested provisions are exceptions to the one above them, each with a `type`, `permit` or `deny`. R4's definition of `type` says it is "not permitted in root rule", so Nasima's root provision has none and only sets the period, though some of R4's own examples put a `type` on the root. When no rule matches, the `policyRule` decides: under `OPTIN`, nothing is shared. Read Nasima's from the outside in:

```mermaid
flowchart TB
  P["policy: opt-in<br/>(no match means no sharing)"] --> B["24 Dec 2026 – 24 Dec 2027"]
  B --> C["permit the district hospital<br/>to access, for treatment"]
  B --> D["deny data<br/>labelled PSY"]
```

Both rules apply to the hospital's request for her depression diagnosis. R4 does not say which one wins; whoever enforces the consent must decide and write it down (letting the deny win is the safe choice). R5 restructures all this (below).

## Enforcing it

A FHIR server stores a Consent like any other resource; it does not, by itself, refuse requests that break it. Enforcement is a decision made on every request, by something that knows who is asking and why:

- **The server's own security code.** HAPI FHIR's **consent interceptor** calls a consent service you write on each request: it can let a request through unchecked, decide whether each resource may be seen (removing it from a search before the user sees the results), or change a resource before it is returned (for example to hide an element), and it can write audit records when the request ends. HAPI calls it a framework for local policies, not a complete solution: reading the patient's Consent resources and deciding is your code. Requests it should refuse outright belong to the authorization rules of [Part 23](../securing-a-server/).
- **An interoperability layer** in front of several systems: the [HIE guide's Part 16](../../hie/consent/) enforces consent at an exchange.
- **A specification for the exchange case.** IHE's **Privacy Consent on FHIR** (PCF) profiles patient privacy consents and access control for health information exchanges reached through a FHIR API, with OAuth tokens for the requests.

Whatever does it, the request's `actor`, `purpose` and role must come from something the requester cannot forge: an authenticated token ([Part 14](../security/)), issued by a service that knows the requester's role. And the decision itself must be written down and tested, because enforcement code is the one place where a small slip opens data:

- **No match means the policy's default.** Under `OPTIN`, a request no rule covers is refused. A tempting shortcut, answering "the opposite of the rule" when nothing matches, would let a consent whose only rule is "deny the university" permit everyone else.
- **Several consents.** Decide how they combine: commonly an explicit deny in any of them wins, so a newer, narrower consent adds to an older one instead of silently replacing it.
- **What you cannot evaluate, refuse.** A permit limited to blood pressure readings (`code`) must not become a permit for everything because your code skipped the condition. A deny rule is the dangerous case: if "deny the university" is written in a form your code cannot compare (an absolute URL, a CareTeam the university belongs to), "no match" removes the refusal.
- **Code hierarchies.** A deny for `PSY` does not, by exact comparison, catch a narrower code, and the same goes for purposes. Either follow the code system's hierarchy or refuse what you cannot compare.
- **Labels must be applied.** Nasima's deny rule works only because her diagnosis carries `PSY`. Labelling, by hand or by rules on codes, is part of the system, and the weak point of most of them. Some labels live elsewhere: a DocumentReference has a `securityLabel` element of its own, and a contained resource can carry its own labels.
- **Withheld is not the same as absent.** The hospital gets three resources, not four. Many policies require the response to say that something was withheld, without saying what, so the doctor can ask through other channels.

How consents combine, and what an emergency may open, are policy decisions, and jurisdictions differ.

## Break the glass

In an emergency, a doctor may need a record the consent does not open to them. Most policies allow **break-the-glass** access: permitted, but recorded, and reviewed afterwards. This is the organisation's policy, not the patient's consent: typically only staff with an emergency role may use it, only to read, and some information, such as psychiatric records labelled `PSY`, stays sealed even then. The role, like the actor and the purpose, must come from an authenticated source, never from the request itself.

Each use is recorded in an **AuditEvent**: who did what to which data, when, for what purpose, and whether it succeeded. IHE's **Basic Audit Log Patterns** (BALP) defines reusable AuditEvent patterns, including one for a privacy disclosure and one for a consent decision. Audit records are only useful if someone reads them: a break-the-glass policy needs a person who reviews every use.

## Withdrawal

A patient can withdraw consent. The record of what she once agreed stays, so earlier sharing can be explained: the Consent is updated to `inactive`, the server keeps both versions in its history, and decisions change from then on. Withdrawal does not recall what was already shared. The hospital still has what it saw during treatment; policies and law say what it must do with it.

## Consent in R5

Consent changed a good deal in R5. The main differences:

| R4 | R5 |
|---|---|
| `scope` | removed; `category` says what kind of consent it is |
| `patient` | `subject` |
| `performer`, `organization` | `grantor`, `grantee`, `manager`, `controller` |
| `policyRule`, `policy` | `regulatoryBasis`, `policyBasis` |
| `provision.type` on each nested provision (not on the root) | `decision` once, on the Consent; nested provisions are exceptions to it |

R5 also adds a separate **Permission** resource for access rules that are not a person's consent, such as an organisation's sharing agreement. If you work across versions, map Consent carefully ([Part 26](../versions-in-practice/)).

## Provenance

A **Provenance** records how a resource came to be: the `target` (what it describes), when it was `recorded`, the `activity` (create, update, delete…), the `agent`s (who, in what role, on whose behalf), the `entity`s it came from (a source document, an earlier version), a `reason`, and optionally a digital `signature`. Here a nurse, Moni Das, records a blood pressure reading for the clinic from a paper chart:

```json
{
  "resourceType": "Provenance",
  "target": [{ "reference": "Observation/2789" }],
  "recorded": "2026-12-23T16:02:11+00:00",
  "activity": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation", "code": "CREATE" }] },
  "agent": [{
    "type": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "author" }] },
    "who": { "reference": "Practitioner/2726" },
    "onBehalfOf": { "reference": "Organization/2758" }
  }],
  "entity": [{ "role": "source", "what": { "display": "Paper vital signs chart, follow-up clinic" } }]
}
```

Sent in one transaction with the reading itself, neither exists without the other. Provenance points at the data, not the other way round, so you find it with a reverse include ([Part 8](../search/)): `GET Observation?_id=2789&_revinclude=Provenance:target`. A correction is a new version of the reading, sent with `If-Match` as in the capstone, and a second Provenance with the activity `UPDATE`, a `reason`, and the earlier version as an entity with the role `revision`.

The specification says a Provenance's `target` should point at the specific version it describes, such as `Observation/2789/_history/2`. HAPI FHIR, by default, removes the version from references when it stores a resource, so both records then point at `Observation/2789`. The audit trail still works, through the `recorded` times and the resource's history, but a reader has to line them up. Check what your server does before you rely on versioned references.

Where Provenance earns its keep:

- **Data from elsewhere.** A result converted from HL7 v2 ([Part 28](../hl7-v2/)) or extracted from a form ([Part 27](../forms/)) can carry a Provenance naming the message or QuestionnaireResponse it came from.
- **Corrections and deletions.** Who changed what, and why, in a form other systems can read.
- **Exchange.** A shared record that holds data from many sources should say which source each resource came from; an exercise in the [HIE guide's capstone](../../hie/capstone/) adds one to every write.
- **Signatures.** `Provenance.signature` holds a digital signature over the target, for data that must be shown not to have changed.

## Things to try

1. Nasima also agrees that the university may access her blood pressure readings for research (`HRESCH`). Sketch the second Consent's provision. Should it repeat the deny rule for `PSY`?

   <details><summary>What you should see</summary>

   A root provision (with a period, if the agreement has one) and one nested rule: `type` `permit`, the university as the actor in the role `IRCP`, the purpose `HRESCH`, and `class` `Observation` (system `http://hl7.org/fhir/resource-types`), or a `code` for blood pressure. It need not repeat the `PSY` rule if whoever enforces it lets an explicit deny in any active consent win, because the first consent's `PSY` rule names no actor. If the enforcement treats each consent alone, it must. That is why the way consents combine has to be written down.

   </details>

2. The hospital asks for Nasima's four resources and gets three. What should its screen show?

   <details><summary>What you should see</summary>

   Something like "1 item is not shown because of the patient's consent", without saying what it is, so the doctor knows the list is incomplete and can ask through other channels. Showing nothing makes withheld look like absent.

   </details>

## Sources

- HL7 FHIR R4, *Consent* (including the definition of `provision.type` and the twelve examples), *Provenance* and *AuditEvent*, and the security labels in *Security Labels* ([hl7.org/fhir/R4/consent.html](https://hl7.org/fhir/R4/consent.html), [provenance.html](https://hl7.org/fhir/R4/provenance.html)).
- HL7 FHIR R5, *Consent* and *Permission* ([hl7.org/fhir/R5/consent.html](https://hl7.org/fhir/R5/consent.html)).
- HAPI FHIR, *Consent Interceptor* ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/security/consent_interceptor.html)), read December 2026.
- IHE, *Privacy Consent on FHIR* (PCF) 1.1.0 and *Basic Audit Log Patterns* (BALP) 1.1.4, IT Infrastructure ([profiles.ihe.net/ITI/PCF](https://profiles.ihe.net/ITI/PCF/), [profiles.ihe.net/ITI/BALP](https://profiles.ihe.net/ITI/BALP/)), read December 2026.
- HL7 terminology: consentscope, consentaction, v3 ActCode (OPTIN, OPTOUT, PSY), v3 ActReason (TREAT, ETREAT, HRESCH), v3 ParticipationType, v3 DataOperation and provenance-participant-type, checked through tx.fhir.org.

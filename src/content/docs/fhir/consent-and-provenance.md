---
title: "Consent and Provenance"
description: "Record a patient's consent to share data with Consent, and enforce it with your own code: provisions, actors, purposes, periods and security labels, break-the-glass access with an AuditEvent, and withdrawal. Then record where data came from and who changed it, with Provenance."
sidebar:
  order: 30
  label: "30. Consent and Provenance"
---

Two questions follow data around once it is shared. **May this person see it?** A patient has agreed to some uses of her record and not others, and the law usually says what needs her agreement. **Where did it come from?** A reading on a screen is only as good as what you know about who recorded it, when, from what, and whether anyone changed it since. FHIR has a resource for each: **Consent** and **Provenance**.

This part records a patient's consent to share her record with the district hospital, then writes the code that enforces it, because FHIR itself does not. Then it records the provenance of a reading and of its correction.

## Run it

Start a FHIR server, as for the capstone ([Part 21](../capstone/#run-it)), or use the workbench:

:::note[In the workbench]
The `fhir` profile already runs the server. See [running the examples](../../run-the-examples/).
:::

From `examples/fhir`:

```bash
pip install requests
python3 consent/run.py
```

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
    "type": "permit",
    "period": { "start": "2026-12-24", "end": "2027-12-24" },
    "actor": [{ "role": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "IRCP" }] },
                "reference": { "reference": "Organization/2759" } }],
    "action": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/consentaction", "code": "access" }] }],
    "purpose": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "TREAT" }],
    "provision": [{ "type": "deny", "securityLabel": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY" }] }]
  }
}
```

The parts:

| Element | Here | Means |
|---|---|---|
| `scope` | `patient-privacy` | a consent about sharing data (others: treatment, research, advance directives) |
| `patient`, `performer`, `organization` | Nasima; Nasima; the clinic | whose data, who agreed, who manages the consent |
| `policyRule` | `OPTIN` | the policy it works under: nothing is shared unless she agrees |
| `provision` | a tree of rules | what is permitted and denied |
| `sourceAttachment`, `sourceReference` | (none here) | the signed form or document the consent came from |

**Provisions** are the heart of it. Each has a `type`, `permit` or `deny`, and conditions: `actor` (who), `action` (access, collect, use, disclose, correct), `purpose` (treatment, payment, research, emergency treatment…), `period`, `class` (resource types), `code`, `securityLabel`, `dataPeriod` and `data` (specific resources). A provision applies only when all its conditions match. **Nested provisions are exceptions to their parent.** And when no provision matches, the `policyRule` decides: under `OPTIN`, nothing is shared. Read Nasima's from the outside in:

```mermaid
flowchart TB
  P["policy: opt-in<br/>(no match means no sharing)"] --> B["permit the district hospital<br/>to access, for treatment,<br/>24 Dec 2026 – 24 Dec 2027"]
  B --> C["except: deny data<br/>labelled PSY"]
```

This shape, a root `permit` with the conditions and a nested `deny` for the exception, is the usual way to write an opt-in consent in R4, and it maps directly to R5 (below).

## Enforcing it

A FHIR server stores a Consent like any other resource; it does not, by itself, refuse requests that break it. Enforcement is a decision made on every request, by something that knows who is asking and why: an access control service in front of the server, an interoperability layer (the [HIE guide's Part 16](../../hie/consent/) enforces consent in one), or the server's own security code. `consent/consent.py` is a small version of that decision:

```python
decide(consents, request)                         # -> ("permit" | "deny", reason)
filter_resources(consents, request, resources)    # -> what may be shared, and what is withheld
```

A request says who is asking (`actor`), why (`purpose`), for what (`action`), when, and about which resource. For each active consent, the function finds the most specific provision that matches: it walks the tree, and a nested provision that matches overrides its parent. If nothing matches, the consent's policy decides.

```text
== Decide: the district hospital asks for her record, for treatment
ok   shared: the hypertension, the medicine and the blood pressure: Blood pressure, Essential hypertension, amlodipine
ok   withheld: the psychiatric diagnosis (the nested deny): Depressive disorder: Consent/2787, provision at depth 1

== Decide: requests the consent does not cover
ok   the same hospital, for research: deny: outside the terms of every active consent
ok   the university, for treatment: deny: outside the terms of every active consent
ok   the hospital, after the consent's year: deny: outside the terms of every active consent
```

The ids vary between runs.

### Failing closed

Enforcement code is the one place where a small slip opens data. An earlier version of this sample answered "the opposite of the base provision" when nothing matched; a consent whose only rule was "deny the university" then permitted everyone else. `decide()` now follows three rules, and `run.py` tests each one:

- **No match means the policy's default**: deny under `OPTIN`, permit only under `OPTOUT`, and deny for any policy the code does not know.
- **All active consents count.** An explicit deny in any of them wins, then an explicit permit in any of them, then the default. A newer, narrower consent adds to an older one instead of silently replacing it.
- **No consent means deny.**

```text
== Decide: what enforcement code must not get wrong
ok   a consent that only refuses the university does not open the record to others: outside the terms of every active consent
ok   a newer consent for research adds to the older one; it does not replace it: hospital: Consent/2787, provision at depth 0; university: Consent/research, provision at depth 0
ok   the same refusal under an opt-out policy shares with the hospital: outside every consent's terms; the policy is opt-out
ok   under a policy the code does not know, it denies: outside the terms of every active consent
```

How consents combine is a policy decision, and jurisdictions differ; write yours down and test it the same way, with requests that must be refused.

The request's `actor` and `purpose` are the hard part in a real system. They must come from somewhere the requester cannot forge: an authenticated token ([Part 14](../security/)), with the purpose as a claim or a scope, issued by a service that knows the requester's role. IHE's **Privacy Consent on FHIR** (PCF) profile describes this, with consent decisions carried in OAuth tokens.

Two more things a decision must handle:

- **Withheld is not the same as absent.** The hospital gets three resources, not four. If its doctor believes the list is complete, that can mislead. Many policies require the response to say that something was withheld, without saying what, so the doctor can ask through other channels.
- **Security labels must be applied.** The nested deny works only because the diagnosis carries `PSY`. Labelling, by hand or by rules on codes, is part of the system, and the weak point of most of them.

## Break the glass

In an emergency, a doctor may need a record the consent does not open to them. Most policies allow **break-the-glass** access: permitted, but recorded, and reviewed afterwards. This is the organisation's policy, not the patient's consent, so `decide()` handles the purpose `ETREAT` (emergency treatment) before it looks at any consent, under two rules of its own: the requester must hold an emergency role, and information labelled `PSY` stays sealed even then. The script records the access in an **AuditEvent**:

```text
== Break the glass: an emergency, at a hospital the consent does not name
ok   emergency treatment by an emergency clinician is permitted: emergency treatment (break the glass): permitted, and must be audited
ok   anyone else claiming an emergency is refused: break the glass needs an emergency role, not 'receptionist'
ok   an emergency does not open the psychiatric diagnosis: emergency access does not open sealed information (PSY)
ok   and the access is recorded in an AuditEvent: AuditEvent/2788
```

The role, like the actor and the purpose, must come from an authenticated source, never from the request itself. Whether an emergency may override a refusal, and which labels it may open, is set by law and local policy; the sample's choices are examples.

AuditEvent records who did what to which data, when, for what purpose, and whether it succeeded. IHE's **Basic Audit Log Patterns** (BALP) profile says how to fill it in for common events. Audit records are only useful if someone reads them: a break-the-glass policy needs a person who reviews every use.

## Withdrawal

A patient can withdraw consent. The record of what she once agreed stays, so earlier sharing can be explained; the Consent becomes `inactive`, and decisions change from then on:

```text
== She withdraws her consent
ok   the Consent is updated to inactive
ok   the hospital's treatment request is now denied: no active consent
ok   the server keeps both versions of the Consent
```

Withdrawal does not recall what was already shared. The hospital still has what it saw during treatment; policies and law say what it must do with it.

## Consent in R5

Consent changed a good deal in R5. The main differences:

| R4 | R5 |
|---|---|
| `scope` | removed; `category` says what kind of consent it is |
| `patient` | `subject` |
| `performer`, `organization` | `grantor`, `grantee`, `manager`, `controller` |
| `policyRule`, `policy` | `regulatoryBasis`, `policyBasis` |
| `provision.type` on every provision | `decision` once, on the Consent; nested provisions are exceptions to it |

R5 also adds a separate **Permission** resource for access rules that are not a person's consent, such as an organization's sharing agreement. If you work across versions, map Consent carefully ([Part 26](../versions-in-practice/)).

## Provenance

A **Provenance** records how a resource came to be: the `target` (what it describes), when it was `recorded`, the `activity` (create, update, delete…), the `agent`s (who, in what role, on whose behalf), the `entity`s it came from (a source document, an earlier version), a `reason`, and optionally a digital `signature`.

The script records a blood pressure reading with its Provenance, in one transaction so neither exists without the other:

```json
{
  "resourceType": "Provenance",
  "target": [{ "reference": "urn:uuid:…" }],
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

Provenance points at the data, not the other way round, so you find it with a reverse include ([Part 8](../search/)):

```text
== Provenance: who recorded a new reading, on whose behalf, from what
ok   the reading and its Provenance are stored together
ok   _revinclude finds the Provenance that points at the reading: author Practitioner/2726 on behalf of Organization/2758
```

Then the nurse finds a mistake: the chart says 164, not 146. She corrects the reading (a new version, sent with `If-Match`, as in the capstone) and records why:

```text
== Provenance: a correction
ok   the reading is corrected (a new version): W/"2"
ok   two Provenance records: created, then corrected: CREATE -> Observation/2789; UPDATE -> Observation/2789
ok   the correction says why: Systolic value mistyped as 146; the chart says 164
ok   this server dropped the version from the stored references (HAPI's default): sent Observation/2789/_history/2, stored Observation/2789
ok   the history still has both versions, which the recorded times line up with: v1 146, v2 164
```

Note the fourth line. The specification says a Provenance's `target` should point at the specific version it describes, `Observation/2789/_history/2`. HAPI FHIR, by default, removes the version from references when it stores a resource, so both Provenance records point at `Observation/2789`. The audit trail still works, through the `recorded` times and the resource's history, but a reader has to line them up. The HAPI library has options to keep versions on chosen paths; check what your server does before you rely on versioned references.

Where Provenance earns its keep:

- **Data from elsewhere.** A result converted from HL7 v2 ([Part 28](../hl7-v2/)) or extracted from a form ([Part 27](../forms/)) can carry a Provenance naming the message or QuestionnaireResponse it came from.
- **Corrections and deletions.** Who changed what, and why, in a form other systems can read.
- **Exchange.** A shared record that holds data from many sources should say which source each resource came from. IHE's profiles for health information exchange use Provenance for this.
- **Signatures.** `Provenance.signature` holds a digital signature over the target, for data that must be shown not to have changed.

## Things to try

Run `python3 consent/run.py` first, so the patient and her record are on the server. Exercise 1 works in memory, with `decide()`; the others write to the local server.

1. Write a second consent for Nasima that permits the university to access her record for research (`HRESCH`), but only `Observation` resources (`class`, with the system `http://hl7.org/fhir/resource-types`). Call `decide()` with both consents (set the first back to `active`) for the university's research request, the university's treatment request and the hospital's treatment request, on each of her five resources.

   <details><summary>What you should see</summary>

   University, research: only the two Observations (the blood pressure in her record and the reading recorded with its Provenance) are permitted; the Conditions and the MedicationStatement are denied. University, treatment: everything denied. Hospital, treatment: as before, everything but the PSY-labelled diagnosis. The research consent adds a permission without touching the first. Notice that it has no nested deny for `PSY`: had the diagnosis been an Observation, research would see it. Exceptions do not carry over from one consent to another.

   </details>

2. Make `filter_resources()` also return a count of withheld resources, and think about what the hospital's screen should show.

   <details><summary>What you should see</summary>

   For the hospital's request: 3 shared, 1 withheld. A good screen says "1 item is not shown because of the patient's consent" without saying what it is, so the doctor knows the list is incomplete and can ask. Showing nothing makes withheld look like absent, which is the danger named above.

   </details>

3. Record a Provenance for the lab results from [Part 28](../hl7-v2/), with an entity whose `what` names the v2 message by its control id.

   <details><summary>What you should see</summary>

   A Provenance with `target` pointing at each Observation and the DiagnosticReport, `activity` `CREATE`, an `agent` for the listener (a Device) on behalf of the clinic, and `entity: [{"role": "source", "what": {"identifier": {"system": "…/v2-message", "value": "DHL20261222-0117"}}}]`. `GET DiagnosticReport?_id=…&_revinclude=Provenance:target` finds it. Anyone asking "where did this potassium come from?" can then trace it to one message in the listener's log.

   </details>

4. Delete the reading (`DELETE Observation/<id>`, using the id `run.py` printed). What happens? What would you have to do to delete it and keep an audit trail?

   <details><summary>What you should see</summary>

   HAPI refuses with `409 Conflict`: "Unable to delete Observation/2789 because at least one resource has a reference to this resource. First reference found was resource Provenance/2790 in path Provenance.target". HAPI enforces referential integrity on delete by default. To delete, you must delete the Provenance records first, which removes the trail, or turn the check off in the server's settings. Either way the delete is a decision someone makes deliberately. For an erasure request, keep the AuditEvent saying that it happened, without the data. For a clinical mistake, mark the Observation `entered-in-error` instead of deleting it.

   </details>

## Sources

- HL7 FHIR R4, *Consent*, *Provenance* and *AuditEvent*, and the security labels in *Security Labels* ([hl7.org/fhir/R4/consent.html](https://hl7.org/fhir/R4/consent.html), [provenance.html](https://hl7.org/fhir/R4/provenance.html)).
- HL7 FHIR R5, *Consent* and *Permission* ([hl7.org/fhir/R5/consent.html](https://hl7.org/fhir/R5/consent.html)).
- IHE, *Privacy Consent on FHIR* (PCF) and *Basic Audit Log Patterns* (BALP), IT Infrastructure ([profiles.ihe.net/ITI](https://profiles.ihe.net/ITI/)).
- HL7 terminology: consentscope, consentaction, v3 ActCode (OPTIN, PSY), v3 ActReason (TREAT, ETREAT, HRESCH), v3 ParticipationType, v3 DataOperation and provenance-participant-type, checked through tx.fhir.org.
- Run against HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`), December 2026.

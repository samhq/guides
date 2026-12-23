---
title: "Consent and Provenance"
description: "Record a patient's consent to share data with Consent, and enforce it with your own code: provisions, actors, purposes, periods and security labels, break-the-glass access with an AuditEvent, and withdrawal. Then record where data came from and who changed it, with Provenance."
sidebar:
  order: 27
  label: "27. Consent and Provenance"
---

Two questions follow data around once it is shared. **May this person see it?** A patient has agreed to some uses of her record and not others, and the law usually says what needs her agreement. **Where did it come from?** A reading on a screen is only as good as what you know about who recorded it, when, from what, and whether anyone changed it since. FHIR has a resource for each: **Consent** and **Provenance**.

This part records a patient's consent to share her record with the district hospital, then writes the code that enforces it, because FHIR itself does not. Then it records the provenance of a reading and of its correction.

## Run it

Start a FHIR server, as for the capstone ([Part 20](../capstone/#run-it)), or use the workbench:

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
  "patient": { "reference": "Patient/2801" },
  "dateTime": "2026-12-23T16:02:11+00:00",
  "performer": [{ "reference": "Patient/2801" }],
  "organization": [{ "reference": "Organization/2767" }],
  "policyRule": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "OPTIN" }] },
  "provision": {
    "type": "deny",
    "provision": [{
      "type": "permit",
      "period": { "start": "2026-12-23", "end": "2027-12-23" },
      "actor": [{ "role": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "IRCP" }] },
                  "reference": { "reference": "Organization/2768" } }],
      "action": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/consentaction", "code": "access" }] }],
      "purpose": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "TREAT" }],
      "provision": [{ "type": "deny", "securityLabel": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "PSY" }] }]
    }]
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

**Provisions** are the heart of it. Each has a `type`, `permit` or `deny`, and conditions: `actor` (who), `action` (access, collect, use, disclose, correct), `purpose` (treatment, payment, research, emergency treatment…), `period`, `class` (resource types), `code`, `securityLabel`, `dataPeriod` and `data` (specific resources). **Nested provisions are exceptions to their parent.** Read Nasima's from the outside in:

```mermaid
flowchart TB
  A["deny everything<br/>(opt-in)"] --> B["except: permit the district hospital<br/>to access, for treatment,<br/>23 Dec 2026 – 23 Dec 2027"]
  B --> C["except: deny data<br/>labelled PSY"]
```

## Enforcing it

A FHIR server stores a Consent like any other resource; it does not, by itself, refuse requests that break it. Enforcement is a decision made on every request, by something that knows who is asking and why: an access control service in front of the server, an interoperability layer (the [HIE guide's Part 16](../../hie/consent/) enforces consent in one), or the server's own security code. `consent/consent.py` is a small version of that decision:

```python
decide(consents, request)                         # -> ("permit" | "deny", reason)
filter_resources(consents, request, resources)    # -> what may be shared, and what is withheld
```

A request says who is asking (`actor`), why (`purpose`), for what (`action`), when, and about which resource. The function finds the most specific provision that matches: it walks the tree, and a nested provision that matches overrides its parent.

```text
== Decide: the district hospital asks for her record, for treatment
ok   shared: the hypertension, the medicine and the blood pressure: Blood pressure, Essential hypertension, amlodipine
ok   withheld: the psychiatric diagnosis (the nested deny): Depressive disorder: Consent/2806, provision at depth 2

== Decide: requests the consent does not cover
ok   the same hospital, for research: deny: Consent/2806, provision at depth 0
ok   the university, for treatment: deny: Consent/2806, provision at depth 0
ok   the hospital, after the consent's year: deny: Consent/2806, provision at depth 0
```

The request's `actor` and `purpose` are the hard part in a real system. They must come from somewhere the requester cannot forge: an authenticated token ([Part 14](../security/)), with the purpose as a claim or a scope, issued by a service that knows the requester's role. IHE's **Privacy Consent on FHIR** (PCF) profile describes this, with consent decisions carried in OAuth tokens.

Two more things a decision must handle:

- **Withheld is not the same as absent.** The hospital gets three resources, not four. If its doctor believes the list is complete, that can mislead. Many policies require the response to say that something was withheld, without saying what, so the doctor can ask through other channels.
- **Security labels must be applied.** The nested deny works only because the diagnosis carries `PSY`. Labelling, by hand or by rules on codes, is part of the system, and the weak point of most of them.

## Break the glass

In an emergency, a doctor may need a record the consent does not open to them. Most policies allow **break-the-glass** access: permitted, but recorded, and reviewed afterwards. `decide()` permits the purpose `ETREAT` (emergency treatment) for anyone, and the script records the access in an **AuditEvent**:

```text
== Break the glass: an emergency, at a hospital the consent does not name
ok   emergency treatment is permitted: emergency treatment (break the glass): permitted, and must be audited
ok   and the access is recorded in an AuditEvent: AuditEvent/2818
```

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

R5 also adds a separate **Permission** resource for access rules that are not a person's consent, such as an organization's sharing agreement. If you work across versions, map Consent carefully ([Part 23](../versions-in-practice/)).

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
    "who": { "reference": "Practitioner/2770" },
    "onBehalfOf": { "reference": "Organization/2767" }
  }],
  "entity": [{ "role": "source", "what": { "display": "Paper vital signs chart, follow-up clinic" } }]
}
```

Provenance points at the data, not the other way round, so you find it with a reverse include ([Part 8](../search/)):

```text
== Provenance: who recorded a new reading, on whose behalf, from what
ok   the reading and its Provenance are stored together
ok   _revinclude finds the Provenance that points at the reading: author Practitioner/2770 on behalf of Organization/2767
```

Then the nurse finds a mistake: the chart says 164, not 146. She corrects the reading (a new version, sent with `If-Match`, as in the capstone) and records why:

```text
== Provenance: a correction
ok   the reading is corrected (a new version): W/"2"
ok   two Provenance records: created, then corrected: CREATE -> Observation/2808; UPDATE -> Observation/2808
ok   the correction says why: Systolic value mistyped as 146; the chart says 164
ok   this server dropped the version from the stored references (HAPI's default): sent Observation/2808/_history/2, stored Observation/2808
ok   the history still has both versions, which the recorded times line up with: v1 146, v2 164
```

Note the fourth line. The specification says a Provenance's `target` should point at the specific version it describes, `Observation/2808/_history/2`. HAPI FHIR, by default, removes the version from references when it stores a resource, so both Provenance records point at `Observation/2808`. The audit trail still works, through the `recorded` times and the resource's history, but a reader has to line them up. The HAPI library has options to keep versions on chosen paths; check what your server does before you rely on versioned references.

Where Provenance earns its keep:

- **Data from elsewhere.** A result converted from HL7 v2 ([Part 25](../hl7-v2/)) or extracted from a form ([Part 24](../forms/)) can carry a Provenance naming the message or QuestionnaireResponse it came from.
- **Corrections and deletions.** Who changed what, and why, in a form other systems can read.
- **Exchange.** A shared record that holds data from many sources should say which source each resource came from. IHE's profiles for health information exchange use Provenance for this.
- **Signatures.** `Provenance.signature` holds a digital signature over the target, for data that must be shown not to have changed.

## Things to try

1. Add a second nested provision that permits the university to access the record for research (`HRESCH`), but only `Observation` resources (`class`). Which requests change?
2. Make `filter_resources()` return a count of withheld resources, and think about what the hospital's screen should show.
3. Record a Provenance for the lab results from [Part 25](../hl7-v2/), with an entity whose `what` names the v2 message by its control id.
4. Delete a reading and record a Provenance with activity `DELETE`. Can you still find the Provenance? What does it point at?

## Sources

- HL7 FHIR R4, *Consent*, *Provenance* and *AuditEvent*, and the security labels in *Security Labels* ([hl7.org/fhir/R4/consent.html](https://hl7.org/fhir/R4/consent.html), [provenance.html](https://hl7.org/fhir/R4/provenance.html)).
- HL7 FHIR R5, *Consent* and *Permission* ([hl7.org/fhir/R5/consent.html](https://hl7.org/fhir/R5/consent.html)).
- IHE, *Privacy Consent on FHIR* (PCF) and *Basic Audit Log Patterns* (BALP), IT Infrastructure ([profiles.ihe.net/ITI](https://profiles.ihe.net/ITI/)).
- HL7 terminology: consentscope, consentaction, v3 ActCode (OPTIN, PSY), v3 ActReason (TREAT, ETREAT, HRESCH), v3 ParticipationType, v3 DataOperation and provenance-participant-type, checked through tx.fhir.org.
- Run against HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`), December 2026.

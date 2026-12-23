---
title: "HL7 v2 to FHIR"
description: "Read HL7 version 2, the messages most hospital systems still send: segments, fields, components, escapes, ADT and ORU, MLLP and acknowledgements. Then turn them into FHIR, following HL7's v2-to-FHIR mappings, with a parser, a mapper and an MLLP listener in Python."
sidebar:
  order: 25
  label: "25. HL7 v2 to FHIR"
---

Most of the data a hospital moves between its systems does not travel as FHIR. It travels as **HL7 version 2**, a message format from the late 1980s that is still the workhorse of hospital integration: admissions, lab orders and results, radiology, pharmacy, billing. A lab system that sends results today almost certainly sends v2. If you build FHIR systems that talk to hospitals, you will receive v2 messages and need to turn them into FHIR.

This part reads two messages from the district hospital, a registration and a lab result, and turns them into FHIR: first by hand, to understand the format; then with a small parser, a mapper that follows HL7's official v2-to-FHIR mappings, and a listener that receives messages the way hospitals send them.

## Run it

Start a FHIR server, as for the capstone ([Part 20](../capstone/#run-it)), or use the workbench:

:::note[In the workbench]
The `fhir` profile already runs the server. See [running the examples](../../run-the-examples/).
:::

From `examples/fhir`:

```bash
pip install requests
python3 v2/run.py
```

It parses the messages in `v2/messages/`, converts them, starts the listener, sends both messages to it, and checks what reached the server.

## A v2 message

Here is the lab result, `oru_r01.hl7`, one segment per line (shortened on the right):

```text
MSH|^~\&|DHLIS|NORTHBROOK DH|CLINIC|RIVERSIDE|20261222143000+0600||ORU^R01^ORU_R01|DHL20261222-0117|P|2.5.1
PID|1||DH-77812^^^NORTHBROOK DH^MR~CN-000318^^^RIVERSIDE^MR||Sultana^Shirin^^^Mrs||19680517|F
ORC|RE|RV-ORD-2291^RIVERSIDE|L-88213^NORTHBROOK DH
OBR|1|RV-ORD-2291^RIVERSIDE|L-88213^NORTHBROOK DH|24362-6^Renal function 2000 panel - Serum or Plasma^LN|||20261222081000+0600|…|F
OBX|1|NM|2951-2^Sodium [Moles/volume] in Serum or Plasma^LN||139|mmol/L^mmol/L^UCUM|135-145|N|||F|||20261222081000+0600
OBX|2|NM|2823-3^Potassium [Moles/volume] in Serum or Plasma^LN||5.6|mmol/L^mmol/L^UCUM|3.5-5.1|H|||F|||20261222081000+0600
NTE|1|L|Potassium repeated: sample not haemolysed \T\ result confirmed.
OBX|3|NM|2160-0^Creatinine [Mass/volume] in Serum or Plasma^LN||1.1|mg/dL^mg/dL^UCUM|0.5-1.1|N|||F|||20261222081000+0600
```

Plain text, with a structure you can learn in ten minutes:

| Level | Separator | Example |
|---|---|---|
| **Segment** | a carriage return (`\r`, not a newline) | `PID|…` is one segment; its first three letters are its name |
| **Field** | `|` | `PID-7`, the seventh field, is `19680517`, the date of birth |
| **Repetition** | `~` | `PID-3` repeats: two identifiers |
| **Component** | `^` | `PID-5` is `Sultana^Shirin^^^Mrs`: family name, given name, …, prefix |
| **Subcomponent** | `&` | rare; inside a component |

Positions are written `SEG-field.component`: `PID-5.2` is the given name. The separators are declared in the first segment: `MSH-1` is `|` and `MSH-2` is `^~\&`, which is why MSH counts its fields one differently from other segments. When a value contains a separator, it is **escaped**: `\T\` in the NTE stands for `&`, `\F\` for `|`, `\S\` for `^`.

The segments of this message:

| Segment | Holds | Key fields |
|---|---|---|
| **MSH** | the header | sender (MSH-3, -4), receiver (-5, -6), time (-7), message type (-9), control id (-10), version (-12) |
| **PID** | the patient | identifiers (-3), name (-5), birth date (-7), sex (-8), address (-11) |
| **ORC**, **OBR** | the order and what was tested | placer order number, the clinic's (-2); filler order number, the lab's (-3); test (OBR-4) |
| **OBX** | one result | value type (-2), test (-3), value (-5), units (-6), reference range (-7), flag (-8), status (-11), time (-14) |
| **NTE** | a note on the segment before it | text (-3) |

**Message types** name an event: `ORU^R01` is an unsolicited observation result; `ADT^A04` registers an outpatient; `ADT^A01` admits an inpatient; `ADT^A08` updates patient information; `ORM^O01` or `OML^O21` orders a test. The other example, `adt_a04.hl7`, registers the patient at the hospital's outpatient department, with a PV1 segment for the visit.

Each segment's structure is in the v2 standard, which HL7 publishes free of charge (you register to download it). Versions run from 2.1 to 2.9 and later; 2.3 and 2.5.1 are the most common in the field, and new versions add fields at the end without breaking old ones.

## Reading it with code

`v2/hl7v2.py` is a parser in about 150 lines. It splits on the separators, decodes escapes, and lets you ask for a position:

```python
msg = parse(text)
msg.type                       # 'ORU^R01'
msg["PID"].get(5, 1, 1)        # 'Sultana': PID-5, first repetition, first component
msg["PID"].repeats(3)          # [['DH-77812', '', '', 'NORTHBROOK DH', 'MR'], ['CN-000318', '', '', 'RIVERSIDE', 'MR']]
msg.segments("OBX")            # the three results
```

```text
== Parse: what a v2 message holds
ok   message type and control id from MSH-9 and MSH-10: ADT^A04 DH20261221-0042
ok   PID-3 has two repetitions: the hospital's number and the clinic's
ok   PID-5 components: family name, given name, prefix
ok   escape sequences are decoded (\T\ is the & character): Potassium repeated: sample not haemolysed & result confirmed.
ok   v2 dates become FHIR dates
```

v2 dates are compact: `20261222081000+0600` is 22 December 2026, 08:10:00 at UTC+6, which FHIR writes as `2026-12-22T08:10:00+06:00`.

For real work, use a maintained library: **HAPI HL7v2** (Java), **NHapi** (.NET), **python-hl7** or **hl7apy** (Python). They know every segment of every version and handle the cases this parser skips.

## The mappings

HL7 publishes the **HL7 Version 2 to FHIR** implementation guide, release 1.0.0 (STU 1), mapping v2 messages, segments, data types and code tables to FHIR R4. It is the place to start a mapping, because it records decisions that took the authors years to agree. For the fields here:

| v2 | FHIR | Notes |
|---|---|---|
| PID-3 | `Patient.identifier` | the assigning authority (PID-3.4) becomes the identifier `system` |
| PID-5 | `Patient.name` | family, given, prefix |
| PID-7 | `Patient.birthDate` | |
| PID-8 | `Patient.gender` | table 0001: F → `female`, M → `male`, O → `other`, U → `unknown` |
| PV1-2 | `Encounter.class` | table 0004: O (outpatient) → `AMB` |
| PV1-19 | `Encounter.identifier` | the visit number |
| OBR-3 | `DiagnosticReport.identifier` | the filler (lab) order number |
| OBR-2 | `DiagnosticReport.basedOn` | the placer order: the clinic's own order |
| OBR-4 | `DiagnosticReport.code` | |
| OBR-25 | `DiagnosticReport.status` | table 0123 |
| OBX-3 | `Observation.code` | |
| OBX-5, OBX-6 | `Observation.value[x]` | OBX-2 picks the type: `NM` → `valueQuantity`, with OBX-6 as the unit |
| OBX-7 | `Observation.referenceRange` | as `text`; also `low` and `high` when the text parses |
| OBX-8 | `Observation.interpretation` | table 0078 → v3 ObservationInterpretation: H, L, N… |
| OBX-11 | `Observation.status` | table 0085: F → `final`, P → `preliminary`, C → `corrected` |
| OBX-14 | `Observation.effectiveDateTime` | |
| NTE after an OBX | `Observation.note` | |

`v2/to_fhir.py` implements these for ADT^A04 and ORU^R01. Each message becomes one **transaction Bundle** ([Part 9](../bundles-and-transactions/)). The potassium result becomes:

```json
{
  "resourceType": "Observation",
  "identifier": [{ "system": "https://northbrook-dh.example/sid/lab-order", "value": "L-88213-2" }],
  "status": "final",
  "category": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory" }] }],
  "code": { "coding": [{ "system": "http://loinc.org", "code": "2823-3", "display": "Potassium [Moles/volume] in Serum or Plasma" }] },
  "subject": { "reference": "urn:uuid:e60e50fe-…" },
  "effectiveDateTime": "2026-12-22T08:10:00+06:00",
  "valueQuantity": { "value": 5.6, "unit": "mmol/L", "system": "http://unitsofmeasure.org", "code": "mmol/L" },
  "referenceRange": [{ "text": "3.5-5.1", "low": { "value": 3.5, "unit": "mmol/L", … }, "high": { "value": 5.1, "unit": "mmol/L", … } }],
  "interpretation": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation", "code": "H" }] }],
  "note": [{ "text": "Potassium repeated: sample not haemolysed & result confirmed." }]
}
```

```text
== Convert: v2 to FHIR transaction Bundles
ok   ADT^A04 becomes a Patient, a Practitioner and an Encounter: Patient, Practitioner, Encounter
ok   the patient is created only if the clinic number is new (ifNoneExist)
ok   PID-8 F maps to gender female (table 0001)
ok   PV1-2 O maps to Encounter class AMB (table 0004)
ok   ORU^R01 becomes a DiagnosticReport and three Observations
ok   potassium: value, UCUM unit, range and the H flag (table 0078)
ok   the NTE after potassium becomes its note
```

The official mappings answer *where* each field goes. Every interface still has to decide things they cannot:

- **Identifier systems.** v2 names assigning authorities with local strings like `NORTHBROOK DH`; FHIR needs URIs. `to_fhir.py` has a table, `AUTHORITIES`, and refuses an identifier whose authority it does not know. Agreeing that table is part of every interface project.
- **Matching the patient.** The hospital sends its own number and, here, the clinic's. The mapper matches on the clinic's number with a conditional create, so the patient is created only if the clinic has no record yet. It does not overwrite the clinic's record with the hospital's demographics: whether an ADT message should update your data is a decision, not a mapping. (Matching patients without a shared number is the job of record linkage and client registries, which the [HIE guide](../../hie/patient-identity/) covers.)
- **Duplicates.** Each Observation gets an identifier made of the lab's order number and the OBX set id, and is created only if new. A resent message does not double the results.
- **Local codes.** These messages use LOINC. Many labs send their own codes, which need a map to LOINC first ([terminology Part 9](../../terminology/mapping/)).
- **Local habits.** Senders put things in odd fields, send a Z-segment of their own, or leave required fields empty. Real mappings are built from real messages: ask each sender for a sample of every message type, and test with them.

## Sending and acknowledging: MLLP

v2 messages usually travel over **MLLP**, the Minimal Lower Layer Protocol: a TCP connection on which each message is framed by a start byte (`0x0B`) and two end bytes (`0x1C 0x0D`). The receiver answers every message with an **acknowledgement**, an `ACK` message whose MSA segment carries a code and the control id of the message it answers:

| MSA-1 | Means | The sender should |
|---|---|---|
| `AA` | accepted: stored | send the next message |
| `AE` | error: understood but could not be processed | fix the data, or ask someone to |
| `AR` | rejected: not even understood | check the message format and connection settings |

`v2/mllp.py` is a listener that parses each message, converts it and sends the transaction to the FHIR server, then answers `AA` if the server stored it, or `AE` with the reason in an ERR segment. It also has `send()`, what the hospital system does. `run.py` starts the listener and sends both messages:

```text
== Send: the hospital sends both messages over MLLP
ok   adt_a04.hl7: ACK with MSA-1 AA: AA for DH20261221-0042
ok   oru_r01.hl7: ACK with MSA-1 AA: AA for DHL20261222-0117

== Read back from the FHIR server
ok   one patient, with both identifiers
ok   the report and its three results: DiagnosticReport/2711, Renal function 2000 panel - Serum or Plasma
ok   the high potassium can be found by code
ok   the encounter
```

The ACK matters more than it looks. A sender that gets no ACK sends again, so a receiver must expect duplicates, which is why the conditional creates matter:

```text
== Send the lab message again (a resend after a lost ACK)
ok   accepted again
ok   still one report and three results (conditional creates)
```

And a receiver must say clearly when it cannot use a message. Because each message is one transaction, a failure stores nothing:

```text
== Messages the clinic cannot process
ok   a value that is not a number: AE, with the reason in ERR: OBX-5 '5,6' is not a number
ok   an identifier from an unknown hospital: AE: unknown assigning authority 'SOUTHFIELD' for MR
ok   nothing from the failed messages was stored
ok   an unhandled message type is refused: message type ADT^A08 is not handled
```

The hospital's interface team sees the AE and the reason, and can fix the data or the configuration. A listener that answers AA to everything and drops what it cannot use is worse than none: everyone believes the data arrived.

To run the listener on its own, `python3 v2/mllp.py`, then send it a file from another terminal:

```bash
python3 -c "import sys; sys.path.insert(0, 'v2'); import mllp; print(mllp.send(open('v2/messages/oru_r01.hl7', newline='').read()).replace('\r', '\n'))"
```

MLLP itself has no encryption or authentication. Hospitals run it inside their own network, or wrap it in TLS or a VPN; never expose an MLLP port to the internet.

## In production: integration engines

Few organisations write their own listeners. They use an **integration engine**, which receives messages in many formats, routes them, transforms them, retries failures, keeps a log of every message, and alerts someone when a feed stops:

- **Open Integration Engine**, a community fork, hosted at the Eclipse Foundation, of the last open-source release of **Mirth Connect**. NextGen made Mirth Connect commercial-only from version 4.6, in March 2025; 4.5.2 was its last open-source release.
- **OpenHIM**, the interoperability layer from the OpenHIE community, often used in national programmes with *mediators* that do conversions like this part's. The [HIE guide](../../hie/the-interoperability-layer/) runs it, and writes a mediator in [its Part 5](../../hie/mediators/).
- Commercial engines such as Rhapsody, InterSystems HealthShare and Iguana, and the conversion services of the cloud providers, such as Microsoft's open-source **FHIR Converter**, which uses Liquid templates for v2 to FHIR.

Whatever you use, the work in this part stays the same: know the messages, agree identifiers and codes, follow the published mappings, keep every conversion repeatable, and acknowledge honestly.

## Things to try

1. Change OBX-11 of the potassium result to `C` (corrected) and the value to `5.2`, then send it again. What happens, and why? What would the mapper need to do to apply a correction?
2. Add an ADT^A08 (update patient information) handler. Should it update the clinic's record? Which fields?
3. Write a message with a value type of `ST` (a string), such as a result reported as `>10`. What does the mapper produce?
4. Send the listener a message with newlines instead of carriage returns between segments. The parser accepts it; should it?

## Sources

- HL7, *HL7 Version 2 to FHIR* 1.0.0 (STU 1): segment, data type and vocabulary maps, including the OBX-to-Observation map and the ConceptMaps for tables 0001, 0004, 0078 and 0085 ([hl7.org/fhir/uv/v2mappings](https://hl7.org/fhir/uv/v2mappings/)).
- HL7, *Version 2 Product Suite*, v2.5.1 and later: message structures, segments, data types, encoding rules and acknowledgements; and the MLLP transport specification, from HL7 International's standards pages ([hl7.org](https://www.hl7.org/)).
- LOINC 2.83, through tx.fhir.org: 24362-6, 2951-2, 2823-3 and 2160-0. LOINC is copyright Regenstrief Institute, Inc., free to use under the LOINC licence.
- NextGen Healthcare, *A new era for Mirth Connect*, March 2025; the Open Integration Engine project ([github.com/openintegrationengine/engine](https://github.com/openintegrationengine/engine)).
- Microsoft, *FHIR Converter* ([github.com/microsoft/FHIR-Converter](https://github.com/microsoft/FHIR-Converter)).
- Run against HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`), December 2026.

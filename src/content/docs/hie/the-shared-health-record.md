---
title: "The shared health record"
description: "Records from several facilities, kept by person: how the mediator rewrites every patient reference to the enterprise ID, keeps a copy of the person in the shared record, stamps the sending facility, rewrites searches, and serves an International Patient Summary."
sidebar:
  order: 11
  label: "11. The shared health record"
---

The **shared health record** (SHR) holds the clinical information that more than one facility needs: problems, medicines, allergies, results, visits. In the Northbrook exchange it is a HAPI FHIR server at `http://localhost:8080/fhir`, behind the mediator. Facilities write to it and read from it through the front door, in their own terms; the mediator makes sure everything about one person ends up under one patient.

## One patient, many names

Riverside Clinic knows Nasrin as CN-000512; the hospital knows her as DH-80431. If each wrote to the SHR with its own patient, the SHR would have two Nasrins, and Part 9's work would be wasted. So in the SHR, every clinical resource points at **`Patient/<EUID>`**, the person, whatever the facility called her.

Facilities name patients in any of these ways, and the mediator accepts them all:

| A facility writes | Example |
|---|---|
| a logical reference, by its own identifier | `"subject": {"identifier": {"system": "<clinic-number>", "value": "CN-000512"}}` |
| a conditional reference | `"subject": {"reference": "Patient?identifier=<hospital mrn>\|DH-80431"}` |
| the person, if it already knows the EUID | `"subject": {"reference": "Patient/<EUID>"}` |

Before a write reaches the SHR, `records.py` finds every reference to a patient in the resource (or in every resource of a transaction), resolves each through the client registry (`identity.resolve`, [Part 9](../the-client-registry/)), and replaces it:

```python
def rewrite(ex: Exchange, resource: dict) -> set[str]:
    stamp(ex, resource)
    used = set()
    for ref in patient_references(resource):
        euid = resolve(ex, ref)
        display = ref.get("display")
        ref.clear()
        ref["reference"] = f"Patient/{euid}"
        if display:
            ref["display"] = display
        used.add(euid)
    return used
```

Then it makes sure the SHR has that Patient. For a transaction, it adds one entry at the front:

```python
{"fullUrl": f"{SHR}/Patient/{euid}", "resource": person, "request": {"method": "PUT", "url": f"Patient/{euid}"}}
```

`person` is the person as the client registry presents them: the golden record, with the EUID as its `id` and every facility's identifier. `PUT` with a chosen id creates the Patient the first time and refreshes it after that; HAPI keeps the version unchanged when nothing changed. So the SHR's Patient is a copy of the registry's person, and the registry stays the source of truth for demographics.

Using the EUID as the SHR's Patient id has a pleasant result: the SHR's answers already say `Patient/<EUID>`, which is also what the exchange calls the person, so nothing has to be translated on the way out.

## Who sent it

`stamp` adds a tag to every resource written:

```python
meta["tag"] = [t for t in meta.get("tag", []) if t.get("system") != SOURCE_TAG]
meta["tag"].append({"system": "https://healthdataguides.com/hie/sid/source-facility", "code": org})
```

`org` comes from OpenHIM's client ID, never from the resource: any tag the sender put there under that system is removed first. The tag answers "where did this come from?" for anyone reading the record, and consent rules use it: a facility always sees what it wrote itself ([Part 16](../consent/)). A fuller record of origin is a Provenance resource for each write, which FHIR [Part 30](../../fhir/consent-and-provenance/) builds.

## Searches by any name

Reads get the same treatment. Riverside asks for `Observation?patient.identifier=<clinic-number>|CN-000512`; the mediator resolves CN-000512 to the person and asks the SHR for `Observation?patient=Patient/<EUID>`. The answer holds every facility's observations for her.

Searches like these, for a patient's problems, medicines, allergies, results and visits, are what IHE's **QEDm** profile (Query for Existing Data for Mobile) describes for a clinical data repository; the SHR answers them as plain FHIR searches.

The SHR's links (the `next` page of a search, the `Location` of a new resource) point at the exchange's front door, not at the server, because the server is configured with `hapi.fhir.server_address: http://localhost:5001/fhir/`. A facility following a link goes back through OpenHIM, with its own credentials, and gets the same checks.

## Run it

```bash
python3 shared_record.py
```

```text
Riverside Clinic sends 4 resources: HTTP 200, entries 201 Created, 201 Created, 201 Created, 201 Created, 201 Created
Northbrook DH sends 3 resources: HTTP 200, entries 200 OK, 201 Created, 201 Created, 201 Created

Riverside asks for the observations of CN-000512:
  2026-11-02  Blood pressure panel with all children optio 148/94 mmHg   from RIVERSIDE, subject Patient/41acc47c-b03...
  2026-11-21  Creatinine [Mass/volume] in Serum or Plasma  1.3 mg/dL  from NORTHBROOK-DH, subject Patient/41acc47c-b03...

in the SHR she is Patient/41acc47c-b034-4ec2-bafb-cc0624195e39, with identifiers CN-000512, DH-80431, 9301457726

International Patient Summary: HTTP 200, 9 entries
  Allergies and Intolerances               1 entries
  Medication List                          1 entries
  Problem List                             2 entries
  Diagnostic Results                       1 entries
  Vital Signs                              1 entries

a result for an unregistered patient: HTTP 422: No patient is registered with https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-
a result for CN-618637, whose identity is under review: HTTP 409: Patient CN-618637 may be the same person as another patient, and a dat...
```

Line by line:

- **Two transactions, two ways of naming her.** Riverside named her by CN-000512; the hospital by a conditional reference on DH-80431. Each answer has one more entry than the facility sent: the mediator's `PUT Patient/<EUID>` at the front. (On a second run, every entry answers `200 OK`: each resource was created conditionally on its own identifier, and exists.)
- **One search, both facilities.** Riverside asked by its own number and got the hospital's creatinine with its blood pressure, both pointing at the same `Patient/<EUID>`, each tagged with its source.
- **One Patient in the SHR**, with both facilities' numbers and the national ID.
- **An International Patient Summary**, generated by the SHR from everything it holds: the hospital's diagnosis is in the problem list next to the clinic's.
- **Two refusals.** A result for a patient nobody registered is refused with `422`. A result for a patient whose identity is still under review in the client registry is refused with `409 Conflict`: storing it would mean guessing who the patient is.

## The patient summary

The **International Patient Summary** (IPS) is an HL7 standard for a short, standard summary of a patient: problems, medicines, allergies, recent results, vital signs, immunisations. HAPI generates one on request with the `$summary` operation on a Patient, as a FHIR document: a Bundle of type `document` whose first entry, a Composition, lists the sections. FHIR [Part 29](../../fhir/patient-summaries/) explains it in detail, including a problem with the references in HAPI 9.0.0's generated documents and how to fix it.

HAPI 9.0.0 is slow to build its first summary after it starts. In our runs that first `$summary` took 13 seconds on an otherwise idle two-CPU machine and 242 seconds on the same machine kept busy by other work; once the first had succeeded, later ones took under two seconds. So the mediator waits up to ten minutes for `$summary` (`SUMMARY_TIMEOUT` in `mediator/records.py`), against one minute for every other call, and the shared record's channel in OpenHIM allows eleven (its `timeout`, in `setup.py`; OpenHIM's default is one minute). If this lab's summary seems to hang the first time, it is working.

For an exchange, the IPS is the answer to the doctor at 11 pm: one request, and the patient's essentials from every facility, in a format their software can display. It is also what the patient can carry when they cross a border: the European Union's patient summary is aligned with it.

## What a shared record has to decide

Building the SHR was the easy part. Running one raises questions the code does not answer:

- **What goes in.** Everything, or a defined set (problems, medicines, allergies, results, encounters)? A defined set is easier to keep clean and to protect.
- **What comes out for analysis.** The shared record is the obvious source for a district's statistics, and the most dangerous one to copy wholesale. The analytics guide turns FHIR records into tables with privacy built in ([from records to tables](../../analytics/from-records-to-tables/)).
- **Checking what comes in.** The mediator could validate each resource against a national profile before storing it, with the FHIR server's `$validate` or the validator (FHIR [Part 11](../../fhir/validation-and-fhirpath/)), and check codes against a terminology server ([terminologies guide](../../terminology/)). Bad data refused at the door is far cheaper than bad data found later.
- **Two facilities disagreeing.** The clinic's medicine list says amlodipine 5 mg, the hospital's discharge says 10 mg. The SHR keeps both, each with its source and date; deciding which is current is a clinical job, not the exchange's.
- **Corrections and deletions.** A facility that sent a wrong result must be able to correct it, and readers must see the correction. FHIR's versioning keeps the history; Provenance records who changed what.
- **Merges in the client registry.** When the steward merges two people, records written before the merge sit under two EUIDs in the SHR. The mediator writes new records under the surviving EUID, even when a facility sends the old one ([Part 9](../the-client-registry/#after-a-merge)), but it does not move the old records. [Part 18](../in-production/) covers what to do about them.

[Part 12](../documents/) adds documents to the record: the hospital's discharge letter.

## Things to try

1. Write a short script that asks the exchange, as Northbrook District Hospital, for Nasrin's conditions by the hospital's own number, DH-80431, and prints each one's display and source tag.

   <details><summary>What you should see</summary>

   For example:

```python
from common import DH_MRN, HIM, client

SOURCE = "https://healthdataguides.com/hie/sid/source-facility"
r = client("northbrook-dh").get(f"{HIM}/fhir/Condition", params={"patient.identifier": f"{DH_MRN}|DH-80431"})
for e in r.json().get("entry", []):
    c = e["resource"]
    print(c["code"]["coding"][0]["display"], next(t["code"] for t in c["meta"]["tag"] if t["system"] == SOURCE))
```

<!-- check-output dir=examples/hie run="python3 exercises.py the-shared-health-record 1" -->
```text
Essential hypertension RIVERSIDE
Hypertensive disorder NORTHBROOK-DH
...
```

The clinic's diagnosis and the hospital's, found by the hospital's own number. After [Part 16](../consent/) there is a third, the hospital's `Depressive disorder`, which the hospital sees because it wrote it.

   </details>

2. Send one more Observation from Riverside that names Nasrin by her EUID (`"subject": {"reference": "Patient/<EUID>"}`), with an identifier of your own so you can send it twice. Then search as the hospital. What do you see, and what changes the second time you send it?

   <details><summary>What you should see</summary>

   Send it with a conditional update on your identifier, `PUT /fhir/Observation?identifier=<system>|<value>`. The first time: `201`, version 1. The second time: `200`, still version 1, because nothing changed. The hospital, searching by DH-80431, sees your Observation, with `subject` `Patient/<EUID>`: the mediator checked that the EUID is a person in the client registry and kept it. Naming a patient by EUID is the cheapest way to write, once a facility has learned the EUID from its registration. The extra Observation also moves the shared record's ids on by one, so the ids later pages print (`List/2748`, `Binary/2750` and so on) are one higher on your run.

   </details>

3. A facility sends a transaction with a Condition for a patient whose identity is under review. What happens to the other entries in the same transaction, and why is that right?

   <details><summary>What you should see</summary>

   The whole transaction is refused with `409`, and nothing in it is stored, not even the entries for patients the registry knows. The mediator resolves every patient in the Bundle before sending anything to the shared record, and stops at the first it cannot resolve. That is what a FHIR transaction promises (all or nothing), and it is right here: a facility that sends a visit with its observations wants them stored together or not at all, and can resend the whole Bundle once the steward has decided. (Try it with a patient whose identity is still under review; `shared_record.py` prints one, such as CN-618637.)

   </details>

## Sources

- HL7, [International Patient Summary 2.0.1](https://hl7.org/fhir/uv/ips/) and HAPI FHIR's `$summary` operation, checked 24 December 2026.
- IHE PCC, [QEDm 3.0.0](https://profiles.ihe.net/PCC/QEDm/), checked 25 December 2026.
- The guide's own runs of `examples/hie/shared_record.py`, 25 December 2026.

---
title: "Offline-first apps"
description: "Build the sync behind an app that works without a connection: a local store, an outbox, uploads that can be repeated, conflicts merged or handed to a person, deletes, and whose clock to trust."
sidebar:
  order: 31
  label: "31. Offline-first apps"
---

A community health worker visits homes where there is no signal for hours. Her app must let her look up her patients, register new ones and record readings with no connection, and send everything when she is back in coverage, without losing anything, without creating duplicates, and without overwriting what a nurse changed at the clinic meanwhile. FHIR has no sync protocol of its own. You build sync from pieces this guide has already taught: search, transactions, conditional creates, versions and history.

This part builds that sync in about 250 lines of Python against the lab's HAPI server, and breaks it on purpose in the ways real networks break it: a lost answer, two people editing one record, a record deleted on the server, and a phone whose clock is wrong. [Building apps and libraries](../building-apps-and-libraries/#offline-first-and-mobile-apps) gave the patterns in brief; this part makes them run.

## What offline-first means

In an **offline-first** app, the copy on the device is what the user works with, always. The app reads and writes its local store, and **sync** runs in the background when it can: it sends local changes up and brings the server's changes down. A connection makes the app current; it never makes it work.

That design raises the questions the rest of this part answers:

- What does the device keep, and how little can it keep?
- How does a record made on the device get an id before the server has seen it?
- What happens when an upload reaches the server but the answer never comes back?
- What happens when the device and someone else changed the same record?
- How does the device learn what changed, and what was deleted, while it was away?

## The lab

Parvin Sultana is a community health worker for Riverside Clinic, responsible for its northern catchment. The clinic tags each of her patients' records with the catchment, so her app can ask for exactly those. While she is out of coverage, Elora Gomes, a nurse at the clinic, edits some of the same records on the server.

The code is in `examples/fhir/offline`:

| File | What it is |
|---|---|
| `device.py` | the app's sync engine: a local SQLite store, an outbox, upload and download |
| `merge.py` | a three-way merge of two edits to one resource |
| `run.py` | the story: six steps, each checked |

The device keeps four tables: `resources`, its copy of each record together with `base`, the server's copy when it last synced; `outbox`, the changes made on the device, in order; `state`, the sync marker; and `conflicts`, the changes it could not merge. With the `fhir` profile running, from the `examples/fhir` folder in the workbench:

```bash
python3 offline/run.py
```

Each section below shows its step's output. Ids and times differ on your run; counts and decisions do not, and the script runs as often as you like.

## 1. The first sync

At the clinic, on Wi-Fi, the device downloads Parvin's patients with a search on the catchment tag, following each `next` link (and only to the same server) until the last page:

```
GET [base]/Patient?_tag=https://healthdataguides.com/fhir/CodeSystem/catchment|riverside-north&_count=50
```

```text
1. First sync, at the clinic
  downloaded 3 patients; sync marker taken from the server's clock
  ok   the device holds the three catchment patients
```

Three decisions are already made here:

- **Keep only what the worker needs.** A phone can be lost. The catchment tag limits the download to her patients, not the clinic's thousands. The SMART Guidelines guide makes the same point for decision support on the device ([Implementing L3 in software](../../smart/implementing-l3-in-software/#offline-or-on-a-server)).
- **Remember where you got to.** The **sync marker** is the moment the device was last up to date; the next download asks for changes after it. The device takes it from the server: HAPI puts the time it ran the search in the search Bundle's `meta.lastUpdated`. It is taken from the first page, so anything that changes while the later pages download is caught next time.
- **Ask for fresh results.** HAPI answers an identical search from a copy for up to a minute ([Part 19](../your-own-server/#the-search-cache)), and a sync that gets a copy gets an old marker with it. An early version of this lab did exactly that, and downloaded the same change twice. The device sends `Cache-Control: no-cache` on every request.

## 2. Working without a connection

Out of coverage, Parvin registers a new patient, Sabina Ferdous, with a blood pressure reading, and updates two phone numbers:

```text
2. Out of coverage
  registered Sabina Ferdous with a reading of 152/96; changed Hasina's and Mitu's phone numbers
  outbox: 3 changes waiting
  meanwhile, at the clinic: Elora Gomes adds Hasina's address and changes Mitu's phone number
```

**New records get their ids on the device.** The new Patient, Encounter and Observation must refer to each other before the server has given them ids. In the outbox they are entries of a future transaction, each with a `urn:uuid` that the others reference, exactly as in [Part 9](../bundles-and-transactions/). Each also gets an **identifier** made on the device, which matters in the next step:

```json
{
  "fullUrl": "urn:uuid:5c7d0e0a-...",
  "resource": {
    "resourceType": "Patient",
    "identifier": [{ "system": "https://healthdataguides.com/fhir/device-record-id", "value": "5c7d0e0a-..." }],
    "name": [{ "family": "Ferdous", "given": ["Sabina"] }],
    "birthDate": "1988-05-14"
  },
  "request": { "method": "POST", "url": "Patient", "ifNoneExist": "identifier=https://healthdataguides.com/fhir/device-record-id|5c7d0e0a-..." }
}
```

**Edits remember where they started.** Changing a phone number updates the device's copy and puts an update in the outbox. The device keeps `base`, the server's copy it started from, and its version. Both are needed when the change is sent.

## 3. Uploads that can be repeated

Back in coverage, the device sends the outbox. The new visit goes as one transaction, so the patient, encounter and reading arrive together or not at all. Then the connection drops at the worst moment: the server has received and stored everything, but its answer never reaches the phone. The device cannot tell this apart from an upload that never arrived, so it keeps its outbox and sends it all again:

```text
3. Back in coverage: the upload's answer is lost, and the device sends it again
  first upload reached the server, but the answer did not reach the device; outbox: 3
  second upload: 1 visit, 0 updated, 1 merged, 1 left for a person
  ok   Sabina is on the server once: 1
  ok   the outbox is empty
```

The second upload creates nothing new because every created resource carries `ifNoneExist` on its device identifier: a **conditional create**, which creates the resource only if no resource with that identifier exists, and otherwise refers to the one that does. An upload that can be sent twice with the same effect as once is **idempotent**, and on unreliable networks every upload must be. The same run, without the conditions:

```text
   The same, without conditional creates:
  Hanif Molla is on the server 2 times
  ok   without ifNoneExist, the retry duplicates the patient
```

Two patients for one person is the start of the duplicate problem that client registries exist to clean up (the HIE guide's [patient identity](../../hie/patient-identity/) part). Prevent it at the source: an identifier and a conditional create on every resource the device creates, not only on the patient. (The other way is for the device to choose the resources' ids itself and send each with `PUT`, which is repeatable by nature, on servers that accept ids chosen by the client.)

The "1 merged, 1 left for a person" in the second upload are the two phone numbers, which are the next step.

## 4. Two people changed the same record

Each update goes to the server with `If-Match` and the version it started from. Both are refused, because Elora Gomes changed both records first. The specification's answer is 412 Precondition Failed; HAPI answers 409 Conflict ([Part 7](../the-rest-api/#versioning-and-safe-concurrent-updates)); the device treats both the same way. It reads the server's current copy and does a **three-way merge**: it compares its own copy and the server's copy, element by element, with `base`, the copy both started from:

```text
4. Two people changed the same records
  ok   Hasina: different elements, merged: the device's phone and the clinic's address
  Mitu: both changed telecom; device +8801900000102, clinic +8801500000102; kept for a person to decide
  ok   Mitu: same element, not merged
```

- **Hasina**: the device changed `telecom`, the clinic added `address`. Each change is to a different element, so the merge keeps both and sends the result with the clinic's version in `If-Match`.
- **Mitu**: both changed `telecom`, to different numbers. No rule can know which is right. The merge refuses to choose, the device shows the clinic's copy, and the conflict waits in its `conflicts` table until Parvin, or someone at the clinic, decides.

Two-way thinking, "mine is newer, so mine wins", silently throws away the other person's work. That is what "last write wins" does, and in health records the lost write may be an allergy. The `base` copy is what makes a fair merge possible: without it, the device cannot tell "the clinic changed this" from "I changed this".

Merging element by element is a choice, and a coarse one: two people adding different phone numbers to `telecom` conflict here, although both could be kept. Finer merges (by list item, by identifier, by `system`) need rules per element, and the rules are clinical decisions as much as technical ones. Keep them few, written down and tested.

**Something to write.** `merge.py` is about 20 lines. Write your own `merge(base, mine, theirs)` in `offline/my_merge.py` that returns the merged resource and a list of the elements in conflict, ignoring `meta` and `text`. Then run the five test cases against it, from `examples/fhir`:

```bash
python3 offline/test_merge.py my_merge
```

With the repository's answer (`python3 offline/test_merge.py`) the output is:

```text
only the device changed the phone             conflicts=[] {'telecom': [{'system': 'phone', 'value': '0190'}]}
device: phone; clinic: address                conflicts=[] {'telecom': [{'system': 'phone', 'value': '0190'}], 'address': [{'city': 'Northbrook'}]}
both changed the phone, differently           conflicts=['telecom'] {'telecom': [{'system': 'phone', 'value': '0150'}]}
both made the same change                     conflicts=[] {'telecom': [{'system': 'phone', 'value': '0190'}]}
device removed the phone; clinic changed it   conflicts=['telecom'] {'telecom': [{'system': 'phone', 'value': '0150'}]}
```

The fourth case is the one people forget: if both sides made the same change, there is nothing to resolve.

## 5. What changed while the device was away

Next the device asks what changed since its marker. Meanwhile, at the clinic, Elora corrects Hasina's birth date and deletes Rafiq Uddin's record, which was registered in error. Step 5 asks the question two ways, from the same marker:

```text
5. Changes since the last sync
  at the clinic: Hasina's birth date corrected; Rafiq Uddin's record deleted (registered in error)
  search with _lastUpdated: 1 changed, 0 deleted; Rafiq still on the device: True
  _history with _since:     1 changed, 1 deleted; Rafiq still on the device: False
  ok   only history reports the delete
```

- **A search** with `_lastUpdated=gt[marker]` returns resources that exist and changed. A deleted resource no longer exists, so a search can never report it, and the device would keep Rafiq's record for ever.
- **The history**, `GET [base]/Patient/_history?_since=[marker]`, lists every version created since the marker, newest first, and a delete is a version too: an entry whose `request.method` is `DELETE`, with no resource ([Part 7](../the-rest-api/#history) showed one). The device removes the record.

History has a price: it cannot filter by tag, so it returns every patient changed on the server, and the device keeps only the entries for records it already holds. New patients in the catchment still come from the search. Real apps use both, or a server-side feed made for the purpose; Subscriptions ([Part 20](../subscriptions-and-bulk-data/)) can push a change instead of waiting to be asked. `_since` includes versions created at the marker itself, so a change can arrive twice; storing a resource is idempotent, so that does no harm.

## 6. Whose clock?

The marker must come from the server's clock. Phones' clocks are often wrong: set by hand, never synced, or wrong after the battery ran out. Step 6 syncs two devices, one whose clock is 10 minutes fast and which takes its marker from its own clock, and one that takes it from the server. Then the clinic changes a record:

```text
6. Whose clock?
  marker from a device clock 10 minutes fast: 0 changes found
  marker from the server's clock:             1 change found
  ok   the device clock misses the change; the server clock does not
```

The fast device asks for changes after a moment that has not happened yet on the server, and finds nothing, silently, until 10 minutes have passed; a change made in that window is never downloaded. Times the device records about care, such as `effectiveDateTime` on the reading, do come from the device, because only it knows when the reading was taken. Check them for sense when they arrive (a reading dated next year is a clock problem), but never use them to decide what to sync.

## Security on the device

An offline app moves health records from a guarded server to a phone that can be lost, stolen, shared or sold. The lab leaves all of this out; a real app cannot:

- **Encrypt the store at rest**, with the key in the phone's hardware-backed keystore, not in the app.
- **Keep the minimum, for the shortest time**: the worker's catchment, not the clinic; and remove records when a patient leaves her list.
- **Authenticate the user to the app** (a PIN or the phone's biometrics) every time it opens, and lock it after a few minutes idle. On a shared phone, keep each worker's data apart.
- **Use short-lived access tokens with a refresh token** ([SMART App Launch, Part 22](../smart-app-launch/)), so that a phone reported lost can be cut off at the server. Plan a remote wipe for when it next connects.
- **Audit on both sides.** The server records each upload ([Securing a server, Part 23](../securing-a-server/)); the app keeps its own log of what was viewed offline and sends it at the next sync.

## Tools that do this for you

Most teams do not write a sync engine. The **Android FHIR SDK**'s FHIR Engine library stores FHIR resources in an encrypted local database on the phone and syncs in two phases, download then upload, run in the background by Android's WorkManager. The app supplies the download requests (its demo app uses a timestamp, like the marker here) and a **conflict resolver**: the library ships two, one that keeps the local copy and one that keeps the server's. Both pick a winner for the whole resource, which is the "last write wins" this part warns about, so choose deliberately, or write your own resolver that merges and hands real conflicts to a person.

Offline work appears in two other guides from other sides: the SMART Guidelines guide runs decision logic on the device ([Implementing L3 in software](../../smart/implementing-l3-in-software/#offline-or-on-a-server)), and the HIE guide deals with whole facilities that lose their connection to a national exchange ([In production](../../hie/in-production/#facilities-that-go-offline)).

## What this example does not do

It does not encrypt, authenticate or audit (see above); it syncs only patients and new visits; it retries only when told to, where a real app retries with growing waits (**exponential back-off**) and gives up on a change only after telling the user; it resolves conflicts at the level of whole elements; and it does not handle two devices of the same worker, or a record that two workers both create for the same new person (that is a job for matching, in the HIE guide's [client registry](../../hie/the-client-registry/) part).

## Things to try

1. The answer to an *update* can be lost too. Suppose the device's update of Hasina's phone reached the server, the answer did not come back, and the device sends the update again at the next sync. What happens? Think it through, then run `python3 offline/exercises.py` from `examples/fhir`.

   <details><summary>What you should see</summary>

   `1. resend after a lost answer: {'sent': 0, 'updated': 0, 'merged': 1, 'conflicts': 0}`, and one new version on the server, not two. The resend names the old version in `If-Match`, so the server refuses it (409). The device reads the server's copy, which already holds its change, and the merge finds nothing to resolve (the "same change" case). Sending that unchanged copy back creates no new version: HAPI notices that nothing changed. The update was idempotent because of the merge.

   </details>

2. While Parvin is away, she changes Rafiq's phone number, and the clinic deletes Rafiq's record. What should the device do when it sends the change? `exercises.py` prints what this one does.

   <details><summary>What you should see</summary>

   `2. edit to a deleted record: {..., 'conflicts': 1}; for a person: ['deleted on the server']; still on the device: False`. HAPI refuses the update (409), and reading the record gives 410 Gone. The device removes its copy and keeps the change in its conflicts for a person: maybe the record was deleted by mistake, and the clinic needs to know someone was still caring for this patient. Quietly recreating the record, or quietly dropping the change, would both be wrong.

   </details>

3. Why does the device take its marker from the *first* page of the download, not the last?

   <details><summary>What you should see</summary>

   A large download can take minutes. A record changed on the server after the first page was fetched, but on a page already downloaded, would be missed if the marker came from the last page's time: the next sync would ask only for changes after it. With the first page's time, such a change is downloaded again next time; at worst something arrives twice, which does no harm.

   </details>

4. Without running anything: suppose Elora *adds* a second phone number for Mitu, keeping the old one, while Parvin replaces his number. Would `merge.py` keep both new numbers? What would a finer merge need to know?

   <details><summary>What you should see</summary>

   No. Both sides changed `telecom`, so it is a conflict for a person: the third case in `test_merge.py` is exactly this. A finer merge would compare the list item by item and need a rule for when two items are "the same" (the same `system` and `use`?). For phone numbers that rule is easy to write; for allergies, medicines or diagnoses it is a clinical decision.

   </details>

## Sources

- HL7 FHIR R4, RESTful API: managing resource contention with `If-Match` and 412, conditional create, history and `_since`, including deletes in a history ([hl7.org/fhir/R4/http.html](https://hl7.org/fhir/R4/http.html)); transactions and `ifNoneExist` ([hl7.org/fhir/R4/http.html#transaction](https://hl7.org/fhir/R4/http.html#transaction)); search, `_lastUpdated` and `_tag` ([hl7.org/fhir/R4/search.html](https://hl7.org/fhir/R4/search.html)).
- HAPI FHIR 9.0.0, observed with `hapiproject/hapi:v9.0.0-1`, December 2026: 409 for a stale `If-Match`, 410 for a read of a deleted resource, the search Bundle's `meta.lastUpdated`, search results reused for up to a minute unless `Cache-Control: no-cache` is sent, and no new version for an update that changes nothing.
- Android FHIR SDK, *FHIR Engine Library* ([developers.google.com](https://developers.google.com/open-health-stack/android-fhir/fhir-engine)) and *Sync data with FHIR server* ([google.github.io/android-fhir](https://google.github.io/android-fhir/use/FEL/Sync-data-with-FHIR-server)), checked 25 December 2026.
- The guide's own runs of `examples/fhir/offline`, 25 December 2026.

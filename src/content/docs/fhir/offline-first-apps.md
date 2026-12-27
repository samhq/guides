---
title: "Offline-first apps"
description: "The ideas behind an app that works without a connection: a local store, an outbox, uploads that can be repeated, conflicts merged or handed to a person, deletes, and whose clock to trust; the Android FHIR SDK, which does this for you; and what to watch for."
sidebar:
  order: 31
  label: "31. Offline-first apps"
---

A community health worker visits homes where there is no signal for hours. Her app must let her look up her patients, register new ones and record readings with no connection, and send everything when she is back in coverage, without losing anything, without creating duplicates, and without overwriting what a nurse changed at the clinic meanwhile. FHIR has no sync protocol of its own: sync is built from pieces this guide has already taught, search, transactions, conditional creates, versions and history. Most teams should not build it themselves; this part explains the ideas, so you can choose and configure a tool that does, and know what to check. [Building apps and libraries](../building-apps-and-libraries/#offline-first-and-mobile-apps) gives the same patterns in brief.

## What offline-first means

In an **offline-first** app, the copy on the device is what the user works with, always. The app reads and writes its local store, and **sync** runs in the background when it can: it sends local changes up and brings the server's changes down. A connection makes the app current; it never makes it work.

```mermaid
flowchart LR
  U["the worker"] --> S["local store<br/>(device copy, and the server's copy it started from)"]
  S --> O["outbox<br/>(changes not yet sent)"]
  O -- "upload, when online" --> F["FHIR server"]
  F -- "download changes since the marker" --> S
```

Take Parvin Sultana, a community health worker for Riverside Clinic, and Elora Gomes, a nurse at the clinic. Each piece below answers one of the questions that design raises.

## A local store and an outbox

The device keeps the minimum: the patients in Parvin's **catchment**, the area and households she serves, found with a search on a tag or a list, not the whole clinic. For each record it keeps two copies: its own, which she edits, and the server's copy it started from (its `base`, with its version). Every change she makes also goes into an **outbox**, in order, until it is sent. The edit and its outbox entry are saved together, at once, so a phone that is switched off loses nothing.

## Records made on the device

When Parvin registers a new patient, Sabina Ferdous, with a reading, the Patient, Encounter and Observation must refer to each other before the server has given them ids. In the outbox they are entries of a future transaction, each with a `urn:uuid` that the others reference, as in [Part 9](../bundles-and-transactions/). Each also gets an **identifier** made on the device, and a conditional create on it:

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

## Uploads that can be repeated

Networks fail at the worst moment: the server receives and stores an upload, but its answer never reaches the phone. The device cannot tell this from an upload that never arrived, so it keeps its outbox and sends it again. The `ifNoneExist` above makes that safe: a **conditional create** creates the resource only if none with that identifier exists, and otherwise refers to the one that does. An upload that has the same effect sent twice as once is **idempotent**, and on unreliable networks every upload must be. Without it, a retry registers Hanif Molla twice, the start of the duplicate problem that client registries exist to clean up (the HIE guide's [patient identity](../../hie/patient-identity/) part).

Send each new visit as a transaction of its own, so the patient, encounter and reading arrive together or not at all, and a visit the server refuses does not hold back the others.

## Two people changed the same record

Parvin changes Hasina Khatun's phone number; meanwhile Elora adds Hasina's address at the clinic. Each update goes to the server with `If-Match` and the version it started from, so the server refuses an update to a version that is no longer current (the specification says 412; HAPI answers 409, [Part 7](../the-rest-api/#versioning-and-safe-concurrent-updates)). The device then reads the server's copy and does a **three-way merge**: it compares its own copy and the server's, element by element, with `base`, the copy both started from.

- **Different elements** (her phone, the clinic's address): keep both, and send the result with the server's new version in `If-Match`.
- **The same element, changed differently** (both changed Mitu Barua's phone): no rule can know which is right. Show it to a person.
- **The same change on both sides**: nothing to resolve. This is also why a resent update whose answer was lost does no harm.

Two-way thinking, "mine is newer, so mine wins", silently throws away the other person's work. That is what "last write wins" does, and in health records the lost write may be an allergy. Merging element by element is a coarse rule, too: two people adding different phone numbers conflict, although both could be kept; finer rules (by list item, by identifier) are clinical decisions as much as technical ones.

## What changed while the device was away

The device remembers where it got to with a **sync marker**: the moment it was last up to date. The next download asks for changes after it: `GET [base]/Patient?_tag=[catchment]&_lastUpdated=gt[marker]`. Two things to get right:

- **Take the marker from the server's clock**, for example the `meta.lastUpdated` of the search Bundle, never from the phone. Phones' clocks are often wrong; a phone 10 minutes fast asks for changes after a moment that has not happened yet on the server, and misses what changes in that window. Times the device records about care, such as when a reading was taken, do come from the device; check them for sense, but never use them to decide what to sync.
- **Deletes do not appear in a search.** When Elora deletes Rafiq Uddin's record, registered in error, it no longer matches any search, so the device would keep it for ever. Ask about the records the device holds instead (`GET [base]/Patient?_id=a,b,c&_elements=id`, a few dozen ids at a time) and read each one that does not come back: `410 Gone` means deleted. The type's history (`Patient/_history?_since=[marker]`) lists deletes too, but it covers every patient on the server and needs a token that may read them all: that is for a trusted backend, never a phone that can be lost.

Never let a download overwrite a change that is still in the outbox: keep the device's copy, and its `base`, until the upload has merged it.

## Tools that do this for you

Most teams do not write a sync engine. Google's **Android FHIR SDK**, now part of the Open Health Stack at the Linux Foundation, has a **FHIR Engine Library** that stores FHIR resources on the phone, encrypted by default, with a search API, and syncs with a FHIR server such as HAPI FHIR or Google's Cloud Healthcare API. Its sync runs on Android's WorkManager, once on demand or periodically. The app supplies:

- a **download work manager** that makes the download requests and handles the answers (the demo app's uses a timestamp, like the marker above);
- a **conflict resolver**: the library ships two, one that keeps the local copy and one that keeps the server's. Both pick a winner for the whole resource, which is the "last write wins" warned about above, so choose deliberately, or write one that merges and hands real conflicts to a person;
- an **upload strategy**: the documented one squashes all local changes into one Bundle sent with `PUT`, which needs a server that accepts `PUT` to a location that does not exist yet (HAPI does, by default).

Offline work appears in two other guides from other sides: the SMART Guidelines guide runs decision logic on the device ([Implementing L3 in software](../../smart/implementing-l3-in-software/#offline-or-on-a-server)), and the HIE guide deals with whole facilities that lose their connection to a national exchange ([In production](../../hie/in-production/#facilities-that-go-offline)).

## Security on the device

An offline app moves health records from a guarded server to a phone that can be lost, stolen, shared or sold. An offline app must:

- **Encrypt the store at rest**, with the key in the phone's hardware-backed keystore, not in the app.
- **Keep the minimum, for the shortest time**: the worker's catchment, not the clinic; and remove records when a patient leaves her list.
- **Authenticate the user to the app** (a PIN or the phone's biometrics) every time it opens, and lock it after a few minutes idle. On a shared phone, keep each worker's data apart.
- **Use short-lived access tokens with a refresh token** ([SMART App Launch, Part 22](../smart-app-launch/)), so that a phone reported lost can be cut off at the server. Plan a remote wipe for when it next connects.
- **Audit on both sides.** The server records each upload ([Part 23](../securing-a-server/)); the app keeps its own log of what was viewed offline and sends it at the next sync.

## What to watch for

- **Retries without conditions** create duplicates. Every resource the device creates needs an identifier and a conditional create, or an id it chose itself sent with `PUT`.
- **"Last write wins"** loses work silently. Make conflicts visible, and decide who resolves them.
- **The server's quirks.** On HAPI 9.0.0, in this guide's runs: a stale `If-Match` answers 409, not 412; an identical search within a minute is answered from a cache unless the request sends `Cache-Control: no-cache`, so a sync can miss a fresh change; tags and security labels are kept when an update leaves them out, and can change without a new version (`$meta-add`, `$meta-delete`), so a device should not send back its old copy's tags; and an update to an id the server does not know creates it, so a record erased for good with `$expunge` comes back if a device updates it.
- **Errors that say "not now"** (`401`, `408`, `429`, `5xx`) mean keep the change and retry later, with growing waits (**exponential back-off**); errors that say the change is wrong mean show it to a person, without holding back the rest.
- **Patients who leave the list.** A record that no longer matches the download search stays on the device until something removes it.

## Things to try

1. Parvin's upload reached the server, but the answer was lost, and the device sends the same visit and the same phone-number update again. What does each one do the second time?

   <details><summary>What you should see</summary>

   The visit's resources carry conditional creates on their device identifiers, so the server finds the ones it already stored and creates nothing new. The update names the old version in `If-Match`, so the server refuses it; the device reads the server's copy, which already holds its change, and the three-way merge finds the "same change on both sides": nothing left to send.

   </details>

2. Why must the sync marker come from the server, when the device knows the time too?

   <details><summary>What you should see</summary>

   The marker is compared with the server's `lastUpdated` times. A phone whose clock is fast asks for changes after a moment the server has not reached, and misses whatever changes before then; one whose clock is slow downloads the same changes again. The server's own time, such as the search Bundle's `meta.lastUpdated`, is the only one that lines up.

   </details>

## Sources

- HL7 FHIR R4, RESTful API: managing resource contention with `If-Match` and 412, conditional create, history and `_since`, including deletes in a history ([hl7.org/fhir/R4/http.html](https://hl7.org/fhir/R4/http.html)); transactions and `ifNoneExist` ([hl7.org/fhir/R4/http.html#transaction](https://hl7.org/fhir/R4/http.html#transaction)); search, `_lastUpdated` and `_tag` ([hl7.org/fhir/R4/search.html](https://hl7.org/fhir/R4/search.html)).
- HAPI FHIR 9.0.0, observed with `hapiproject/hapi:v9.0.0-1`, December 2026: 409 for a stale `If-Match`, 410 for a read of a deleted resource, the search Bundle's `meta.lastUpdated`, search results reused for up to a minute unless `Cache-Control: no-cache` is sent, tags kept by an update and changed by `$meta-add` and `$meta-delete` without a new version, and an update to an unknown id stored as a create.
- Android FHIR SDK, *FHIR Engine Library* ([developers.google.com](https://developers.google.com/open-health-stack/android-fhir/fhir-engine)) and *Sync data with FHIR server* ([google.github.io/android-fhir](https://google.github.io/android-fhir/use/FEL/Sync-data-with-FHIR-server)), read December 2026.

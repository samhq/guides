---
title: "The client registry"
description: "Record linkage as a running service: HAPI FHIR's MDM, golden records and enterprise IDs, matching rules and their limits, a data steward helped by the Part 7 model, and IHE PIXm and PDQm queries."
sidebar:
  order: 9
  label: "9. The client registry"
---

A **client registry** (also called a master patient index, or MPI) is record linkage as a service. Facilities send it their registrations, one at a time, all day. It matches each against everyone it already knows, gives each person a lasting **enterprise ID**, answers "who is this?" and "find this patient", and lets a **data steward** settle the cases a machine should not.

The Northbrook client registry is HAPI FHIR with its **MDM** (master data management) module switched on, at `http://localhost:8084/fhir`. Facilities never call it directly: the mediator does, and presents its answers as the exchange's own `/fhir/Patient`.

## Source records, golden records, links

MDM keeps two kinds of Patient:

- **Source records**: the registrations, exactly as facilities sent them (after the mediator's tidying). Riverside's CN-000512 is one; the hospital's DH-80431 is another.
- **Golden records**: one per person, created and kept up to date by MDM. Each has an **enterprise ID** (EUID), an identifier in the system `http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id`, and a tag that marks it as golden. Its name, birth date and other details come from its sources; by default, from the first.

Between them are **links**, each with a result and a source:

| Link result | Meaning |
|---|---|
| `MATCH` | this source record is this person |
| `POSSIBLE_MATCH` | this source record may be this person; a person must decide |
| `NO_MATCH` | this source record is not this person (set by a person) |
| `POSSIBLE_DUPLICATE` | these two golden records may be one person |
| `REDIRECT` | this golden record was merged into another |

A link's source is `AUTO` (MDM decided) or `MANUAL` (a person decided). MDM never overrides a manual link.

In the exchange, a person is `Patient/<EUID>`. Riverside sends CN-000512; the mediator finds the source record, follows its `MATCH` link to the golden record, and uses its EUID. If there is only a `POSSIBLE_MATCH`, there is no person yet, and clinical records for that patient are refused until someone decides ([Part 11](../the-shared-health-record/) shows the refusal).

## The matching rules

HAPI's rules live in one JSON file, `registry/mdm-rules.json`, mounted into the server:

```json
{
  "mdmTypes": ["Patient"],
  "candidateSearchParams": [
    { "resourceType": "Patient", "searchParams": ["identifier"] },
    { "resourceType": "Patient", "searchParams": ["phone"] },
    { "resourceType": "Patient", "searchParams": ["birthdate"] },
    { "resourceType": "Patient", "searchParams": ["address-city", "gender"] }
  ],
  "matchFields": [
    { "name": "given", "resourcePath": "name.given", "matcher": { "algorithm": "DOUBLE_METAPHONE" } },
    { "name": "family", "resourcePath": "name.family", "matcher": { "algorithm": "DOUBLE_METAPHONE" } },
    { "name": "birthdate", "resourcePath": "birthDate", "matcher": { "algorithm": "STRING" } },
    { "name": "gender", "resourcePath": "gender", "matcher": { "algorithm": "STRING" } },
    { "name": "phone", "resourcePath": "telecom.value", "matcher": { "algorithm": "STRING" } },
    { "name": "nid", "resourcePath": "identifier", "matcher": { "algorithm": "IDENTIFIER", "identifierSystem": "https://nid.example/sid/national-id" } },
    { "name": "village", "resourcePath": "address.city", "similarity": { "algorithm": "JARO_WINKLER", "matchThreshold": 0.85 } }
  ],
  "matchResultMap": {
    "nid,given,gender": "MATCH",
    "nid": "POSSIBLE_MATCH",
    "given,family,birthdate,gender": "MATCH",
    "given,birthdate,phone,gender": "MATCH",
    "given,family,phone,gender": "POSSIBLE_MATCH",
    "given,family,gender,village": "POSSIBLE_MATCH"
  }
}
```

(Each match field also says `"resourceType": "Patient"`; it is left out above to save space.)

**`candidateSearchParams`** is blocking, written as FHIR searches. When a record arrives, MDM runs each search with the record's own values (`Patient?phone=+8801712345678`, `Patient?birthdate=1994-03-12`, and so on) and compares the record only with what they return.

**`matchFields`** say how to compare one field. Names use **Double Metaphone**, a phonetic code: Nasrin and Nasreen both become `NSRN`, Akter and Akhter both `AKTR`, Hossain and Hussain both `HSN`. That handles most romanisation differences in one step. Village names use Jaro-Winkler. The others must be equal.

**`matchResultMap`** turns the fields that agree into a decision. A pair whose agreeing fields include all of `given,family,birthdate,gender` is a `MATCH`; one that agrees on the national ID and little else is a `POSSIBLE_MATCH`. There are no weights: a combination of fields either is on the list or is not.

That is the big difference from Part 7. Fellegi-Sunter weighs evidence; HAPI's rules check boxes. So the rules are written cautiously:

- **Name, phone and village are not enough for a `MATCH`**: fathers and sons share all three. Without a birth date, the most they give is `POSSIBLE_MATCH`.
- **A national ID alone is only a `POSSIBLE_MATCH`**: one mistyped digit makes it someone else's.

Three things in HAPI's behaviour shaped these rules, and each is worth knowing before you write your own:

1. **A candidate search can return everyone.** A first version blocked on `address`. Every Northbrook address includes "Northbrook", so every search returned every patient, and matching slowed to a crawl. The village is in `address.city`, and the rule blocks on `address-city`.
2. **A name field matches if any value matches any value.** `name.given` is a list, and one agreeing element is enough. That is why the mediator moves "Md." to `prefix` ([Part 5](../mediators/)); otherwise every "Md." would agree with every other. It also means that when a clerk typed the whole name in one box, the family name sits among the given names, and can agree with someone else's given name.
3. **Matching runs in the background.** A new record is stored at once and linked a moment later. The mediator waits for the link before answering; a bulk load does not.

## Load the district

Each facility registers its patients through the exchange (all but DH-80431, Nasrin's hospital record, which comes later):

```bash
python3 registry/load.py
```

```text
sent 3176 registrations in 141 s: {200: 1, 201: 3175}
waiting for the client registry to finish linking............................................... 3209 links
```

One registration answers `200`, not `201`: Nasrin's record at Riverside, which you registered in [Part 5](../mediators/). The registrations take a couple of minutes, and MDM takes a few more to link them. Now measure what it did against `truth.csv`:

```bash
python3 registry/measure.py
```

```text
3209 links: 2768 MATCH, 16 POSSIBLE_DUPLICATE, 425 POSSIBLE_MATCH
2089 golden records for 2000 real people; 409 records wait for a steward, with no golden record of their own
MATCH links                        precision 1.000  recall 0.553  (784 right, 0 wrong, 633 missed)
possible matches: 300 of 409 records are the person MDM suspects
```

Precision is perfect or nearly so: MDM's automatic matches are almost never wrong. Recall is about half: many true pairs differ in a birth date or a spelling that no rule allows for, and those people have two golden records instead of one. And a few hundred registrations have only `POSSIBLE_MATCH` links, no person at all, until someone decides.

That is what cautious rules do. The work they leave is the data steward's.

## The data steward

A **data steward** looks after the registry's quality: reviews possible matches, merges people who were split, splits people who were wrongly merged, and investigates complaints ("this is not my record"). In a national registry this is a team with a work queue. HAPI gives them FHIR operations:

| Operation | What it does |
|---|---|
| `$mdm-query-links` | list links, filtered by golden record, source record or result |
| `$mdm-update-link` | set a link to `MATCH` or `NO_MATCH`; the link becomes `MANUAL` |
| `$mdm-create-link` | link a source record to a golden record by hand |
| `$mdm-merge-golden-resources` | merge two golden records; the losing one becomes a `REDIRECT` |
| `$mdm-not-duplicate` | mark two golden records as definitely different people |

The steward reaches them through the exchange, on the `Client registry: data steward` channel, so every decision is in OpenHIM's log with who made it.

Hundreds of decisions by hand is a lot. `registry/steward.py` is a helper that does the obvious ones and leaves the rest. It reads every source record from the registry, trains [Part 7](../record-linkage-by-hand/)'s Fellegi-Sunter model on them (no labels, as before), and then:

1. For each `POSSIBLE_MATCH`, scores the record against the golden record's members. Above a match probability of 0.99, it sets the link to `MATCH`; below 0.05, to `NO_MATCH`; in between, it leaves the link for a person.
2. Finds people split across two golden records, where the model is almost certain (probability above 0.999) that records in each are the same person, and merges them.
3. Applies Part 7's vetoes throughout: no automatic decision joins birth dates years apart, different sexes or different national IDs.

Run it first without changing anything:

```bash
python3 registry/steward.py
```

```text
  same phone                                757 pairs
  same national ID                          301 pairs
  same birth date                          1381 pairs
  same first name, sex and birth year      1883 pairs
  same last name, village and sex          6434 pairs
model trained on 3177 registry records; accept at 18.3 bits, reject below 7.5, merge golden records at 21.7
possible matches: 261 accepted, 87 rejected, 71 left for review
golden records to merge: 106 pairs (not merged: run with --apply)
wrote out/registry/review.csv
```

Then let it act, twice: merges can make new possible matches clear.

```bash
python3 registry/steward.py --apply
python3 registry/steward.py --apply
python3 registry/measure.py
```

```text
3387 links: 3113 MATCH, 87 NO_MATCH, 9 POSSIBLE_DUPLICATE, 69 POSSIBLE_MATCH, 109 REDIRECT
2046 golden records for 2000 real people; 69 records wait for a steward, with no golden record of their own
MATCH links                        precision 0.994  recall 0.902  (1278 right, 8 wrong, 139 missed)
possible matches: 39 of 69 records are the person MDM suspects
```

Recall rises a lot, and precision stays high. What is left is in `out/registry/review.csv`, one doubtful pair per line, with the score and both records side by side: the queue a person works through.

Why not let the model decide everything, since Part 7 scored better than MDM? Because a registry's decisions are not a batch result. They are permanent, people build on them, and an undoing is expensive. Cautious rules for what happens automatically, a model to propose, and a person for what is left: that division is common in production registries, whatever their software.

:::caution[HAPI FHIR and long searches]
`measure.py` and `steward.py` read thousands of records. In HAPI FHIR 9.0.0, following a search's `next` links stopped after 2,000 results in our tests, without an error, while `_summary=count` reported the full total. So both scripts fetch records by ID, 100 at a time. If you page through large searches on HAPI, compare the number you received with the total.
:::

## Nasrin arrives at the hospital

Now the hospital registers Nasreen Akhter, DH-80431:

```bash
python3 registry/pix_pdq.py
```

```text
Northbrook DH registers Nasreen Akhter: HTTP 201, http://localhost:5001/fhir/Patient/35bf944c-d04f-4249-bc65-576ffd7ad3a9
  http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id 35bf944c-d04f-4249-bc65-576ffd7ad3a9
  https://healthdataguides.com/ig/clinic/sid/clinic-number       CN-000512
  https://northbrook-dh.example/sid/mrn                          DH-80431
  https://nid.example/sid/national-id                            9301457726

PIXm: CN-000512 at Riverside Clinic is also
  targetIdentifier  http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id 35bf944c-d04f-4249-bc65-576ffd7ad3a9
  targetIdentifier  https://northbrook-dh.example/sid/mrn DH-80431
  targetIdentifier  https://nid.example/sid/national-id 9301457726
  targetId           Patient/35bf944c-d04f-4249-bc65-576ffd7ad3a9
  with targetSystem=https://northbrook-dh.example/sid/mrn: DH-80431

PDQm: given=Nasrin&family=Akter finds 2 people
  born 1994-03-12  Kalibari     records CN-000512, DH-80431
  born 1996-07-02  Shibpur      records CN-764355, SG-59396
PDQm: given=Nasreen&birthdate=1994-03-12 finds 1 person: Patient/35bf944c-d04f-4249-bc65-576ffd7ad3a9
```

The hospital's answer is the person Riverside registered: the same EUID, now with both facilities' numbers and the national ID the hospital recorded. MDM matched them on `given,family,birthdate,gender`: Double Metaphone made Nasreen Akhter and Nasrin Akter agree.

## PIXm: identifiers elsewhere

**PIXm** (Patient Identifier Cross-referencing for Mobile) answers one question: "this patient is X in my system; what are they in the others?" The query, ITI-83, is a FHIR operation:

```http
GET /fhir/Patient/$ihe-pix?sourceIdentifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000512
```

The answer is a `Parameters` resource: a `targetIdentifier` for each of the patient's other identifiers, and a `targetId` with the reference to use for the person. `targetSystem` limits the answer to one system: the hospital asks only for Riverside's number, a laboratory only for the national ID.

HAPI has no `$ihe-pix` operation, so the mediator implements it (`identity.pix`) from MDM's links: find the source record, follow its `MATCH` link, list the identifiers of every source linked to the same golden record.

## PDQm: find a patient

**PDQm** (Patient Demographics Query for Mobile) is a Patient search: by name, birth date, sex, phone, address or identifier. Its query, ITI-78, uses ordinary FHIR search parameters, so `GET /fhir/Patient?given=Nasrin&family=Akter` is a PDQm query.

The answer above found more than one Nasrin Akter, and the birth date picked hers. That is how it should work: a search by name alone must not be trusted to find one person.

The mediator searches the **source** records, then answers with each matching **person**. A golden record has one spelling (the first source's); searching the sources finds Nasrin whichever way the clerk wrote her name. PDQm 3.2 also defines a `$match` operation (ITI-119), which scores candidates instead of filtering them; this exchange does not implement it.

## PMIR, and what this registry leaves out

IHE's **PMIR** profile (Patient Master Identity Registry) describes a registry like this one more completely: facilities send identities as FHIR messages (ITI-93), with explicit merges ("this record replaces that one"), and can subscribe to changes (ITI-94). This exchange's feed is simpler: a conditional update per registration. Two things a production registry would add:

- **Telling facilities about merges.** When the steward merges two people, every facility that stored the old EUID should hear about it. PMIR's subscriptions do that; [Part 13](../notifications/) shows the mechanism for clinical data.
- **Unmerging.** Splitting a wrongly merged person also means moving their clinical records in the shared record to the right person. [Part 18](../in-production/) discusses it.

[Part 10](../the-facility-registry/) builds the other registry every exchange needs: the facilities.

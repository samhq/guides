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

- **Source records**: the registrations, as facilities sent them, plus the matching copy of the name and the tidy phone number the mediator adds ([Part 5](../mediators/)). Riverside's CN-000512 is one; the hospital's DH-80431 is another.
- **Golden records**: one per person, created and kept up to date by MDM. Each has an **enterprise ID** (EUID), an identifier in the system `http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id`, and a tag that marks it as golden. Its name, birth date and other details come from its sources. In this guide's run, when the hospital's record for Nasreen Akhter joined Nasrin's person (the last lab in this part), her golden record took the hospital's spelling, "Nasreen Akhter", in place of Riverside's "Nasrin Akter": the golden record followed the newest source, not the first.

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
  "version": "1",
  "mdmTypes": ["Patient"],
  "candidateSearchParams": [
    { "resourceType": "Patient", "searchParams": ["identifier"] },
    { "resourceType": "Patient", "searchParams": ["phone"] },
    { "resourceType": "Patient", "searchParams": ["birthdate"] },
    { "resourceType": "Patient", "searchParams": ["address-city", "gender"] }
  ],
  "candidateFilterSearchParams": [
    { "resourceType": "Patient", "searchParam": "active", "fixedValue": "true" }
  ],
  "matchFields": [
    { "name": "given", "fhirPath": "name.where(extension('https://healthdataguides.com/hie/StructureDefinition/name-for-matching').exists() or %resource.name.extension('https://healthdataguides.com/hie/StructureDefinition/name-for-matching').empty()).given", "matcher": { "algorithm": "DOUBLE_METAPHONE" } },
    { "name": "family", "fhirPath": "name.where(extension('https://healthdataguides.com/hie/StructureDefinition/name-for-matching').exists() or %resource.name.extension('https://healthdataguides.com/hie/StructureDefinition/name-for-matching').empty()).family", "matcher": { "algorithm": "DOUBLE_METAPHONE" } },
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

**`candidateSearchParams`** is blocking, written as FHIR searches. When a record arrives, MDM runs each search with the record's own values (`Patient?phone=+8801712345678`, `Patient?birthdate=1994-03-12`, and so on) and compares the record only with what they return. **`candidateFilterSearchParams`** narrows every one of those searches: here, only `active` patients are candidates, so a record a facility marks inactive is never matched again.

**`matchFields`** say how to compare one field. Most give a `resourcePath`, a simple path into the record. The two name fields give a `fhirPath` instead, a FHIRPath expression, so that they read only the copy of the name the mediator added for matching, the one marked with its extension ([Part 5](../mediators/)), and not the name as the facility sent it. The second half of each expression (`or %resource.name.extension(...).empty()`) is for records that have no such copy, such as the FHIR guide's [matching lab](../../fhir/beyond-basic-rest/#patient-matching-match): for them, every name counts. Names use **Double Metaphone**, a phonetic code: Nasrin and Nasreen both become `NSRN`, Akter and Akhter both `AKTR`, Hossain and Hussain both `HSN`. That handles most romanisation differences in one step. Village names use Jaro-Winkler. The others must be equal.

**`matchResultMap`** turns the fields that agree into a decision. A pair whose agreeing fields include all of `given,family,birthdate,gender` is a `MATCH`; one that agrees on the national ID and little else is a `POSSIBLE_MATCH`. There are no weights: a combination of fields either is on the list or is not.

That is the big difference from Part 7. Fellegi-Sunter weighs evidence; HAPI's rules check boxes. So the rules are written cautiously:

- **Name, phone and village are not enough for a `MATCH`**: fathers and sons share all three. Without a birth date, the most they give is `POSSIBLE_MATCH`.
- **A national ID alone is only a `POSSIBLE_MATCH`**: one mistyped digit makes it someone else's.

Three things in HAPI's behaviour shaped these rules, and each is worth knowing before you write your own:

1. **A candidate search can return everyone.** Blocking on `address` would do it: every Northbrook address includes "Northbrook", so every search would return every patient, and matching would slow to a crawl. The village is in `address.city`, and the rule blocks on `address-city`.
2. **A name field matches if any value matches any value.** `name.given` is a list, and one agreeing element is enough. That is why the mediator gives the matching rules a copy of the name with "Md." moved to `prefix` ([Part 5](../mediators/)); otherwise every "Md." would agree with every other. It also means that when a clerk typed the whole name in one box, the family name sits among the given names, and can agree with someone else's given name.
3. **Matching runs in the background.** A new record is stored at once and linked a moment later. The mediator waits for the link before answering; a bulk load does not.

## Load the district

Each facility registers its patients through the exchange (all but DH-80431, Nasrin's hospital record, which comes later):

```bash
python3 registry/load.py
```

```text
sent 3176 registrations in 165 s: {200: 1, 201: 3175}
waiting for the client registry to finish linking......................................................................... 3209 links
```

One registration answers `200`, not `201`: Nasrin's record at Riverside, which you registered in [Part 5](../mediators/). The registrations take a couple of minutes, and MDM takes a few more to link them. If you did Part 5's first exercise, the registry also holds CN-000901, so the counts of links and `MATCH` links from here on, and of the records the steward's model is trained on, are one higher than below. Now measure what it did against `truth.csv`:

```bash
python3 registry/measure.py
```

```text
3209 links: 2768 MATCH, 16 POSSIBLE_DUPLICATE, 425 POSSIBLE_MATCH
2089 golden records for 2000 real people; 409 records wait for a steward, with no golden record of their own
MATCH links                        precision 1.000  recall 0.553  (784 right, 0 wrong, 633 missed)
possible matches: 300 of 409 records are the person MDM suspects
```

Precision is perfect or nearly so: MDM's automatic matches are almost never wrong. Recall is about half: many true pairs differ in a birth date or a spelling that no rule allows for, and those people have two golden records instead of one. And a few hundred registrations have only `POSSIBLE_MATCH` links, no person at all, until someone decides. For those patients the exchange refuses clinical records ([Part 11](../the-shared-health-record/)); what a clinic's software should do while it waits is in [Part 18](../in-production/#facilities-that-go-offline).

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
| `$mdm-link-history` | every change to a link, and who or what made it: what a steward reads before undoing a decision |
| `$mdm-duplicate-golden-resources` | list the golden records MDM suspects are one person (`POSSIBLE_DUPLICATE`) |

There is no unmerge operation. HAPI MDM's documented operations do not include one: once two golden records are merged, separating them means setting the wrong links to `NO_MATCH` by hand, so that MDM matches those records again (and gives them a new golden record if nothing else fits), and then sorting out whatever was written under the merged person. [Part 18](../in-production/#merges-unmerges-and-the-shared-record) describes the work.

The steward reaches them through the exchange, on the `Client registry: data steward` channel, so every decision is in OpenHIM's log with who made it.

Hundreds of decisions by hand is a lot. `registry/steward.py` is a helper that does the obvious ones and leaves the rest. It reads every source record from the registry, trains [Part 7](../record-linkage-by-hand/)'s Fellegi-Sunter model on them (no labels, as before), and then:

1. For each `POSSIBLE_MATCH`, scores the record against the golden record's members. Above a match probability of 0.99, it sets the link to `MATCH`; below 0.05, to `NO_MATCH`; in between, it leaves the link for a person. It trains on the records sorted by facility and number, so the same registry always gives the same model and the same decisions.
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
possible matches: 247 accepted, 87 rejected, 85 left for review
golden records to merge: 105 pairs (not merged: run with --apply)
wrote out/registry/review.csv
```

The counts in these outputs measure different things, which is why they do not add up. `measure.py` counts links (425 `POSSIBLE_MATCH`) and records with no `MATCH` link (409): a record can be a possible match for two people. `steward.py` counts the records it accepts (247) but the links it rejects (87) or leaves for review (85). 

Then let it act, twice: merges can make new possible matches clear.

```bash
python3 registry/steward.py --apply
python3 registry/steward.py --apply
python3 registry/measure.py
```

Each `steward.py --apply` prints lines like the ones above (the second run: `5 accepted, 0 rejected, 84 left for review`); this is what `measure.py` prints after them:

```text
3386 links: 3098 MATCH, 87 NO_MATCH, 9 POSSIBLE_DUPLICATE, 84 POSSIBLE_MATCH, 108 REDIRECT
2047 golden records for 2000 real people; 84 records wait for a steward, with no golden record of their own
MATCH links                        precision 0.994  recall 0.886  (1256 right, 8 wrong, 161 missed)
possible matches: 54 of 84 records are the person MDM suspects
```

The steward's counts, and the link and golden-record counts after it, can differ by one or two between runs from empty servers (one of our runs gave 86 rejected and 86 left for review, against 87 and 85 above); precision and recall changed by 0.001 at most. Recall rises a lot, and precision stays high: from 784 to 1,256 true pairs joined, at the cost of 8 false ones. The helper sorts the records before training, so on the same registry it makes the same decisions every time. What is left is in `out/registry/review.csv`, one doubtful pair per line, with the score and both records side by side: the queue a person works through.

Look at what the helper has done, though. It made 8 false matches where MDM alone made none, and it made them through `$mdm-update-link` and `$mdm-merge-golden-resources`, which HAPI records as `MANUAL`: decisions MDM will never revisit, as if a person had taken each one. With no unmerge operation, none of the eight can be undone by anything this guide has shown. That is a fair picture of what automation in a steward's name costs. A real registry would record such decisions as a source of their own, not as a person's (for example, by having the tool tag the links it set, or keep its own log of them, since HAPI's link source has only `AUTO` and `MANUAL`), sample them regularly for review, and let a person approve merges, which are the decisions hardest to reverse.

Why not let the model decide everything, since Part 7 scored better than MDM? Because a registry's decisions are not a batch result. They are permanent, people build on them, and an undoing is expensive. Cautious rules for what happens automatically, a model to propose, and a person for what is left: that division is common in production registries, whatever their software.

## After a merge

A facility that stored an EUID before the steward merged that person away still holds the old EUID. HAPI keeps the merged golden record, tagged `REDIRECTED`, and copies its EUID onto the surviving golden record, after the survivor's own. So the old EUID still finds the person, and the mediator answers with the survivor's EUID, the first one, and lists the old one as an identifier with `"use": "old"`:

```bash
python3 registry/merged.py
```

```text
REDIRECT links in the client registry: 108
merged away: Patient/5157, tagged REDIRECTED, EUID a6d24dde-4c1e-4d2d-af1f-a17dcebfb208
Riverside asks for Patient/a6d24dde...: HTTP 200, the person is Patient/1414ab10-ce00-4605-8e18-7005f283144c
  the old EUID is kept as an old identifier: True
  PDQm by the old EUID finds Patient/1414ab10-ce00-4605-8e18-7005f283144c
```

The mediator also writes clinical records under the surviving EUID, whichever EUID a facility sends, so nothing new is split. Records written under the old EUID before the merge stay where they were: the shared record does not move them ([Part 18](../in-production/#merges-unmerges-and-the-shared-record)). So the mediator reads them where they are. A search about the person asks the shared record for every EUID they have had (`patient=Patient/<EUID>,Patient/<old EUID>`), and consent is decided on every Consent recorded under any of them: otherwise a Consent recorded before the merge would stop applying, and a facility the patient had refused would see her new records. `enforcement.py`, in [Part 16](../consent/#trying-to-get-around-it), merges two people after one of them has records and a Consent, and checks both. An AuditEvent search by patient (`entity`) covers every EUID too, so an emergency access recorded before the merge is still found. Two things are not covered: a patient summary (`$summary`), which HAPI builds from the records under the surviving EUID only, and a Subscription stored before the merge, whose criteria name only the EUIDs the person had then.

:::caution[HAPI FHIR and long searches]
`measure.py` and `steward.py` read thousands of records. In HAPI FHIR 9.0.0 with the workbench's settings, following a search's `next` links stopped after 2,000 results, without an error, while `_summary=count` reported the full total. We reproduced it directly on the client registry's own port, without OpenHIM or the mediator in between (2,296 patients, 2,000 received). So both scripts fetch records by ID, 100 at a time. If you page through large searches on HAPI, compare the number you received with the total.
:::

## Nasrin arrives at the hospital

Now the hospital registers Nasreen Akhter, DH-80431:

```bash
python3 registry/pix_pdq.py
```

```text
Northbrook DH registers Nasreen Akhter: HTTP 201, http://localhost:5001/fhir/Patient/41acc47c-b034-4ec2-bafb-cc0624195e39
  http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id 41acc47c-b034-4ec2-bafb-cc0624195e39
  https://healthdataguides.com/ig/clinic/sid/clinic-number       CN-000512
  https://northbrook-dh.example/sid/mrn                          DH-80431
  https://nid.example/sid/national-id                            9301457726

PIXm: CN-000512 at Riverside Clinic is also
  targetIdentifier  http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id 41acc47c-b034-4ec2-bafb-cc0624195e39
  targetIdentifier  https://northbrook-dh.example/sid/mrn DH-80431
  targetIdentifier  https://nid.example/sid/national-id 9301457726
  targetId           Patient/41acc47c-b034-4ec2-bafb-cc0624195e39
  with targetSystem=https://northbrook-dh.example/sid/mrn: DH-80431
  a number nobody registered: HTTP 404, sourceIdentifier Patient Identifier not found
  a target system the exchange does not know: HTTP 403, targetSystem not found

PDQm: given=Nasrin&family=Akter finds 2 people
  born 1994-03-12  Kalibari     records CN-000512, DH-80431
  born 1996-07-02  Shibpur      records CN-764355, SG-59396
PDQm: given=Nasreen&birthdate=1994-03-12 finds 1 person: Patient/41acc47c-b034-4ec2-bafb-cc0624195e39
```

The hospital's answer is the person Riverside registered: the same EUID, now with both facilities' numbers and the national ID the hospital recorded. MDM matched them on `given,family,birthdate,gender`: Double Metaphone made Nasreen Akhter and Nasrin Akter agree.

## PIXm: identifiers elsewhere

**PIXm** (Patient Identifier Cross-referencing for Mobile) answers one question: "this patient is X in my system; what are they in the others?" The query, ITI-83, is a FHIR operation:

```http
GET /fhir/Patient/$ihe-pix?sourceIdentifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000512
```

The answer is a `Parameters` resource: a `targetIdentifier` for each of the patient's other identifiers, and a `targetId` with the reference to use for the person. `targetSystem` limits the answer to one system: the hospital asks only for Riverside's number, a laboratory only for the national ID.

HAPI has no `$ihe-pix` operation, so the mediator implements it (`identity.pix`) from MDM's links: find the source record, follow its `MATCH` link, list the identifiers of every source linked to the same golden record.

ITI-83 also says how to answer a question the exchange cannot answer, and the lab tries two:

| The question | The answer ITI-83 requires |
|---|---|
| a number in a system the exchange knows, but that nobody registered | `404 Not Found`, "sourceIdentifier Patient Identifier not found" |
| a source system the exchange does not know | `400 Bad Request`, "sourceIdentifier Assigning Authority not found" |
| a `targetSystem` the exchange does not know | `403 Forbidden`, "targetSystem not found" |
| a patient registered but not yet linked to a person | `200`, with no identifiers: there is nothing to cross-reference yet |

## PDQm: find a patient

**PDQm** (Patient Demographics Query for Mobile) is a Patient search: by name, birth date, sex, phone, address or identifier. Its query, ITI-78, uses ordinary FHIR search parameters, so `GET /fhir/Patient?given=Nasrin&family=Akter` is a PDQm query.

The answer above found more than one Nasrin Akter, and the birth date picked hers. That is how it should work: a search by name alone must not be trusted to find one person.

The mediator searches the **source** records, then answers with each matching **person**. A golden record has one spelling (Nasrin's has the hospital's, as above); searching the sources finds Nasrin under any spelling a facility used for her. Its PDQm is not complete: it accepts only the search parameters in `identity.PDQ_PARAMS`, at most 20 people per answer, and it does not page its answers. It also refuses a search that is not narrow enough to look for one person: it needs an identifier, a given and a family name, or one name with the birth date or the phone (`name` matches any part of a name, so it cannot be combined with `given` or `family`). Every value is checked by its form, not only its presence: a birth date must be a real date, a phone must start and end with a digit, an identifier needs a system and a value, and nothing may be blank or padded with spaces, because HAPI quietly drops a blank parameter, which would turn "a name with the phone" into "a name alone". The mediator writes phones in `+880` form before it asks, as registrations are stored, and keeps only records that really carry that phone (`01712345678` works; in a URL, a `+` must be written `%2B`, or it arrives as a space and is refused). A value the client registry still cannot use gets `400`. Names must be whole, three characters or more, and the mediator asks the client registry for them exactly (`given:exact=Nasrin`): HAPI's plain string search matches the start of a name, so `given=N` would find every Nasrin and Nur. Exact matching is also case-sensitive, and finds Nasrin only as written ("Nasreen" is another search), which a desk's software can live with since it searches on what the patient says. Demographics are shared with every facility ([Part 16](../consent/#the-exchanges-default-policy)), but `Patient?gender=female` would list hundreds of women with every identifier they have, which is a different thing from finding a patient. These rules bound what one request returns; they cannot stop a facility from searching for one person after another, by real names or by guessing patient numbers. OpenHIM's log shows who is doing it, and a real exchange adds a rate limit and an alert on search volume ([Part 16](../consent/#what-enforcement-at-the-exchange-cannot-do)).

## PDQm match: before creating a record

A search filters: it returns what fits the parameters exactly. A registration desk needs a different question: "here is what this person tells me; who might they be?" PDQm 3.2 defines it as **ITI-119, Patient Demographics Match**: `POST /fhir/Patient/$match` with a `Parameters` resource holding the details as a Patient, and an answer of people ranked by a **score**, each with a **match grade** (`certain`, `probable`, `possible`, `certainly-not`). The lab's request body, from `registry/pix_pdq.py`:

```json
{"resourceType": "Parameters", "parameter": [
    {"name": "resource", "resource": {"resourceType": "Patient", "name": [{"given": ["Nasreen"], "family": "Akhter"}],
                                      "gender": "female", "birthDate": "1994-03-12"}},
    {"name": "count", "valueInteger": 3}]}
```

The mediator implements it (`identity.match`) with HAPI's `$mdm-match`, which scores the details with the client registry's own MDM rules, so a desk and the registry agree on what counts as the same person. The mediator does not pass the details on as sent: it builds the Patient it sends from one name (a family name and up to two given names), the birth date, the sex, one address (its city), up to two phones and up to two identifiers, and refuses anything else with `400`. MDM compares every value with every value, so a Patient with twenty given names and every village would match a crowd. The name gets a matching copy and the phones their `+880` form, as a registration does, because the rules read only those. The grade comes from the rules: a `MATCH` combination is `certain`, a `POSSIBLE_MATCH` combination `possible`. HAPI's score is the share of the rules' fields that agreed, so 0.57 means 4 of the 7.

The lab's last step is a desk at Southfield General Hospital, before it creates a record:

```text
PDQm match at Southfield's registration desk, before creating a record:
  Nasreen Akhter, born 1994-03-12: Patient/41acc47c-b034-4ec2-bafb-cc0624195e39, certain, score 0.57, records CN-000512, DH-80431
  Rumana Chowdhury, born 1971-08-30: 0 matches, so the desk registers her as new
```

Asking first is the cheapest quality measure a registry has. Every duplicate the desk avoids is one less possible match for the steward, and one less person whose history is split. A desk's software can do it on every new registration: search by `$match`, show the clerk the candidates with their facilities and numbers, and register a new patient only when none is right.

## PMIR, and what this registry leaves out

The facilities' registrations are PIXm's **Patient Identity Feed**, ITI-104: a conditional update per registration ([Part 5](../mediators/)). ITI-104 can also carry a merge: the facility sends its old record with a `link` of type `replaced-by` pointing to the record that replaces it, when it has found its own duplicate. And it can delete a record. This exchange accepts neither; the client registry's steward does the merging.

IHE's **PMIR** profile (Patient Master Identity Registry) describes a registry like this one more completely: facilities send identities as FHIR messages (ITI-93), with explicit merges, and can subscribe to changes (ITI-94). Two things a production registry would add:

- **Telling facilities about merges.** When the steward merges two people, every facility that stored the old EUID should hear about it. PMIR's subscriptions do that; [Part 13](../notifications/) shows the mechanism for clinical data.
- **Unmerging.** Splitting a wrongly merged person also means moving their clinical records in the shared record to the right person. [Part 18](../in-production/) discusses it.

[Part 10](../the-facility-registry/) builds the other registry every exchange needs: the facilities.

## Things to try

1. Write a short script that asks the exchange, as Riverside, for PIXm cross-references of three numbers: CN-000512, DH-80431 and DH-80432, and prints the status and the identifiers of each answer.

   <details><summary>What you should see</summary>

   For example:

```python
from common import CLINIC_NUMBER, DH_MRN, HIM, client

clinic = client("riverside-clinic")
for system, value in ((CLINIC_NUMBER, "CN-000512"), (DH_MRN, "DH-80431"), (DH_MRN, "DH-80432")):
    r = clinic.get(f"{HIM}/fhir/Patient/$ihe-pix", params={"sourceIdentifier": f"{system}|{value}"})
    if r.ok:
        print(value, r.status_code, [p.get("valueIdentifier", {}).get("value") or p["valueReference"]["reference"]
                                     for p in r.json().get("parameter", [])])
    else:
        print(value, r.status_code, r.json()["issue"][0]["diagnostics"])
```

<!-- check-output dir=examples/hie run="python3 exercises.py the-client-registry 1" mask="[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" -->
```text
CN-000512 200 ['796cf88e-b1a1-4672-a9b5-fc0ae967dd0c', 'DH-80431', '9301457726', 'Patient/796cf88e-b1a1-4672-a9b5-fc0ae967dd0c']
DH-80431 200 ['796cf88e-b1a1-4672-a9b5-fc0ae967dd0c', 'CN-000512', '9301457726', 'Patient/796cf88e-b1a1-4672-a9b5-fc0ae967dd0c']
DH-80432 404 sourceIdentifier Patient Identifier not found
```

The first two are the same person seen from each side: each answer leaves out the identifier that was asked about, as ITI-83 requires. DH-80432 was never registered, so the answer is ITI-83's `404`. (The EUID differs on your run.)

   </details>

2. In `registry/mdm-rules.json`, MDM would join name, phone and village on their own only as a `POSSIBLE_MATCH`. Using `review.csv`, find the Selim Haque father and son from [Part 6](../patient-identity/). Where did they end up, and why?

   <details><summary>What you should see</summary>

   Search `out/registry/review.csv` for `CN-317907`:

```bash
grep CN-317907 out/registry/review.csv
```

<!-- check-output dir=examples/hie run="python3 exercises.py the-client-registry 2" mask="Patient/\d+" mask=",1[0-7]\.\d," -->
```text
Patient/2995,DH-56813,Patient/4392,18.2,selim hokue,2004-07-27,CN-317907 selim hakue 1980-01-25
Patient/4464,SG-96281,Patient/4392,12.0,selim hakue,2004-07-27,CN-317907 selim hakue 1980-01-25
```

Both of the son's hospital records wait for a person, against the father's golden record. MDM's rules made them only a possible match (name, phone and village, no birth date). The steward helper's model scored DH-56813 above its accept threshold, as Part 7's did (19.8 bits), but the birth-date veto caps a vetoed pair just below that threshold (18.2), so it is left for review rather than accepted. The resource ids differ on your run; the local numbers do not. The second score moves a little between runs as the registry's contents change (we have seen 12.0 and 12.9); the first stays just below the threshold.

   </details>

3. Ask `$match` about Nasrin with only her name and phone number (`01712345678`, as `"telecom": [{"system": "phone", "value": "01712345678"}]` in the Patient), no birth date and no sex. Then add `"gender": "female"`. What do you get each time, and why?

   <details><summary>What you should see</summary>

   With name and phone only: no matches. No combination in the rules' `matchResultMap` is just `given,family,phone`, so the registry has nothing to say. With the sex added, Nasrin's person comes back with the grade `possible`: `given,family,phone,gender` is a `POSSIBLE_MATCH` in the rules. The score is 0.57 both times she is found, here and in the lab, because HAPI's score is the share of the rules' fields that agreed (4 of 7); the grade comes from the rules. A desk should show a `possible` candidate to the clerk and ask for her birth date, not register her again or assume it is her.

   </details>

## Sources

- HAPI FHIR, [MDM rules](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_rules.html), [MDM details](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_details.html) and [MDM operations](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_operations.html), checked 24 December 2026.
- IHE ITI, [PIXm 3.1.0](https://profiles.ihe.net/ITI/PIXm/): [ITI-83](https://profiles.ihe.net/ITI/PIXm/ITI-83.html) and [ITI-104](https://profiles.ihe.net/ITI/PIXm/ITI-104.html); [PDQm 3.2.0](https://profiles.ihe.net/ITI/PDQm/); [PMIR 1.6.0](https://profiles.ihe.net/ITI/PMIR/), checked 24 and 25 December 2026.
- The guide's own runs of `examples/hie/registry/`, 25 December 2026.

---
title: "Patient summaries: IPS"
description: "The International Patient Summary: a document of the essentials about a patient, for care anywhere. Documents, Compositions and sections, the required and optional content, generating one with $summary, validating it (and fixing what a server gets wrong), reading one you receive, and storing it."
sidebar:
  order: 29
  label: "29. Patient summaries: IPS"
---

When a patient walks into a hospital that has never seen her, the doctor needs a few things fast: what she is allergic to, what she takes, what she has. The **International Patient Summary** (IPS) is a standard answer to that need: a short document with the essentials about one patient, readable by a person and by software, usable across systems and across borders. Its content comes from the ISO 27269 and EN 17269 standards; its FHIR form is HL7's IPS implementation guide, currently 2.0.1 (STU 2), for FHIR R4.

This part follows a referral. Farida Yasmin, a hypertension patient at the Riverside clinic, is sent to the district hospital. The clinic's server builds her summary; the script checks it, fixes it, reads it as the hospital would, and stores it.

## Run it

The server must be able to generate summaries. HAPI FHIR does it when started with `hapi.fhir.ips_enabled=true`, alongside the IPS package from the capstone ([Part 21](../capstone/#run-it)):

```bash
docker run -d --name fhir -p 127.0.0.1:8080:8080 \
  -e hapi.fhir.ips_enabled=true \
  -e hapi.fhir.implementationguides.ips.name=hl7.fhir.uv.ips \
  -e hapi.fhir.implementationguides.ips.version=2.0.1 \
  -e hapi.fhir.implementationguides.ips.installMode=STORE_AND_INSTALL \
  -e hapi.fhir.implementationguides.ext.name=hl7.fhir.uv.extensions.r4 \
  -e hapi.fhir.implementationguides.ext.version=5.3.0 \
  -e hapi.fhir.implementationguides.ext.installMode=STORE_AND_INSTALL \
  hapiproject/hapi:v9.0.0-1
```

:::note[In the workbench]
The `fhir` profile already runs this server, with IPS generation switched on. See [running the examples](../../run-the-examples/).
:::

From `examples/fhir`:

```bash
pip install requests simplejson
python3 ips/run.py
```

Resource ids (`Patient/2758`) and the date in each summary's title come from your server and the day you run it, so yours will differ from the output shown here. The script reads and writes JSON with exact decimals (Python's `Decimal` and `simplejson`), so Farida's creatinine, recorded as `1.40`, is still `1.40` in the document it stores, as a document that "stays the same once issued" must be.

## Documents

Most of this guide treats FHIR data as separate resources on a server, read and changed one at a time. A **document** is different: a fixed set of resources, put together at one moment by one author, that travels and is kept as a whole, like a signed letter. In FHIR a document is a **Bundle of type `document`**:

- The first entry is a **Composition**: the document's header and table of contents. It says what kind of document this is, who it is about, who wrote it and when, and lists the **sections**.
- Each section has a title, a code, a **narrative** (XHTML for people to read) and entries that refer to the resources holding the data.
- The other entries are those resources: the Patient, the Conditions, the AllergyIntolerances and so on.
- The Bundle has its own `identifier` and `timestamp`, and may carry a digital `signature`.

The rules for references matter in a document. Every entry has a `fullUrl`, and every reference must resolve to an entry *inside the Bundle*, so the document can be read without asking any server. That rule catches out real servers, as you will see.

## What an IPS holds

An IPS is a document whose Composition has the type LOINC `60591-5`, *Patient summary document*. Its sections, each identified by a LOINC code:

| Sections | In IPS 2.0 |
|---|---|
| Allergies and intolerances, Medication summary, Problem list | **required** |
| Immunizations, Results, History of procedures, Medical devices | recommended |
| Vital signs, Past illness history, Functional status, Plan of care, Social history, History of pregnancy, Advance directives, Alerts, Patient story | optional |

Required means *present*, not *full*. When the author has nothing to say, the section still appears. IPS 2.0 says *why* it is empty in one of two ways, and the difference is clinical:

| Situation | How IPS 2.0 says it |
|---|---|
| Nobody knows: there is no information about allergies | The section has no entries and an **`emptyReason`**, such as `unavailable` from FHIR's list empty reasons, with text for people (rule `ips-comp-1`: a section has entries or an emptyReason) |
| Someone asked or checked, and the patient has no known allergies | The section has an entry that says so with a SNOMED CT code: `716186003` *No known allergy*; for medicines `787481004` *No known medications*, and for problems `160245001` *No current problems or disability* |

IPS 1.x did this differently, with its own *absent and unknown* code system (`no-allergy-info`, `no-known-allergies` and so on). IPS 2.0 removed that code system, but you will still meet it: older documents use it, and HAPI FHIR 9.0.0's generator still writes it, as the lab below shows. A receiving system should understand both; a sending system should use the 2.0 form.

A receiving doctor treats these very differently. Never send the second when you mean the first.

IPS profiles the resources it uses (Patient, AllergyIntolerance, Condition, MedicationStatement, Immunization, Observation and others), and prefers international code systems: SNOMED CT, LOINC, and for medicines and vaccines ATC or national systems. The profiles are deliberately light, so that any reasonable record can produce a summary.

## Generating one

IPS defines an operation for this, **`$summary`** on Patient. It returns an IPS document Bundle, much as `$everything` works on the Patient resource. The operation changes nothing on the server, so it answers both GET and POST. `run.py` prints the patient's id; or find it by her clinic number, the identifier `run.py` gives her, first. `run.py` made the same search a moment ago, before it created her, and HAPI answers a search it has seen in the last minute from a copy; `Cache-Control: no-cache` asks for a fresh answer:

```bash
curl -s "http://localhost:8080/fhir/Patient?identifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000402&_elements=id" \
  -H "Accept: application/fhir+json" -H "Cache-Control: no-cache"
curl -s "http://localhost:8080/fhir/Patient/2758/\$summary" -H "Accept: application/fhir+json"
```

The script records Farida's history first, then asks:

<!-- check-output dir=examples/fhir run="python3 ips/run.py" mask="(Patient|Bundle)/\d+" mask="as of \d\d/\d\d/\d{4}" -->
```text
...
== Generate: ask the server for her patient summary
ok   a document Bundle that starts with a Composition
ok   the Composition is a patient summary (LOINC 60591-5)
ok   the three required sections are there
     sections: Allergies and Intolerances, Medication List, Problem List, History of Immunizations, Diagnostic Results, Vital Signs
ok   every section has a narrative for people to read
ok   the document has its own identifier and timestamp
...
```

Generation is a choice of what goes in: which conditions are still relevant, which medicines are current, which results are recent enough to matter. HAPI's generator uses simple rules for each section; IPS leaves the rules to implementers, and a production system should decide them with clinicians.

## Validating it

Check what a server generates, as you would check anything you send. The script validates the Bundle against the IPS profile with `$validate` ([Part 11](../validation-and-fhirpath/)):

<!-- check-output dir=examples/fhir run="python3 ips/run.py" mask="(Patient|Bundle)/\d+" mask="as of \d\d/\d\d/\d{4}" -->
```text
...
== Validate against the IPS profile
ok   as generated, references inside the document do not resolve: 7 errors, such as: Can't find 'Patient/2758' in the bundle (Composition.subject). Note that there is a resource in the bundle wit
ok   with urn:uuid full URLs and references, it validates
...
```

HAPI FHIR 9.0.0 gives the Composition a `urn:uuid:` fullUrl but the other entries their server URLs, and the Composition refers to them relatively, as `Patient/2758`. By the document reference rules, a relative reference inside an entry with a `urn:uuid:` fullUrl does not resolve to anything in the Bundle, so every section entry fails. The fix in `ips/ips.py` is the usual one for documents that travel: give every entry a `urn:uuid:` fullUrl and point every reference at those. Then the document stands on its own, with nothing tied to the server that made it:

```python
def portable(bundle):
    doc = copy.deepcopy(bundle)
    new_ids = {}
    for e in doc["entry"]:
        r, new = e["resource"], f"urn:uuid:{uuid.uuid4()}"
        if r.get("id"):
            new_ids[f"{r['resourceType']}/{r['id']}"] = new
        new_ids[e["fullUrl"]] = new
        e["fullUrl"] = new
    # ... then replace every "reference" found in new_ids
```

The lesson is general. Generators, converters and servers all have bugs at the edges of the specification, and documents are an edge. Validate before you send.

## Reading one

A summary is for people first. Each section's narrative is what a doctor reads, often in a viewer that knows nothing about FHIR. `ips.to_html()` puts the narratives together in one page, `ips/out/summary.html`:

![The narrative of Farida's patient summary: tables of allergies, medicines, problems, immunizations, results and vital signs](../../../assets/fhir/ips-narrative.png)

Look at it critically, as a clinician would. The allergy table has no column for criticality, so the *high criticality* recorded for the penicillin allergy does not appear in the text a person reads. The dates have moved from Dhaka time to GMT. The blood pressure shows LOINC codes where a person expects *152/96 mmHg*. None of this is wrong by the profile, but all of it matters to the reader. When you generate narratives, test them with the people who will read them.

Software reads the entries. `ips.summarize()` walks the sections and resolves each entry, as a receiving system would:

<!-- check-output dir=examples/fhir run="python3 ips/run.py" mask="(Patient|Bundle)/\d+" mask="as of \d\d/\d\d/\d{4}" -->
```text
...
== Read it as the receiving hospital would
     Patient Summary as of 12/24/2026: Farida Yasmin, born 1962-11-30
       Allergies and Intolerances: Penicillin
       Medication List: amlodipine
       Problem List: Essential hypertension
       History of Immunizations: tetanus toxoid, combinations with diphtheria toxoid
       Diagnostic Results: Creatinine [Mass/volume] in Serum or Plasma: 1.40 mg/dL
       Vital Signs: Blood pressure: 152/96
...
```

A patient the clinic knows nothing about still gets a summary, with the required sections saying exactly that. But look at how HAPI says it:

<!-- check-output dir=examples/fhir run="python3 ips/run.py" mask="(Patient|Bundle)/\d+" mask="as of \d\d/\d\d/\d{4}" -->
```text
...
== A patient the clinic knows nothing about
     Patient Summary as of 12/24/2026: Imran Ali, born 1985-04-02
       Allergies and Intolerances: [No information about allergies]
       Medication List: [No information about medications]
       Problem List: [No information about problems]
ok   the required sections say there is no information, not that there are no allergies: Allergies and Intolerances: [No information about allergies]
ok   but HAPI says so with IPS 1.x codes, which IPS 2.0 removed: no-allergy-info, no-medication-info, no-problem-info
...
```

That summary still passes `$validate`, because IPS 2.0.1 only *prefers* its value sets for these elements and does not forbid other codes. Passing validation is not the same as following the guide. `to_ips2()` in `ips.py` rewrites the 1.x statements: a "no information" entry is removed and its section gets an `emptyReason`, and a "none known" entry gets its SNOMED CT code:

<!-- check-output dir=examples/fhir run="python3 ips/run.py" mask="(Patient|Bundle)/\d+" mask="as of \d\d/\d\d/\d{4}" -->
```text
...
== Say it the IPS 2.0 way
     Allergies and Intolerances: no-allergy-info -> emptyReason unavailable
     Medication List: no-medication-info -> emptyReason unavailable
     Problem List: no-problem-info -> emptyReason unavailable
     Patient Summary as of 12/24/2026: Imran Ali, born 1985-04-02
       Allergies and Intolerances: (empty: No information available)
       Medication List: (empty: No information available)
       Problem List: (empty: No information available)
ok   each required section has no entries and an emptyReason
ok   the IPS 2.0 form validates
...
```

## Storing what you receive

The hospital receives the document. What should it do with it?

- **Keep the document as it came.** It is a record of what the clinic said, at that moment. A FHIR server stores a document Bundle as one resource (`POST /Bundle`), and gives it back whole. Index it with a **DocumentReference**, which describes the document (patient, type, date, author) and is what other systems search for (IHE's MHD profile for document sharing builds on this).
- **Do not pour it into your record automatically** (the [HIE guide's shared record](../../hie/the-shared-health-record/#what-a-shared-record-has-to-decide) faces the same choice at national scale). The clinic's *Essential hypertension* and the hospital's own problem list may say the same thing in different words, or contradict each other. Bringing items into your own record is **reconciliation**: a clinician reviews them and accepts, merges or rejects each one. Software can propose matches; a person decides.

<!-- check-output dir=examples/fhir run="python3 ips/run.py" mask="(Patient|Bundle)/\d+" mask="as of \d\d/\d\d/\d{4}" -->
```text
...
== Store the document as it was received
ok   the server stores the document Bundle unchanged: http://localhost:8080/fhir/Bundle/2767
ok   and gives it back with every entry: 9 entries
ok   the creatinine recorded as 1.40 is still 1.40 in the stored document: 1.40
...
```

## Where IPS is used

IPS was designed for unplanned care across borders. The patient summary that European countries exchange is aligned with it, several national programmes build on it, and it is the summary most often shared with **SMART Health Links**, which let a patient share data from a phone with a QR code. WHO's **Global Digital Health Certification Network** (GDHCN), which grew out of the COVID-19 certificates, uses the same idea for verifiable documents that cross borders; one of its trust domains is a verifiable IPS for pilgrims travelling to Saudi Arabia. Inside a country it is a common choice for referrals, discharge and the summary held by a shared health record, as in the [HIE guide's shared record](../../hie/the-shared-health-record/#the-patient-summary). Where a national IG exists, it usually builds on IPS, as the clinic IG in [Part 13](../designing-an-ig/) does.

### Summaries before FHIR: CDA

Many countries and networks already exchange patient summaries, but as **CDA** documents: HL7's Clinical Document Architecture, an XML format from the 2000s ([Part 1](../why-fhir-exists/) has the history). Most document-sharing networks built on IHE's XDS profiles carry CDA, and the US C-CDA and the European eHDSI patient summary began as CDA. A FHIR system that joins such a network either converts (HL7 publishes mappings between C-CDA and FHIR) or stores the CDA as-is, in a DocumentReference with the XML as an attachment, as the [HIE guide's documents part](../../hie/documents/) does with PDFs. IPS itself was designed to work in both forms: its first release had a CDA version too.

### IPA: the API next to the document

IPS 2.0.1 depends on another HL7 guide, **International Patient Access** (IPA, version 1.1.0). Where IPS is one document, IPA is an API: the minimum a server should support so that a patient's app can read their data with SMART on FHIR ([Part 22](../smart-app-launch/)), reading and searching Patient, AllergyIntolerance, Condition, Immunization, MedicationRequest, MedicationStatement, Observation and DocumentReference, among others. It is the international counterpart of US Core for patient-facing access, and national guides can build on it the way they build on IPS.

## Things to try

1. Record that Imran has no known allergies: an AllergyIntolerance with the SNOMED CT code `716186003` *No known allergy*, `clinicalStatus` active and `verificationStatus` confirmed. Generate his summary again, and run it through `to_ips2()`. What changes, and what does not?

   <details><summary>What you should see</summary>

   The allergies section now has one entry, `[No known allergy]`, and `to_ips2()` leaves it alone, because it is already in the IPS 2.0 form. The medication and problem sections still say there is no information, and `to_ips2()` turns those into `emptyReason`. A receiving doctor can now prescribe knowing that someone checked for allergies, which "no information" never allows.

   </details>

2. Record a Condition with `clinicalStatus` *resolved*. Does it appear in the problem list? Should it, and in which section?

   <details><summary>What you should see</summary>

   No. HAPI puts it in a section of its own, which it titles *History of Past Illness*, and the Problem List says there is no information about problems. That is right: in IPS 2.0.1 the Problem List holds the problems "currently being monitored", and the optional History of Past Problems section holds conditions "no longer tracked in the Problem List". `python3 ips/exercises.py` checks this answer, and those of exercises 1 and 3, on a new test patient each time:

   ```text
     Problem List: [No information about problems]
     History of Past Illness: Essential hypertension
   exercise 2: ok
   ```

   </details>

3. Write a DocumentReference for the stored summary: its `type` (LOINC `60591-5`), `subject`, `date` and `content.attachment.url` pointing at the Bundle. Search for it with `DocumentReference?patient=...&type=http://loinc.org|60591-5`.

   <details><summary>What you should see</summary>

   The search finds exactly one DocumentReference, whose attachment URL points at the stored Bundle (`exercises.py` prints `1 found, pointing at Bundle/…`). A receiving system searches DocumentReferences by patient, type and date, and fetches only the documents it needs, instead of opening every Bundle.

   </details>

4. Improve `to_html()` so the blood pressure reads *152/96 mmHg*. Should a receiving system rewrite the sender's narrative?

   <details><summary>What you should see</summary>

   One way: after each section's narrative, add your own line built from the entries, as `ips.summarize()` does (`Blood pressure: 152/96`), with each component's `unit`. But do not change the sender's narrative itself. In a FHIR document the narrative is the *attested* content, what the sender stands behind; data taken out of a document is no longer attested, and wherever it is shown there should be a way to see the original. Show your rendering beside the narrative, labelled as yours.

   </details>

## Sources

- HL7, *International Patient Summary Implementation Guide* 2.0.1 (STU 2): the document, the sections and their cardinality, the profiles, the rule that an empty section has an `emptyReason` (`ips-comp-1`), the SNOMED CT codes for known absence, the removal of IPS 1.x's absent-and-unknown code system ("Empty Sections and Missing Data"), and the `$summary` operation and IPS generation guidance ([hl7.org/fhir/uv/ips](https://hl7.org/fhir/uv/ips/)).
- HL7 FHIR R4, *Documents*, *Composition* and *Bundle*: document structure and reference resolution rules ([hl7.org/fhir/R4/documents.html](https://hl7.org/fhir/R4/documents.html)).
- ISO 27269 and EN 17269, *The International Patient Summary*.
- HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`), IPS generation with `hapi.fhir.ips_enabled`, run in December 2026.
- SNOMED CT codes and their preferred terms, looked up on tx.fhir.org in the International Edition (version 20260701), all active, 26 December 2026; whether each is in the Global Patient Set was not checked. LOINC 2.83 and ATC 2026, also through tx.fhir.org.
- HL7, *International Patient Access* 1.1.0, its server CapabilityStatement ([hl7.org/fhir/uv/ipa](https://hl7.org/fhir/uv/ipa/)); and WHO, *SMART Trust* and the GDHCN trust domains ([smart.who.int/trust](https://smart.who.int/trust/)), checked 24 December 2026.

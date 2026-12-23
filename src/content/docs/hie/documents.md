---
title: "Documents"
description: "Share whole documents with IHE MHD: a discharge letter sent as a Provide Document Bundle (List, DocumentReference, Binary), found by another facility with Find Document References, and retrieved and checked with Retrieve Document."
sidebar:
  order: 12
  label: "12. Documents"
---

Not everything a facility shares is a neat set of resources. A discharge letter, a scanned referral, an ECG tracing, a radiology report from a system that only makes PDFs: these are **documents**, and the useful thing to share is the document itself, with enough description to find it. IHE's **MHD** profile (Mobile access to Health Documents, version 4.2.5) says how, in FHIR.

## Three resources per document

MHD describes each document with three resources:

| Resource | What it is | Key elements |
|---|---|---|
| **DocumentReference** | the description of one document: the catalogue card | `masterIdentifier` (the document's unique ID), `type`, `subject`, `date`, `author`, and `content.attachment` (format, size, hash, and where the document is) |
| **Binary** | the document itself: the bytes, with a content type | `contentType`, `data` |
| **List** with code `submissionset` | one act of submitting: who sent which documents, when | `source`, `date`, `entry` |

A facility sends all three at once, in one transaction: MHD's **Provide Document Bundle** (ITI-65). Another facility finds documents with **Find Document References** (ITI-67), a DocumentReference search, and fetches one with **Retrieve Document** (ITI-68), a plain read of the attachment's URL.

MHD has two levels of detail: **Minimal** profiles require little beyond the essentials, **Comprehensive** profiles require everything an XDS-based registry needs (more on XDS below). The Northbrook exchange uses Minimal.

## The discharge letter

When Nasrin left the hospital, it wrote a discharge letter. `documents.py` makes one, a one-page PDF written by hand in a few lines of Python (no PDF library), and sends it:

```python
{"resourceType": "Bundle", "type": "transaction",
 "meta": {"profile": ["https://profiles.ihe.net/ITI/MHD/StructureDefinition/IHE.MHD.Minimal.ProvideBundle"]},
 "entry": [
   {"fullUrl": submission, "request": {"method": "POST", "url": "List"}, "resource": {
       "resourceType": "List", "status": "current", "mode": "working",
       "code": {"coding": [{"system": "https://profiles.ihe.net/ITI/MHD/CodeSystem/MHDlistTypes", "code": "submissionset"}]},
       "subject": nasreen, "source": hospital, "entry": [{"item": {"reference": docref}}], ...}},
   {"fullUrl": docref, "request": {"method": "POST", "url": "DocumentReference"}, "resource": {
       "resourceType": "DocumentReference", "status": "current",
       "masterIdentifier": {"system": "urn:ietf:rfc:3986", "value": "urn:oid:2.25.302458160174561327715963431526814271904"},
       "type": {"coding": [{"system": "http://loinc.org", "code": "18842-5", "display": "Discharge Summary"}]},
       "subject": nasreen, "author": [hospital],
       "content": [{"attachment": {"contentType": "application/pdf", "url": binary,
                                   "size": len(letter), "hash": sha1, "title": "Discharge letter"}}], ...}},
   {"fullUrl": binary, "request": {"method": "POST", "url": "Binary"}, "resource": {
       "resourceType": "Binary", "contentType": "application/pdf", "data": base64.b64encode(letter).decode()}}]}
```

A few details matter:

- **`masterIdentifier`** is the document's permanent, unique ID. Here it is an OID under `2.25`, the arc for IDs made from a UUID, so nobody needs to register it. Systems use it to tell whether they already have a document.
- **`attachment.url`** points at the Binary by its temporary `urn:uuid` name. When the SHR stores the transaction, it replaces the name with the Binary's real address (`Binary/123`), as it does for references between entries.
- **`size` and `hash`** describe the bytes: the length, and a SHA-1 digest in base64. Whoever retrieves the document can check that they got exactly what was sent.
- **The patient** is named by the hospital's own number. The mediator resolves it to the person in both the List and the DocumentReference, as in [Part 11](../the-shared-health-record/).

## Run it

```bash
python3 documents.py
```

```text
Northbrook DH sends the discharge letter (ITI-65): HTTP 200, List/2748, DocumentReference/2749, Binary/2750

Riverside finds documents for CN-000512 (ITI-67): 1
  2026-11-22  Discharge Summary: Discharge letter, hypertensive urgency  (application/pdf, 890 bytes, at Binary/2750)
Riverside retrieves it (ITI-68): 890 bytes, size and hash match; saved to out/documents/discharge-letter.pdf
```

Riverside searched by its own patient number, found the hospital's letter, fetched it, and checked the size and hash. Open `out/documents/discharge-letter.pdf` to read it. Run the script again and the hospital does not send the letter twice: it asks first whether the SHR has a document with that `masterIdentifier`.

One HAPI detail shows here: a search on `identifier=urn:ietf:rfc:3986|urn:oid:2.25...` (system and value) found nothing in our tests, while the value alone found the letter. So `documents.py` searches by value.

## Where MHD sits

MHD is the FHIR face of an older and very widespread family of IHE profiles for document sharing, built on SOAP web services:

- **XDS** (Cross-Enterprise Document Sharing): a **document registry** holds the descriptions, and one or more **document repositories** hold the documents. A facility can keep its documents in its own repository and only register them centrally: the federated model from [Part 1](../what-is-hie/).
- **XCA** (Cross-Community Access): one exchange asks another, for example across regions or borders.

Many national exchanges run XDS. MHD can sit in front of one: a facility speaks MHD, and the exchange translates to XDS behind the front door. That is a job for a mediator, and an example of why the interoperability layer exists.

## Documents or resources?

A discharge letter as a PDF is readable by any person and by no software: the creatinine value inside it is not searchable. The same information as resources (an Observation, a MedicationRequest) is computable, but only if both sides agree on the details. Exchanges usually do both, as Nasrin's hospital did: the results went to the SHR as resources in Part 11, and the letter went as a document here. A third way is a FHIR document, such as the International Patient Summary: structured resources bundled with a readable narrative, signed or sealed as one unit if needed.

[Part 13](../notifications/) makes the exchange tell Riverside about new results, instead of waiting to be asked.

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

A facility sends all three at once, in one transaction: MHD's **Provide Document Bundle** (ITI-65). Another facility finds documents with **Find Document References** (ITI-67), a DocumentReference search, and fetches one with **Retrieve Document** (ITI-68), a plain read of the attachment's URL whose answer is the document's own bytes: the PDF itself, with its content type.

This exchange's retrieve is not quite ITI-68. The mediator answers in FHIR JSON only, so that it can check consent on everything it returns ([Part 16](../consent/)), so Riverside receives the Binary as a FHIR resource and decodes its base64 `data` itself. A conforming MHD Document Consumer asking for `application/pdf` would get JSON instead. A real exchange would pass the caller's `Accept` header through for Binary reads, after the consent check, and return the bytes untouched.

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

- **`masterIdentifier`** is the document's permanent, unique ID. Here it is an **OID** (object identifier: a dotted number that names something uniquely, used throughout older HL7 and IHE standards) under `2.25`, the arc for IDs made from a UUID, so nobody needs to register it. Systems use it to tell whether they already have a document.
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

Riverside searched by its own patient number, found the hospital's letter, fetched it, and checked the size and hash. (**Hypertensive urgency**, in the letter's title, is very high blood pressure, such as a systolic pressure above 180, without signs of damage to the organs it harms, mainly the brain, the heart and blood vessels, and the kidneys.) Open `out/documents/discharge-letter.pdf` to read it. Run the script again and the hospital does not send the letter twice: it asks first whether the SHR has a document with that `masterIdentifier`.

## Where MHD sits

MHD is the FHIR face of an older and very widespread family of IHE profiles for document sharing, built on **SOAP** web services (an older XML-based way for services to call each other):

- **XDS** (Cross-Enterprise Document Sharing): a **document registry** holds the descriptions, and one or more **document repositories** hold the documents. A facility can keep its documents in its own repository and only register them centrally: the federated model from [Part 1](../what-is-hie/).
- **XCA** (Cross-Community Access): one exchange asks another, for example across regions or borders.

Many national exchanges run XDS. MHD can sit in front of one: a facility speaks MHD, and the exchange translates to XDS behind the front door. That is a job for a mediator, and an example of why the interoperability layer exists.

The documents in most XDS networks are not PDFs but **CDA** documents (HL7's Clinical Document Architecture, the XML standard for clinical documents that came before FHIR): discharge summaries, referral letters, continuity-of-care documents, with a readable part and, often, coded entries. An exchange built today with FHIR still receives them from older systems, and MHD carries them like any other document, with a `contentType` of `text/xml` or `application/hl7-v3+xml` and a format code saying which CDA template they follow.

Imaging travels through the same registry. IHE's **XDS-I.b** registers a manifest of a patient's studies as a document, and the images are retrieved from the hospital's archive with DICOM or DICOMweb; IHE's newer **MADO** profile does the same with a FHIR ImagingStudy as the manifest. The DICOM guide covers both, in its [FHIR part](../../dicom/dicom-and-fhir/#sharing-imaging-between-organisations-ihe-mado) and its [workflow part](../../dicom/workflow-integration/#ihe-profiles).

## Documents or resources?

A discharge letter as a PDF is readable by any person and by no software: the creatinine value inside it is not searchable. The same information as resources (an Observation, a MedicationRequest) is computable, but only if both sides agree on the details. Exchanges usually do both, as Nasrin's hospital did: the results went to the SHR as resources in Part 11, and the letter went as a document here. A third way is a FHIR document, such as the International Patient Summary: structured resources bundled with a readable narrative, signed or sealed as one unit if needed. The FHIR guide's [patient summaries part](../../fhir/patient-summaries/) builds one.

[Part 13](../notifications/) makes the exchange tell Riverside about new results, instead of waiting to be asked.

## Things to try

1. Write a few lines that search, as Southfield General Hospital, for Nasrin's documents by her EUID, and print the type, date and size of each. Then do the same as Riverside.

   <details><summary>What you should see</summary>

   For example:

```python
from common import CLINIC_NUMBER, HIM, client

euid = client("riverside-clinic").get(f"{HIM}/fhir/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000512"}
                                      ).json()["entry"][0]["resource"]["id"]
for name in ("southfield-gh", "riverside-clinic"):
    docs = client(name).get(f"{HIM}/fhir/DocumentReference", params={"patient": f"Patient/{euid}"}).json()
    print(name, [(e["resource"]["type"]["coding"][0]["display"], e["resource"]["date"][:10],
                  e["resource"]["content"][0]["attachment"]["size"]) for e in docs.get("entry", [])])
```

<!-- check-output dir=examples/hie run="python3 exercises.py documents 1" -->
```text
southfield-gh [('Discharge Summary', '2026-11-22', 890)]
riverside-clinic [('Discharge Summary', '2026-11-22', 890)]
```

Both see the letter: it carries no sensitivity label, so the default policy shares it for care. While Nasrin's consent in [Part 16](../consent/) denies Southfield everything, Southfield's search comes back empty, and a direct read of the letter's Binary is refused.

   </details>

2. Change one byte of the saved `out/documents/discharge-letter.pdf` (for example, with `python3 -c "p='out/documents/discharge-letter.pdf'; b=bytearray(open(p,'rb').read()); b[100]^=1; open(p,'wb').write(b)"`), and compute its SHA-1 again as `documents.py` does. Does it still match the DocumentReference's hash? Run `documents.py` afterwards to fetch a good copy.

   <details><summary>What you should see</summary>

   No. The intact file's SHA-1 in base64 is `Af6IyN9yGZYjcP/4aamccjSrZTM=`, the DocumentReference's `hash`; with one bit changed it becomes a completely different value, while the size (890 bytes) stays the same. That is why MHD carries both: the size catches a truncated download, and the hash catches any change at all. SHA-1 is enough to detect accidents; it does not prove who made the document, which needs a signature.

   </details>

3. The hospital sends a corrected discharge letter. Which MHD elements would say "this replaces that one"?

   <details><summary>What you should see</summary>

   A new DocumentReference, with its own `masterIdentifier`, whose `relatesTo` has `code: replaces` and points at the old DocumentReference; the old one's `status` becomes `superseded`. Both stay in the record, so a reader can see what changed, and anyone who already read the old letter can be told. In MHD this is a Provide Document Bundle (ITI-65) carrying the new DocumentReference, its Binary, and the old DocumentReference updated.

   </details>

## Sources

- IHE ITI, [MHD 4.2.5](https://profiles.ihe.net/ITI/MHD/) (18 October 2026): [ITI-65](https://profiles.ihe.net/ITI/MHD/ITI-65.html), [ITI-67](https://profiles.ihe.net/ITI/MHD/ITI-67.html), [ITI-68](https://profiles.ihe.net/ITI/MHD/ITI-68.html) and the Minimal profiles, checked 24 December 2026.
- HL7, [CDA Release 2](https://www.hl7.org/implement/standards/product_brief.cfm?product_id=7), for the documents XDS networks carry.
- MSD Manual Professional Version, [Hypertensive emergencies](https://www.msdmanuals.com/professional/cardiovascular-disorders/hypertension/hypertensive-emergencies) (reviewed February 2025), for hypertensive urgency, checked 25 December 2026.
- The guide's own runs of `examples/hie/documents.py`, 25 December 2026.

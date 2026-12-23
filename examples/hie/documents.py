"""Documents: the hospital's discharge letter, shared with IHE MHD, and found by the clinic.

    python3 documents.py

1. Northbrook District Hospital writes a discharge letter (a small PDF made here).
2. It sends it with MHD's Provide Document Bundle (ITI-65): a transaction holding a SubmissionSet
   (List), the DocumentReference that describes the letter, and the letter itself (Binary).
3. Riverside Clinic finds Nasrin's documents (ITI-67) by its own patient number, and retrieves
   the letter (ITI-68), checking its size and SHA-1 hash against the DocumentReference.
The letter is sent once: if the SHR has it already, step 2 says so and moves on.
"""
from __future__ import annotations

import base64
import hashlib
import uuid

from common import CLINIC_NUMBER, DH_MRN, HIM, ORG_SYSTEM, OUT, client

MHD = "https://profiles.ihe.net/ITI/MHD"
LETTER_ID = "urn:oid:2.25.302458160174561327715963431526814271904"   # the document's unique ID (masterIdentifier)
SUBMISSION_ID = "urn:oid:2.25.105394612858813870341837526870386317733"
LINES = ["Northbrook District Hospital - Discharge letter",
         "Patient: Nasreen Akhter, DH-80431, born 12 March 1994",
         "Admitted 20 November 2026 with hypertensive urgency; discharged 22 November 2026.",
         "Creatinine 1.3 mg/dL. HbA1c 6.1%.",
         "Plan: amlodipine 10 mg once a day; review at Riverside Clinic in two weeks."]


def pdf(lines: list[str]) -> bytes:
    """A one-page PDF with a few lines of text, written by hand: no library needed."""
    text = "BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(f"({line}) '" for line in lines) + " ET"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
               f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def provide_bundle(letter: bytes) -> dict:
    nasreen = {"identifier": {"system": DH_MRN, "value": "DH-80431"}}
    hospital = {"identifier": {"system": ORG_SYSTEM, "value": "NORTHBROOK-DH"}, "display": "Northbrook District Hospital"}
    binary, docref, submission = (f"urn:uuid:{uuid.uuid4()}" for _ in range(3))
    sha1 = base64.b64encode(hashlib.sha1(letter).digest()).decode()
    return {"resourceType": "Bundle", "type": "transaction",
            "meta": {"profile": [f"{MHD}/StructureDefinition/IHE.MHD.Minimal.ProvideBundle"]},
            "entry": [
        {"fullUrl": submission, "request": {"method": "POST", "url": "List"}, "resource": {
            "resourceType": "List", "meta": {"profile": [f"{MHD}/StructureDefinition/IHE.MHD.Minimal.SubmissionSet"]},
            "extension": [{"url": f"{MHD}/StructureDefinition/ihe-sourceId",
                           "valueIdentifier": {"value": "urn:oid:2.25.276437584372146092468935171549463087"}}],
            "identifier": [{"use": "usual", "system": "urn:ietf:rfc:3986", "value": SUBMISSION_ID}],
            "status": "current", "mode": "working",
            "code": {"coding": [{"system": f"{MHD}/CodeSystem/MHDlistTypes", "code": "submissionset"}]},
            "subject": dict(nasreen), "date": "2026-11-22T11:30:00+06:00", "source": dict(hospital),
            "entry": [{"item": {"reference": docref}}]}},
        {"fullUrl": docref, "request": {"method": "POST", "url": "DocumentReference"}, "resource": {
            "resourceType": "DocumentReference", "meta": {"profile": [f"{MHD}/StructureDefinition/IHE.MHD.Minimal.DocumentReference"]},
            "masterIdentifier": {"system": "urn:ietf:rfc:3986", "value": LETTER_ID},
            "status": "current",
            "type": {"coding": [{"system": "http://loinc.org", "code": "18842-5", "display": "Discharge Summary"}]},
            "category": [{"coding": [{"system": "http://loinc.org", "code": "11488-4", "display": "Consult Note"}]}],
            "subject": dict(nasreen), "date": "2026-11-22T11:30:00+06:00", "author": [dict(hospital)],
            "description": "Discharge letter, hypertensive urgency",
            "content": [{"attachment": {"contentType": "application/pdf", "language": "en", "url": binary,
                                        "size": len(letter), "hash": sha1, "title": "Discharge letter",
                                        "creation": "2026-11-22T11:00:00+06:00"},
                         "format": {"system": "http://ihe.net/fhir/ihe.formatcode.fhir/CodeSystem/formatcode",
                                    "code": "urn:ihe:iti:xds:2017:mimeTypeSufficient"}}],
            "context": {"period": {"start": "2026-11-20", "end": "2026-11-22"},
                        "facilityType": {"text": "District hospital"}}}},
        {"fullUrl": binary, "request": {"method": "POST", "url": "Binary"}, "resource": {
            "resourceType": "Binary", "contentType": "application/pdf", "data": base64.b64encode(letter).decode()}},
    ]}


def main() -> None:
    letter = pdf(LINES)
    hospital = client("northbrook-dh")
    headers = {"Content-Type": "application/fhir+json"}
    existing = hospital.get(f"{HIM}/fhir/DocumentReference", params={"identifier": LETTER_ID}).json()
    if existing.get("total", len(existing.get("entry", []))):
        print("Northbrook DH: the SHR already has the discharge letter, not sending it again")
    else:
        r = hospital.post(f"{HIM}/fhir", json=provide_bundle(letter), headers=headers)
        print(f"Northbrook DH sends the discharge letter (ITI-65): HTTP {r.status_code}, "
              f"{', '.join(e['response']['location'].split('/_history')[0] for e in r.json()['entry'][-3:])}")

    clinic = client("riverside-clinic")
    found = clinic.get(f"{HIM}/fhir/DocumentReference", params={
        "patient.identifier": f"{CLINIC_NUMBER}|CN-000512", "status": "current"}).json()
    print(f"\nRiverside finds documents for CN-000512 (ITI-67): {len(found.get('entry', []))}")
    for e in found.get("entry", []):
        d = e["resource"]
        a = d["content"][0]["attachment"]
        print(f"  {d['date'][:10]}  {d['type']['coding'][0]['display']}: {d.get('description')}  "
              f"({a['contentType']}, {a['size']} bytes, at {a['url']})")
    doc = next(e["resource"] for e in found["entry"] if e["resource"]["masterIdentifier"]["value"] == LETTER_ID)
    attachment = doc["content"][0]["attachment"]
    binary = clinic.get(f"{HIM}/fhir/{attachment['url']}").json()
    data = base64.b64decode(binary["data"])
    ok = len(data) == attachment["size"] and base64.b64encode(hashlib.sha1(data).digest()).decode() == attachment["hash"]
    (OUT / "documents").mkdir(parents=True, exist_ok=True)
    (OUT / "documents" / "discharge-letter.pdf").write_bytes(data)
    print(f"Riverside retrieves it (ITI-68): {len(data)} bytes, size and hash {'match' if ok else 'DO NOT match'}; "
          f"saved to out/documents/discharge-letter.pdf")


if __name__ == "__main__":
    main()

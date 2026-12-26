"""Part 12: describe the studies in FHIR, from what DICOMweb says about them.

    python3 fhir_imaging.py

Builds, and sends to the FHIR server in one transaction:
  - the Patient and the radiology order (ServiceRequest) with its accession number;
  - an Endpoint saying where the images can be fetched (Orthanc's DICOMweb);
  - an ImagingStudy for each study, with its series and instances, made from QIDO-RS;
  - for the December CT, a DiagnosticReport, with the nodule as a group Observation and its
    diameter as a member Observation, in the pattern of HL7's DICOM SR to FHIR guide.
Running it again updates the same resources: each has an identifier the transaction matches on.

Two details matter when copying it. A DICOM time has no time zone: it is the scanner's local time
unless the file gives TimezoneOffsetFromUTC, so a FHIR dateTime gets a time only when the offset is
known, and is a date alone otherwise (never a time with a made-up "Z"). And a measured value is a
decimal string in the SR; it goes to FHIR as a Decimal, written by simplejson, never through a float.
"""
from __future__ import annotations

from decimal import Decimal

import requests
import simplejson

from common import DICOMWEB, FHIR

DCM = "http://dicom.nema.org/resources/ontology/DCM"
SCT = "http://snomed.info/sct"
LOINC = "http://loinc.org"
ACCESSION_SYSTEM = "http://riverside-clinic.example/accession"
MRN_SYSTEM = "http://riverside-clinic.example/mrn"


def qido(path: str, **params) -> list[dict]:
    r = requests.get(f"{DICOMWEB}/{path}", params=params, headers={"Accept": "application/dicom+json"})
    r.raise_for_status()
    return r.json()


def value(item: dict, tag: str, default=None):
    """One value out of DICOM JSON: item[tag]["Value"][0], or a default if it is absent."""
    values = item.get(tag, {}).get("Value")
    return values[0] if values else default


def imaging_study(study: dict) -> dict:
    """An ImagingStudy for one study, with its series and instances, from QIDO-RS."""
    study_uid = value(study, "0020000D")
    series_out = []
    for series in sorted(qido(f"studies/{study_uid}/series"), key=lambda s: value(s, "00200011", 0)):
        series_uid = value(series, "0020000E")
        instances = qido(f"studies/{study_uid}/series/{series_uid}/instances")
        modality = value(series, "00080060")
        entry = {
            "uid": series_uid,
            "number": value(series, "00200011"),
            "modality": {"system": DCM, "code": modality},
            "numberOfInstances": len(instances),
            "instance": [
                {"uid": value(i, "00080018"),
                 "sopClass": {"system": "urn:ietf:rfc:3986", "code": f"urn:oid:{value(i, '00080016')}"},
                 "number": value(i, "00200013")}
                for i in sorted(instances, key=lambda i: value(i, "00200013", 0))
            ],
        }
        if value(series, "0008103E"):
            entry["description"] = value(series, "0008103E")
        if modality in ("CT", "CR"):
            entry["bodySite"] = {"system": SCT, "code": "51185008", "display": "Thoracic structure"}
        series_out.append(entry)
    accession = value(study, "00080050")
    date = value(study, "00080020")
    return {
        "resourceType": "ImagingStudy",
        "identifier": [
            {"system": "urn:dicom:uid", "value": f"urn:oid:{study_uid}"},
            {"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": "ACSN"}]},
             "system": ACCESSION_SYSTEM, "value": accession},
        ],
        "status": "available",
        "modality": [{"system": DCM, "code": code} for code in sorted({s["modality"]["code"] for s in series_out})],
        "subject": {"reference": "urn:uuid:patient"},
        "started": f"{date[:4]}-{date[4:6]}-{date[6:]}",
        "endpoint": [{"reference": "urn:uuid:endpoint"}],
        "numberOfSeries": len(series_out),
        "numberOfInstances": sum(s["numberOfInstances"] for s in series_out),
        "description": value(study, "00081030"),
        "series": series_out,
    }


def fhir_datetime(date: str, time: str | None, offset: str | None) -> str | None:
    """A FHIR dateTime from a DICOM DA, TM and TimezoneOffsetFromUTC (such as "+0600"). With no
    offset, the zone is unknown, so only the date is given."""
    if not date:
        return None
    day = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
    if not (time and offset and len(time) >= 6 and len(offset) == 5):
        return day
    return f"{day}T{time[:2]}:{time[2:4]}:{time[4:6]}{offset[:3]}:{offset[3:]}"


def measured(sr, meaning: str) -> Decimal | None:
    """A measurement from an SR's content tree, as the decimal string (DS) the SR holds, so 8.40
    stays 8.40. (highdicom's own reader gives a float.)"""
    for item in sr.get("ContentSequence", []):
        if item.ValueType == "NUM" and item.ConceptNameCodeSequence[0].CodeMeaning == meaning:
            return Decimal(str(item.MeasuredValueSequence[0].NumericValue))
        found = measured(item, meaning)
        if found is not None:
            return found
    return None


def conditional(resource: dict, full_url: str, query: str) -> dict:
    """A transaction entry that creates the resource, or updates the one that matches the query."""
    return {"fullUrl": full_url, "resource": resource,
            "request": {"method": "PUT", "url": f"{resource['resourceType']}?{query}"}}


def build() -> dict:
    studies = qido("studies", PatientID="RV-1001", includefield="StudyDescription,TimezoneOffsetFromUTC")
    patient = {
        "resourceType": "Patient",
        "identifier": [{"system": MRN_SYSTEM, "value": "RV-1001"}],
        "name": [{"family": "Ahmed", "given": ["Farah"]}],
        "gender": "female",
        "birthDate": "1961-03-14",
    }
    endpoint = {
        "resourceType": "Endpoint",
        "identifier": [{"system": "http://riverside-clinic.example/endpoint", "value": "pacs-dicomweb"}],
        "status": "active",
        "connectionType": {"system": "http://terminology.hl7.org/CodeSystem/endpoint-connection-type",
                           "code": "dicom-wado-rs"},
        "name": "Riverside Clinic PACS (DICOMweb)",
        "payloadType": [{"text": "DICOM"}],
        "payloadMimeType": ["application/dicom"],
        "address": DICOMWEB,
    }
    entries = [
        conditional(patient, "urn:uuid:patient", f"identifier={MRN_SYSTEM}|RV-1001"),
        conditional(endpoint, "urn:uuid:endpoint", "identifier=http://riverside-clinic.example/endpoint|pacs-dicomweb"),
    ]
    for n, study in enumerate(sorted(studies, key=lambda s: (value(s, "00080020"), value(s, "00080050")))):
        accession = value(study, "00080050")
        order = {
            "resourceType": "ServiceRequest",
            "identifier": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": "ACSN"}]},
                            "system": ACCESSION_SYSTEM, "value": accession}],
            "status": "completed",
            "intent": "order",
            "code": {"text": value(study, "00081030")},
            "subject": {"reference": "urn:uuid:patient"},
        }
        imaging = imaging_study(study)
        imaging["basedOn"] = [{"reference": f"urn:uuid:order-{n}"}]
        entries.append(conditional(order, f"urn:uuid:order-{n}", f"identifier={ACCESSION_SYSTEM}|{accession}"))
        study_uid = value(study, "0020000D")
        entries.append(conditional(imaging, f"urn:uuid:study-{n}", f"identifier=urn:dicom:uid|urn:oid:{study_uid}"))
        if accession == "RV-A0957":
            entries += report_entries(n, accession, study)
    return {"resourceType": "Bundle", "type": "transaction", "entry": entries}


def report_entries(n: int, accession: str, study: dict) -> list[dict]:
    """The report on the December CT, from the SR stored in Part 11, mapped the way HL7's DICOM SR
    to FHIR guide does: a group Observation for the finding (the nodule), with a member
    Observation for each measurement, each part of the ImagingStudy. That guide targets FHIR R5;
    this is the same shape in R4. (It also carries the tracking identifiers on a BodyStructure;
    here they are identifiers on the finding, to keep the lab short.)"""
    from pathlib import Path
    import pydicom
    sr_path = Path(__file__).parent / "out" / "ct-2026-12-sr.dcm"
    sr = pydicom.dcmread(sr_path) if sr_path.exists() else None
    diameter = measured(sr, "Diameter") if sr else None
    # The study's date, with its time only if the archive knows the scanner's offset from UTC.
    effective = fhir_datetime(value(study, "00080020"), value(study, "00080030"), value(study, "00080201"))
    # FHIR's issued is an instant, which needs a time zone: without the SR's offset, it is left out.
    issued = fhir_datetime(sr.ContentDate, sr.get("ContentTime"), sr.get("TimezoneOffsetFromUTC")) if sr else None
    if issued and "T" not in issued:
        issued = None
    imaging = [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "imaging"}]}]
    lung = {"coding": [{"system": SCT, "code": "3341006", "display": "Right lung structure"}]}
    measurement = {
        "resourceType": "Observation",
        "identifier": [{"system": "http://riverside-clinic.example/finding", "value": f"{accession}-nodule-1-diameter"}],
        "status": "final",
        "category": imaging,
        "code": {"coding": [{"system": SCT, "code": "81827009", "display": "Diameter"}]},
        "subject": {"reference": "urn:uuid:patient"},
        "effectiveDateTime": effective,
        "bodySite": lung,
        "partOf": [{"reference": f"urn:uuid:study-{n}"}],
        "valueQuantity": {"value": diameter, "unit": "mm", "system": "http://unitsofmeasure.org", "code": "mm"},
    }
    finding = {
        "resourceType": "Observation",
        "identifier": [{"system": "http://riverside-clinic.example/finding", "value": f"{accession}-nodule-1"},
                       # the SR's tracking identifier and UID: the same nodule in every study
                       {"type": {"text": "Tracking Identifier"}, "value": "Nodule 1"},
                       {"system": "urn:dicom:uid", "type": {"text": "Tracking UID"}, "value": f"urn:oid:{uid_of_nodule()}"}],
        "status": "final",
        "category": imaging,
        "code": {"coding": [{"system": SCT, "code": "27925004", "display": "Nodule"}], "text": "Nodule 1"},
        "subject": {"reference": "urn:uuid:patient"},
        "effectiveDateTime": effective,
        "bodySite": lung,
        "partOf": [{"reference": f"urn:uuid:study-{n}"}],
        "hasMember": [{"reference": "urn:uuid:obs-nodule-diameter"}],
    }
    report = {
        "resourceType": "DiagnosticReport",
        "identifier": [{"system": "http://riverside-clinic.example/report", "value": accession}],
        "status": "final",
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "RAD"}]}],
        "code": {"coding": [{"system": LOINC, "code": "29252-4", "display": "CT Chest WO contrast"}]},
        "subject": {"reference": "urn:uuid:patient"},
        "effectiveDateTime": effective,
        **({"issued": issued} if issued else {}),
        "basedOn": [{"reference": f"urn:uuid:order-{n}"}],
        "imagingStudy": [{"reference": f"urn:uuid:study-{n}"}],
        "result": [{"reference": "urn:uuid:obs-nodule"}],
        "conclusion": f"Right lung nodule, now {diameter} mm (5.6 mm in June 2026). Example report, synthetic data.",
    }
    finding_id = "identifier=http://riverside-clinic.example/finding|"
    return [conditional(measurement, "urn:uuid:obs-nodule-diameter", f"{finding_id}{accession}-nodule-1-diameter"),
            conditional(finding, "urn:uuid:obs-nodule", f"{finding_id}{accession}-nodule-1"),
            conditional(report, f"urn:uuid:report-{n}", f"identifier=http://riverside-clinic.example/report|{accession}")]


def uid_of_nodule() -> str:
    from common import uid
    return uid("nodule-1")


def main() -> None:
    bundle = build()
    r = requests.post(FHIR, data=simplejson.dumps(bundle, use_decimal=True), headers={"Content-Type": "application/fhir+json"})
    r.raise_for_status()
    outcomes = [e["response"]["status"].split()[0] for e in r.json()["entry"]]
    print(f"Transaction: {len(outcomes)} entries, statuses {sorted(set(outcomes))}")
    found = requests.get(f"{FHIR}/ImagingStudy", params={"patient.identifier": f"{MRN_SYSTEM}|RV-1001", "_sort": "started"},
                         headers={"Cache-Control": "no-cache"}).json()
    for e in found.get("entry", []):
        s = e["resource"]
        modalities = ",".join(m["code"] for m in s["modality"])
        print(f"  ImagingStudy/{s['id']}  {s['started']}  {modalities}  {s['numberOfSeries']} series, "
              f"{s['numberOfInstances']} instances  {s.get('description', '')}")
    reports = requests.get(f"{FHIR}/DiagnosticReport", params={"identifier": "http://riverside-clinic.example/report|RV-A0957"},
                           headers={"Cache-Control": "no-cache"}).json()
    for e in reports.get("entry", []):
        print(f"  DiagnosticReport/{e['resource']['id']}: {e['resource']['conclusion']}")


if __name__ == "__main__":
    main()

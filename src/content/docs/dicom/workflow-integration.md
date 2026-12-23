---
title: "Workflow integration"
description: "Connect a scanner to the order that caused it: an order becomes a modality worklist entry, the scanner queries it, reports the procedure with MPPS, and sends images that match. Built end to end with Orthanc's worklists and pynetdicom. Plus IHE's imaging profiles."
sidebar:
  order: 14
  label: "14. Workflow integration"
---

[Part 2](../the-imaging-workflow/) followed a scan from order to report. This part builds the steps around the scanner: the **modality worklist**, which brings the order to the scanner, and **MPPS**, which reports back what was done. Together they mean nobody types a patient's name at the scanner, and images match their order without manual fixing.

## The scenario

Dr Lee orders a chest CT for a new patient, **Karim Hossain** (RV-1002), for a persistent cough. `worklist.py` plays every part:

```bash
python3 worklist.py
```

```text
1. Order: ServiceRequest for CT Chest, accession RV-A1001
2. Worklist entry created in Orthanc: 4d2886a8-8c1b-4e75-acff-65feb709594b
3. C-FIND from CT01: 1 scheduled
     Hossain^Karim  RV-1002  RV-A1001  CT chest without contrast
4. MPPS at the RIS: N-CREATE IN PROGRESS, N-SET COMPLETED, worklist entry removed
5. C-STORE: 10 of 10 images stored
   Orthanc has accession RV-A1001 with Study Instance UID matching the worklist
6. Worklist entries left for RV-A1001: 0
```

```mermaid
sequenceDiagram
    participant EHR as EHR (FHIR)
    participant RIS
    participant WL as Orthanc worklists
    participant CT as Scanner CT01
    participant PACS as Orthanc PACS
    EHR->>RIS: ServiceRequest (accession RV-A1001)
    RIS->>WL: create worklist entry (REST)
    CT->>WL: C-FIND worklist for CT01, today
    WL-->>CT: Hossain^Karim, RV-A1001, Study UID
    CT->>RIS: MPPS N-CREATE (IN PROGRESS)
    CT->>PACS: C-STORE images with the worklist's identifiers
    CT->>RIS: MPPS N-SET (COMPLETED)
    RIS->>WL: delete the entry
```

## 1. The order

The order is a FHIR `ServiceRequest` with the accession number as its identifier, for LOINC 24627-2, CT Chest, sent to the FHIR server with Karim's `Patient`. In many hospitals this is still an HL7 v2 `ORM` or `OMI` message from the EHR to the RIS.

## 2. The worklist entry

The RIS turns the order into a **worklist item**: the patient's demographics, the accession number, a requested procedure, and one or more **scheduled procedure steps**, each saying which station (scanner AE title), modality, date and time.

Orthanc's worklist plugin has a REST call for this:

```python
body = {"Tags": {
    "PatientName": "Hossain^Karim", "PatientID": "RV-1002", "PatientBirthDate": "19580902", "PatientSex": "M",
    "AccessionNumber": "RV-A1001",
    "StudyInstanceUID": uid("worklist", "RV-A1001", "study"),
    "RequestedProcedureID": "RP1001",
    "RequestedProcedureDescription": "CT CHEST WITHOUT CONTRAST",
    "ReferringPhysicianName": "Lee^Sam^^Dr",
    "ScheduledProcedureStepSequence": [{
        "ScheduledStationAETitle": "CT01",
        "Modality": "CT",
        "ScheduledProcedureStepStartDate": TODAY,
        "ScheduledProcedureStepStartTime": "140000",
        "ScheduledProcedureStepID": "SPS1001",
        "ScheduledProcedureStepDescription": "CT chest without contrast",
    }],
}}
requests.post("http://localhost:8042/worklists/create", json=body)
```

The **Study Instance UID** is set here, by the RIS, before any image exists. Every image the scanner makes for this order will carry it, so the study is tied to the order from the start.

(Orthanc's older worklist plugin read `.wl` files from a folder, which other RIS software wrote. The REST call is newer.)

## 3. The scanner's query

The scanner asks for its work with a **Modality Worklist C-FIND**: the same C-FIND as in [Part 8](../classic-dicom-networking/#the-commands), with a different information model. Its matching keys sit inside the scheduled procedure step: "for station CT01, modality CT, today".

```python
step = Dataset()
step.ScheduledStationAETitle = "CT01"
step.ScheduledProcedureStepStartDate = TODAY
step.Modality = "CT"
step.ScheduledProcedureStepID = step.ScheduledProcedureStepDescription = ""
query.ScheduledProcedureStepSequence = [step]
assoc.send_c_find(query, ModalityWorklistInformationFind)
```

Orthanc answers only scanners it knows: `CT01` is in its list of modalities in the example's `docker-compose.yml`. The first version of this lab got zero results and no error, until Orthanc's log said why: "This AET is not listed in configuration option DicomModalities". The lab now checks the query's final status and stops if it failed. Silent empty answers are the commonest worklist fault in real installations too.

## 4. MPPS: the scanner reports back

**Modality Performed Procedure Step** (MPPS) tells the RIS what the scanner actually did. It uses DICOM's **N-** commands, which manage an object held by the receiver:

- **N-CREATE**, when scanning starts: a new performed procedure step, status `IN PROGRESS`, saying which scheduled step it performs (accession number, study UID, requested procedure ID).
- **N-SET**, when scanning ends: status `COMPLETED` (or `DISCONTINUED`, with a reason), and the series and images made.

Orthanc does not accept MPPS, so the RIS in the lab is a small pynetdicom service in the same script. When a step completes, it deletes the worklist entry:

```python
def on_set(self, event):
    step = self.steps[event.request.RequestedSOPInstanceUID]
    step.update(event.modification_list)
    if step.PerformedProcedureStepStatus == "COMPLETED":
        requests.delete(f"{ORTHANC}/worklists/{self.worklist_id}")
    return 0x0000, step
```

A real RIS uses MPPS to mark the exam done, start billing, put it on the reading list, and know how many images to expect. Orthanc can also remove a worklist entry by itself once a stable study arrives with its Study Instance UID (`DeleteWorklistsOnStableStudy`).

## 5. Images that match

The scanner's images carry the worklist's values: patient name, ID, birth date and sex, accession number and Study Instance UID. The lab checks the result in Orthanc: the study with accession RV-A1001 has exactly the Study Instance UID the worklist entry gave. Nothing was retyped, so nothing could be mistyped.

(The "scanner" in the lab relabels ten slices of Farah's synthetic CT with Karim's identifiers, which is how test systems simulate a modality. Open the study in OHIF: same chest, different patient.)

## Unified Procedure Step

Modality worklist and MPPS date from the 1990s and are fixed to one scanner and one step. **Unified Procedure Step** (UPS) generalises both into one object that any system can create, claim, update and complete, over classic DICOM or over DICOMweb as **UPS-RS**. It suits work beyond the scanner: AI processing, post-processing, reading. Fewer products support it than MWL and MPPS, but it is where workflow is going.

## IHE profiles

**IHE** profiles say which standards to use, how, for a whole workflow. When choosing or connecting imaging systems, these are the names to know:

| Profile | Covers |
|---|---|
| **Scheduled Workflow** (SWF.b) | this part and [Part 2](../the-imaging-workflow/): order, worklist, MPPS, storage, storage commitment, reporting |
| **Patient Information Reconciliation** (PIR) | fixing images acquired under the wrong or a temporary patient |
| **Import Reconciliation Workflow** (IRWF.b) | importing studies from elsewhere: matching patients, replacing local identifiers |
| **Consistent Presentation of Images** (CPI) | images look the same on every display |
| **Portable Data for Imaging** (PDI) | images on CDs and USB media, with a DICOMDIR index |
| **Cross-Enterprise Document Sharing for Imaging** (XDS-I.b) | sharing imaging between organisations |
| **Web-based Image Access** (WIA) and **Invoke Image Display** (IID) | DICOMweb access, and opening a viewer from another application |
| **Audit Trail and Node Authentication** (ATNA) | secure connections and audit logs ([Part 15](../security/)) |
| **AI Results** (AIR) and **AI Workflow for Imaging** (AIW-I) | AI outputs as DICOM SEG and SR, and requesting AI processing |

Vendors publish **IHE integration statements** saying which profiles and actors their products support, like DICOM conformance statements one level up.

## Try it

1. Run `worklist.py` with the RIS's MPPS service stopped (comment out `Ris(...)`). What does the scanner do when MPPS fails? What should it do?
2. Create a second worklist entry for station `MR01` and check that `CT01`'s query does not return it.
3. Make the scanner send `DISCONTINUED` instead of `COMPLETED`. Should the RIS remove the worklist entry?

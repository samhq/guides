---
title: "Workflow integration"
description: "Connect a scanner to the order that caused it: an order becomes a modality worklist entry, the scanner queries it, reports the procedure with MPPS, and sends images that match. Built end to end with Orthanc's worklists and pynetdicom. Plus IHE's imaging profiles."
sidebar:
  order: 14
  label: "14. Workflow integration"
---

[Part 2](../the-imaging-workflow/) followed a scan from order to report. This part builds the steps around the scanner: the **modality worklist**, which brings the order to the scanner, and **MPPS**, which reports back what was done. Together they mean nobody types a patient's name at the scanner, and images match their order without manual fixing.

## The scenario

Dr Lee orders a chest CT for a new patient, **Nayeem Mahmud** (RV-1002), for a persistent cough. `worklist.py` plays every part. From `examples/dicom`:

```bash
python3 worklist.py
```

<!-- check-output dir=examples/dicom run="python3 worklist.py" mask="[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" -->
```text
1. Order: ServiceRequest for CT Chest WO contrast, accession RV-A1001
2. Worklist entry created in Orthanc: 4d2886a8-8c1b-4e75-acff-65feb709594b
3. C-FIND from CT01: 1 scheduled
     Mahmud^Nayeem  RV-1002  RV-A1001  CT chest without contrast
4. MPPS at the RIS: N-CREATE IN PROGRESS, N-SET COMPLETED, worklist entry removed
5. C-STORE: 10 of 10 images stored
   Orthanc has accession RV-A1001 with Study Instance UID matching the worklist
6. Worklist entries left for RV-A1001: 0
```

The worklist entry's id is new on every run.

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
    WL-->>CT: Mahmud^Nayeem, RV-A1001, Study UID
    CT->>RIS: MPPS N-CREATE (IN PROGRESS)
    CT->>RIS: MPPS N-SET (COMPLETED), listing the images made
    RIS->>WL: delete the entry
    CT->>PACS: C-STORE images with the worklist's identifiers
```

## 1. The order

The order is a FHIR `ServiceRequest` with the accession number as its identifier, for LOINC 29252-4, CT Chest WO contrast, sent to the FHIR server with Nayeem's `Patient`. In many hospitals the order and its scheduling still travel as HL7 version 2 messages instead: lines of text, one **segment** per line, each named by three letters (`PID` holds the patient), with numbered fields (`OBR-18` is field 18 of the `OBR` segment). IHE's Scheduled Workflow uses two of them:

| Step (IHE transaction) | From, to | HL7 v2 message | What it carries |
|---|---|---|---|
| The order (RAD-2) | EHR to RIS | `ORM^O01`, or `OMG^O19` in HL7 v2.5.1 | `PID`: the patient. `ORC`: what to do with the order (new, change, cancel) and the placer order number, the EHR's own number for it. `OBR`: the procedure ordered |
| The procedure scheduled (RAD-4) | RIS to the archive and the reporting system, once the RIS has scheduled it | `ORM^O01`, or `OMI^O23` in v2.5.1 | The same, plus what the RIS has added: the accession number, the requested procedure ID and the scheduled procedure step ID. An `ORM^O01` puts them in `OBR-18` to `OBR-20`; an `OMI^O23` puts them, with the Study Instance UID, in an `IPC` segment |

Turning the order into a worklist entry is the most common imaging integration job; the RIS maps its fields to the worklist attributes below. The [FHIR guide's HL7 v2 part](../../fhir/hl7-v2/) shows how to read v2 messages and turn them into FHIR. When the order comes from another organisation, such as a clinic referring a patient to the hospital for a scan, it arrives through the exchange as a FHIR referral; the HIE guide's [orders and referrals](../../hie/orders-and-referrals/) part follows one.

## 2. The worklist entry

The RIS turns the order into a **worklist item**: the patient's demographics, the accession number, a requested procedure, and one or more **scheduled procedure steps**, each saying which station (scanner AE title), modality, date and time.

Orthanc's worklist plugin has a REST call for this:

```python
body = {"Tags": {
    "PatientName": "Mahmud^Nayeem", "PatientID": "RV-1002", "PatientBirthDate": "19580902", "PatientSex": "M",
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

Orthanc answers only scanners it knows: `CT01` is in its list of modalities in the example's `docker-compose.yml`. A scanner it does not know gets zero results and no error; only Orthanc's log says why: "This AET is not listed in configuration option DicomModalities". The lab checks the query's final status and stops if it failed. Silent empty answers are the commonest worklist fault in real installations too.

## 4. MPPS: the scanner reports back

**Modality Performed Procedure Step** (MPPS) tells the RIS what the scanner actually did. It uses DICOM's **N-** commands, which manage an object held by the receiver:

- **N-CREATE**, when scanning starts: a new performed procedure step, status `IN PROGRESS`, saying which scheduled step it performs (accession number, study UID, requested procedure ID). PS3.4 F.7.2 lists what must be present at creation, and it is a long list: the patient, the station name and location, the step's description, the study ID, the procedure and protocol codes, and, inside the Scheduled Step Attributes Sequence, the requested procedure's description and the order numbers. Attributes the scanner has no value for (Type 2) are still sent, empty. The lab sends all of these, most of them empty; a real RIS may reject an N-CREATE that leaves one out.
- **N-SET**, when scanning ends: status `COMPLETED` (or `DISCONTINUED`, with a reason), and the series and images made: for each series its UID, description, the AE title to retrieve it from, and the images and other objects in it.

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

The scanner's images carry the worklist's values: patient name, ID, birth date and sex, accession number and Study Instance UID. They also carry a **Request Attributes Sequence** `(0040,0275)`, with the requested procedure ID, the scheduled step ID and its description: that, more than the patient's name, is how Scheduled Workflow ties each image to the step it was scheduled for. The lab checks the result in Orthanc: the study with accession RV-A1001 has exactly the Study Instance UID the worklist entry gave. Nothing was retyped, so nothing could be mistyped.

(The "scanner" in the lab relabels ten slices of Farah's synthetic CT with Nayeem's identifiers, which is how test systems simulate a modality. It gives them a new Frame of Reference UID and study ID too: a copied `FrameOfReferenceUID` would tell software that Nayeem's images share Farah's coordinate system. Open the study in OHIF: same chest, different patient. The lab is still shortened: a real scanner fills many attributes it leaves empty.)

### When the RIS is down

Run the lab with the RIS switched off:

```bash
python3 worklist.py --no-ris
```

<!-- check-output dir=examples/dicom run="python3 worklist.py --no-ris" mask="(?<=worklists/)\S+" -->
```text
...
4. MPPS at the RIS: not sent: the RIS could not be reached
5. C-STORE: 10 of 10 images stored
   Orthanc has accession RV-A1001 with Study Instance UID matching the worklist
6. Worklist entries left for RV-A1001: 1
   With no MPPS "completed", nobody removed it. Run worklist.py again (it replaces the entry),
   or delete it: curl -X DELETE http://localhost:8042/worklists/...
```

The scanner carries on: the images matter more than the status messages, and real scanners queue MPPS messages and send them later. But the RIS never learns the exam was done, so the worklist entry stays, the exam is not marked complete, and nobody is told it is ready to read. Watching for worklist entries that outlive their exams is a simple, useful monitor.

## Storage commitment

When a scanner has sent its images with C-STORE, can it delete its own copy? A successful C-STORE only says the archive received each image, not that it is safely stored. **Storage Commitment** asks the archive to take responsibility:

1. The scanner sends an **N-ACTION** request to the archive, listing the SOP Instance UIDs it wants committed.
2. The archive checks it holds each one safely (on disk, backed up, whatever its policy is), and answers later with an **N-EVENT-REPORT**, often on a new association it opens back to the scanner: which instances it commits to, and which failed.
3. Only for committed instances may the scanner delete its local copy. For failures it sends again, or warns the radiographer.

A scanner configured to delete images after C-STORE alone loses a study whenever the archive accepts an image and then fails to keep it. Storage commitment is part of IHE Scheduled Workflow, and a conformance statement says whether a product supports it ([Part 6](../iods-modules-and-sop-classes/#conformance-statements)). Orthanc supports it as an archive (an SCP) for its DICOM peers.

## Correcting images

Images will be stored under the wrong patient: an emergency scan under a temporary ID, a typo at a scanner without a worklist, the wrong order picked from the list. Fixing that safely is a workflow of its own:

- **Change the identifiers, keep a record.** Orthanc's REST API can change a study's patient: `POST /studies/{id}/modify` with the new `PatientID` and name. It writes new copies, with new UIDs for the study, its series and its instances (unless told to keep them), made by Orthanc rather than starting `2.25.` like the guide's, and can delete the old ones. The copy then no longer carries the Study Instance UID the worklist gave, so it is no longer tied to its order. Every system that already received the study (the viewer's cache, the FHIR server, a research archive) must learn of the change too, which IHE **Patient Information Reconciliation** (PIR) and **Imaging Object Change Management** (IOCM) describe.
- **Reject, do not just delete.** IOCM uses a **rejection note**, a Key Object Selection document with a reason code (for example "rejected for patient safety reasons" or "incorrect modality worklist entry"), stored like any other object. Downstream systems that receive it hide or remove the rejected images. Deleting the images in one archive, silently, leaves copies everywhere else.

Try the first step with the lab's study. Find its Orthanc id with `curl -s -X POST http://localhost:8042/tools/find -d '{"Level":"Study","Query":{"AccessionNumber":"RV-A1001"}}'`, then:

```bash
curl -s -X POST http://localhost:8042/studies/<orthanc id>/modify -d '{"Replace": {"PatientID": "RV-1003"}, "Force": true}'
```

The answer gives the `ID` of a new study with 10 instances, now under RV-1003; the original, under RV-1002, is still there, because Orthanc keeps the source unless told otherwise (`"KeepSource": false`). Two copies of one exam under two patients is exactly the state that PIR and IOCM exist to prevent from spreading. Delete the new copy afterwards with `curl -X DELETE http://localhost:8042/studies/<new id>`. CI does not run these `curl` commands.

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
| **Cross-Enterprise Document Sharing for Imaging** (XDS-I.b) | sharing imaging between organisations, with manifests in a document registry ([HIE guide](../../hie/documents/)) |
| **Manifest-based Access to DICOM Objects** (MADO) | the newer way to share: an imaging manifest as a FHIR ImagingStudy or a DICOM KOS, retrieved with WADO-RS; trial implementation, 2026 ([Part 12](../dicom-and-fhir/#sharing-imaging-between-organisations-ihe-mado)) |
| **Imaging Object Change Management** (IOCM) | rejecting and correcting images, and telling other systems |
| **Web-based Image Access** (WIA) and **Invoke Image Display** (IID) | DICOMweb access, and opening a viewer from another application |
| **Audit Trail and Node Authentication** (ATNA) | secure connections and audit logs ([Part 15](../security/); the [HIE guide's security part](../../hie/security/)) |
| **AI Results** (AIR) and **AI Workflow for Imaging** (AIW-I) | AI outputs as DICOM SEG and SR, and requesting AI processing |

Vendors publish **IHE integration statements** saying which profiles and actors their products support, like DICOM conformance statements one level up.

## Things to try

1. Run `python3 worklist.py --no-ris`. What does the scanner do when MPPS cannot be sent, and what is left behind?

   <details><summary>What you should see</summary>

   It stores its images anyway (10 of 10) and reports `MPPS ... not sent: the RIS could not be reached`. The worklist entry is left (`Worklist entries left for RV-A1001: 1`), because nobody received "completed". A real scanner queues MPPS and retries; the leftover entry is what a monitor should catch. Run `worklist.py` again to clean up.

   </details>

2. Create a worklist entry for station `MR01` with Orthanc's `/worklists/create` (the body as in [The worklist entry](#2-the-worklist-entry), with `ScheduledStationAETitle` `MR01` and `Modality` `MR`), then run `python3 worklist.py` again, which makes CT01's entry and runs the scanner's query for `CT01`. Is the MR entry returned?

   <details><summary>What you should see</summary>

   No: step 3 says `C-FIND from CT01: 1 scheduled`, RV-A1001 only. The scheduled station AE title and the modality are matching keys inside the scheduled procedure step. Delete the MR entry afterwards with `curl -X DELETE http://localhost:8042/worklists/<id>`.

   </details>

3. Make the scanner send `DISCONTINUED` instead of `COMPLETED`. Should the RIS remove the worklist entry?

   <details><summary>What you should see</summary>

   Not automatically. Discontinued means the exam was stopped (the patient was unwell, the scanner failed); the order may need to be rescheduled or partly repeated, and someone must decide. The lab's RIS removes the entry only on `COMPLETED`, so it stays.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.4 Annexes F (MPPS), J (storage commitment) and K (modality worklist).
- IHE Radiology, [Scheduled Workflow, Patient Information Reconciliation, Imaging Object Change Management](https://profiles.ihe.net/RAD/); and the [Radiology Technical Framework, Volume 2, Revision 18.0](https://www.ihe.net/uploadedFiles/Documents/Radiology/IHE_RAD_TF_Rev18-0_Vol2_FT_2019-08-09.pdf) (2019), transactions RAD-2 (the order: `ORM^O01`, `OMG^O19`) and RAD-4 (Procedure Scheduled, from the RIS to the archive and the reporting system: the `OBR` and `IPC` fields in Tables 4.4-6 and 4.4-16), checked 26 December 2026.
- Orthanc Book, [worklists plugin](https://orthanc.uclouvain.be/book/plugins/worklists-plugin-new.html) and [REST API: modifying studies](https://orthanc.uclouvain.be/book/users/anonymization.html).
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

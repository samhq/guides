---
title: "The imaging workflow"
description: "One CT scan from order to report: who does what, which system holds what, and which standard carries each step. The map for the rest of the guide."
sidebar:
  order: 2
  label: "2. The imaging workflow"
---

Before the details, follow one scan through a hospital. Farah Ahmed's doctor at the Riverside Clinic wants a follow-up CT of her chest. Here is what happens, and which standard carries each step.

```mermaid
sequenceDiagram
    participant EHR
    participant RIS
    participant CT as CT scanner
    participant PACS
    participant R as Radiologist
    EHR->>RIS: order (HL7 v2 or FHIR)
    RIS->>RIS: schedule, accession number
    CT->>RIS: what is on my worklist? (C-FIND)
    RIS-->>CT: Farah Ahmed, CT chest
    CT->>RIS: procedure started (MPPS)
    CT->>PACS: images (C-STORE)
    CT->>RIS: procedure completed (MPPS)
    R->>PACS: open the study (viewer)
    R->>RIS: report
    RIS->>EHR: report (HL7 v2 or FHIR)
```

## 1. The order

The clinician orders "CT chest without contrast" in the EHR: a CT scan of the chest, with no contrast agent (a substance that makes vessels and organs show up) given. The order goes to the RIS, as an HL7 version 2 message in most hospitals today, or as a FHIR `ServiceRequest`. The RIS gives it an **accession number**: the identifier that will tie the order, the images and the report together. Farah's December CT is accession `RV-A0957`.

## 2. Scheduling and the worklist

The RIS books the scan for a time and a scanner, and puts it on that scanner's **modality worklist**. The **radiographer** (the person who operates the scanner) does not type the patient's details: the scanner asks the RIS for its worklist, with a DICOM query (C-FIND), and the radiographer picks Farah from the list. Her name, ID, date of birth, the accession number, and even the Study Instance UID the images will carry, all come from the order.

This matters more than it looks. Typing errors at the scanner are a classic cause of images attached to the wrong patient, or to no patient at all. [Part 14](../workflow-integration/) builds this step.

## 3. The scan

The scanner tells the RIS when it starts and finishes, with **Modality Performed Procedure Step** (MPPS) messages, so the RIS knows what was done. The images go to the PACS with C-STORE, the classic DICOM "store" command ([Part 8](../classic-dicom-networking/)). A chest CT is a few hundred images; this guide's synthetic one has 48.

The PACS checks each image, indexes it by patient, study, series and instance ([Part 4](../patients-studies-series-instances/)), and keeps it. Some PACS also forward images to other systems: an AI tool, a backup archive, another hospital.

## 4. Reading

The radiologist opens a reading list (often in the RIS or the PACS), picks the study, and the viewer fetches the images: with classic DICOM in many desktop viewers, with DICOMweb in web viewers ([Parts 9](../dicomweb/) and [10](../viewers/)). The viewer also fetches **prior** studies of the same patient to compare: Farah's June CT. The radiologist measures the nodule, now and then.

Measurements and markings can be saved as DICOM objects of their own: a **segmentation** that outlines the nodule, and a **structured report** with its size ([Part 11](../structured-reports-and-segmentations/)). AI tools produce the same kinds of object.

## 5. The report

The radiologist writes or dictates the report in the RIS: findings, and a conclusion such as "right lung nodule, increased from 5.6 mm to 8.4 mm since June". The report goes back to the EHR, again as HL7 v2 or FHIR (a `DiagnosticReport`, [Part 12](../dicom-and-fhir/)), with a link that opens the images.

## After the report

The images stay in the archive for years: how long depends on local law, often seven years or more for adults, and longer for children. They are fetched again for the next comparison, sent to other hospitals on request, and sometimes copied for research, after de-identification ([Part 13](../de-identification/)).

## Who standardises the connections

DICOM covers the images and the conversations with the modality and the PACS. HL7 v2 and FHIR cover orders and reports: the FHIR guide translates v2 messages ([FHIR Part 28](../../fhir/hl7-v2/)), and the HIE guide tracks orders between facilities with FHIR Task ([HIE Part 14](../../hie/orders-and-referrals/)). **IHE** (Integrating the Healthcare Enterprise) writes **profiles** that say which standards to use, and how, for each step: the flow above is IHE's **Scheduled Workflow** profile. When a hospital buys a scanner or a PACS, it asks which IHE profiles it supports. [Part 14](../workflow-integration/) has the main ones.

## Where the examples fit

| Step | Example | Part |
|---|---|---|
| The images | `generate.py`, `first_file.py`, `explore.py`, `pixels.py` | 3 to 7 |
| Storing and finding | `dimse.py`, `dicomweb_lab.py` | 8, 9 |
| Reading | OHIF, `viewer.py` | 10 |
| Measurements | `reports.py` | 11 |
| Order and report in FHIR | `fhir_imaging.py` | 12 |
| Research copies | `deidentify.py` | 13 |
| Worklist and MPPS | `worklist.py` | 14 |
| Securing it | `tls.py` | 15 |

## Things to try

1. In the workflow map, which system gives the study its accession number, and which gives it its Study Instance UID, in a hospital with a worklist?

   <details><summary>What you should see</summary>

   The RIS (or the EHR's ordering system) gives the accession number when the order is placed. With a worklist, the RIS also sets the Study Instance UID before any image exists, and the scanner copies it ([Part 14](../workflow-integration/)). Without a worklist, the scanner makes the UID itself.

   </details>

2. A radiographer types a patient's ID with one digit wrong at a scanner that has no worklist. Where in the workflow will the mistake show up, and who fixes it?

   <details><summary>What you should see</summary>

   At the PACS, as images for a patient who does not exist or, worse, for another real patient; and at reporting, when the study cannot be matched to its order. The PACS administrator corrects it, ideally with the reconciliation steps of [Part 14](../workflow-integration/#correcting-images), and every system that already received the study must be told.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page.
- IHE Radiology Technical Framework, [Scheduled Workflow](https://profiles.ihe.net/RAD/).

---
title: "What DICOM is"
description: "What the DICOM standard covers, the systems in an imaging department, how DICOM differs from FHIR and how the two meet, and how the standard is published and changes."
sidebar:
  order: 1
  label: "1. What DICOM is"
---

A CT scanner makes hundreds of images in a few seconds. Each must reach an archive, be found again by any viewer in the hospital, stay attached to the right patient for decades, and carry everything needed to interpret it: the scanner's settings, the patient's position, the size of each pixel in millimetres. **DICOM** is the standard that makes this work between machines from different makers.

It started as ACR-NEMA, a 1985 standard from the American College of Radiology and the US National Electrical Manufacturers Association (NEMA), and became DICOM 3.0 in 1993. It has been extended continuously since: today it covers radiology, cardiology, dentistry, eye care, pathology slides, radiotherapy and more. It is also an international standard, ISO 12052.

## Three things in one standard

DICOM is easier to learn once you see that it is three things at once:

| Part | What it defines | In this guide |
|---|---|---|
| **An information model** | what an image *is*: a patient has studies, a study has series, a series has instances; and which attributes each kind of image must carry | Parts [4](../patients-studies-series-instances/) and [6](../iods-modules-and-sop-classes/) |
| **A file format** | how one instance is written as bytes: a header of tagged attributes, then the pixels | Parts [3](../your-first-dicom-file/), [5](../data-elements/) and [7](../pixel-data/) |
| **Network services** | how systems send, find and fetch instances: classic DICOM networking over TCP, and DICOMweb over HTTP | Parts [8](../classic-dicom-networking/) and [9](../dicomweb/) |

An image is not just pixels. A DICOM CT slice carries, beside its pixels, the patient's name and ID, the study it belongs to, where in the body it was taken to a fraction of a millimetre, how to convert its numbers into tissue density, and dozens of other facts. Software can only use an image correctly if all of that travels with it.

## The systems in an imaging department

You will meet these names everywhere:

| System | What it does |
|---|---|
| **Modality** | the machine that makes images: CT, MR, X-ray, ultrasound. DICOM also uses "modality" for the kind of image, as a code: `CT`, `MR`, `CR`, `US`. |
| **PACS** | Picture Archiving and Communication System: stores images and serves them to viewers. Orthanc, in this guide, is a small PACS. |
| **VNA** | Vendor Neutral Archive: a PACS-like archive meant to outlast any one viewer, often shared by several departments. |
| **RIS** | Radiology Information System: orders, scheduling, reports, billing. It tells the modality what to scan. |
| **Viewer** | shows images to radiologists and clinicians. Diagnostic viewers are often desktop software; web viewers such as OHIF run in a browser. |
| **EHR** | the electronic health record, where orders start and reports end up. |

[Part 2](../the-imaging-workflow/) follows one scan through all of them.

## DICOM and FHIR

If you have read the [FHIR guide](../../fhir/), DICOM will feel both familiar and strange:

| | DICOM | FHIR |
|---|---|---|
| Age | 1993, from 1985 roots | 2014 onward |
| Unit of data | an instance: one image or object, with every attribute it needs | a resource: small, linked to others by reference |
| Identity | UIDs, globally unique dotted numbers | ids on a server, and business identifiers |
| Encoding | binary tags; also JSON and XML in DICOMweb | JSON, XML |
| Size | megabytes to gigabytes per study | kilobytes per resource |

They are complements, not rivals. DICOM holds the images and everything about them; FHIR describes them to the rest of the health record. FHIR's **ImagingStudy** resource says "this patient had this CT, here is where to fetch it", and a **DiagnosticReport** holds the radiologist's findings. [Part 12](../dicom-and-fhir/) builds both from what the archive knows.

## How the standard is published

The standard is free to read at [dicomstandard.org](https://www.dicomstandard.org/). It is split into numbered parts, written PS3.1, PS3.2 and so on. You will mostly use these:

| Part | What it covers |
|---|---|
| PS3.3 | Information Object Definitions: what each kind of image must contain |
| PS3.4 | Service class specifications: what store, query and retrieve mean |
| PS3.5 | Data structures and encoding: tags, value representations, transfer syntaxes |
| PS3.6 | The data dictionary: every tag, with its name and VR |
| PS3.7 | Message exchange: the classic network commands |
| PS3.10 | The file format |
| PS3.15 | Security and confidentiality profiles, including de-identification |
| PS3.16 | Content mapping: templates and code sets for structured reports |
| PS3.18 | Web services: DICOMweb |

DICOM never has a "version 4". It changes continuously, through numbered **supplements** (new features) and **change proposals** (CPs: fixes), and the whole standard is republished several times a year as an edition such as 2026c. Features are retired, but rarely deleted, and new software is expected to read old files. A conformance claim names features, not editions. This guide links to the current edition and notes where something changed.

## Who uses DICOM

Everyone in medical imaging: every scanner sold today, every PACS, every radiology viewer. Beyond the hospital, imaging research datasets are distributed as DICOM, cloud providers sell DICOM archives with DICOMweb interfaces, and AI products read DICOM in and write DICOM segmentations and reports out. If your work touches images in health care, you will meet it.

## What you will build

By [Part 16](../capstone/) you will have:

- synthetic chest CTs and a radiograph (an X-ray image), written as valid DICOM files;
- those files in Orthanc, sent with classic DICOM and with DICOMweb, and found again by query;
- the studies open in the OHIF viewer, in your browser;
- a segmentation of the nodule and a measurement report, as DICOM, showing that it grew from 5.6 mm to 8.4 mm;
- the studies and the report described in FHIR;
- a de-identified copy for research, with tests;
- a scanner that takes its work from a worklist and reports back with MPPS;
- DICOM traffic protected by TLS.

[Part 2](../the-imaging-workflow/) first follows a scan through a hospital, so that every piece has a place.

## Things to try

1. A JPEG of a CT slice and the DICOM file it came from show the same picture. Name three things the DICOM file carries that the JPEG cannot.

   <details><summary>What you should see</summary>

   Any three of: who the patient is and which study and series the image belongs to (identifiers and UIDs); where the slice is in the body and how big each pixel is (geometry), so measurements work; what the pixel values mean (Hounsfield units through the rescale), with more than 256 levels; which scanner and settings made it; and, beyond the file, how to send, find and fetch it (the network services).

   </details>

2. Which part of the standard would you open to look up what `(0018,0050)` is, and which to see which attributes a CT image must have?

   <details><summary>What you should see</summary>

   PS3.6, the data dictionary, for the tag (it is `SliceThickness`); PS3.3, the information object definitions, for the CT Image IOD and its modules ([Part 6](../iods-modules-and-sop-classes/)).

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page.
- ISO 12052:2026, the ISO edition of DICOM.

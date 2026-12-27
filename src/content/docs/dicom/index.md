---
title: "How to use this guide"
description: "This guide takes you from “what is a DICOM file?” to “I can read, move, search, report on, de-identify and connect medical images, and link them to FHIR.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “what is a DICOM file?” to “I can read, move, search, report on, de-identify and connect medical images, and link them to FHIR.” It assumes you know a little Python and can send an HTTP request. It assumes nothing about medical imaging. No health knowledge assumed.

**DICOM** (Digital Imaging and Communications in Medicine) is the standard behind almost every medical image: every CT and MRI scan, X-ray, ultrasound, mammogram and more. It is a file format, an information model and a set of network protocols in one, and it is older and larger than most standards you will meet. A hospital's imaging department runs on it: scanners send images to the archive in DICOM, viewers fetch them in DICOM, and reports about them are often DICOM too.

**DICOMweb** is the part of DICOM that works over ordinary HTTP and JSON. Web viewers, cloud imaging services and AI tools use it, and it is how most new software meets DICOM.

By the end you will be able to:

- Explain what DICOM covers, who the systems in an imaging department are (**modality**, **PACS**, **RIS**, **viewer**), and how an image gets from an order to a report.
- Read and write DICOM files: **data elements**, **tags**, **value representations**, **sequences**, **private tags**, **transfer syntaxes**, and the **UIDs** that tie patients, studies, series and instances together.
- Find your way around the standard: **IODs**, **modules**, **SOP classes**, and a vendor's **conformance statement**.
- Turn **pixel data** into something a person can read: Hounsfield units, windows, 3D volumes.
- Move images with **classic DICOM networking** (C-ECHO, C-STORE, C-FIND, C-MOVE, C-GET) and with **DICOMweb** (QIDO-RS, WADO-RS, STOW-RS).
- Run a web viewer, **OHIF**, on your own archive, and see what it asks for.
- Create **segmentations** and **measurement reports** in DICOM, and describe imaging in **FHIR** with ImagingStudy and DiagnosticReport.
- **De-identify** images for research without breaking them, and know why text in the pixels is the hard part.
- Connect a scanner to the order that caused it: **modality worklist** and **MPPS**, and the **IHE** profiles that describe them.
- Secure all of it with **TLS**, authentication and audit trails.

## How the guide is organised

**Getting started.** [Part 1](./what-is-dicom/) explains what DICOM is and where it fits. [Part 2](./the-imaging-workflow/) follows one scan from order to report. In [Part 3](./your-first-dicom-file/) you open your first DICOM file.

**The data model.** Parts 4 to 7 cover the [identifiers](./patients-studies-series-instances/), the [data elements](./data-elements/), [how the standard is organised](./iods-modules-and-sop-classes/), and the [pixels](./pixel-data/).

**Moving images.** [Part 8](./classic-dicom-networking/) is classic DICOM networking, [Part 9](./dicomweb/) is DICOMweb, and [Part 10](./viewers/) puts a viewer on top.

**Beyond images.** [Part 11](./structured-reports-and-segmentations/) adds measurements and segmentations; [Part 12](./dicom-and-fhir/) connects imaging to FHIR.

**Privacy, workflow and security.** [Part 13](./de-identification/) de-identifies images, [Part 14](./workflow-integration/) connects scanners to orders, and [Part 15](./security/) secures it all.

**Putting it together.** [Part 16](./capstone/) is the capstone: the whole Riverside Clinic imaging system end to end. [Part 17](./in-production/) covers what changes with real archives, real volumes and AI.

If you only have an afternoon, read Parts 1, 3, 4 and 9, then do the capstone.

## The running example

The Riverside Clinic, an imaginary clinic, has one imaging patient: **Farah Ahmed**. In June 2026 a chest CT found a small **nodule**, a small round lump, in her right lung. In December she had a follow-up CT, and a chest X-ray the same day. The question her doctor asks is the one radiologists answer every day: has the nodule grown?

Every image in this guide is **synthetic**: a script, `generate.py`, draws a simple chest in numbers, with the nodule 6 mm across in June and 9 mm in December, and writes it as DICOM. No real patient is involved anywhere, so you can copy, change and share everything. In [Part 14](./workflow-integration/) a second patient, Nayeem Mahmud, is booked for a CT.

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker (`docker compose --profile dicom up -d` in the repository's `workbench` folder, then `docker compose exec tools bash`), or in your browser with GitHub Codespaces. The `dicom` profile starts Orthanc, with the OHIF viewer, and a FHIR server.
:::

Without the workbench, you need:

- **Python 3.11 or later**, with `pip install -r examples/dicom/requirements.txt`: pydicom, pynetdicom, highdicom, dicomweb-client and a few others.
- **Docker**, for Orthanc and a FHIR server: `docker compose -f examples/dicom/docker-compose.yml up -d`.

Then make the example images, once. From the root of the guides repository:

```bash
cd examples/dicom
python3 generate.py
```

<!-- check-output dir=examples/dicom run="python3 generate.py" -->
```text
Wrote 97 files, 13.2 MB, to examples/dicom/data
```

The tools, all free and open source:

| Tool | What it is | Licence |
|---|---|---|
| [Orthanc](https://www.orthanc-server.com/) | a DICOM server (a small PACS), with DICOMweb, worklists and OHIF as plugins | GPL (server), AGPL (several plugins) |
| [OHIF](https://ohif.org/) | a web viewer for medical images | MIT |
| [pydicom](https://pydicom.github.io/) | reads and writes DICOM files in Python | MIT |
| [pynetdicom](https://pydicom.github.io/pynetdicom/) | classic DICOM networking in Python | MIT |
| [highdicom](https://highdicom.readthedocs.io/) | builds DICOM segmentations and structured reports | MIT |
| [dicomweb-client](https://dicomweb-client.readthedocs.io/) | a DICOMweb client in Python | MIT |

All the code is in [`examples/dicom`](https://github.com/samhq/guides/tree/main/examples/dicom) in the guide's repository. Every lab is checked on each change, end to end, against Orthanc and a FHIR server.

## Conventions

- **Versions.** Everything here was run between 21 and 26 December 2026, and written against the DICOM standard's 2026c edition, with the tables, codes, UIDs and profile names that the [sources page](./sources/#the-standard) lists rechecked against 2026e, Orthanc 1.13.1 in the `orthancteam/orthanc:26.12.0` image, OHIF as bundled with its Orthanc plugin, HAPI FHIR 9.0.0 on FHIR R4, pydicom 3.0.2 and pynetdicom 3.0.4. The [sources page](./sources/) lists every version.
- **Examples** are Python scripts in `examples/dicom`, run from that folder in the workbench's `bash` shell, plus `curl` for DICOMweb. Every script prints what it did; the outputs on these pages come from a real run. On every change, CI runs every lab with `run.py`, then runs the command behind each printed output again and compares the result with the page. The few outputs and commands it does not check (what a browser shows, a query whose answer depends on which parts you have run, a few `curl` commands) say so where they appear.
- **Values that change between runs.** Orthanc's own ids and the times in logs are new on every run. The DICOM UIDs are not: `generate.py` makes them from fixed names, so the same images always get the same UIDs.
- **Identifiers you will meet.** Farah Ahmed's patient ID `RV-1001`, accession numbers, the dotted-digit DICOM UIDs (`2.25...`) and AE titles such as `ORTHANC`. "Instance" and "UID" mean something else in the DHIS2 guide; [Words that change meaning](../words/) lists them.
- **Other guides' subjects explained in place**: just enough FHIR for ImagingStudy and DiagnosticReport ([Part 12](./dicom-and-fhir/)), the HL7 version 2 order messages a scanner's worklist comes from, and TLS. FHIR, HL7 version 2, de-identification in general and sharing between organisations are left to the [FHIR](../fhir/), [analytics](../analytics/) and [HIE](../hie/) guides, with links.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all, with a table of licences and terms.

## Where this guide fits

This guide is part of the “New to all of it” and “Imaging” [learning paths](../#learning-paths) on the home page. In “New to all of it” it comes after the [HIE guide](../hie/) and before the [DHIS2 guide](../dhis2/).

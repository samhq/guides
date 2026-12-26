---
title: "DICOM in production"
description: "What changes beyond the examples: real volumes and storage tiers, compression, archives and VNAs, cloud imaging services, scaling Orthanc, image sharing between organisations, AI in the workflow, conformance statements, testing with real-world quirks, and regulation."
sidebar:
  order: 17
  label: "17. In production"
---

The examples in this guide run on a laptop with one synthetic patient. A hospital's imaging runs on many machines, stores millions of studies for decades, and must never lose one. This part covers what changes, so you know what to ask and where to look.

## Volume

Our CT is 48 slices of 256 × 256, about 6 MB. A real chest CT at 0.625 mm slices is around 500 slices of 512 × 512, two bytes a pixel: about 260 MB before compression, and a scanner may produce several reconstructions of the same scan (thin and thick slices, lung and soft-tissue kernels). MR studies have many series; mammography tomosynthesis and digital pathology slides run to gigabytes per study. A mid-sized hospital adds tens of terabytes a year, and keeps it for as long as the law requires: often many years for adults, and until well into adulthood for children.

Consequences:

- **Storage tiers.** Recent studies on fast storage, older ones on cheaper, slower storage, with **prefetching**: when a patient is booked, the archive moves their prior studies to the fast tier, so the radiologist can compare without waiting.
- **Rendering where the data is.** Moving a 260 MB study to a browser is slow. Viewers stream frames on demand (DICOMweb's frame and rendered requests, [Part 9](../dicomweb/)), progressively (low resolution first), or render on a server and send pictures.
- **Backups and disaster recovery** at this scale need planning, and restores need testing. Losing an archive is a clinical incident, not just an IT one.

## Compression

DICOM carries compressed pixels in the transfer syntaxes you met in [Part 5](../data-elements/#transfer-syntaxes):

| Kind | Examples | Use |
|---|---|---|
| lossless | RLE, JPEG-LS lossless, JPEG 2000 lossless, HTJ2K lossless | archive: typically half to a third of the size |
| lossy | JPEG baseline, JPEG-LS near-lossless, JPEG 2000, HTJ2K | some modalities and teaching; national rules and professional bodies say where lossy compression is acceptable for diagnosis |
| video | MPEG-2, MPEG-4 (H.264), HEVC (H.265) | endoscopy, ultrasound cine, surgical video |

**HTJ2K** (High-Throughput JPEG 2000) is one of the newest additions: as compact as JPEG 2000 but far faster to decode, with progressive resolution, which suits streaming to web viewers. **JPEG XL** transfer syntaxes followed in 2024, with little support yet. Once an image has been compressed lossily, `LossyImageCompression` says so, and it stays so in every copy.

### Compressed files in practice

The guide's files are uncompressed, and real ones often are not. Three things to know before your first real file:

- **Decoding needs plugins.** pydicom reads compressed pixel data only with a decoder installed: `pylibjpeg` with `pylibjpeg-libjpeg`, `pylibjpeg-openjpeg` (JPEG 2000 and HTJ2K) and `pylibjpeg-rle`, or `python-gdcm`, or `pyjpegls` for JPEG-LS. Without one, `pixel_array` fails with "unable to decode". `pydicom.pixels` lists what is installed.
- **Encapsulated pixel data.** Compressed frames are stored as **fragments** in an undefined-length element, with an **offset table** saying where each frame starts (the Basic Offset Table, and for very large objects the Extended Offset Table). A file whose offset table is empty is still valid, but a reader must scan the fragments to find a frame, which is slow for a whole-slide image of a million fragments.
- **Transcoding.** An archive can store what it receives as it is, or convert it. Orthanc's `IngestTranscoding` option transcodes every image it stores to a chosen transfer syntax (for example JPEG 2000 lossless, to save space), and it can transcode on the way out for a viewer or a C-MOVE peer that cannot handle the stored one. Check what it costs in time before switching it on for a busy scanner.

## Archives

| System | Does |
|---|---|
| **PACS** | stores, indexes, routes and displays images for one department or hospital |
| **VNA** (vendor-neutral archive) | a long-term archive for many departments and PACS, storing standard DICOM (and often other formats) so it can outlive any one viewer vendor |
| **Router** | receives images and forwards them by rules: to the PACS, to an AI service, to a research archive |
| **Enterprise viewer** | a zero-footprint web viewer for all clinicians, reading from the VNA |

Open-source options: **Orthanc** (this guide), **dcm4chee-arc** (a full Java archive, with worklist, MPPS, IHE profiles and HL7 v2), **OHIF** and other web viewers, and **Kheops** for sharing over DICOMweb.

### Scaling Orthanc

The guide's Orthanc keeps its index in SQLite and its files on a local volume. For production:

- **PostgreSQL** (or MySQL, or ODBC) for the index, with the PostgreSQL plugin;
- **object storage** (S3, Azure Blob, Google Cloud Storage) for the files, with the cloud storage plugins, which can encrypt files at rest;
- several Orthanc instances behind a load balancer, sharing the database, for availability;
- **authentication and authorisation**, as in [Part 15](../security/).

The scalability and cloud plugins are AGPL-licensed, unlike the GPL server; check what that means for your deployment ([sources](../sources/)).

## Cloud imaging services

The large cloud providers offer managed DICOM stores that speak DICOMweb: **Google Cloud Healthcare API** (DICOM stores), **AWS HealthImaging**, and the **DICOM service** in **Azure Health Data Services**. They handle storage, scaling and backup; you bring identity, networking and the classic DICOM gateway (scanners still speak C-STORE, so something on-site must receive and forward). The labs in [Part 9](../dicomweb/) work against them with the same requests, which is the point of DICOMweb; but each service supports its own subset (which transactions, which media types and transfer syntaxes for frames, rendered images, fuzzy matching), as its conformance statement says, and some need more than a bearer token (AWS signs each request). Check the conformance statement before you assume a call will work.

## Sharing between organisations

Patients move, and their images should follow:

- **CDs and USB media** (IHE PDI) are still common, and a well-known source of viruses, unreadable discs and lost studies.
- **Image exchange networks**, in many countries now, move studies between hospitals over the internet.
- **IHE XDS-I.b** and its successors register imaging in a regional or national document-sharing system, with retrieval over DICOM or DICOMweb. The document registry is the same one that carries discharge letters; the HIE guide's [documents part](../../hie/documents/) shares one through MHD.
- **FHIR**, as in [Part 12](../dicom-and-fhir/): an ImagingStudy and an Endpoint let any authorised app find and open a study. Patients' own access to their images (in patient portals, or through apps using FHIR) is growing, and in some countries a legal right.

When images arrive from elsewhere, the receiving system usually **reconciles** them: matches the patient to its own record, replaces the patient ID with its own (keeping the other as an "other patient ID"), and sometimes changes accession numbers (IHE's [Import Reconciliation Workflow](../workflow-integration/#ihe-profiles), IRWF.b). Never change UIDs when importing, or references and later comparisons break.

## AI in the workflow

AI tools for imaging (detecting nodules, fractures, bleeds; measuring; triaging the reading list) fit into the workflow this guide built:

1. A **router** or the PACS sends the right studies to the AI service, by modality, body part and protocol, or the service queries DICOMweb.
2. The service returns results **as DICOM**: SEG for regions, SR (TID 1500) for measurements and findings, like `reports.py` in [Part 11](../structured-reports-and-segmentations/); sometimes a secondary capture or a "summary" image, which is easier to show and harder to reuse.
3. The results are stored with the study, shown in the viewer, and (as in Part 12) summarised in FHIR.

The IHE **AI Results** (AIR) and **AI Workflow for Imaging** (AIW-I) profiles describe this. Ask any AI vendor whether results come back as standard SEG and SR, and whether the DICOM is valid ([Part 6](../iods-modules-and-sop-classes/)); many "integrations" are screenshots.

Training AI needs large, de-identified, well-labelled datasets ([Part 13](../de-identification/)), and running it needs monitoring: a model trained on one scanner model can quietly degrade on another, and many hospitals now track AI performance as they would any other clinical tool. The analytics guide's [machine learning part](../../analytics/machine-learning/) shows how a model is evaluated before use and monitored after: leaks, calibration, subgroups and drift, on records rather than images, and the rules that apply to AI medical devices.

## Conformance statements

Every DICOM product must publish a **conformance statement** (PS3.2): which SOP classes it supports as SCU and SCP, which transfer syntaxes, which query keys, how it handles character sets, which DICOMweb services, which security profiles. Before connecting two systems, read both statements and check they overlap. After connecting, test with real studies: statements are sometimes optimistic.

## Other objects a hospital has

The guide uses CT, a radiograph, a segmentation and a measurement report. An archive holds more:

| Object | What it is | Why it matters |
|---|---|---|
| Radiation Dose SR | a structured report of the dose a CT or X-ray gave | many countries' regulators require dose monitoring; dose registries read these |
| Secondary Capture | an image made by software, often a screenshot | no geometry, and often text burned in ([Part 13](../de-identification/#burned-in-text)) |
| Encapsulated PDF or CDA | a document stored as DICOM, such as a scanned request form | lives with the study; may be full of identifiers |
| Presentation state (GSPS) | a saved window, zoom and annotations for an image | how a radiologist's view is kept without changing the image ([Part 7](../pixel-data/#the-whole-greyscale-pipeline)) |
| Key Object Selection (KOS) | a list of chosen images, with a reason | key images, rejection notes ([Part 14](../workflow-integration/#correcting-images)), imaging manifests |
| Whole-slide images | digital pathology, a multi-frame tiled pyramid | gigapixel images, millions of frames |
| Waveforms | ECGs and other signals | DICOM holds them alongside images in some departments |

## Small sites and low-resource settings

Much of the world's imaging happens without a RIS, a big PACS or a fast network. The same standards still help, used differently:

- **No RIS, so no worklist.** Typing the patient at the scanner is where most identifier errors come from. A small worklist can be run by Orthanc alone, filled from a spreadsheet, a simple web form or the clinic's patient register, as `worklist.py` shows; even a printed list with barcodes beats retyping.
- **Computed radiography and film digitisers.** Older CR readers and film scanners produce DICOM, often Secondary Capture or CR with missing or odd attributes; check them with `iod_check.py`-style validation before they reach the archive.
- **Teleradiology over poor links.** Send studies with store-and-forward, so a dropped connection resumes instead of failing; agree a compression policy with the reading radiologists (lossless for diagnosis where possible, lossy only where accepted for the purpose); Orthanc's peers and its transfers accelerator plugin send studies between Orthanc servers in compressed, resumable chunks.
- **Power and storage.** A mini-PACS on modest hardware works (Orthanc runs on a small server), but an unexpected power cut can corrupt a database. Use a database server rather than SQLite for anything shared, a UPS for the archive, and backups to an external disk that is unplugged and taken off-site, with restores tested.
- **CDs and phones.** Studies arrive on CDs from elsewhere: import them through a reconciliation step, not by copying files. Point-of-care ultrasound and phone photos can be stored as DICOM with STOW-RS (a JPEG plus metadata), so they join the patient's record instead of living on a phone.

## Real-world data is messy

Synthetic data is tidy. Real data has:

- **missing or wrong attributes**: an empty `BodyPartExamined`, a `PatientSex` of `O`, a study description in a local abbreviation;
- **character sets**: names in Bangla, Arabic, Chinese or Thai, with `SpecificCharacterSet` set wrongly or not at all;
- **vendor private elements** carrying essential information (diffusion parameters, dose details) that only vendor tools understand;
- **non-standard files**: a missing preamble, a wrong transfer syntax in the file meta, an odd VR. pydicom's `force=True` reads many of them, and **dciodvfy** (from dicom3tools) reports how far a file is from its IOD;
- **duplicates and conflicts**: the same SOP Instance UID with different content, which Orthanc handles by keeping the first copy unless told otherwise (its `OverwriteInstances` option; see [Part 11](../structured-reports-and-segmentations/#store-once-never-change)).

Test with public datasets from many vendors (The Cancer Imaging Archive has them), and run validators in your pipeline the way this guide runs `iod_check.py`.

## Regulation

In most countries, software that helps diagnose is a **medical device**: a diagnostic viewer, a measurement tool, an AI detector. Regulators (the FDA in the United States, notified bodies under the EU's Medical Device Regulation, and others) classify it by risk and expect a quality system, clinical evaluation, and post-market surveillance. A viewer for reviewing images already reported may be treated differently from one used for primary diagnosis. OHIF says "for investigational use only" for this reason: it is not cleared as a device, although products built on it can be.

The code in this guide is for learning. Using any of it on real patients means regulation, validation and clinical safety work first.

## Where to go next

- The [cheat sheet](../cheat-sheet/) and [glossary](../glossary/) for quick reference.
- [Where to learn more](../where-to-learn-more/): the standard, the tools, datasets and communities.
- The [FHIR guide](../../fhir/) and [terminologies guide](../../terminology/), if you have not read them, for the record around the images.

## Things to try

1. A 2000-slice CT is about 1 GB uncompressed. If lossless compression halves it, how much storage do 50 such studies a day need for ten years, before backups?

   <details><summary>What you should see</summary>

   50 × 0.5 GB × 365 × 10 ≈ 91 TB, and at least twice that with a second copy. The arithmetic, not the software, usually decides an archive's design.

   </details>

2. A clinic's PACS keeps refusing files from a vendor's new scanner with "unable to decode". What do you check first?

   <details><summary>What you should see</summary>

   The transfer syntax in the file meta (`TransferSyntaxUID`): the new scanner probably sends a compressed syntax (JPEG 2000, HTJ2K or JPEG-LS) the receiving software has no decoder for. Either install the decoder, or configure the scanner or the archive (Orthanc's transcoding) to use one both support. The scanner's conformance statement lists what it can send.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page.
- Orthanc Book, [scalability](https://orthanc.uclouvain.be/book/faq/scalability.html) and transcoding options.
- [Google Cloud Healthcare API](https://cloud.google.com/healthcare-api/docs/dicom), [AWS HealthImaging](https://docs.aws.amazon.com/healthimaging/), [Azure DICOM service](https://learn.microsoft.com/en-us/azure/healthcare-apis/dicom/) documentation.
- [pylibjpeg](https://github.com/pydicom/pylibjpeg) and pydicom's pixel data handlers.

---
title: "Sources"
description: "The standard, specifications, codes, tools, reports and test runs this guide was written and checked against, in December 2026, with their versions and licences."
sidebar:
  order: 21
  label: "Sources"
---

Checked in December 2026. Every output in the guide comes from running the examples in `examples/dicom` against the versions below, between 21 and 23 December 2026. Every image is synthetic, made by `generate.py`; no real patient's data appears anywhere in the guide.

## Versions used

| What | Version |
|---|---|
| DICOM standard | **2026c** edition when the labs were written; Table E.1-1 for Part 13 taken from **2026e**, the edition current in late December 2026. DICOM publishes five editions a year (a to e); always work from [the current one](https://www.dicomstandard.org/current) |
| Orthanc | Docker image `orthancteam/orthanc:26.12.0` (Orthanc 1.13.1, DICOMweb plugin 1.24, OHIF plugin 1.8, worklists plugin 1.0.0, GDCM and Orthanc Explorer 2 plugins) |
| OHIF | as bundled with the Orthanc OHIF plugin 1.8 |
| HAPI FHIR | Docker image `hapiproject/hapi:v9.0.0-1` |
| FHIR | R4 (4.0.1) |
| Python | 3.12 in the workbench (3.13 also tested), with pydicom 3.0.2, pynetdicom 3.0.4, highdicom 0.29.1, pyjpegls 1.5.1, dicomweb-client 0.62.0, numpy 2.5.5, pillow 13.0.0, cryptography 51.0.1 and requests 2.34.2 |

## The standard

NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), 2026c edition (2026e for PS3.15 Annex E), in particular:

- PS3.3, information object definitions: the CT Image, CR Image, Segmentation and Comprehensive 3D SR IODs and their modules (Part 6, 7, 11);
- PS3.4, service classes: storage, query/retrieve, modality worklist, MPPS, unified procedure step (Parts 8, 14);
- PS3.5, data structures and encoding: VRs, sequences, transfer syntaxes, UIDs and the `2.25` root (Parts 4, 5);
- PS3.6, the data dictionary;
- PS3.7 and PS3.8, message exchange and network communication (Part 8);
- PS3.10, the file format (Part 3);
- PS3.15, security profiles: secure transport connections and Annex E, the attribute confidentiality profiles, Table E.1-1 and its options (Parts 13, 15);
- PS3.16, templates and codes: TID 1500 Measurement Report and the DCM coding scheme (Part 11);
- PS3.18, web services: STOW-RS, QIDO-RS, WADO-RS, WADO-URI, UPS-RS and the DICOM JSON model (Part 9);
- PS3.2, conformance statements (Parts 6, 17).

Also ISO 12052:2026, the ISO edition of DICOM.

## FHIR and mapping

- HL7, [FHIR R4](https://hl7.org/fhir/R4/): ImagingStudy, Endpoint, ServiceRequest, DiagnosticReport, Observation, Patient, transactions and conditional updates (Part 12).
- HL7, [FHIR R5 ImagingSelection](https://hl7.org/fhir/R5/imagingselection.html).
- HL7 Imaging Integration work group, [DICOM SR to FHIR Resource Mapping](https://build.fhir.org/ig/HL7/dicom-sr/), 1.0.0 ballot (September 2024) and continuous build.

## IHE

- IHE, [Radiology Technical Framework](https://www.ihe.net/ihe_domains/radiology/): Scheduled Workflow (SWF.b), Patient Information Reconciliation, Import Reconciliation Workflow, Consistent Presentation of Images, Portable Data for Imaging, XDS-I.b, Web-based Image Access, Invoke Image Display, AI Results and AI Workflow for Imaging; and the IT Infrastructure profile Audit Trail and Node Authentication (Parts 14, 15, 17).

## Codes

- [LOINC](https://loinc.org/): [29252-4](https://loinc.org/29252-4) (CT Chest WO contrast). LOINC is copyright Regenstrief Institute, Inc., and free to use under the [LOINC licence](https://loinc.org/license/).
- [SNOMED CT](https://www.snomed.org/): 27925004 (Nodule), 3341006 (Right lung structure), 81827009 (Diameter), 51185008 (Thoracic structure), 373098007 (Mean, in an exercise). SNOMED CT is copyright SNOMED International. These codes are in the set of SNOMED CT codes that DICOM uses, which SNOMED International makes free for implementers worldwide, and in the Global Patient Set (identifiers and terms, CC BY-ND 4.0) ([snomed.org, DICOM](https://snomed.org/standards-partnerships/dicom)). Using SNOMED CT beyond those sets, such as its hierarchy, needs an Affiliate Licence, free in member and low-income countries; the [terminologies guide](../../terminology/snomed-ct-the-model/) says more.
- DICOM's own coding scheme (DCM), part of PS3.16: modality codes, 113100–113111 for de-identification methods, 126010 and the other TID 1500 concepts.

## Security

- Greenbone Networks' report on patient data freely accessible on the internet (September 2019, updated November 2019), on 590 PACS without access protection, reported for example by [SecurityWeek](https://www.securityweek.com/unprotected-medical-systems-expose-data-millions-patients/).
- Aplite, on more than 3,800 internet-accessible DICOM servers in over 110 countries, reported in December 2023 by [TechCrunch](https://techcrunch.com/2023/12/06/medical-scans-health-records-dicom-pacs-security/).

## Tools

- [Orthanc](https://www.orthanc-server.com/) and the [Orthanc Book](https://orthanc.uclouvain.be/book/): the REST API, the DICOMweb, OHIF and worklist plugins, `DicomModalities`, `OverwriteInstances`, DICOM TLS options and the authorization plugin. Findings in the guide observed with `orthancteam/orthanc:26.12.0`: queries and worklist C-FINDs from AE titles not in `DicomModalities` are refused; a second copy of an instance is ignored by default; a WADO-RS frames request with `Accept: multipart/related; type="*/*"` gets 400 (a bare `*/*` gets 200); QIDO-RS with no match answers 200 with `[]`; WADO-URI answers PNG even when JPEG is asked for; C-FIND and worklist answers are in UTF-8 with `DefaultEncoding` set to `Utf8`, and in Latin-1 without it.
- [OHIF](https://ohif.org/), served by Orthanc's OHIF plugin with the `dicom-web` data source.
- [pydicom](https://pydicom.github.io/pydicom/), [pynetdicom](https://pydicom.github.io/pynetdicom/), [highdicom](https://highdicom.readthedocs.io/) and [dicomweb-client](https://dicomweb-client.readthedocs.io/). Observed with the versions above: `pydicom.uid.generate_uid(prefix=None, entropy_srcs=...)` ignores the entropy sources, so the examples make `2.25` UIDs from UUID version 5 themselves; highdicom shares nested items between sequences, which a de-identifier must allow for.
- Python 3.13's `ssl` module, which requires the Authority Key Identifier and related extensions on certificates (Part 15).

## Test runs

On every change to the repository, CI starts the workbench with the `dicom` profile (Orthanc with OHIF, and HAPI FHIR) and runs, inside it, `python3 run.py` in `examples/dicom`, twice: 35 checks of every lab from Part 3 to Part 15, including the de-identifier's 20 unit tests, the worklist with the RIS down, and the FHIR mapping of the report, against the live servers.

## Licences

The guide's text is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and its code under the MIT licence. The DICOM standard is copyright NEMA and published free of charge; DICOM® is the registered trademark of the National Electrical Manufacturers Association for its standards publications relating to digital communications of medical information. Tag numbers, keywords and short descriptions in this guide come from it. FHIR is copyright HL7 International and licensed under CC0.

Orthanc is free software: the server under the GPL version 3 or later, and the DICOMweb plugin and several others (including the scalability and cloud storage plugins) under the AGPL version 3 or later. OHIF is MIT-licensed. pydicom, pynetdicom, highdicom and dicomweb-client are MIT-licensed. HAPI FHIR is Apache 2.0. All images, reports and outputs in the guide were produced by running the guide's own code on synthetic data.

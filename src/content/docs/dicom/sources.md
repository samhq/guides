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

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| DICOM standard (NEMA) | Copyright NEMA; free to download; no licence is required to download or implement it. DICOM® is NEMA's registered trademark | Build products on it without fees. Reproducing the standard itself needs NEMA's permission, through the DICOM Secretariat. Tag numbers, keywords and short descriptions in this guide come from it |
| DICOM coding scheme (DCM, PS3.16) | Part of the standard, same terms | Use the codes freely in DICOM objects and FHIR resources |
| IHE Radiology and IT Infrastructure profiles | Copyright IHE International; free to read and to implement | Build products on them without fees; Connectathon testing has its own terms |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| DICOM SR to FHIR mapping (HL7 ballot) | Published by HL7 under the same terms as FHIR | Free to read; a ballot, so it can still change |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide](../../terminology/loinc/#licence) |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | The codes in this guide are also in the set SNOMED International makes free for DICOM implementers. Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets needs an Affiliate Licence. See the [terminologies guide](../../terminology/snomed-ct-in-practice/#licensing) |
| Orthanc (server) | GPL version 3 or later | Free to run and to call over REST or DICOM, including from closed software. Changing Orthanc, or writing a plugin that runs inside it, brings your code under the GPL |
| Orthanc DICOMweb plugin | AGPL version 3 or later | As above, and the AGPL reaches network use: if you change the plugin, or run your own code inside the same Orthanc process, you must offer your source to the server's users |
| Orthanc OHIF plugin; other Orthanc plugins in the image | GPL version 3 or later (OHIF plugin); GPL or AGPL, as each plugin's repository states | Check each plugin before building on it; the Orthanc Book's licensing page has a table of cases |
| OHIF viewer | MIT | Free to use and change |
| HAPI FHIR | Apache-2.0 | Free to use and change, including commercially |
| pydicom, pynetdicom, highdicom, dicomweb-client | MIT | Free to use and change |
| pyjpegls, numpy, pillow, cryptography, requests | MIT (pyjpegls); BSD-3-Clause (numpy); MIT-CMU (pillow); Apache-2.0 or BSD (cryptography); Apache-2.0 (requests) | Free to use |
| Synthetic images, reports and outputs | Made by the guide's own code | Covered by the guide's licences below |

Where these terms come from:

- DICOM Standards Committee, [IP / Patent Policy](https://www.dicomstandard.org/patent) ("No license is required to download or implement the DICOM Standard") and [Trademark and Copyright](https://www.dicomstandard.org/trademark), checked 25 December 2026.
- IHE International, [profiles.ihe.net](https://profiles.ihe.net/) and the technical frameworks' copyright statements.
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)); SNOMED International, [SNOMED CT and DICOM](https://snomed.org/standards-partnerships/dicom) and *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)).
- The Orthanc Book, [Licensing of the Orthanc ecosystem](https://orthanc.uclouvain.be/book/faq/licensing.html); the READMEs of the [DICOMweb](https://orthanc.uclouvain.be/hg/orthanc-dicomweb/) and [OHIF](https://orthanc.uclouvain.be/hg/orthanc-ohif/raw-file/default/README) plugins.
- The projects' own repositories for OHIF, HAPI FHIR and the Python libraries.

The guide's own text is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and its code under the MIT licence. All images, reports and outputs in the guide were produced by running the guide's own code on synthetic data.

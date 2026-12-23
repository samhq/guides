---
title: "Glossary"
description: "Glossary for the DICOM guide: the standard's terms for data, networking, DICOMweb, reports and workflow, the imaging department's systems, and the few FHIR and privacy terms the guide uses."
sidebar:
  order: 19
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| accession number | The number the RIS gives an imaging order; it ties the order, the study and the report together ([Part 4](../patients-studies-series-instances/#the-other-identifiers)) |
| AE title | Application entity title: the name, up to 16 characters, of a DICOM node on the network. It identifies, but does not authenticate ([Part 8](../classic-dicom-networking/#application-entities-and-ae-titles)) |
| application entity (AE) | A program that sends or receives DICOM: a scanner, an archive, a viewer, a script |
| association | A DICOM connection between two AEs, with the presentation contexts they agreed ([Part 8](../classic-dicom-networking/#associations-and-presentation-contexts)) |
| attribute | A named item of information in a DICOM object, such as Patient's Name; stored as a data element |
| attribute type | Whether an attribute must be present and have a value: type 1 (required, with a value), 2 (required, may be empty), 3 (optional), and 1C or 2C (conditional) ([Part 6](../iods-modules-and-sop-classes/#modules-and-attribute-types)) |
| bulk data | Large values (pixels, waveforms) that DICOMweb's metadata leaves out and links with a BulkDataURI |
| burned-in annotation | Text drawn into the pixels themselves, such as a patient's name on an old radiograph; header de-identification does not remove it ([Part 7](../pixel-data/#the-radiograph-and-burned-in-text)) |
| C-ECHO, C-STORE, C-FIND, C-MOVE, C-GET | The composite DIMSE services: verify, store, query, and retrieve by sending elsewhere or on the same association ([Part 8](../classic-dicom-networking/#the-commands)) |
| conformance statement | A product's published description of which DICOM services, SOP classes and transfer syntaxes it supports (PS3.2) |
| CR, CT, MR, US, SEG, SR | Modality codes: computed radiography, computed tomography, magnetic resonance, ultrasound, segmentation, structured report |
| data element | One tag, VR, length and value in a DICOM dataset ([Part 5](../data-elements/)) |
| dataset | The collection of data elements that makes up a DICOM object, or an item in a sequence |
| de-identification | Removing or replacing identifying information so a dataset can be used without identifying patients ([Part 13](../de-identification/)) |
| DICOM | Digital Imaging and Communications in Medicine: the standard for medical images, their information and their exchange ([Part 1](../what-is-dicom/)) |
| DICOMDIR | An index file on removable media listing the patients, studies, series and files on it |
| DICOM JSON | DICOMweb's JSON form of a dataset: tags as eight hex digits, each with a `vr` and a `Value` ([Part 9](../dicomweb/#the-dicom-json-model)) |
| DICOMweb | DICOM's web services over HTTP: STOW-RS, QIDO-RS, WADO-RS and others ([Part 9](../dicomweb/)) |
| DIMSE | DICOM Message Service Element: the commands of classic DICOM networking (C-ECHO, C-STORE, N-CREATE and the rest) |
| Endpoint | The FHIR resource that says where and how a study's images can be fetched, such as a DICOMweb root ([Part 12](../dicom-and-fhir/#endpoint-where-the-images-are)) |
| file meta information | Group 0002 at the start of a DICOM file: the transfer syntax, the SOP class and instance, the program that wrote it ([Part 5](../data-elements/#the-file-meta-information)) |
| frame | One image in a multi-frame object, or the single image in a single-frame one |
| frame of reference | A shared coordinate system: images with the same Frame of Reference UID can be lined up in space |
| Hounsfield unit (HU) | The CT scale of radiodensity: air about −1000, water 0, bone several hundred and up ([Part 7](../pixel-data/#from-stored-values-to-hounsfield-units)) |
| IHE | Integrating the Healthcare Enterprise: profiles that say how to combine standards for a workflow, such as Scheduled Workflow ([Part 14](../workflow-integration/#ihe-profiles)) |
| ImagingStudy | The FHIR resource that describes a DICOM study, its series and instances, linked by UIDs ([Part 12](../dicom-and-fhir/#imagingstudy)) |
| implicit and explicit VR | Whether each data element states its VR (explicit) or the reader must look it up in the dictionary (implicit) |
| instance | One DICOM object, such as one CT slice, identified by its SOP Instance UID |
| IOD | Information object definition: the modules and attributes a kind of object must or may have ([Part 6](../iods-modules-and-sop-classes/)) |
| key object selection (KOS) | A small SR that flags particular images, such as key images for a report |
| modality | The kind of equipment or object: CT, MR, CR, US, SEG, SR, and so on; also the device itself |
| module | A group of related attributes within an IOD, such as the Patient or the Image Pixel module |
| MPPS | Modality Performed Procedure Step: a scanner's report of what it actually did, with N-CREATE and N-SET ([Part 14](../workflow-integration/#4-mpps-the-scanner-reports-back)) |
| multi-frame | An object holding many frames in one instance, such as an enhanced CT or a SEG |
| OHIF | The Open Health Imaging Foundation's web viewer, which reads DICOMweb ([Part 10](../viewers/)) |
| Orthanc | The open-source DICOM server used in this guide, with DICOMweb, worklist and OHIF plugins |
| PACS | Picture archiving and communication system: stores, indexes and displays a department's images |
| photometric interpretation | How pixel values are to be shown: MONOCHROME1 or 2, RGB, YBR and others ([Part 7](../pixel-data/#monochrome-and-colour)) |
| presentation context | An agreed combination of an abstract syntax (a SOP class) and a transfer syntax for an association |
| private element | A data element in an odd-numbered group, defined by a vendor, found by its private creator ([Part 5](../data-elements/#private-elements)) |
| pseudonym | A consistent replacement for an identifier, such as `RES-FDF760855E` for a patient ID, made with a secret key |
| QIDO-RS | Query based on ID for DICOM Objects: DICOMweb's search ([Part 9](../dicomweb/#qido-rs-search)) |
| RIS | Radiology information system: orders, scheduling, worklists and reports |
| SCP, SCU | Service class provider and user: the side of a DICOM service that answers, and the side that asks ([Part 6](../iods-modules-and-sop-classes/#roles-scu-and-scp)) |
| SEG | A segmentation object: a mask of which pixels belong to a region, such as a nodule ([Part 11](../structured-reports-and-segmentations/#the-segmentation)) |
| sequence (SQ) | A data element whose value is a list of items, each a dataset of its own |
| series | A set of instances from one acquisition or one derived result in a study, identified by its Series Instance UID |
| SOP class | Service-Object Pair class: a kind of object together with what can be done with it, such as CT Image Storage ([Part 6](../iods-modules-and-sop-classes/#sop-classes)) |
| SR | Structured report: a tree of coded content items for findings and measurements, defined by templates such as TID 1500 ([Part 11](../structured-reports-and-segmentations/#the-measurement-report)) |
| STOW-RS | Store Over the Web: DICOMweb's way to store instances ([Part 9](../dicomweb/#stow-rs-store)) |
| study | All the series from one imaging examination of a patient, identified by its Study Instance UID |
| tag | A data element's number, written (group,element) in hex, such as (0010,0010) for Patient's Name |
| TID 1500 | The measurement report template for SR, used for measurements from people and AI tools |
| transfer syntax | How a dataset is encoded: byte order, implicit or explicit VR, and the pixel compression ([Part 5](../data-elements/#transfer-syntaxes)) |
| UID | Unique identifier: digits and dots, up to 64 characters, globally unique; names studies, series, instances, classes and syntaxes ([Part 4](../patients-studies-series-instances/#uids)) |
| UPS | Unified Procedure Step: a newer, general workflow object that can replace worklist and MPPS ([Part 14](../workflow-integration/#unified-procedure-step)) |
| VNA | Vendor-neutral archive: a long-term, standards-based archive for many departments ([Part 17](../in-production/#archives)) |
| VR | Value representation: a data element's type, such as PN for a person name or DA for a date ([Part 5](../data-elements/#value-representations)) |
| WADO-RS | Web Access to DICOM Objects by RESTful Services: DICOMweb's retrieval of instances, metadata, frames and rendered images ([Part 9](../dicomweb/#wado-rs-retrieve)) |
| window | A centre and width that map a range of values, such as Hounsfield units, to shades of grey ([Part 7](../pixel-data/#windows)) |
| worklist (MWL) | The list of scheduled procedures a scanner queries with C-FIND, so it does not need patient details typed in ([Part 14](../workflow-integration/)) |

---
title: "Glossary"
description: "Glossary for the DICOM guide: the standard's terms for data, networking, DICOMweb, reports and workflow, the imaging department's systems, and the few FHIR and privacy terms the guide uses."
sidebar:
  order: 19
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| accession number | The number the RIS gives an imaging order; it ties the order, the study and the report together ([Part 4](../patients-studies-series-instances/#the-other-identifiers)) |
| AE title | Application entity title: the name, up to 16 characters, of a DICOM node on the network. It identifies, but does not authenticate ([Part 8](../classic-dicom-networking/#application-entities-and-ae-titles)) |
| allow-list | A list of what is known to be safe to keep, with everything else removed: failing closed. The guide's de-identifier keeps an attribute that Table E.1-1 does not list only if it is on its allow-list ([Part 13](../de-identification/#the-allow-list)) |
| application entity (AE) | A program that sends or receives DICOM: a scanner, an archive, a viewer, a script |
| association | A DICOM connection between two AEs, with the presentation contexts they agreed ([Part 8](../classic-dicom-networking/#associations-and-presentation-contexts)) |
| attribute | A named item of information in a DICOM object, such as Patient's Name; stored as a data element |
| attribute type | Whether an attribute must be present and have a value: type 1 (required, with a value), 2 (required, may be empty), 3 (optional), and 1C or 2C (conditional) ([Part 6](../iods-modules-and-sop-classes/#modules-and-attribute-types)) |
| axial | A slice across the body, as if looking up from the feet; the usual direction of CT slices. A coronal slice is seen from the front, a sagittal slice from the side ([Part 7](../pixel-data/#from-slices-to-a-volume)) |
| bulk data | Large values (pixels, waveforms) that DICOMweb's metadata leaves out and links with a BulkDataURI |
| burned-in annotation | Text drawn into the pixels themselves, such as a patient's name on an old radiograph; header de-identification does not remove it ([Part 7](../pixel-data/#the-radiograph-and-burned-in-text)) |
| C-ECHO, C-STORE, C-FIND, C-MOVE, C-GET | The composite DIMSE services: verify, store, query, and retrieve by sending elsewhere or on the same association ([Part 8](../classic-dicom-networking/#the-commands)) |
| CID (context group) | A numbered list of codes the standard allows in one place, such as the units for a measurement ([Part 11](../structured-reports-and-segmentations/#coded-concepts)) |
| conformance statement | A product's published description of which DICOM services, SOP classes and transfer syntaxes it supports (PS3.2) |
| contrast | A substance given to make blood vessels or organs show up on an image; "CT chest without contrast" means none was given |
| coronal | A slice or view of the body seen from the front, as `pixels.py` makes from the axial slices ([Part 7](../pixel-data/#from-slices-to-a-volume)) |
| CR, CT, MR, US, SEG, SR | Modality codes: computed radiography, computed tomography, magnetic resonance, ultrasound, segmentation, structured report |
| data element | One tag, VR, length and value in a DICOM dataset ([Part 5](../data-elements/)) |
| dataset | The collection of data elements that makes up a DICOM object, or an item in a sequence |
| de-identification | Removing or replacing identifying information so a dataset can be used without identifying patients ([Part 13](../de-identification/)) |
| defacing | Removing the face from a head CT or MR volume, so that a picture made from it cannot be recognised ([Part 13](../de-identification/#other-hiding-places)) |
| DICOM | Digital Imaging and Communications in Medicine: the standard for medical images, their information and their exchange ([Part 1](../what-is-dicom/)) |
| DICOM JSON | DICOMweb's JSON form of a dataset: tags as eight hex digits, each with a `vr` and a `Value` ([Part 9](../dicomweb/#the-dicom-json-model)) |
| DICOMDIR | An index file on removable media listing the patients, studies, series and files on it |
| DICOMweb | DICOM's web services over HTTP: STOW-RS, QIDO-RS, WADO-RS and others ([Part 9](../dicomweb/)) |
| DIMSE | DICOM Message Service Element: the commands of classic DICOM networking (C-ECHO, C-STORE, N-CREATE and the rest) |
| DIMSE-N | The N- commands (N-CREATE, N-SET, N-ACTION, N-EVENT-REPORT and others), which manage an object held by the receiver; MPPS and storage commitment use them ([Part 14](../workflow-integration/)) |
| EHR (electronic health record) | The system in which clinicians record and look up a patient's care. EMR (electronic medical record) means the same thing on this site |
| Endpoint | The FHIR resource that says where and how a study's images can be fetched, such as a DICOMweb root ([Part 12](../dicom-and-fhir/#endpoint-where-the-images-are)) |
| FHIR | HL7's standard for health data as web resources; [Part 12](../dicom-and-fhir/) describes imaging in it |
| file meta information | Group 0002 at the start of a DICOM file: the transfer syntax, the SOP class and instance, the program that wrote it ([Part 5](../data-elements/#the-file-meta-information)) |
| frame | One image in a multi-frame object, or the single image in a single-frame one |
| frame of reference | A shared coordinate system: images with the same Frame of Reference UID can be lined up in space |
| functional group | In a multi-frame object, a sequence of attributes for all frames (shared) or for each frame (per-frame), such as each frame's position ([Part 7](../pixel-data/#multi-frame-objects)) |
| GSPS | Grayscale Softcopy Presentation State: a saved window, zoom and annotations for an image, as a separate object ([Part 7](../pixel-data/#the-whole-greyscale-pipeline)) |
| HL7 v2 | The older, pipe-delimited messaging standard still used for most orders (`ORM`, `OMI`) and results between EHRs and RIS ([Part 14](../workflow-integration/#1-the-order)) |
| Hounsfield unit (HU) | The CT scale of radiodensity: air about −1000, water 0, bone several hundred and up ([Part 7](../pixel-data/#from-stored-values-to-hounsfield-units)) |
| HTJ2K | High-Throughput JPEG 2000: a fast, compact compression, common for streaming to web viewers ([Part 5](../data-elements/#transfer-syntaxes)) |
| IHE | Integrating the Healthcare Enterprise: profiles that say how to combine standards for a workflow, such as Scheduled Workflow ([Part 14](../workflow-integration/#ihe-profiles)) |
| ImagingStudy | The FHIR resource that describes a DICOM study, its series and instances, linked by UIDs ([Part 12](../dicom-and-fhir/#imagingstudy)) |
| implicit and explicit VR | Whether each data element states its VR (explicit) or the reader must look it up in the dictionary (implicit) |
| `includefield` | The QIDO-RS parameter that asks for more attributes than the default set ([Part 9](../dicomweb/#qido-rs-search)) |
| instance | One DICOM object, such as one CT slice, identified by its SOP Instance UID |
| IOCM | IHE Imaging Object Change Management: rejecting and correcting images, and telling other systems ([Part 14](../workflow-integration/#correcting-images)) |
| IOD | Information object definition: the modules and attributes a kind of object must or may have ([Part 6](../iods-modules-and-sop-classes/)) |
| key object selection (KOS) | A small SR that flags particular images, such as key images for a report |
| KVP | The peak voltage of the X-ray tube, in kilovolts, `(0018,0060)`; it changes how tissues appear |
| label map segmentation | A SEG in which each pixel's value is the number of the segment it belongs to; suits multi-organ AI output ([Part 11](../structured-reports-and-segmentations/#the-segmentation)) |
| LOINC | A code system for tests and clinical observations, including imaging procedures such as 29252-4, CT chest without contrast |
| LPS | DICOM's patient coordinate system: x to the patient's left, y to the back, z to the head ([Part 7](../pixel-data/#from-slices-to-a-volume)) |
| MADO | IHE Manifest-based Access to DICOM Objects: an imaging manifest as a FHIR ImagingStudy or a KOS, for sharing between organisations ([Part 12](../dicom-and-fhir/#sharing-imaging-between-organisations-ihe-mado)) |
| mediastinum | The middle of the chest between the lungs, holding the heart, large vessels and lymph nodes |
| modality | The kind of equipment or object: CT, MR, CR, US, SEG, SR, and so on; also the device itself |
| modality LUT | The first step of the greyscale pipeline: stored values to meaningful ones, usually with `RescaleSlope` and `RescaleIntercept` ([Part 7](../pixel-data/#the-whole-greyscale-pipeline)) |
| module | A group of related attributes within an IOD, such as the Patient or the Image Pixel module |
| MPPS | Modality Performed Procedure Step: a scanner's report of what it actually did, with N-CREATE and N-SET ([Part 14](../workflow-integration/#4-mpps-the-scanner-reports-back)) |
| multi-frame | An object holding many frames in one instance, such as an enhanced CT or a SEG |
| nodule | A small round lump in an organ, here in the lung; whether it grows between scans is what radiologists watch ([Part 7](../pixel-data/#measuring)) |
| OHIF | The Open Health Imaging Foundation's web viewer, which reads DICOMweb ([Part 10](../viewers/)) |
| Orthanc | The open-source DICOM server used in this guide, with DICOMweb, worklist and OHIF plugins |
| PA | Posteroanterior: a radiograph taken with the X-rays passing from the patient's back to the front, the usual chest view |
| PACS | Picture archiving and communication system: stores, indexes and displays a department's images |
| photometric interpretation | How pixel values are to be shown: MONOCHROME1 or 2, RGB, YBR and others ([Part 7](../pixel-data/#monochrome-and-colour)) |
| PIR | IHE Patient Information Reconciliation: fixing images acquired under the wrong or a temporary patient ([Part 14](../workflow-integration/#ihe-profiles)) |
| preamble | The first 128 bytes of a DICOM file, before `DICM`: usually zeros, and free for other uses, which is a risk ([Part 3](../your-first-dicom-file/#what-a-dicom-file-looks-like-inside), [Part 15](../security/#files-are-untrusted-input)) |
| presentation context | An agreed combination of an abstract syntax (a SOP class) and a transfer syntax for an association |
| private element | A data element in an odd-numbered group, defined by a vendor, found by its private creator ([Part 5](../data-elements/#private-elements)) |
| Profile | FHIR and IHE both have profiles. A FHIR profile constrains a resource ([FHIR guide](../../fhir/profiles-and-igs/)); an IHE profile describes how several systems work together for one use case, such as PIXm or MHD ([HIE guide](../../hie/the-openhie-architecture/)) |
| pseudonym | A consistent replacement for an identifier, such as `RES-2222BBE7E7650ABF` for a patient ID, made with a secret key |
| QIDO-RS | Query based on ID for DICOM Objects: DICOMweb's search ([Part 9](../dicomweb/#qido-rs-search)) |
| radiograph | An X-ray image, such as the chest radiograph in the examples ([Part 7](../pixel-data/#the-radiograph-and-burned-in-text)) |
| radiographer | The person who operates the scanner and carries out the scan; in some countries called a radiologic technologist ([Part 2](../the-imaging-workflow/)) |
| rejection note | A Key Object Selection document that marks images as rejected, with a reason, so that other systems hide or remove them (IOCM) ([Part 14](../workflow-integration/#correcting-images)) |
| RIS | Radiology information system: orders, scheduling, worklists and reports |
| sagittal | A slice or view of the body seen from the side ([Part 7](../pixel-data/#from-slices-to-a-volume)) |
| SCP, SCU | Service class provider and user: the side of a DICOM service that answers, and the side that asks ([Part 6](../iods-modules-and-sop-classes/#roles-scu-and-scp)) |
| secondary capture | An image made outside a scanner's own acquisition, such as a screenshot or a scanned page; often full of text ([Part 13](../de-identification/#burned-in-text)) |
| SEG | A segmentation object: a mask of which pixels belong to a region, such as a nodule ([Part 11](../structured-reports-and-segmentations/#the-segmentation)) |
| sequence (SQ) | A data element whose value is a list of items, each a dataset of its own |
| series | A set of instances from one acquisition or one derived result in a study, identified by its Series Instance UID |
| SNOMED CT | A clinical terminology; the codes DICOM uses are free worldwide ([Sources](../sources/#codes)) |
| SOP class | Service-Object Pair class: a kind of object together with what can be done with it, such as CT Image Storage ([Part 6](../iods-modules-and-sop-classes/#sop-classes)) |
| SR | Structured report: a tree of coded content items for findings and measurements, defined by templates such as TID 1500 ([Part 11](../structured-reports-and-segmentations/#the-measurement-report)) |
| storage commitment | A request (N-ACTION) asking an archive to take responsibility for stored images, so the sender may delete its copy ([Part 14](../workflow-integration/#storage-commitment)) |
| STOW-RS | Store Over the Web: DICOMweb's way to store instances ([Part 9](../dicomweb/#stow-rs-store)) |
| study | All the series from one imaging examination of a patient, identified by its Study Instance UID |
| tag | A data element's number, written (group,element) in hex, such as (0010,0010) for Patient's Name |
| template (TID) | A pattern for an SR's content tree, such as TID 1500 for measurement reports ([Part 11](../structured-reports-and-segmentations/)) |
| TID 1500 | The measurement report template for SR, used for measurements from people and AI tools |
| TLS (Transport Layer Security) | The encryption behind HTTPS. It protects data on the network and, with certificates, proves who the server (and, with mutual TLS, the client) is |
| tracking UID | The UID that marks the same finding, such as a nodule, across reports ([Part 11](../structured-reports-and-segmentations/)) |
| transfer syntax | How a dataset is encoded: byte order, implicit or explicit VR, and the pixel compression ([Part 5](../data-elements/#transfer-syntaxes)) |
| UCUM | The code system for units of measure, such as `mm` and `[hnsf'U]` (Hounsfield unit) |
| UID | Unique identifier: digits and dots, up to 64 characters, globally unique; names studies, series, instances, classes and syntaxes ([Part 4](../patients-studies-series-instances/#uids)) |
| UPS | Unified Procedure Step: a newer, general workflow object that can replace worklist and MPPS ([Part 14](../workflow-integration/#unified-procedure-step)) |
| VNA | Vendor-neutral archive: a long-term, standards-based archive for many departments ([Part 17](../in-production/#archives)) |
| VOI LUT | Values-of-interest lookup: the window step of the greyscale pipeline, from `WindowCenter` and `WindowWidth` or a table ([Part 7](../pixel-data/#the-whole-greyscale-pipeline)) |
| VR | Value representation: a data element's type, such as PN for a person name or DA for a date ([Part 5](../data-elements/#value-representations)) |
| WADO-RS | Web Access to DICOM Objects by RESTful Services: DICOMweb's retrieval of instances, metadata, frames and rendered images ([Part 9](../dicomweb/#wado-rs-retrieve)) |
| WADO-URI | The older one-URL-per-instance web retrieval service ([Part 9](../dicomweb/#wado-uri)) |
| window | A centre and width that map a range of values, such as Hounsfield units, to shades of grey ([Part 7](../pixel-data/#windows)) |
| worklist (MWL) | The list of scheduled procedures a scanner queries with C-FIND, so it does not need patient details typed in ([Part 14](../workflow-integration/)) |
| XDS-I.b | IHE Cross-Enterprise Document Sharing for Imaging: registering and sharing imaging between organisations ([Part 14](../workflow-integration/#ihe-profiles)) |

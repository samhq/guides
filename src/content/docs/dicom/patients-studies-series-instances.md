---
title: "Patients, studies, series and instances"
description: "The four levels every DICOM system organises images by, the UIDs that identify each level, how UIDs are made, and the other identifiers you will meet: patient ID, accession number, study ID."
sidebar:
  order: 4
  label: "4. Patients, studies, series and instances"
---

Every DICOM system, from a scanner to a cloud archive, organises images the same way: in four levels. Learn them once and every query, folder layout and API in DICOM makes sense.

## The four levels

| Level | What it is | Farah's December CT | Identified by |
|---|---|---|---|
| **Patient** | a person | Farah Ahmed | Patient ID (and its issuer) |
| **Study** | one examination, usually one order | the chest CT of 17 December | Study Instance UID |
| **Series** | one set of images made together, in one way | the axial 5 mm slices (cross-sections of the chest, each 5 mm thick) | Series Instance UID |
| **Instance** | one object: an image, a report, a segmentation | slice 25 | SOP Instance UID |

A study can have many series. A CT might produce thin slices, thick slices, and reformatted views, each a series; a segmentation and a measurement report each add a series of their own ([Part 11](../structured-reports-and-segmentations/)). Every instance carries the identifiers of all the levels above it, so any single file says exactly where it belongs.

`hierarchy.py` reads the example files and prints the tree they make:

```bash
python3 hierarchy.py
```

<!-- check-output dir=examples/dicom run="python3 hierarchy.py" -->
```text
Patient RV-1001 Ahmed^Farah
  Study 20260618 RV-A0412  2.25.233331146687671352610489867197038008255
    Series CT 'Axial 5 mm': 48 instances  2.25.259845845017134452962059467440773821876
  Study 20261217 RV-A0957  2.25.88266464440726683633690670789853773094
    Series CT 'Axial 5 mm': 48 instances  2.25.312467729690788573060994048576788511266
  Study 20261217 RV-A0958  2.25.143465380619195418486632099807740373848
    Series CR 'PA': 1 instances  2.25.275574880407748012842335601373926437550
```

The radiograph's series is called `PA`, for posteroanterior: the X-rays pass from the patient's back to the front, the usual chest view. The tree is built only from attributes inside the files, not from folder or file names. That is the rule for any DICOM software: file names mean nothing, and a folder of files from a CD or a download may be in any order.

## UIDs

A **UID** (unique identifier) is a string of numbers separated by dots, at most 64 characters, such as `1.2.840.10008.5.1.4.1.1.2`. UIDs are meant to be **globally unique, forever**: no two images anywhere should ever share a SOP Instance UID.

Uniqueness comes from a **root**: an organisation registers a root (an OID, from ISO's tree of object identifiers) and adds numbers of its own below it. `1.2.840.10008` is DICOM's own root, so a UID that starts with it names something defined by the standard. For example:

| UID | What it names |
|---|---|
| `1.2.840.10008.5.1.4.1.1.2` | CT Image Storage: a **SOP class**, the kind of object ([Part 6](../iods-modules-and-sop-classes/)) |
| `1.2.840.10008.1.2.1` | Explicit VR Little Endian: a **transfer syntax** ([Part 5](../data-elements/#transfer-syntaxes)) |

Without a registered root, a UID can be made from a UUID: `2.25.` followed by the UUID written as one decimal number. All the guide's UIDs are made this way. The standard describes the method in PS3.5, so it needs no registration, and a UUID is random enough that collisions are not a practical worry. The guide's `common.uid()` uses name-based UUIDs, so the same input always gives the same UID; that keeps the examples repeatable, and is not something a real scanner would do.

The UIDs you will meet most:

| UID | Level | Same for |
|---|---|---|
| Study Instance UID | study | every instance in the study |
| Series Instance UID | series | every instance in the series |
| SOP Instance UID | instance | one instance only |
| SOP Class UID | | every instance of the same kind (every CT image) |
| Frame of Reference UID | | images that share a coordinate system, so positions can be compared |

Two rules matter in practice:

- **Never reuse a UID for different content.** A changed image is a new instance with a new SOP Instance UID. A system that "fixes" an image in place and keeps the UID breaks every copy and every reference to it.
- **Never treat a UID as meaningful.** Software must not parse a UID to learn the date or the manufacturer, even when it can.

## The other identifiers

UIDs are for machines. People and older systems use other identifiers, and they are less reliable:

| Identifier | Tag keyword | What it is | Caution |
|---|---|---|---|
| Patient ID | `PatientID` | the hospital's number for the patient: `RV-1001` | unique only within one hospital; add `IssuerOfPatientID` when images cross hospitals |
| Accession Number | `AccessionNumber` | the RIS's number for the order: `RV-A0957` | at most 16 characters; ties images to order and report |
| Study ID | `StudyID` | a short number the scanner shows | not unique; do not rely on it |
| Series Number, Instance Number | `SeriesNumber`, `InstanceNumber` | 1, 2, 3 within a study or series | for sorting and display only; not unique, and not always the order in space |

Instance numbers often follow the order slices were made, but the safe way to put slices in order is their position in space, `ImagePositionPatient` ([Part 7](../pixel-data/#from-slices-to-a-volume)).

## How archives index instances

A PACS keeps a database index of the four levels, with the attributes people search by at each level: patient name and ID; study date, description and accession number; series modality and description; instance number. Queries are made at a level: "find studies for patient RV-1001", "find the series in this study". Both classic DICOM queries ([Part 8](../classic-dicom-networking/)) and DICOMweb ([Part 9](../dicomweb/)) work this way.

Orthanc gives each patient, study, series and instance its own id as well, a hash of its UIDs, such as `e2fb292d-9de5e3ca-...`. These appear in Orthanc's own REST API. They are Orthanc's, not DICOM's: use UIDs for anything that leaves Orthanc.

## When identifiers go wrong

Most real-world DICOM problems are identifier problems:

- **The same patient under two IDs**, because two hospitals each gave her a number, or a scanner had a typo. The images exist but cannot be found together. Worklists ([Part 14](../workflow-integration/)) prevent the typo; a master patient index links the rest, and the HIE guide builds one, from record linkage by hand to a running client registry ([HIE Part 6](../../hie/patient-identity/) to [Part 9](../../hie/the-client-registry/)).
- **Two patients under one ID**, which is worse: one patient's images shown as another's.
- **A UID changed in a copy**, so a report or segmentation no longer points at its images. De-identification must change UIDs consistently for this reason ([Part 13](../de-identification/)).
- **A UID reused**, so two different images claim to be the same instance, and an archive keeps one and silently drops the other.

## Things to try

1. Print each CT's `FrameOfReferenceUID` (`pydicom.dcmread("data/ct-2026-06/CT001.dcm").FrameOfReferenceUID`, and the same for December). Do the June and December CTs share one? Should they?

   <details><summary>What you should see</summary>

   No, they differ. They should: a frame of reference is the coordinate system of one acquisition, and Farah lay on the table differently six months apart. Software that compares the two must register them, not assume a millimetre means the same place.

   </details>

2. Copy one CT file to a scratch folder, change its `PatientID` to `RV-9999` with pydicom, save it into `data/ct-2026-12/`, and run `hierarchy.py`. Run `generate.py` afterwards to put things back.

   <details><summary>What you should see</summary>

   The tree shows a second patient, RV-9999, with one study holding one instance, and that study has the same Study Instance UID as Farah's December study (and the instance the same SOP Instance UID as one of hers). One UID, two patients: an archive would either reject it or file it under one of them, mixing the records. This is the identifier error [When identifiers go wrong](#when-identifiers-go-wrong) describes.

   </details>

3. Find the SOP Class UID of the radiograph and its name: `pydicom.dcmread("data/cr-2026-12/CR001.dcm").SOPClassUID.name`.

   <details><summary>What you should see</summary>

   `1.2.840.10008.5.1.4.1.1.1`, Computed Radiography Image Storage.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

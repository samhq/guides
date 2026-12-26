---
title: "IODs, modules and SOP classes"
description: "How the standard says what each kind of object must contain: information object definitions, modules, attribute types and conditions, SOP classes; how to read PS3.3; and how to read a vendor's conformance statement."
sidebar:
  order: 6
  label: "6. IODs, modules and SOP classes"
---

[Part 5](../data-elements/) showed how attributes are written. This part shows how the standard says **which** attributes a CT image, an MR image or a report must have. It is the part of DICOM that looks most bureaucratic, and the one you need to read the standard itself.

## Information object definitions

An **information object definition** (IOD) describes one kind of object: a CT image, an MR image, a radiograph, a segmentation, a structured report. PS3.3 has a few hundred of them. Each IOD lists the **information entities** it involves (patient, study, series, equipment, frame of reference, image) and, for each, the **modules** an object must or may include.

Here is the shape of the **CT Image IOD** (PS3.3 section A.3), shortened:

| Information entity | Module | Usage |
|---|---|---|
| Patient | Patient | M |
| Study | General Study | M |
| | Patient Study | U |
| Series | General Series | M |
| Frame of Reference | Frame of Reference | M |
| Equipment | General Equipment | M |
| Image | General Image | M |
| | Image Plane | M |
| | Image Pixel | M |
| | Contrast/Bolus | C: required if contrast was used |
| | CT Image | M |
| | SOP Common | M |

**M** is mandatory, **U** user option (may be included), and **C** conditional: required when the condition holds. A chest CT without contrast leaves out Contrast/Bolus; one with contrast must include it.

## Modules and attribute types

A **module** is a named group of attributes, defined once and reused by many IODs. The Patient module appears in nearly every IOD; the Image Pixel module in every image IOD. Each attribute in a module has a **type**:

| Type | Meaning |
|---|---|
| **1** | must be present, with a value |
| **1C** | like 1, when a condition holds |
| **2** | must be present; may be empty when the value is unknown |
| **2C** | like 2, when a condition holds |
| **3** | optional |

Type 2 is the one that surprises people. `PatientName` is type 2: a CT image must have the attribute, but it may be empty, for an unconscious patient brought in with no name, for example. An empty value says "unknown"; a missing attribute says "this file is broken".

Modules also add rules beyond presence: the values a code string may take (`PhotometricInterpretation` must be one of a defined list), or relationships (in a CT image, `SamplesPerPixel` must be 1). The CT Image module, for instance, requires `RescaleIntercept` and `RescaleSlope`, which turn stored values into Hounsfield units. That is why [Part 3](../your-first-dicom-file/)'s script failed on the radiograph: the CR Image IOD has no such requirement, and the radiograph has no rescale attributes.

## Check a file against the IOD

`iod_check.py` knows a few attributes from each module of the CT Image IOD, with their types, and checks a file. From `examples/dicom`:

```bash
python3 iod_check.py
```

<!-- check-output dir=examples/dicom run="python3 iod_check.py" -->
```text
CT Image Storage (1.2.840.10008.5.1.4.1.1.2)

Patient (C.7.1.1)
   type 2   PatientName                  ok       'Ahmed^Farah'
   type 2   PatientID                    ok       'RV-1001'
   ...
Image Plane (C.7.6.2)
   type 1   PixelSpacing                 ok       [1.4, 1.4]
   type 1   ImageOrientationPatient      ok       [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]
   type 1   ImagePositionPatient         ok       [-178.5, -178.5, 2.5]
   type 2   SliceThickness               ok       '5.0'
...
CT Image (C.8.2.1)
   type 1   ImageType                    ok       ['ORIGINAL', 'PRIMARY', 'AXIAL']
   type 1   RescaleIntercept             ok       '-1024.0'
   type 1   RescaleSlope                 ok       '1.0'
   type 2   KVP                          ok       '120.0'
   type 2   AcquisitionNumber            ok       '1'
...
0 problems

The same file, without ImageOrientationPatient and with an empty PatientName:
1 problems: ImageOrientationPatient (type 1): MISSING
```

With no file named, it checks slice 25 of the December CT, then a broken copy of it. The broken copy has two changes, and only one is a problem: an empty type 2 attribute is allowed; a missing type 1 attribute is not. A viewer given that file could not tell which way the slice faces.

This check knows a few dozen attributes. A real validator knows every module, condition and value rule in PS3.3. The best known is **dciodvfy**, from David Clunie's free dicom3tools; run it on files from any new system before you trust them.

## SOP classes

A **SOP class** (Service-Object Pair class) is an IOD paired with a service: "store a CT image", "find studies", "store a structured report". It has a UID, and every instance carries its SOP Class UID, which tells software what kind of object it is.

| SOP class | UID |
|---|---|
| CT Image Storage | `1.2.840.10008.5.1.4.1.1.2` |
| Enhanced CT Image Storage (multi-frame) | `1.2.840.10008.5.1.4.1.1.2.1` |
| MR Image Storage | `1.2.840.10008.5.1.4.1.1.4` |
| Computed Radiography Image Storage | `1.2.840.10008.5.1.4.1.1.1` |
| Digital X-Ray Image Storage, For Presentation | `1.2.840.10008.5.1.4.1.1.1.1` |
| Ultrasound Image Storage | `1.2.840.10008.5.1.4.1.1.6.1` |
| Segmentation Storage | `1.2.840.10008.5.1.4.1.1.66.4` |
| Label Map Segmentation Storage | `1.2.840.10008.5.1.4.1.1.66.7` |
| Comprehensive 3D SR Storage | `1.2.840.10008.5.1.4.1.1.88.34` |
| Study Root Query/Retrieve – FIND | `1.2.840.10008.5.1.4.1.2.2.1` |
| Verification (C-ECHO) | `1.2.840.10008.1.1` |

The first group are **storage** SOP classes: kinds of object. The last two are **service** SOP classes, which name operations; [Part 8](../classic-dicom-networking/) uses them. Two systems can exchange an object only if both support its SOP class. A PACS that does not know Segmentation Storage may refuse a segmentation, or store it without being able to show it.

## Roles: SCU and SCP

Each service has two roles. The **service class user** (SCU) asks; the **service class provider** (SCP) answers. A scanner is a Storage SCU; the PACS is a Storage SCP. In a C-FIND, a viewer is the SCU, the PACS the SCP. One system usually plays several roles. You will see "SCU" and "SCP" in every conformance statement and in the names of tools: `storescu`, `findscu`.

## Conformance statements

Every DICOM product must publish a **conformance statement** (PS3.2 gives the format). It is the first thing to read when connecting two systems. It tells you:

- which **SOP classes** the product supports, and in which **roles** (it can store CT images as an SCP; it can query as an SCU);
- which **transfer syntaxes** it accepts and proposes for each;
- its **AE title**, ports and network behaviour;
- which **attributes** it writes and reads, including private ones;
- which character sets, security profiles and IHE profiles it supports.

When two systems will not talk, the answer is nearly always in the two conformance statements: a SOP class one side does not support, a transfer syntax neither shares, or a required attribute one side leaves empty. Orthanc's own conformance statement is in its documentation.

## Things to try

1. Open PS3.3 section A.3 (the CT Image IOD) at [dicomstandard.org](https://www.dicomstandard.org/current) and find a module the example files leave out. Is it mandatory, conditional, or a user option?

   <details><summary>What you should see</summary>

   For example the **Contrast/Bolus** module: conditional (C), required if contrast was given. The study is without contrast, so leaving it out is correct. Others, such as Device or Specimen, are user options (U).

   </details>

2. Add `ContentDate` and `ContentTime` (type 2C) to `iod_check.py`. What is their condition? Undo the change with `git checkout examples/dicom/iod_check.py` afterwards.

   <details><summary>What you should see</summary>

   In the General Image module they are required if the image is part of a series in which the images are temporally related, and may be present otherwise. A type 2C attribute, when its condition holds, must be present but may be empty.

   </details>

3. Run `python3 iod_check.py data/cr-2026-12/CR001.dcm`. Which problems are real, and which come from checking a radiograph against the CT IOD?

   <details><summary>What you should see</summary>

   It reports 10, and stops there (the broken copy is shown only for the example CT): frame of reference, position reference indicator, pixel spacing, image orientation and position, slice thickness, rescale, KVP and acquisition number. None is a real fault: a radiograph is a different IOD (CR Image), without a frame of reference, slices or rescale. A check is only as right as the IOD it checks against, which is why the SOP Class UID comes first.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.3 (IODs and modules), PS3.4 (SOP classes), Supplement 243 (label map segmentation); its SOP Class UID rechecked in PS3.6 2026e on 26 December 2026.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

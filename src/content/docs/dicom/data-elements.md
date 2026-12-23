---
title: "Data elements"
description: "Tags, value representations, value multiplicity, sequences, private elements, character sets, the file meta information, and transfer syntaxes: how a DICOM dataset is built, and how its bytes are written."
sidebar:
  order: 5
  label: "5. Data elements"
---

A DICOM dataset is a list of **data elements**. Each has four parts:

| Part | Example | What it is |
|---|---|---|
| **Tag** | `(0010,0010)` | which attribute: a group number and an element number, in hexadecimal |
| **VR** | `PN` | the value representation: what kind of value |
| **VM** | `1` | the value multiplicity: how many values |
| **Value** | `Ahmed^Farah` | the value itself |

The standard's data dictionary, PS3.6, lists every tag with its name, keyword, VR and VM. pydicom carries a copy, which is how it knows that `PatientName` is `(0010,0010)`.

## Look at some

`explore.py` prints a few elements of a CT slice:

```bash
python3 explore.py
```

```text
1. A few data elements
   (0010,0010)  PN  VM=1  PatientName       Ahmed^Farah
   (0010,0030)  DA  VM=1  PatientBirthDate  19610314
   (0020,000D)  UI  VM=1  StudyInstanceUID  2.25.88266464440726683633690670789853773094
   (0018,0050)  DS  VM=1  SliceThickness    5.0
   (0008,0008)  CS  VM=3  ImageType         ['ORIGINAL', 'PRIMARY', 'AXIAL']
   (0028,0030)  DS  VM=2  PixelSpacing      [1.4, 1.4]
   (0028,0010)  US  VM=1  Rows              256
   (0028,1050)  DS  VM=2  WindowCenter      [40.0, -600.0]
```

Tags are grouped by subject: group `0008` holds general study and series information, `0010` the patient, `0018` acquisition settings, `0020` identifiers and positions, `0028` how to read the pixels, and `7FE0` the pixel data itself.

## Value representations

The VR says what kind of value an element holds, and how long it may be. These are the ones you will meet most:

| VR | Name | Example | Rule |
|---|---|---|---|
| `PN` | Person Name | `Ahmed^Farah` | parts separated by `^` |
| `DA` | Date | `20261217` | `YYYYMMDD` |
| `TM` | Time | `093000` | `HHMMSS.FFFFFF`, later parts optional |
| `UI` | Unique Identifier | `2.25.8826...` | digits and dots, up to 64 characters |
| `CS` | Code String | `CT`, `ORIGINAL` | upper case, up to 16 characters |
| `LO` | Long String | `CT CHEST WITHOUT CONTRAST` | up to 64 characters |
| `SH` | Short String | `RV-A0957` | up to 16 characters |
| `DS` | Decimal String | `1.4` | a number written as text, up to 16 characters |
| `IS` | Integer String | `25` | an integer written as text |
| `US`, `SS`, `UL`, `SL` | unsigned and signed binary integers | `256` | 16 or 32 bits |
| `FL`, `FD` | binary floats | | 32 or 64 bits |
| `OB`, `OW` | other byte, other word | pixel data | raw bytes |
| `SQ` | Sequence | | a list of nested datasets |

Two oddities catch everyone out. Numbers like `SliceThickness` are often **text** (`DS`), so `"5.0"` in the file; pydicom converts them for you. And string values are **padded with a space** to an even length, which some tools leave on the value.

## Value multiplicity

An element can hold several values, separated by `\` in the file. `ImageType` has three (`ORIGINAL\PRIMARY\AXIAL`), `PixelSpacing` two (row spacing, then column spacing), and `WindowCenter` here two, for two suggested windows. PS3.6 gives each element's allowed multiplicity, such as `1`, `2`, `1-n`.

## Sequences

A **sequence** (VR `SQ`) holds a list of **items**, each a dataset of its own, which can hold sequences in turn. Sequences are how DICOM nests structured information: codes, references to other images, and the whole content of a structured report. `explore.py` adds a procedure code to the slice:

```python
code = Dataset()
code.CodeValue = "24627-2"
code.CodingSchemeDesignator = "LN"
code.CodeMeaning = "CT Chest"
ds.ProcedureCodeSequence = [code]
```

```text
3. A sequence
   (0008,1032)  SQ  ProcedureCodeSequence with 1 item:
      (0008,0100)  SH  CodeValue              24627-2
      (0008,0102)  SH  CodingSchemeDesignator LN
      (0008,0104)  LO  CodeMeaning            CT Chest
```

This three-part code (value, scheme, meaning) appears all over DICOM. `LN` is LOINC, `SCT` SNOMED CT, and `DCM` DICOM's own codes. It is the same idea as a FHIR `Coding`, older and with different names.

## Private elements

Manufacturers often need attributes the standard does not have. DICOM gives them **private elements**: tags with an **odd group number**. To keep two makers from clashing, each reserves a block of element numbers with a **private creator** string. The example files have one, as many scanners do:

```text
4. Private elements
   (0011,0010)  LO  Private Creator                          RIVERSIDE CLINIC
   (0011,1001)  LO  Private tag data                         Operator: Rahim Uddin
   (0011,1002)  DS  Private tag data                         3.2
   Found by creator, not by number: Operator: Rahim Uddin
```

`(0011,0010)` says "block `10` of group `0011` belongs to RIVERSIDE CLINIC", so its elements are `(0011,10xx)`. Another file might put the same creator's block at `(0011,1100)`; software should find private elements by their creator, as pydicom's `private_block` does, never by fixed number.

Private elements are a de-identification hazard: here, one holds the name of the radiographer who ran the scan. [Part 13](../de-identification/) removes them.

## Character sets

`SpecificCharacterSet` `(0008,0005)` says how text is encoded. The default is plain ASCII; the example files use `ISO_IR 192`, which is UTF-8, so names in any script work. Older systems use other values (`ISO_IR 100` for Latin-1, ISO 2022 escape sequences for Japanese and others). A system that ignores this attribute shows names with accents or non-Latin characters as garbage.

## The file meta information

A DICOM file starts with a 128-byte preamble, `DICM`, and then the **file meta information**: group `0002`, always encoded the same way, so any reader can find out how to read the rest.

```text
2. File meta information
   (0002,0000)  UL  FileMetaInformationGroupLength 186
   (0002,0001)  OB  FileMetaInformationVersion   b'\x00\x01'
   (0002,0002)  UI  MediaStorageSOPClassUID      1.2.840.10008.5.1.4.1.1.2
   (0002,0003)  UI  MediaStorageSOPInstanceUID   2.25.224958817776770992846266322607706216790
   (0002,0010)  UI  TransferSyntaxUID            1.2.840.10008.1.2.1
   (0002,0012)  UI  ImplementationClassUID       1.2.826.0.1.3680043.8.498.1
   (0002,0013)  SH  ImplementationVersionName    PYDICOM 3.0.2
```

The most important line is the **Transfer Syntax UID**. File meta information exists only in files: over the network, the transfer syntax is agreed when the connection is set up ([Part 8](../classic-dicom-networking/)).

## Transfer syntaxes

A **transfer syntax** says how the dataset is turned into bytes. It fixes three things:

- **Explicit or implicit VR**: whether each element's VR is written in the file, or left for the reader to look up in the dictionary;
- **Byte order**: little endian, nearly always; big endian is retired;
- **Pixel compression**: none, or one of several lossless or lossy methods.

The common ones:

| Transfer syntax | UID | Pixels |
|---|---|---|
| Implicit VR Little Endian | `1.2.840.10008.1.2` | uncompressed; every DICOM system must support it |
| Explicit VR Little Endian | `1.2.840.10008.1.2.1` | uncompressed; the usual default |
| RLE Lossless | `1.2.840.10008.1.2.5` | run-length encoding, lossless |
| JPEG Baseline | `1.2.840.10008.1.2.4.50` | lossy, 8-bit |
| JPEG Lossless | `1.2.840.10008.1.2.4.70` | lossless |
| JPEG-LS Lossless | `1.2.840.10008.1.2.4.80` | lossless, fast and effective |
| JPEG 2000 Lossless | `1.2.840.10008.1.2.4.90` | lossless; common in archives |
| High-Throughput JPEG 2000 | `1.2.840.10008.1.2.4.201` and `.202`, `.203` | newer and much faster; growing in DICOMweb |

`explore.py` writes the same slice three ways, reads each back, and compares the pixels:

```text
5. Transfer syntaxes
   Explicit VR Little Endian  1.2.840.10008.1.2.1   132516 bytes  pixels identical: True
   RLE Lossless               1.2.840.10008.1.2.5    71760 bytes  pixels identical: True
   JPEG-LS Lossless           1.2.840.10008.1.2.4.80    52548 bytes  pixels identical: True
```

JPEG-LS halves the file and more, without losing a single value. Real CT images compress less than this synthetic one, because real anatomy has more detail, but two to three times is typical for lossless compression of CT.

Lossy compression is smaller still, and is used for some purposes (sharing, mammography priors, ultrasound clips). Whether it is acceptable for diagnosis depends on the kind of image and local rules, and an image that was ever compressed lossily must say so: `LossyImageCompression` is set to `01` and stays set in every copy.

## Try it

1. Read `data/ct-2026-12/CT025.dcm` with `pydicom.dcmread` and set `ds.PatientName = "Ahmed^Farah^^Mrs"`. What does `ds.PatientName.family_name` give? `ds.PatientName.name_prefix`?
2. Look up `(0018,0060)` in PS3.6 (or with `pydicom.datadict.keyword_for_tag(0x00180060)`). Does the example file have it? Would a real CT?
3. Save a copy of a slice in Implicit VR Little Endian: set `ds.file_meta.TransferSyntaxUID = pydicom.uid.ImplicitVRLittleEndian`, then `ds.save_as(path)`. Compare its size with the explicit one. Why is it a little smaller?

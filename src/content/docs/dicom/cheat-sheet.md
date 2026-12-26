---
title: "Cheat sheet"
description: "Cheat sheet for the DICOM guide: the hierarchy and UIDs, common tags, VRs, transfer syntaxes, SOP classes, DIMSE services and status codes, DICOMweb requests, pydicom and pynetdicom snippets, de-identification actions, and the example's commands."
sidebar:
  order: 18
  label: "Cheat sheet"
---

Written against the DICOM standard's 2026c edition, with the de-identification codes (CID 7050) and the newer transfer syntax UIDs rechecked against 2026e, and the tool versions on the [sources](../sources/) page, in December 2026.

## The hierarchy

| Level | Identified by | Example attributes |
|---|---|---|
| Patient | Patient ID (0010,0020), with its issuer | PatientName, PatientBirthDate, PatientSex |
| Study | Study Instance UID (0020,000D) | StudyDate, AccessionNumber, StudyDescription |
| Series | Series Instance UID (0020,000E) | Modality, SeriesNumber, SeriesDescription |
| Instance | SOP Instance UID (0008,0018) | SOPClassUID, InstanceNumber |

UIDs: digits and dots, at most 64 characters, globally unique. Make your own as `2.25.` followed by a UUID as a decimal integer. A changed object needs a new UID.

## Common tags

| Tag | Keyword | VR |
|---|---|---|
| (0008,0016) | SOPClassUID | UI |
| (0008,0018) | SOPInstanceUID | UI |
| (0008,0020) | StudyDate | DA |
| (0008,0050) | AccessionNumber | SH |
| (0008,0060) | Modality | CS |
| (0008,103E) | SeriesDescription | LO |
| (0010,0010) | PatientName | PN |
| (0010,0020) | PatientID | LO |
| (0018,0050) | SliceThickness | DS |
| (0020,000D) | StudyInstanceUID | UI |
| (0020,000E) | SeriesInstanceUID | UI |
| (0020,0013) | InstanceNumber | IS |
| (0020,0032) | ImagePositionPatient | DS, 3 values |
| (0020,0037) | ImageOrientationPatient | DS, 6 values |
| (0020,0052) | FrameOfReferenceUID | UI |
| (0028,0010), (0028,0011) | Rows, Columns | US |
| (0028,0030) | PixelSpacing | DS, 2 values (row, column) |
| (0028,0100) | BitsAllocated | US |
| (0028,1050), (0028,1051) | WindowCenter, WindowWidth | DS |
| (0028,1052), (0028,1053) | RescaleIntercept, RescaleSlope | DS |
| (7FE0,0010) | PixelData | OB or OW |

Odd group numbers are private: find the block by its creator (gggg,0010–00FF), never by a fixed tag.

## Value representations

| VR | Holds | | VR | Holds |
|---|---|---|---|---|
| AE | AE title, 16 chars | | LO | long string, 64 chars |
| AS | age, `065Y` | | PN | person name, `Family^Given^Middle^Prefix^Suffix` |
| CS | code string, 16 chars | | SH | short string, 16 chars |
| DA | date, `YYYYMMDD` | | SQ | sequence of items |
| DS | decimal as text | | TM | time, `HHMMSS.FFFFFF` |
| DT | date and time | | UI | UID |
| IS | integer as text | | UL, US | unsigned 32, 16-bit integer |
| OB, OW | bytes, words | | UN | unknown |

## Transfer syntaxes

| UID | Name | Compression |
|---|---|---|
| 1.2.840.10008.1.2 | Implicit VR Little Endian | none (the default for networking) |
| 1.2.840.10008.1.2.1 | Explicit VR Little Endian | none |
| 1.2.840.10008.1.2.5 | RLE Lossless | lossless |
| 1.2.840.10008.1.2.4.80 | JPEG-LS Lossless | lossless |
| 1.2.840.10008.1.2.4.90 | JPEG 2000 (lossless only) | lossless |
| 1.2.840.10008.1.2.4.50 | JPEG Baseline | lossy |
| 1.2.840.10008.1.2.4.201 | HTJ2K Lossless | lossless |

## SOP classes in this guide

| UID | Name |
|---|---|
| 1.2.840.10008.1.1 | Verification (C-ECHO) |
| 1.2.840.10008.5.1.4.1.1.2 | CT Image Storage |
| 1.2.840.10008.5.1.4.1.1.1 | Computed Radiography Image Storage |
| 1.2.840.10008.5.1.4.1.1.66.4 | Segmentation Storage |
| 1.2.840.10008.5.1.4.1.1.88.34 | Comprehensive 3D SR Storage |
| 1.2.840.10008.5.1.4.1.2.1.1 / .2 / .3 | Patient Root Query/Retrieve: FIND / MOVE / GET |
| 1.2.840.10008.5.1.4.1.2.2.1 / .2 / .3 | Study Root Query/Retrieve: FIND / MOVE / GET |
| 1.2.840.10008.5.1.4.31 | Modality Worklist Information Model: FIND |
| 1.2.840.10008.3.1.2.3.3 | Modality Performed Procedure Step |

## DIMSE services

| Service | Does |
|---|---|
| C-ECHO | "are you there?" |
| C-STORE | send an instance |
| C-FIND | query; matching keys and return keys in one dataset |
| C-MOVE | ask an archive to send instances to an AE title, on a new association |
| C-GET | retrieve instances on the same association |
| N-CREATE, N-SET | create and update an object held by the other side (MPPS) |
| N-ACTION, N-EVENT-REPORT | ask the other side to act, and its report back later (storage commitment) |
| C-CANCEL | stop a C-FIND, C-MOVE or C-GET half-way |

Status codes: `0x0000` success; `0xFF00` pending (a C-FIND match, or a C-MOVE or C-GET progress report); `0xFF01` pending, C-FIND only (a match with optional keys the SCP does not support); `0xFE00` cancelled; `0xB000`-range warnings; `0xA700` out of resources; `0xA702` unable to perform sub-operations (C-MOVE, C-GET); `0xA801` move destination unknown (C-MOVE: the archive does not know the AE title to send to); `0xA900` dataset does not match SOP class; `0xC000`-range failures.

## DICOMweb

| Request | Service |
|---|---|
| `POST {root}/studies` (multipart/related; type="application/dicom") | STOW-RS: store |
| `GET {root}/studies?PatientID=RV-1001&StudyDate=20260101-` | QIDO-RS: search studies |
| `GET {root}/studies/{study}/series?Modality=CT` | QIDO-RS: series in a study |
| `GET {root}/studies/{study}/series/{series}/instances` | QIDO-RS: instances |
| `GET {root}/studies/{study}/series/{series}/metadata` | WADO-RS: metadata, DICOM JSON with BulkDataURIs |
| `GET {root}/studies/{study}/series/{series}/instances/{instance}` | WADO-RS: the instance (Accept: multipart/related; type="application/dicom") |
| `GET .../instances/{instance}/frames/1` | WADO-RS: raw pixels of a frame (name a transfer syntax in Accept) |
| `GET .../instances/{instance}/rendered?window=-600,1500,linear` | WADO-RS: a JPEG or PNG |

QIDO-RS options: `includefield=00081030` (or `all`), `limit`, `offset`, `fuzzymatching=true`. DICOM JSON: `{"00100010": {"vr": "PN", "Value": [{"Alphabetic": "Ahmed^Farah"}]}}`.

## pydicom

```python
import pydicom
ds = pydicom.dcmread("CT001.dcm")                   # force=True reads some non-standard files (Part 17)
ds.PatientName, ds[0x0010, 0x0020].value            # by keyword, by tag
hu = ds.pixel_array * ds.RescaleSlope + ds.RescaleIntercept
for item in ds.get("ProcedureCodeSequence", []): print(item.CodeValue)   # absent in the example CTs; explore.py adds one
block = ds.private_block(0x0011, "RIVERSIDE CLINIC")
ds.save_as("out.dcm")
```

## pynetdicom

```python
from pynetdicom import AE
from pynetdicom.sop_class import Verification, CTImageStorage, StudyRootQueryRetrieveInformationModelFind
ae = AE(ae_title="LEARNER")
ae.add_requested_context(Verification)
assoc = ae.associate("localhost", 4242, ae_title="ORTHANC")
if assoc.is_established:
    status = assoc.send_c_echo()
    assoc.release()
```

## De-identification actions (PS3.15 Annex E)

| Code | Action |
|---|---|
| D | replace with a dummy value |
| Z | replace with an empty or dummy value |
| X | remove |
| K | keep |
| C | clean (keep, removing identifying content) |
| U | replace a UID, consistently |

Profile: 113100. Options: 113101 clean pixel data, 113102 clean recognizable visual features, 113103 clean graphics, 113104 clean structured content, 113105 clean descriptors, 113106 full dates, 113107 modified dates, 113108 patient characteristics, 113109 device identity, 113110 UIDs, 113111 safe private, 113112 institution identity. `deidentify.py` records 113100, 113104, 113107 and 113108, and 113101 when it masks burned-in text ([Part 13](../de-identification/)).

## Orthanc

| Address | |
|---|---|
| `http://localhost:8042/ui/app/` | Orthanc Explorer 2 |
| `http://localhost:8042/ohif/` | OHIF viewer |
| `http://localhost:8042/dicom-web/` | DICOMweb root |
| port 4242, AE title `ORTHANC` | classic DICOM |
| `POST /tools/find`, `DELETE /patients/{id}` | REST: find, delete |
| `POST /worklists/create`, `GET /worklists/` | worklists |
| `GET /changes` | what was stored, in order |

## The example's commands

```bash
docker compose -f examples/dicom/docker-compose.yml up -d     # or: workbench, --profile dicom
cd examples/dicom
python3 generate.py          # Part 3: 97 synthetic files
python3 first_file.py        # Part 3
python3 hierarchy.py         # Part 4
python3 explore.py           # Part 5
python3 iod_check.py         # Part 6
python3 pixels.py            # Part 7
python3 dimse.py             # Part 8
python3 dicomweb_lab.py      # Part 9
python3 viewer.py            # Part 10
python3 reports.py           # Part 11
python3 fhir_imaging.py      # Part 12
python3 deidentify.py --demo-key   # Part 13; python3 -m unittest test_deidentify; python3 annex_e1.py
python3 worklist.py          # Part 14
python3 tls.py               # Part 15
python3 run.py               # Part 16: every check
```

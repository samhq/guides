---
title: "DICOMweb"
description: "DICOM over HTTP: STOW-RS to store, QIDO-RS to search, WADO-RS to retrieve instances, metadata, frames and rendered pictures, and the DICOM JSON model. With curl and Python against Orthanc."
sidebar:
  order: 9
  label: "9. DICOMweb"
---

**DICOMweb** is DICOM's set of HTTP services, defined in PS3.18. It does what classic networking does, with URLs, ordinary HTTP methods and JSON instead of associations and AE titles, so any language with an HTTP client can use it, through firewalls and proxies, with web authentication. Web viewers, cloud archives and AI platforms use it, and it is the part of DICOM most new software meets first.

## The services

| Service | Method | Does | Classic equivalent |
|---|---|---|---|
| **STOW-RS** | `POST` | store instances | C-STORE |
| **QIDO-RS** | `GET` | search for studies, series, instances | C-FIND |
| **WADO-RS** | `GET` | retrieve instances, metadata, frames, bulk data, rendered pictures | C-MOVE, C-GET |
| **UPS-RS** | various | worklist items (unified procedure steps) | modality worklist, MPPS |

The paths follow the hierarchy from [Part 4](../patients-studies-series-instances/):

```text
{root}/studies
{root}/studies/{StudyInstanceUID}/series
{root}/studies/{study}/series/{SeriesInstanceUID}/instances
{root}/studies/{study}/series/{series}/instances/{SOPInstanceUID}
           .../metadata     .../frames/1     .../rendered
```

Orthanc's DICOMweb root is `http://localhost:8042/dicom-web`.

## Run the lab

`dicomweb_lab.py` stores the December CT, then searches and retrieves in every way:

```bash
python3 dicomweb_lab.py
```

```text
1. STOW-RS: 48 instances sent, 48 stored, 0 failed
2. QIDO-RS: GET /studies?PatientID=RV-1001 -> 200, 3 studies
     20260618  RV-A0412  CT CHEST WITHOUT CONTRAST
     20261217  RV-A0957  CT CHEST WITHOUT CONTRAST
     20261217  RV-A0958  XR CHEST PA
   One study in DICOM JSON, three of its attributes:
     {"00080020": {"Value": ["20261217"], "vr": "DA"}, "00100010": {"Value": [{"Alphabetic": "Ahmed^Farah"}], "vr": "PN"}, "0020000D": {"Value": ["2.25.88266464440726683633690670789853773094"], "vr": "UI"}}
3. QIDO-RS: 1 series; 48 instances in the CT series
4. WADO-RS metadata: 59 attributes; pixel data given as ['BulkDataURI', 'vr']
5. WADO-RS frames: frame 1 is 131072 bytes (256 x 256 x 2 = 131072)
6. WADO-RS rendered: 200, image/png, 30736 bytes -> out/rendered.png
7. WADO-RS instance: CT Image Storage, Ahmed^Farah, instance 27
```

It uses the **dicomweb-client** library for most calls and plain `requests` where it helps to see the request itself.

## STOW-RS: store

```python
client = DICOMwebClient(url="http://localhost:8042/dicom-web")
response = client.store_instances([pydicom.dcmread(f) for f in files])
```

One `POST {root}/studies` with a `multipart/related` body: one part per DICOM file, each `application/dicom`. The answer is a DICOM JSON dataset listing what was stored (`ReferencedSOPSequence`) and what failed, and why (`FailedSOPSequence`). There is no association and no AE title: who may store is decided by the server's ordinary HTTP authentication ([Part 15](../security/)).

## QIDO-RS: search

QIDO-RS is a `GET` with the matching keys as query parameters, by keyword or tag:

```bash
curl -s "http://localhost:8042/dicom-web/studies?PatientID=RV-1001&StudyDate=20261217&ModalitiesInStudy=CT" \
  -H "Accept: application/dicom+json" | python3 -m json.tool
```

```json
[
    {
        "00080020": { "vr": "DA", "Value": ["20261217"] },
        "00080050": { "vr": "SH", "Value": ["RV-A0957"] },
        "00080061": { "vr": "CS", "Value": ["CT", "SEG", "SR"] },
        "00100010": { "vr": "PN", "Value": [{ "Alphabetic": "Ahmed^Farah" }] },
        "0020000D": { "vr": "UI", "Value": ["2.25.88266464440726683633690670789853773094"] },
        "...": "..."
    }
]
```

(Shortened. After [Part 11](../structured-reports-and-segmentations/), the study also has SEG and SR series, as here.) The same matching rules as C-FIND apply: wildcards, date ranges, lists of UIDs. More parameters:

| Parameter | Does |
|---|---|
| `includefield=StudyDescription` or `includefield=all` | return more attributes than the default set |
| `limit=25`, `offset=50` | page through results |
| `fuzzymatching=true` | approximate name matching, if the server supports it |

Then go down a level: `GET {root}/studies/{study}/series`, then `.../series/{series}/instances`.

## The DICOM JSON model

DICOMweb uses a JSON form of the dataset, defined in PS3.18 annex F. Every attribute is keyed by its tag, as eight hexadecimal digits, and holds its VR and a `Value` array (always an array, even for one value):

```json
"00080020": { "vr": "DA", "Value": ["20261217"] }
```

A few VRs have their own shapes:

| VR | JSON |
|---|---|
| `PN` | an object per name: `{"Alphabetic": "Ahmed^Farah"}`, and optionally `Ideographic` and `Phonetic` |
| `SQ` | an array of datasets, each in the same form |
| `OB`, `OW` and other bulk data | `InlineBinary` (Base64), or a `BulkDataURI` to fetch it from |
| numbers in `DS`, `IS` | JSON numbers |

An attribute with no value has no `Value` key at all. Keys are tags, not keywords, so code reading DICOM JSON needs the dictionary: pydicom converts both ways with `Dataset.from_json()` and `to_json_dict()`.

## WADO-RS: retrieve

WADO-RS retrieves at any level, in several forms, chosen with the URL and the `Accept` header:

| Request | Gives |
|---|---|
| `GET .../instances/{sop}` with `Accept: multipart/related; type="application/dicom"` | the whole DICOM file |
| `GET .../series/{series}` | every instance in the series, as one multipart response |
| `GET .../metadata` with `Accept: application/dicom+json` | every attribute except bulk data, as DICOM JSON |
| `GET .../frames/1` with `Accept: multipart/related; type="application/octet-stream"` | the raw pixels of frame 1 |
| `GET .../rendered` with `Accept: image/png` or `image/jpeg` | a picture a browser can show, windowed by the server |

**Metadata** is how a viewer learns about a series without downloading pixels. In the metadata, the pixel data is a `BulkDataURI`, a link to fetch it from, not the pixels themselves.

**Frames** give just the pixels, in a transfer syntax the client asks for in the `Accept` header. Ask for uncompressed data, or for `transfer-syntax=*` to take whatever the server has. Orthanc refuses a frames request with a bare `Accept: */*`, which is dicomweb-client's default, so the lab names a transfer syntax:

```python
frames = client.retrieve_instance_frames(study_uid, series_uid, instance_uid, frame_numbers=[1],
                                         media_types=(("application/octet-stream", "1.2.840.10008.1.2.1"),))
```

**Rendered** gives a ready-made picture, with an optional window: `?window=-600,1500,linear` asks for the lung window. Open `out/rendered.png`: it is the slice through the nodule. Rendered images are for thumbnails and simple web pages, not diagnosis: they are 8-bit and may be compressed.

## WADO-URI

An older, simpler web service, still common: one URL per instance with query parameters, `GET {wado}?requestType=WADO&studyUID=...&seriesUID=...&objectUID=...&contentType=image/jpeg`. Orthanc serves it at `/wado`. New software should use WADO-RS.

## DICOMweb or classic networking?

Both remain. Inside a hospital, scanners and PACS mostly speak classic DICOM, and will for years. DICOMweb is the better choice for anything new that is not a scanner: web viewers, cloud archives, scripts, AI pipelines, exchanges between organisations. Most current archives, Orthanc included, speak both, so a study stored with C-STORE can be fetched with WADO-RS, as the lab shows: the June CT went in with C-STORE in Part 8 and comes out with QIDO-RS here.

## Try it

1. With `curl`, find the series of the June study, then fetch the metadata of one instance. Which attribute gives the slice's position?
2. Fetch `.../rendered` for the radiograph. Can you read the burned-in name in the picture?
3. Ask QIDO-RS for studies with `StudyDate=20260101-20261231&includefield=NumberOfStudyRelatedInstances`. How many instances does each study have now?

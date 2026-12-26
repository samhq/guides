# DICOM examples

The code for the [DICOM guide](https://healthdataguides.com/dicom/). Every image is synthetic,
made by `generate.py`: there is no real patient anywhere in these examples.

| File | Part | What it does |
|---|---|---|
| `generate.py` | 3 | writes three studies for an imaginary patient to `data/`: two chest CTs six months apart, and a radiograph with her name burned in |
| `first_file.py` | 3 | opens a file, reads data elements, saves a PNG |
| `hierarchy.py` | 4 | patients, studies, series and instances, read from the files |
| `explore.py` | 5 | tags, VRs, a sequence, private elements, three transfer syntaxes |
| `iod_check.py` | 6 | checks a CT against its IOD's modules and attribute types |
| `pixels.py` | 7 | Hounsfield units, windows, a 3D volume and a coronal view, measuring the nodule |
| `dimse.py` | 8 | C-ECHO, C-STORE, C-FIND, C-MOVE and C-GET against Orthanc |
| `dicomweb_lab.py` | 9 | STOW-RS, QIDO-RS and WADO-RS (metadata, frames, rendered, instance) |
| `viewer.py` | 10 | the requests a web viewer makes, timed; the OHIF address |
| `reports.py` | 11 | a segmentation (SEG) and a measurement report (SR, TID 1500), with highdicom |
| `fhir_imaging.py` | 12 | Patient, ServiceRequest, Endpoint, ImagingStudy, the nodule's Observations and DiagnosticReport, from DICOMweb |
| `deidentify.py` | 13 | de-identification after PS3.15 Annex E, keeping only what it knows is safe (an allow-list); `test_deidentify.py` tests it (44 tests) |
| `annex_e1.py` | 13 | builds PS3.15 Table E.1-1 at run time from NEMA's published PS3.15 (2026e), downloaded once into `out/standard/` |
| `worklist.py` | 14 | an order, a worklist entry, the scanner's query, MPPS, and images that match; `--no-ris` shows a scan with the worklist down |
| `tls.py` | 15 | DICOM over TLS with client certificates |
| `run.py` | 16 | runs every lab and checks the results (38 checks) |

## Run them

With the [workbench](https://healthdataguides.com/run-the-examples/), everything is installed:

```bash
cd workbench && docker compose --profile dicom up -d && docker compose exec tools bash
cd examples/dicom && python3 generate.py
```

Without it, you need Python 3.11 or later and Docker:

```bash
pip install -r examples/dicom/requirements.txt
docker compose -f examples/dicom/docker-compose.yml up -d
cd examples/dicom && python3 generate.py
```

Orthanc is at <http://localhost:8042> (classic DICOM on port 4242), the OHIF viewer at
<http://localhost:8042/ohif/>, and HAPI FHIR at <http://localhost:8080/fhir>. Orthanc runs
with no password, which is only safe on your own computer.

To check everything: `python3 run.py`. It removes the example patients from Orthanc first, so
it can be run again.

## Licences

Code: MIT. The first run of `deidentify.py`, `test_deidentify.py` or `annex_e1.py` downloads
PS3.15 (about 3.5 MB) from NEMA's site, dicom.nema.org: the repository no longer holds a copy of
Table E.1-1, because reproducing the standard needs NEMA's permission. Orthanc is free software (GPL for the server, AGPL for several plugins); OHIF is
MIT-licensed; pydicom, pynetdicom, highdicom and dicomweb-client are MIT-licensed. The DICOM
standard is published free of charge by NEMA; DICOM is NEMA's registered trademark. Codes from
LOINC, SNOMED CT and DICOM's own DCM scheme appear in the examples; see the guide's sources
page for their terms.

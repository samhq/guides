---
title: "Capstone: Riverside Clinic imaging, end to end"
description: "Run the whole imaging system from scratch: synthetic studies, a PACS, a viewer, a measurement report, FHIR, a research copy, a worklist and TLS. Follow Farah's follow-up scan from order to research dataset, check everything with one command, then extend it."
sidebar:
  order: 16
  label: "16. Capstone"
---

This part runs the whole Riverside Clinic imaging system from an empty archive, the way a new team member would on their first day, then asks you to extend it. Every step is checked in CI on every change.

## Start everything

From the top of the repository:

```bash
docker compose -f examples/dicom/docker-compose.yml up -d
until curl -sf http://localhost:8042/system > /dev/null && curl -sf http://localhost:8080/fhir/metadata > /dev/null; do sleep 5; done; echo ready
cd examples/dicom
```

:::note[In the workbench]
Start the workbench with `docker compose --profile dicom up -d` in the `workbench` folder, which starts Orthanc (with OHIF) and the FHIR server; skip the first two commands. Open a terminal with `docker compose exec tools bash`, then `cd examples/dicom`.
:::

## Farah's follow-up, from start to finish

In June, a CT found a 6 mm nodule in Farah Ahmed's right lung. Guidelines say to scan again in about six months. Here is that December follow-up, through every system in this guide.

**1. The images exist.** In real life, a scanner makes them. Here, `generate.py` does, with both CTs and a chest radiograph:

```bash
python3 generate.py
```

```text
Wrote 97 files, 13.2 MB
```

**2. They arrive at the PACS.** The scanner sends with C-STORE; a newer system might use STOW-RS. `dimse.py` sends the June CT and the radiograph over classic DICOM, and `dicomweb_lab.py` sends the December CT over DICOMweb:

```bash
python3 dimse.py && python3 dicomweb_lab.py
```

Open <http://localhost:8042/ui/app/> (Orthanc Explorer 2): one patient, three studies.

**3. The radiologist looks.** Open <http://localhost:8042/ohif/>, choose the December CT, press `2` for the lung window, and scroll to slice 27. The nodule is there, bigger than in June.

**4. The measurements are recorded.** In practice the radiologist (or an AI tool) draws and measures; here `reports.py` segments the nodule, measures it, and stores a DICOM SEG and SR for each CT:

```bash
python3 reports.py
```

```text
...
Nodule 1 grew from 5.6 mm to 8.4 mm in six months
```

Reopen the study in OHIF: the segmentation shows in orange over the slices.

**5. The rest of the record knows.** `fhir_imaging.py` describes the studies in FHIR, with the report and the measurement:

```bash
python3 fhir_imaging.py
curl -s "http://localhost:8080/fhir/Observation?code=http://snomed.info/sct|81827009" -H "Cache-Control: no-cache" | python3 -m json.tool | grep -A3 valueQuantity
```

A decision support service or a care-plan app can now see that the nodule grew, without reading DICOM.

**6. A research copy.** The clinic joins a study of nodule growth. `deidentify.py` makes copies with no identifiers, consistent pseudonyms, shifted dates, and working references between SR, SEG and slices:

```bash
DEID_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))") python3 deidentify.py --mask-burned-in
```

(Here the key is made up and thrown away, so nobody can ever re-identify the copies. A project that needs to add later scans for the same patients would keep the key safe instead.)

**7. Meanwhile, the next patient.** Karim Hossain's CT is ordered, and the scanner picks it from its worklist, reports it with MPPS, and sends images that match the order:

```bash
python3 worklist.py
```

**8. And the network is safe.** `tls.py` shows the PACS accepting only scanners with the right certificate:

```bash
python3 tls.py
```

## Check everything

`run.py` runs all of this, in order, and checks the results: what each lab prints, and what it leaves in Orthanc, in the FHIR server and on disk. It removes the example patients from Orthanc first, so it can run again and again:

```bash
python3 run.py
```

```text
generate.py
  ok    generate.py writes 97 files

first_file.py
  ok    first_file.py reads the patient and saves a PNG
...
tls.py
  ok    TLS with the right certificate is accepted
  ok    no certificate, a stranger's, or plain TCP are refused

33 passed, 0 failed
```

CI runs it twice in a row inside the workbench, on every change to the repository, so every output on these pages is one the code really produces.

## Extend it

Each of these builds on the parts before. They are in rough order of size.

1. **A second reader.** Write `second_read.py`: read the December SR, find the nodule's diameter, and print a follow-up recommendation for a nodule of that size and growth. (Real recommendations come from published guidelines such as the Fleischner Society's; for this exercise, any rule you can state will do.) Then do it from FHIR instead, with the Observation. Which was easier, and which would you trust more?
2. **An archive watcher.** Orthanc can call a Lua or Python script when a study becomes stable (no new images for a while). Make it run `fhir_imaging.py`'s logic for just that study, so FHIR stays in step with the PACS automatically ([Part 12](../dicom-and-fhir/#who-keeps-fhir-in-step)).
3. **Key images.** Make a Key Object Selection document (KOS, a small SR) that marks slice 27 of the December CT as the key image, store it, and add a FHIR `ImagingSelection` (in FHIR R5) or a series-level reference that points at it.
4. **A third scan.** Change `generate.py` to make a June 2027 CT where the nodule has stopped growing. Run the whole pipeline: measurements, SR, FHIR, de-identification. What did you have to change besides `generate.py`?
5. **Your own viewer page.** Write a single HTML page that uses QIDO-RS to list Farah's studies and WADO-RS rendered to show the middle slice of each CT side by side. (Orthanc's DICOMweb plugin serves the requests; you will need to serve the page from the same address or allow CORS.)
6. **Break it on purpose.** Give the December CT a different `FrameOfReferenceUID` on half its slices, or swap two `ImagePositionPatient` values. Which labs notice? Which should? Write an IOD or consistency check that catches it, in the style of [Part 6](../iods-modules-and-sop-classes/).

## If you have more time

- Load a real, public, de-identified dataset from The Cancer Imaging Archive (see [where to learn more](../where-to-learn-more/)) into Orthanc and look at it in OHIF. Real images have quirks synthetic ones do not: different vendors, missing attributes, odd private elements. Read their terms first: many collections require citation, and some restrict use.
- Read the DICOM conformance statement of a real scanner or PACS, and find which SOP classes, transfer syntaxes and query keys it supports.

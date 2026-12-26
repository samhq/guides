---
title: "Capstone: Riverside Clinic imaging, end to end"
description: "Run the whole imaging system from scratch: synthetic studies, a PACS, a viewer, a measurement report, FHIR, a research copy, a worklist and TLS. Follow Farah's follow-up scan from order to research dataset, check everything with one command, then extend it."
sidebar:
  order: 16
  label: "16. Capstone"
---

This part runs the whole Riverside Clinic imaging system from an empty archive, the way a new team member would on their first day, then asks you to extend it. Every step is checked in CI on every change.

## Start everything

From the top of the repository. The first command deletes the servers' data from any earlier run, so the archive and the FHIR server start empty; skip it the first time:

```bash
docker compose -f examples/dicom/docker-compose.yml down -v
docker compose -f examples/dicom/docker-compose.yml up -d
until curl -sf http://localhost:8042/system > /dev/null && curl -sf http://localhost:8080/fhir/metadata > /dev/null; do sleep 5; done; echo ready
cd examples/dicom
```

:::note[In the workbench]
In the `workbench` folder, run `docker compose --profile dicom down -v`, then `docker compose --profile dicom up -d`, which starts Orthanc (with OHIF) and the FHIR server again, empty. These take the place of the first two commands above. Then open a terminal with `docker compose exec tools bash` and run the other two there: the `until` line, which waits until both servers answer (the FHIR server takes longest, half a minute or more), and `cd examples/dicom`.
:::

## Farah's follow-up, from start to finish

In June, a CT found a 6 mm nodule in Farah Ahmed's right lung. Guidelines say to scan again in about six months. Here is that December follow-up, through every system in this guide.

**1. The images exist.** In real life, a scanner makes them. Here, `generate.py` does, with both CTs and a chest radiograph:

```bash
python3 generate.py
```

<!-- check-output dir=examples/dicom run="python3 generate.py" -->
```text
Wrote 97 files, 13.2 MB, to examples/dicom/data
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

<!-- check-output dir=examples/dicom run="python3 reports.py" -->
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

CI does not run this `curl` search; `run.py` makes a similar one. The search finds the member Observation, the diameter, 8.4 mm; its group Observation, the nodule, links it to the study ([Part 12](../dicom-and-fhir/#the-order-and-the-report)). A decision support service ([CDS Hooks guide](../../cds-hooks/)) or a care-plan app can now see the nodule's size without reading DICOM. (Only the December diameter is in FHIR: to see growth from FHIR alone, map the June report too.)

**6. A research copy.** The clinic joins a study of nodule growth. `deidentify.py` makes copies with no identifiers, consistent pseudonyms, shifted dates, and working references between SR, SEG and slices:

```bash
rm -rf out/deid
DEID_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))") python3 deidentify.py --mask-burned-in
```

(Here the key is made up and thrown away, so nobody can ever re-identify the copies. A project that needs to add later scans for the same patients would keep the key safe instead.)

**7. Meanwhile, the next patient.** Nayeem Mahmud's CT is ordered, and the scanner picks it from its worklist, reports it with MPPS, and sends images that match the order:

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

<!-- check-output dir=examples/dicom run="python3 run.py" timeout=1800 -->
```text
generate.py
  ok    generate.py writes 97 files

first_file.py
  ok    first_file.py reads the patient and saves a PNG
...
tls.py
  ok    TLS with the right certificate is accepted
  ok    no certificate, a stranger's, or plain TCP are refused

38 passed, 0 failed
```

CI runs it twice in a row inside the workbench, on every change to the repository, then runs the command behind each output printed on these pages and compares the result, so every such output is one the code really produces.

## Projects

Each of these builds on the parts before, and is a few hours' work or more, not a quick exercise. They are in rough order of size. There is no answer to copy: each says where to start and what done looks like.

1. **A second reader.** Write `second_read.py`: read the December SR, find the nodule's diameter, and print a follow-up recommendation for a nodule of that size and growth. (Real recommendations come from published guidelines such as the Fleischner Society's; for this exercise, any rule you can state will do.) Then do it from FHIR instead, with the Observations. Which was easier, and which would you trust more? Done when the script prints the size, the growth and your rule's recommendation; from FHIR you will first need to map the June report too, since only December's diameter is there.
2. **An archive watcher.** Orthanc can call a Lua or Python script when a study becomes stable (no new images for a while). Make it run `fhir_imaging.py`'s logic for just that study, so FHIR stays in step with the PACS automatically ([Part 12](../dicom-and-fhir/#who-keeps-fhir-in-step)). Start from the Orthanc Book's pages on Lua scripting (`OnStableStudy`) or the Python plugin; both need a configuration change to Orthanc's container (a script file mounted into it and the option that loads it). Done when storing a new study makes its ImagingStudy appear in FHIR without running anything by hand.
3. **Key images.** Make a Key Object Selection document (KOS, a small SR) that marks slice 27 of the December CT as the key image, store it, and add a FHIR `ImagingSelection` (in FHIR R5) or a series-level reference that points at it. highdicom's `hd.ko.KeyObjectSelectionDocument` builds the KOS; its content is a title code from the list PS3.16 allows for KOS titles (CID 7010), such as `codes.DCM.OfInterest` (113000, "Of Interest"), and references to the images. Done when Orthanc lists the KOS as a new series and reading it back gives slice 27's SOP Instance UID.
4. **A third scan.** Change `generate.py` to make a June 2027 CT where the nodule has stopped growing. Run the whole pipeline: measurements, SR, FHIR, de-identification. What did you have to change besides `generate.py`? Done when `run.py`'s checks pass with three CT studies (some of them need new expected numbers) and the report says the nodule did not grow.
5. **Your own viewer page.** Write a single HTML page that uses QIDO-RS to list Farah's studies and WADO-RS rendered to show the middle slice of each CT side by side. (Orthanc's DICOMweb plugin serves the requests; you will need to serve the page from the same address, for example as a file Orthanc serves with its `ServeFolders` plugin, or switch on CORS in Orthanc, which then lets any web page on your computer read the archive.) Done when the page shows the June and December middle slices next to each other.
6. **Break it on purpose.** Give the December CT a different `FrameOfReferenceUID` on half its slices, or swap two `ImagePositionPatient` values. Which labs notice? Which should? Write an IOD or consistency check that catches it, in the style of [Part 6](../iods-modules-and-sop-classes/). Done when your check fails on the broken copy and passes on the original; use a copy of `data/`, and run `generate.py` afterwards.

## If you have more time

- Load a real, public, de-identified dataset from The Cancer Imaging Archive (see [where to learn more](../where-to-learn-more/)) into Orthanc and look at it in OHIF. Real images have quirks synthetic ones do not: different vendors, missing attributes, odd private elements. Read their terms first: many collections require citation, and some restrict use.
- Read the DICOM conformance statement of a real scanner or PACS, and find which SOP classes, transfer syntaxes and query keys it supports.

## Cleaning up

When you are done, these are safe to delete:

- `examples/dicom/data/`: `generate.py` makes it again, identically.
- `examples/dicom/out/`: every lab writes it again. It holds the pictures, the de-identified copies, the copy of PS3.15 that `annex_e1.py` downloaded, and the test private keys `tls.py` wrote to `out/tls/`.
- The archive's and the FHIR server's data: `docker compose --profile dicom down -v` in the `workbench` folder, or `docker compose -f examples/dicom/docker-compose.yml down -v` from the top of the repository.

## Things to try

1. After the whole pipeline, how many files does `out/deid` hold for Farah, and in how many pseudonym folders?

   <details><summary>What you should see</summary>

   101 files (two CTs of 48 slices, two SEGs, two SRs and the masked radiograph) in one folder, if you deleted `out/deid` before the last run. If you ran with two keys (the demo key and the random one in step 6), the same patient appears twice under two pseudonyms: delete `out/deid` between runs.

   </details>

## Sources

- NEMA, [PS3.16 CID 7010](https://dicom.nema.org/medical/dicom/current/output/chtml/part16/sect_CID_7010.html), the titles a KOS may have, checked in 2026e on 26 December 2026.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

---
title: "Viewers"
description: "Open the example studies in OHIF, a web viewer running on Orthanc, see the requests a viewer makes over DICOMweb and what they cost, and what separates a web viewer from a diagnostic one."
sidebar:
  order: 10
  label: "10. Viewers"
---

A viewer is where all of DICOM meets a person. This part opens Farah's studies in **OHIF**, a free web viewer, then looks underneath at what a viewer asks the archive for.

## Open OHIF

Orthanc in this guide runs the OHIF plugin, which serves the viewer from Orthanc itself and points it at Orthanc's DICOMweb. Open:

```text
http://localhost:8042/ohif/
```

You see a study list: three studies for Ahmed^Farah, and Nayeem Mahmud's if you have done [Part 14](../workflow-integration/). Open the December CT. `viewer.py` prints a direct link, with the study's UID in it:

```bash
python3 viewer.py
```

<!-- check-output dir=examples/dicom run="python3 viewer.py" mask=" +\d+ ms" mask="(QIDO-RS /studies\)|QIDO-RS \.\.\./series\)) +200 +\d+ bytes" -->
```text
Open the December CT in OHIF:
   http://localhost:8042/ohif/viewer?StudyInstanceUIDs=2.25.88266464440726683633690670789853773094
...
```

:::note[In the workbench]
Port 8042 is published, so the link works in the browser on your own computer. In Codespaces, open the forwarded port 8042 from the Ports tab and add `/ohif/` to its address.
:::

In the viewer:

- scroll with the mouse wheel to move through the slices; the nodule is on slice 27;
- press `2` for a lung window, `1` for soft tissue, `4` for bone (or use the window tool, and drag);
- use the length tool (the ruler) to measure the nodule;
- after [Part 11](../structured-reports-and-segmentations/), double-click **Nodule segmentation** on the left to draw the segmentation over the image, and open **Nodule measurements** to see the report.

![OHIF showing the December CT at slice 27 in a lung window, with the nodule in the right lung drawn in orange from the DICOM segmentation. The study list on the left shows the CT series, the measurement report and the segmentation, and the other two studies.](../../../assets/dicom/ohif.png)

CI cannot check what OHIF shows in a browser; it checks the requests `viewer.py` makes, below, and that OHIF's page is served.

OHIF tells you, on first use, that it is "for investigational use only". It is not approved as a medical device for diagnosis, and that distinction matters: see below.

## What a viewer asks for

Opening a study looks instant, but the viewer makes many requests. `viewer.py` makes the same kinds of request OHIF makes, and times each:

<!-- check-output dir=examples/dicom run="python3 viewer.py" mask=" +\d+ ms" mask="(QIDO-RS /studies\)|QIDO-RS \.\.\./series\)) +200 +\d+ bytes" -->
```text
...
What the viewer asks for:
   1. study list (QIDO-RS /studies)                     200       5520 bytes       7 ms
   2. the study's series (QIDO-RS .../series)           200       4371 bytes       3 ms
   3. every instance's metadata (WADO-RS .../metadata)  200     227692 bytes       6 ms
   4. the pixels of the slice on screen (.../frames/1)  200     131565 bytes       4 ms
   5. then the rest, slice by slice, to scroll through  200    6315110 bytes     139 ms (48 requests)

OHIF itself: http://localhost:8042/ohif/ -> 200, 4847 bytes of HTML
```

The times depend on your computer, and the sizes of the first two answers depend on which parts you have run: after [Part 11](../structured-reports-and-segmentations/) the study has three series, before it one. Like OHIF, `viewer.py` puts the slices in order by their position along the patient's long axis, not by `InstanceNumber` ([Part 7](../pixel-data/#from-slices-to-a-volume)).

1. **The study list**, with QIDO-RS: a few kilobytes.
2. **The study's series**, to draw the thumbnails on the left.
3. **The metadata of every instance** in the series, with WADO-RS. The viewer needs every slice's position, orientation and pixel spacing before it can draw anything correctly: to sort slices, to show measurements in millimetres, to line up a segmentation. Here that is about 228 KB for 48 slices; for a 2000-slice CT it is several megabytes.
4. **The pixels of the slice on screen**, so the user sees something at once.
5. **The rest of the slices**, in the background, so scrolling is smooth: 6 MB here, and 500 MB or more for a large modern study.

On your own computer every request takes milliseconds. Across a hospital network, or from a cloud archive, step 5 is what users feel, and it is why archives store compressed images (often JPEG 2000 or HTJ2K), why viewers fetch frames in a compressed transfer syntax, and why some viewers show a low-resolution version first. A viewer also needs the archive to allow requests from the viewer's web address (CORS), unless, as here, the archive serves the viewer itself.

## Diagnostic and non-diagnostic viewers

Not every viewer may be used to make a diagnosis:

- **Diagnostic viewers** are regulated as medical devices: cleared or certified for primary reading, tested for correct display, and used on calibrated monitors. They show every bit of the image, handle every SOP class the radiologist needs, and support hanging protocols (which series goes where on screen), comparison with priors, and reporting.
- **Clinical or reference viewers** let clinicians see images and reports outside radiology; requirements are lighter, and some are also regulated.
- **Research and development viewers**, like OHIF as you run it here, are for exactly that. OHIF is also a toolkit: companies build regulated viewers on it.

The rules depend on the country. What does not change is that the image must be shown correctly: right patient, right orientation, right window, right size. Most of the attributes in Parts 4 to 7 exist so that it is.

## Other ways to see images

- **Orthanc's own interface**, at `http://localhost:8042/ui/app/`, lists patients, studies and series, and has its own viewers as plugins (the Stone Web Viewer, for one).
- **Desktop viewers**, such as 3D Slicer (free, for research and 3D work), Horos, Weasis and RadiAnt, open files and folders and often speak classic DICOM to a PACS.
- **Python**, as in Part 7: for checking data and making figures, not for reading studies.

## Things to try

1. In OHIF, measure the nodule on slice 27 with the length tool, in the June and the December study. Compare with `pixels.py`.

   <details><summary>What you should see</summary>

   About 5.6 mm and 8.4 mm, give or take a pixel (1.4 mm): the same limits as `pixels.py`, because both measure the same pixels with the same spacing.

   </details>

2. Open the radiograph in OHIF. Is the burned-in name visible? Which way round is the heart?

   <details><summary>What you should see</summary>

   The name is visible: it is in the pixels. The heart is on the right of the picture, which is the patient's left: a PA radiograph is viewed as if facing the patient.

   </details>

3. Watch the browser's developer tools, Network tab, while OHIF opens a study. Find the requests from the list above.

   <details><summary>What you should see</summary>

   A `studies` QIDO-RS request, a `series` request, a `metadata` request for the series, then a long run of `frames/1` requests, one per slice, the first for the slice on screen.

   </details>

## Sources

- [OHIF Viewer](https://ohif.org/) documentation; OHIF's "investigational use only" notice.
- [Orthanc Book](https://orthanc.uclouvain.be/book/): the REST API and the plugins this page uses.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

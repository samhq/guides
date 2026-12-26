---
title: "Structured reports and segmentations"
description: "Measurements and outlines as DICOM objects: segmentations (SEG), measurement reports (SR, template 1500), coded concepts and tracking identifiers, built with highdicom, stored in Orthanc and read back. And where AI results fit."
sidebar:
  order: 11
  label: "11. Structured reports and segmentations"
---

A radiologist's measurement written only in a text report is lost to software: the next radiologist, an AI tool or a research query cannot find "8.4 mm" in a paragraph reliably. DICOM has objects for **what was found and where**, stored beside the images in the same archive:

| Object | What it holds | SOP class |
|---|---|---|
| **Segmentation** (SEG) | an outline, as a mask over the source images: which pixels are the nodule | Segmentation Storage |
| **Structured report** (SR) | findings and measurements as a tree of coded items, pointing at images and segmentations | several: Comprehensive 3D SR here |
| Key object selection (KOS) | "these images matter" | Key Object Selection Document |
| Presentation state (GSPS) | how to show an image: window, zoom, annotations | Grayscale Softcopy Presentation State |

This part makes a SEG and an SR for the nodule in both CT studies, with **highdicom**, a Python library made for exactly this.

## Run the lab

From `examples/dicom`:

```bash
python3 reports.py
```

<!-- check-output dir=examples/dicom run="python3 reports.py" -->
```text
ct-2026-06: SEG with 1 frame(s), SR Comprehensive 3D SR Storage; stored 2 of 2
    Diameter: 5.6 mm
    Volume: 137.2 mm3
ct-2026-12: SEG with 1 frame(s), SR Comprehensive 3D SR Storage; stored 2 of 2
    Diameter: 8.4 mm
    Volume: 313.6 mm3

The December report's content tree:
  Imaging Measurement Report (CONTAINER)
  HAS CONCEPT MOD CODE      Language of Content Item and Descendants: English (United States)
  HAS OBS CONTEXT CODE      Observer Type: Device
  HAS OBS CONTEXT UIDREF    Device Observer UID: 2.25.3117491887281956905...
  HAS OBS CONTEXT TEXT      Device Observer Name: Nodule finder (example)
  HAS CONCEPT MOD CODE      Procedure reported: CT Chest WO contrast
  CONTAINS        CONTAINER Imaging Measurements:
    CONTAINS        CONTAINER Measurement Group:
      HAS OBS CONTEXT TEXT      Tracking Identifier: Nodule 1
      HAS OBS CONTEXT UIDREF    Tracking Unique Identifier: 2.25.2428056195688604214...
      CONTAINS        CODE      Finding: Nodule
      HAS CONCEPT MOD CODE      Finding Site: Right lung
      CONTAINS        NUM       Diameter: 8.4 mm
      CONTAINS        NUM       Volume: 313.6 mm3
      CONTAINS        IMAGE     Referenced Segment: (a reference to an image or segment)
      CONTAINS        IMAGE     Source Image for Segmentation: (a reference to an image or segment)
Nodule 1 grew from 5.6 mm to 8.4 mm in six months
```

For each study it finds the nodule (with `pixels.py`'s `nodule_size`), saves the mask as a SEG, saves the measurements as an SR that points at the SEG, stores both in Orthanc with STOW-RS, then reads the SR back as any other program would. The two reports together answer the clinical question: the nodule grew.

## The segmentation

A SEG is a multi-frame image: one frame per source slice that has something marked, each frame a mask, and per-frame references saying which source slice it lies on.

```python
description = hd.seg.SegmentDescription(
    segment_number=1,
    segment_label="Nodule 1",
    segmented_property_category=codes.SCT.MorphologicallyAbnormalStructure,
    segmented_property_type=NODULE,            # SNOMED CT 27925004, Nodule
    algorithm_type=hd.seg.SegmentAlgorithmTypeValues.AUTOMATIC,
    algorithm_identification=hd.AlgorithmIdentificationSequence(
        name="Nodule finder (example)", version="1.0", family=codes.DCM.ArtificialIntelligence),
    tracking_uid=uid("nodule-1"),              # the same nodule in both studies
    tracking_id="Nodule 1",
    anatomic_regions=[LUNG],                   # SNOMED CT 3341006, Right lung
    display_color=hd.color.CIELabColor.from_string("orange"),
)
seg = hd.seg.Segmentation(
    source_images=[slices[i] for i in keep],
    pixel_array=mask[keep].astype(np.uint8),
    segmentation_type=hd.seg.SegmentationTypeValues.BINARY,
    segment_descriptions=[description],
    ...
)
```

Each **segment** says *what* it is with codes: a category (a morphologically abnormal structure) and a type (a nodule), and where (the right lung), not just a label. It says *how* it was made: automatically, by which algorithm. And it carries a **tracking UID**: the same nodule gets the same tracking UID in June and December, so software can follow one finding over time.

A **binary** SEG marks each pixel in or out; a **fractional** SEG stores a probability or an occupancy for each pixel, which suits AI output. One SEG can hold many segments: every organ in a scan, for example. For that case DICOM added a third kind, the **label map** segmentation (Label Map Segmentation Storage, `1.2.840.10008.5.1.4.1.1.66.7`, from Supplement 243): one frame per slice, in which each pixel's value is the number of the segment it belongs to, instead of one frame per segment per slice. It is far smaller for multi-organ AI output, and highdicom writes it with segmentation type `LABELMAP`. [Part 10](../viewers/) showed OHIF drawing the binary segmentation from this lab over the CT.

## The measurement report

An SR is a tree of **content items**. Each has a **concept name** (a coded question, such as "Diameter"), a **value type** (`CONTAINER`, `CODE`, `NUM`, `TEXT`, `UIDREF`, `IMAGE` and others), a value, and a **relationship** to its parent (`CONTAINS`, `HAS OBS CONTEXT`, `HAS CONCEPT MOD`).

Which items may appear, and where, is set by a **template** (PS3.16). This report follows **TID 1500, Measurement Report**, the template for imaging measurements, used by AI vendors and research archives alike. Its parts, in the tree above:

- the **observation context**: who or what made the observations; here, a device;
- the **procedure reported**: CT Chest WO contrast (LOINC 29252-4);
- **imaging measurements**: one **measurement group** per finding, with its tracking identifiers, the finding (Nodule), its site (Right lung), its measurements (diameter, volume, each with UCUM units), and references to the segment and source images it was measured on.

highdicom builds the tree from objects:

```python
finding = hd.sr.VolumetricROIMeasurementsAndQualitativeEvaluations(
    tracking_identifier=hd.sr.TrackingIdentifier(uid=uid("nodule-1"), identifier="Nodule 1"),
    referenced_segment=hd.sr.ReferencedSegment(...),
    finding_type=NODULE,
    finding_sites=[hd.sr.FindingSite(anatomic_location=LUNG)],
    measurements=[
        hd.sr.Measurement(name=codes.SCT.Diameter, value=size["diameter_mm"], unit=codes.UCUM.Millimeter),
        hd.sr.Measurement(name=codes.SCT.Volume, value=size["volume_mm3"], unit=codes.UCUM.CubicMillimeter),
    ],
)
report = hd.sr.MeasurementReport(observation_context=..., procedure_reported=..., imaging_measurements=[finding])
sr = hd.sr.Comprehensive3DSR(evidence=[*slices, seg], content=report, ...)
```

and reads it back:

```python
parsed = hd.sr.Comprehensive3DSR.from_dataset(sr)
for group in parsed.content.get_volumetric_roi_measurement_groups():
    for m in group.get_measurements():
        print(m.name.meaning, m.value, m.unit.value)
```

Every concept is a code, so a query across thousands of reports for "diameter of nodules in the right lung" works without parsing language. That is the point of structured reporting.

## Coded concepts

The codes come from several schemes, each with its designator:

| Concept | Code | Scheme |
|---|---|---|
| Nodule | 27925004 | SNOMED CT (`SCT`) |
| Right lung | 3341006 | SNOMED CT |
| Diameter | 81827009 | SNOMED CT |
| Imaging Measurement Report | 126000 | DICOM (`DCM`) |
| millimetre | `mm` | UCUM |
| CT Chest WO contrast | 29252-4 | LOINC (`LN`) |

DICOM publishes **context groups** (CIDs) in PS3.16: the lists of codes allowed in each place in a template. pydicom's `codes` object (`codes.SCT.Diameter`, `codes.DCM.Device`) gives the common ones by name.

## Store once, never change

The SEG and SR have UIDs of their own, and new series in the CT study (series 100 and 200). If you change `reports.py` and run it again, the objects have the same UIDs but different content. By default Orthanc **keeps the first copy** of an instance and ignores a second with the same SOP Instance UID; so the change does not appear. That is [Part 4](../patients-studies-series-instances/#uids)'s rule in action: a changed object needs a new UID. (`run.py` removes the patients first, so it always stores fresh copies.)

## Where AI results fit

AI tools that find, outline or measure things in images produce exactly these objects: a SEG for the outline, a TID 1500 SR for the measurements and findings, with the algorithm named in the observation context and the segment. A PACS stores them like any other instance, a viewer shows them beside the images, and the radiologist accepts or rejects them. Writing results as standard objects, rather than as a vendor's own format or a burned-in picture, is what lets them be checked, compared and reused. [Part 17](../in-production/#ai-in-the-workflow) has more.

Other objects you will meet: **RT Structure Sets**, contours used in radiotherapy planning (a different, older way to outline); **parametric maps**, images of computed values; and **Basic Text SR**, a report with free-text sections.

## Things to try

1. Open `out/ct-2026-12-sr.dcm` with pydicom and find the diameter's `NumericValue` by walking `ContentSequence` yourself.

   <details><summary>What you should see</summary>

   8.4, in a `NUM` item whose concept name is *Diameter*, nested two containers down (Imaging Measurements, then Measurement Group), in `MeasuredValueSequence[0].NumericValue`.

   </details>

2. Add a third measurement to the report: the nodule's mean density in HU, with `codes.SCT.Mean` and the unit `codes.UCUM.HounsfieldUnit` (UCUM `[hnsf'U]`). Work on a copy, `cp reports.py reports_mean.py`, and change three things in the copy: in `main`, after `size = nodule_size(...)`, add `size["mean_hu"] = round(float(volume[size["mask"]].mean()), 1)`; in `make_sr`, add `hd.sr.Measurement(name=codes.SCT.Mean, value=size["mean_hu"], unit=codes.UCUM.HounsfieldUnit)` to `measurements`; and replace `client.store_instances([seg, sr])` with `{}`, so nothing is stored. Run `python3 reports_mean.py`. Why not store the new report?

   <details><summary>What you should see</summary>

   `Mean: 32.4 [hnsf'U]` for June and `Mean: 22.9 [hnsf'U]` for December, under the diameter and volume, and a third `NUM` item, *Mean*, in the December tree (with `stored 0 of 2`). Stored with the same UID, STOW-RS would still answer "stored" but Orthanc would keep the first copy, the old report. Stored with a new UID, each CT study would hold two reports and 51 instances, and later parts' counts (50 in Part 12) would differ. The copy has overwritten the SEG and SR files in `out/`: run `python3 reports.py` again to put Part 11's back, then delete `reports_mean.py`.

   </details>

3. Change the tracking UID of the June nodule only. What would software comparing the two reports now conclude?

   <details><summary>What you should see</summary>

   That they are two different nodules, each seen once, so no growth can be measured. The tracking UID is what says "the same nodule in both studies".

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.16 (TID 1500 and codes), PS3.3 (SR and Segmentation IODs).
- [highdicom](https://highdicom.readthedocs.io/) 0.29.1 documentation.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

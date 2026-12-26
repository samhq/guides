---
title: "Pixel data"
description: "How DICOM describes pixels, how CT values become Hounsfield units, windowing, monochrome and colour images, multi-frame objects, building a 3D volume from slices, and measuring in millimetres."
sidebar:
  order: 7
  label: "7. Pixel data"
---

The pixels are most of a DICOM file, and the attributes around them say how to read them. Get those wrong and a viewer shows the image upside down, too dark, or at the wrong size, all of which have caused real clinical errors.

## How pixels are described

The **Image Pixel module** says how the bytes in `PixelData` `(7FE0,0010)` become an array:

| Attribute | Example CT | What it says |
|---|---|---|
| `Rows`, `Columns` | 256, 256 | the image size |
| `SamplesPerPixel` | 1 | 1 for greyscale, 3 for colour |
| `PhotometricInterpretation` | `MONOCHROME2` | how to read the samples: see below |
| `BitsAllocated` | 16 | bits per sample in the file |
| `BitsStored` | 12 | bits actually used |
| `HighBit` | 11 | the most significant bit used |
| `PixelRepresentation` | 0 | 0 unsigned, 1 signed (two's complement) |
| `NumberOfFrames` | absent | more than one frame in the object, if present |

The example CT stores 12-bit values (0 to 4095) in 16-bit words, as many real CT scanners do. pydicom's `ds.pixel_array` reads all of this and returns a NumPy array of the right shape and type.

## From stored values to Hounsfield units

The numbers in a CT file are not yet meaningful. The **rescale** attributes turn them into real units:

```text
value = stored × RescaleSlope + RescaleIntercept
```

For CT the result is in **Hounsfield units** (HU), a scale of how much tissue weakens X-rays, set so that water is 0 and air is -1000. The example files use slope 1 and intercept -1024, the usual choice:

| Tissue | Hounsfield units | In the example |
|---|---|---|
| air | -1000 | outside the body |
| lung | -900 to -500 | -850 |
| fat | -100 to -50 | -100 |
| water | 0 | |
| soft tissue, muscle | 20 to 60 | 40 |
| blood, heart | 30 to 60 | 45 |
| bone | 300 to over 1000 | 600 to 700 |

These are **calibrated**: a pixel at 40 HU means the same tissue density on any CT scanner, which is what makes CT measurements comparable. MR values have no standard unit: they depend on the scanner and the settings. The classic MR Image module has no rescale attributes, but some vendors' MR files carry them anyway, enhanced MR objects have a pixel value transformation, and PET needs its rescale on every slice. The safe rule: apply `RescaleSlope` and `RescaleIntercept` whenever they are present, slice by slice.

## Windows

A CT image holds about 4000 levels; a screen shows 256 greys, and the eye tells far fewer apart. A **window** chooses which range of HU to spread from black to white: a **centre** and a **width**. Values below the window are black; above, white.

`pixels.py` saves one slice, the one through the nodule, in three windows:

```bash
python3 pixels.py
```

<!-- check-output dir=examples/dicom run="python3 pixels.py" -->
```text
Volume: 48 slices of 256 x 256, -1024 to 747 HU
Saved three windows of one slice: out/window-soft-tissue.png, -lung.png, -bone.png
Saved a coronal view built from the axial slices: out/coronal.png
Radiograph: BurnedInAnnotation = YES
ct-2026-06: nodule about 5.6 mm across, 137.2 mm3, on slices [27]
ct-2026-12: nodule about 8.4 mm across, 313.6 mm3, on slices [27]
```

![The same CT slice in three windows. Lung window: the lungs are grey, with a small white nodule in the lung on the left of the picture. Soft tissue window: the lungs are black, the heart and muscle grey. Bone window: everything is grey except the spine and breastbone.](../../../assets/dicom/windows.png)

The pixels are identical in all three; only the window differs. In the lung window the nodule stands out against the lung; in the soft-tissue window the lungs are black and the heart has detail; in the bone window only bone is bright. A radiologist switches between them constantly. The window function is a few lines:

```python
def window(hu, center, width):
    low = center - width / 2
    return (np.clip((hu - low) / width, 0, 1) * 255).astype(np.uint8)
```

The file can suggest windows: `WindowCenter`, `WindowWidth` and `WindowCenterWidthExplanation`. The example files suggest two, soft tissue and lung. Viewers usually start with the first. (The standard's exact formula differs slightly from this one at the edges, and a file can give a lookup table instead; a viewer handles both.)

### The whole greyscale pipeline

The window is one step of a chain that every viewer runs, and most "too dark", "washed out" and "inverted" bugs come from skipping a step:

1. **Modality LUT**: stored values to meaningful ones. Usually `RescaleSlope` and `RescaleIntercept`, as above; sometimes a `ModalityLUTSequence`, a lookup table.
2. **VOI LUT** (values of interest): the window, from `WindowCenter` and `WindowWidth`, or a `VOILUTSequence` table. `VOILUTFunction` says which curve: `LINEAR` (the default, as above), `LINEAR_EXACT`, or `SIGMOID`, an S-shaped curve some radiograph and mammography systems use. Drawing a sigmoid window as linear changes the contrast the radiologist expects.
3. **Presentation LUT**: `PresentationLUTShape` `IDENTITY`, or `INVERSE` to invert, and `MONOCHROME1` (below), which means the same.
4. **Display**: the screen turns grey levels into light. The **Grayscale Standard Display Function** (PS3.14) defines that curve, so the same image looks the same on two calibrated screens. Diagnostic monitors are calibrated to it; an office monitor is not.

A presentation state object (GSPS, Grayscale Softcopy Presentation State) can save a window, annotations and a zoom as a separate DICOM object, so a radiologist's view of an image can be shown again without changing the image.

## Monochrome and colour

`PhotometricInterpretation` says how to turn samples into a picture:

| Value | Meaning | Typical use |
|---|---|---|
| `MONOCHROME2` | higher values are brighter | CT, MR, most images |
| `MONOCHROME1` | higher values are **darker** | many radiographs and mammograms |
| `RGB` | three samples per pixel | photographs, colour ultrasound |
| `YBR_FULL_422` and others | colour as brightness and two colour differences | JPEG-compressed colour |
| `PALETTE COLOR` | one sample, looked up in a colour table | some ultrasound and nuclear medicine |

A viewer that ignores `MONOCHROME1` shows radiographs as negatives: bones black, lungs white. It is a classic bug.

## The radiograph and burned-in text

The example radiograph is different in several ways: it has no rescale (radiograph values are not calibrated like CT), a pixel spacing measured at the detector (`ImagerPixelSpacing`), not in the patient, and text in its pixels.

The pixel spacing matters for measuring. In a radiograph the X-rays fan out from a point, so the body's shadow on the detector is larger than the body: a 10 mm nodule may measure 11 mm at the detector. `ImagerPixelSpacing` gives the size at the detector. A file may also carry `PixelSpacing` corrected to the patient, with `PixelSpacingCalibrationType` saying how, or an `EstimatedRadiographicMagnificationFactor`. A viewer that measures with `ImagerPixelSpacing` as if it were the patient's size overstates every length, and should say which spacing it used.

![The example chest radiograph, with "AHMED, FARAH RV-1001 17 DEC 2026" written in white at the top left of the image itself.](../../../assets/dicom/radiograph.png)

Some machines write the patient's name, ID and date into the pixels. Removing every name from the header does nothing about this text. The file says so with `BurnedInAnnotation` = `YES`, and [Part 13](../de-identification/) uses that. Many older files lie or leave it out, which is why burned-in text is the hardest part of de-identification.

## Multi-frame objects

An instance can hold many frames: `NumberOfFrames` says how many, and `pixel_array` then has a frame dimension. Ultrasound clips, X-ray angiography runs, whole-slide pathology images and the **enhanced** CT and MR objects (one file for a whole series) are multi-frame. Segmentations ([Part 11](../structured-reports-and-segmentations/)) are too: one frame per source slice that has something marked. Per-frame details, such as each frame's position, live in **functional group** sequences instead of top-level attributes: the `SharedFunctionalGroupsSequence` holds what is the same for every frame (the pixel spacing, the orientation), and the `PerFrameFunctionalGroupsSequence` has one item per frame with what differs (its position, which segment it belongs to). To find frame 3's position in the segmentation from [Part 11](../structured-reports-and-segmentations/), read `PerFrameFunctionalGroupsSequence[2].PlanePositionSequence[0].ImagePositionPatient`.

## From slices to a volume

A CT series is a stack of slices, and many tasks need it as one 3D array. Do not sort the files by name or by `InstanceNumber`: sort by **position in space**. Each slice has:

- `ImagePositionPatient`: where the first pixel (top left) is, in millimetres, in the patient's coordinate system;
- `ImageOrientationPatient`: which way the rows and columns run;
- `PixelSpacing`: the distance between pixel centres, row then column, in millimetres.

DICOM's patient coordinates are **LPS**: x increases to the patient's **left**, y to the patient's **back** (posterior), z towards the **head**. For axial slices with the usual orientation `[1,0,0,0,1,0]`, the position along z is enough to sort them:

```python
slices = [pydicom.dcmread(f) for f in folder.glob("*.dcm")]
slices.sort(key=lambda ds: float(ds.ImagePositionPatient[2]))
volume = np.stack([ds.pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept) for ds in slices])
```

For slices at other angles, sort by the position projected onto the slice normal (the cross product of the two orientation vectors).

Real series break the tidy picture in a few common ways, and code that builds volumes should check for each:

- **Gantry tilt.** On some CT scanners the ring tilts, so slices are not perpendicular to the table. Positions then step sideways as well as along z, and a volume built as a straight stack is sheared.
- **Unequal spacing.** `SliceThickness` is how thick each slice is; the distance between slice positions can be different (overlapping or gapped slices), and `SpacingBetweenSlices`, where present, may disagree with the positions. Take the spacing from the positions, and check that it is the same all the way through.
- **Missing slices.** A slice that failed to arrive leaves a gap that only the positions show. Count, and compare the step between positions with the median step.

Once the volume exists, you can cut it any way: `pixels.py` takes one row from every slice to make a **coronal** view, a view from the front, stretched to account for slices being 5 mm apart while pixels are 1.4 mm.

![A coronal view made from the 48 axial slices: the body as a light rectangle, the two lungs as dark tall ovals, cut off at the top and bottom of the scanned range.](../../../assets/dicom/coronal.png)

## Measuring

Because every pixel has a size, measurements come out in millimetres. `pixels.py` finds the nodule (solid tissue surrounded by lung) and measures it: 5.6 mm across in June and 8.4 mm in December. The true sizes in `generate.py` are 6 and 9 mm; the measured ones are smaller because a 1.4 mm pixel grid cannot draw a small sphere exactly, and only one 5 mm slice passes through it. Real measurements have the same limits, which is why radiology guidelines say how to measure, and why follow-up scans should be made the same way.

The measurement is what radiologists report. [Part 11](../structured-reports-and-segmentations/) saves it as DICOM, so that it travels with the images instead of being retyped.

## Things to try

1. In `pixels.py`, add a fourth window for the mediastinum (centre 50, width 350). How does it differ from the soft-tissue window? Undo the change afterwards.

   <details><summary>What you should see</summary>

   Very little: it is slightly narrower, so the heart, vessels and lymph nodes in the middle of the chest show a little more contrast, and fat and fluid are easier to tell apart. Radiologists keep several close windows for different questions.

   </details>

2. Build an **axial maximum intensity projection** (MIP) of the slices around the nodule, which is on slice 27: load the December CT with `pixels.py`'s `load_series`, take `volume[22:32].max(axis=0)`, and save it in a lung window with `window(mip, -600, 1500)`. What does the nodule look like? Then try the whole stack, `volume.max(axis=0)`. Why is the chest white?

   <details><summary>What you should see</summary>

   With the ten slices around it, a small bright round spot in the lung on the left of the picture, the patient's right lung, among dark lung. On real images, vessels would appear as bright branching lines and the nodule as a spot among them, which is why radiologists use MIPs to find small nodules. With the whole stack, the chest is white, with no lungs and no nodule: the lungs are smaller in the slices near the top and bottom of the scan than in the middle, so at nearly every point inside the body some slice has solid tissue, and the maximum keeps it. A MIP of the lungs uses a slab of slices within the lungs, not the whole scan.

   </details>

3. Shuffle the order of the slices before stacking them, without sorting, and save the coronal view. What does it look like?

   <details><summary>What you should see</summary>

   Horizontal bands in random order: each row of the coronal view comes from a different slice, so the lungs break into stripes. Sorting by `ImagePositionPatient` puts them back.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.3 (image pixel, VOI LUT and presentation modules) and PS3.14 (Grayscale Standard Display Function).
- [pydicom](https://pydicom.github.io/pydicom/stable/) 3.0.2 documentation.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

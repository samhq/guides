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

These are **calibrated**: a pixel at 40 HU means the same tissue density on any CT scanner, which is what makes CT measurements comparable. MR images have no such units: their values depend on the scanner and the settings, and have no rescale at all.

## Windows

A CT image holds about 4000 levels; a screen shows 256 greys, and the eye tells far fewer apart. A **window** chooses which range of HU to spread from black to white: a **centre** and a **width**. Values below the window are black; above, white.

`pixels.py` saves one slice, the one through the nodule, in three windows:

```bash
python3 pixels.py
```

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

![The example chest radiograph, with "AHMED, FARAH RV-1001 17 DEC 2026" written in white at the top left of the image itself.](../../../assets/dicom/radiograph.png)

Some machines write the patient's name, ID and date into the pixels. Removing every name from the header does nothing about this text. The file says so with `BurnedInAnnotation` = `YES`, and [Part 13](../de-identification/) uses that. Many older files lie or leave it out, which is why burned-in text is the hardest part of de-identification.

## Multi-frame objects

An instance can hold many frames: `NumberOfFrames` says how many, and `pixel_array` then has a frame dimension. Ultrasound clips, X-ray angiography runs, whole-slide pathology images and the **enhanced** CT and MR objects (one file for a whole series) are multi-frame. Segmentations ([Part 11](../structured-reports-and-segmentations/)) are too: one frame per source slice that has something marked. Per-frame details, such as each frame's position, live in **functional group** sequences instead of top-level attributes.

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

For slices at other angles, sort by the position projected onto the slice normal (the cross product of the two orientation vectors). Once the volume exists, you can cut it any way: `pixels.py` takes one row from every slice to make a **coronal** view, a view from the front, stretched to account for slices being 5 mm apart while pixels are 1.4 mm.

![A coronal view made from the 48 axial slices: the body as a light rectangle, the two lungs as dark tall ovals, cut off at the top and bottom of the scanned range.](../../../assets/dicom/coronal.png)

## Measuring

Because every pixel has a size, measurements come out in millimetres. `pixels.py` finds the nodule (solid tissue surrounded by lung) and measures it: 5.6 mm across in June and 8.4 mm in December. The true sizes in `generate.py` are 6 and 9 mm; the measured ones are smaller because a 1.4 mm pixel grid cannot draw a small sphere exactly, and only one 5 mm slice passes through it. Real measurements have the same limits, which is why radiology guidelines say how to measure, and why follow-up scans should be made the same way.

The measurement is what radiologists report. [Part 11](../structured-reports-and-segmentations/) saves it as DICOM, so that it travels with the images instead of being retyped.

## Try it

1. In `pixels.py`, add a fourth window for the mediastinum (centre 50, width 350). How does it differ from the soft-tissue window?
2. Build an **axial maximum intensity projection** of the lungs: `volume.max(axis=0)` in a lung window. What does the nodule look like?
3. Shuffle the order of `slices` before stacking, without sorting. What does the coronal view look like now?

---
title: "Your first DICOM file"
description: "Make the example images, open one with pydicom, read its attributes by keyword and by tag, and turn its pixels into a picture."
sidebar:
  order: 3
  label: "3. Your first DICOM file"
---

The quickest way into DICOM is to open a file and look. This part makes the guide's example images, opens one slice of a CT, and turns it into a picture.

## Make the example images

From the root of the guides repository:

```bash
cd examples/dicom
python3 generate.py
```

<!-- check-output dir=examples/dicom run="python3 generate.py" -->
```text
Wrote 97 files, 13.2 MB, to examples/dicom/data
```

:::note[In the workbench]
Run it inside the tools container (`docker compose exec tools bash`). Everything in `examples/dicom` is shared with your own computer, so you can open the pictures the labs make in `out/` with any image viewer.
:::

`data/` now has three folders, one per study:

| Folder | What it is | Files |
|---|---|---|
| `ct-2026-06` | chest CT, 18 June 2026, nodule 6 mm | 48, one per slice |
| `ct-2026-12` | chest CT, 17 December 2026, nodule 9 mm | 48 |
| `cr-2026-12` | chest radiograph, 17 December 2026 | 1 |

A CT study is many files: one per slice, each a complete DICOM instance with its own header. That is normal. (Some newer objects put a whole volume in one file as frames, but most CT and MR archives are still a file per slice.)

The script builds a chest out of ellipses, with Hounsfield unit values for air, fat, muscle, lung, heart and bone, adds noise, and writes every attribute a real CT image needs. It makes the same files every time it runs: every identifier is derived from fixed text.

## Open a file

`first_file.py` opens the 25th slice of the December CT:

```python
import pydicom

ds = pydicom.dcmread(DATA / "ct-2026-12" / "CT025.dcm")

# Read data elements by keyword ...
print("Patient:   ", ds.PatientName, ds.PatientID)
print("Study:     ", ds.StudyDate, ds.StudyDescription)
print("Series:    ", ds.Modality, ds.SeriesDescription)
print("Image:     ", f"{ds.Rows} x {ds.Columns}, instance {ds.InstanceNumber}")
# ... or by tag: (group, element), in hexadecimal.
print("(0008,0060)", ds[0x0008, 0x0060].keyword, "=", ds[0x0008, 0x0060].value)
print("Transfer syntax:", ds.file_meta.TransferSyntaxUID.name)
```

```bash
python3 first_file.py
```

<!-- check-output dir=examples/dicom run="python3 first_file.py" -->
```text
Patient:    Ahmed^Farah RV-1001
Study:      20261217 CT CHEST WITHOUT CONTRAST
Series:     CT Axial 5 mm
Image:      256 x 256, instance 25
(0008,0060) Modality = CT
Transfer syntax: Explicit VR Little Endian
Pixel values: 0 to 1762 stored, -1024 to 738 HU
Saved examples/dicom/out/first.png
```

A few things already stand out:

- **Names use `^` between parts**: family name, given name, middle name, prefix, suffix. `Ahmed^Farah` is family name Ahmed, given name Farah. The clinician is `Lee^Sam^^Dr`.
- **Dates are `YYYYMMDD`**, with no separators, and times `HHMMSS`.
- **Every attribute has a tag**, a pair of hexadecimal numbers: `(0008,0060)` is Modality. pydicom lets you use the keyword instead, which reads better; tools and the standard often use the tag.
- **The pixels need converting.** The file stores numbers from 0 to 1762; with the rescale values in the header, they become Hounsfield units, the CT scale of tissue density ([Part 7](../pixel-data/)).

## See everything

Print the whole dataset to see every attribute in the file:

```bash
python3 -c "import pydicom; print(pydicom.dcmread('data/ct-2026-12/CT025.dcm'))" | head -30
```

<!-- check-output dir=examples/dicom run="python3 -c \"import pydicom; print(pydicom.dcmread('data/ct-2026-12/CT025.dcm'))\" | head -30" -->
```text
Dataset.file_meta -------------------------------
(0002,0000) File Meta Information Group Length  UL: 186
(0002,0001) File Meta Information Version       OB: b'\x00\x01'
(0002,0002) Media Storage SOP Class UID         UI: CT Image Storage
(0002,0003) Media Storage SOP Instance UID      UI: 2.25.224958817776770992846266322607706216790
(0002,0010) Transfer Syntax UID                 UI: Explicit VR Little Endian
...
-------------------------------------------------
(0008,0005) Specific Character Set              CS: 'ISO_IR 192'
(0008,0008) Image Type                          CS: ['ORIGINAL', 'PRIMARY', 'AXIAL']
(0008,0016) SOP Class UID                       UI: CT Image Storage
(0008,0018) SOP Instance UID                    UI: 2.25.224958817776770992846266322607706216790
(0008,0020) Study Date                          DA: '20261217'
...
```

Each line is one **data element**: tag, name, **value representation** (the two letters, such as `DA` for date), and value. They are sorted by tag. [Part 5](../data-elements/) explains them properly. Notice the file starts with a separate block, the **file meta information** (group `0002`), which says how the rest is encoded.

## See the picture

The script also saves the slice as a PNG, using a **lung window**: Hounsfield units from -1350 to 150 mapped to black through white, so the lungs show their detail:

```python
hu = ds.pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
low, high = -600 - 1500 / 2, -600 + 1500 / 2
grey = (np.clip((hu - low) / (high - low), 0, 1) * 255).astype(np.uint8)
Image.fromarray(grey).save(OUT / "first.png")
```

Open `out/first.png`. You see a slice through the chest, from below (radiology convention: the patient's right on your left): the body, two dark lungs, the heart between them, the spine at the bottom and the breastbone at the top. The nodule is two slices further up, on slice 27; try `python3 first_file.py data/ct-2026-12/CT027.dcm` and find the small white dot in the lung on the left of the picture.

## What a DICOM file looks like inside

Open the file in a hex viewer, or:

```bash
python3 -c "d=open('data/ct-2026-12/CT025.dcm','rb').read(); print(d[:4], d[128:132], len(d))"
```

<!-- check-output dir=examples/dicom run="python3 -c \"d=open('data/ct-2026-12/CT025.dcm','rb').read(); print(d[:4], d[128:132], len(d))\"" -->
```text
b'\x00\x00\x00\x00' b'DICM' 132526
```

Every DICOM file starts with a **128-byte preamble** (usually zeros; some systems put something else there, which [Part 15](../security/#files-are-untrusted-input) explains is a risk), then the four letters `DICM`, then the file meta information, then the dataset. Of the 132,526 bytes, 131,072 are pixels: 256 × 256 pixels at 2 bytes each. The header is small; the pixels are most of the file.

## Things to try

1. Run `first_file.py` on the radiograph: `python3 first_file.py data/cr-2026-12/CR001.dcm`. Read the error: which attribute is missing, and why would a radiograph not have it?

   <details><summary>What you should see</summary>

   `AttributeError: 'FileDataset' object has no attribute 'RescaleSlope'`. The script converts to Hounsfield units, which only CT has; a radiograph's values are not calibrated to a physical unit, so it has no rescale ([Part 7](../pixel-data/#the-radiograph-and-burned-in-text)).

   </details>

2. Print `ds.PatientAge` and `ds.StudyDate` for the June and the December CT. Farah was born on 14 March 1961. What would each `PatientAge` be if she had been born on 14 October 1961 instead?

   <details><summary>What you should see</summary>

   Both are `065Y` as the files stand: she turned 65 in March 2026, before both studies. With an October birthday she would be `064Y` in June and `065Y` in December. `PatientAge` is recorded per study, at the time of the study, so the same patient's age differs between studies; it is not computed from today's date.

   </details>

3. Change the window in `first_file.py` to a soft-tissue window, centre 40 and width 400. What disappears, and what appears? Undo the change with `git checkout examples/dicom/first_file.py` afterwards.

   <details><summary>What you should see</summary>

   The lungs turn black and the nodule goes with them into the dark; the heart, the large vessels and the muscles of the chest wall now show grey detail. The pixels are the same; only the range spread from black to white has changed ([Part 7](../pixel-data/#windows)).

   </details>

## Sources

- [pydicom](https://pydicom.github.io/pydicom/stable/) 3.0.2 documentation.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.

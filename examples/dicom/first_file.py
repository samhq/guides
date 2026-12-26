"""Part 3: open a DICOM file, read some of its data elements, and save its picture as a PNG.

    python3 first_file.py [path]       default: the 25th slice of the December CT
"""
import sys

import numpy as np
from PIL import Image
import pydicom

from common import DATA, OUT, shown

path = sys.argv[1] if len(sys.argv) > 1 else DATA / "ct-2026-12" / "CT025.dcm"
ds = pydicom.dcmread(path)

# Read data elements by keyword ...
print("Patient:   ", ds.PatientName, ds.PatientID)
print("Study:     ", ds.StudyDate, ds.StudyDescription)
print("Series:    ", ds.Modality, ds.SeriesDescription)
print("Image:     ", f"{ds.Rows} x {ds.Columns}, instance {ds.InstanceNumber}")
# ... or by tag: (group, element), in hexadecimal.
print("(0008,0060)", ds[0x0008, 0x0060].keyword, "=", ds[0x0008, 0x0060].value)
print("Transfer syntax:", ds.file_meta.TransferSyntaxUID.name)

# The pixels: stored values, turned into Hounsfield units with the rescale slope and intercept.
# safety-ok: pixel arithmetic for a picture; the rescale values are not passed on
hu = ds.pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
print(f"Pixel values: {ds.pixel_array.min()} to {ds.pixel_array.max()} stored, "
      f"{hu.min():.0f} to {hu.max():.0f} HU")

# A lung window: -600 HU in the middle, 1500 HU wide, mapped to 0-255.
low, high = -600 - 1500 / 2, -600 + 1500 / 2
grey = (np.clip((hu - low) / (high - low), 0, 1) * 255).astype(np.uint8)
OUT.mkdir(exist_ok=True)
Image.fromarray(grey).save(OUT / "first.png")
print("Saved", shown(OUT / "first.png"))

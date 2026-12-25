"""Make the guide's example studies: synthetic images, so no real patient is involved.

    python3 generate.py

Writes three studies for one imaginary patient, Farah Ahmed, to data/:

  data/ct-2026-06/   a chest CT, 48 axial slices, with a 6 mm nodule in the right lung
  data/ct-2026-12/   a follow-up chest CT six months later; the nodule is now 9 mm
  data/cr-2026-12/   a chest radiograph, with her name burned into the pixels

Every UID is derived from fixed text (see common.uid), and the noise uses a fixed seed,
so every run writes exactly the same files.
"""
from __future__ import annotations

import shutil
from datetime import date

import numpy as np
from PIL import Image, ImageDraw
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.sequence import Sequence
from pydicom.uid import CTImageStorage, ComputedRadiographyImageStorage, ExplicitVRLittleEndian, PYDICOM_IMPLEMENTATION_UID

from common import DATA, shown, uid

PATIENT = dict(PatientName="Ahmed^Farah", PatientID="RV-1001", PatientBirthDate="19610314", PatientSex="F")

# Two CT studies and a radiograph: (folder, study date, accession number, nodule diameter in mm)
CT_STUDIES = [("ct-2026-06", date(2026, 6, 18), "RV-A0412", 6.0), ("ct-2026-12", date(2026, 12, 17), "RV-A0957", 9.0)]

ROWS = COLS = 256
SPACING = 1.4         # mm per pixel
SLICES = 48
THICKNESS = 5.0       # mm
INTERCEPT = -1024     # stored value + intercept = Hounsfield units


def age_on(day: date) -> str:
    born = date(1961, 3, 14)
    years = day.year - born.year - ((day.month, day.day) < (born.month, born.day))
    return f"{years:03d}Y"


def base(sop_class: str, sop_instance: str) -> Dataset:
    """A dataset with its file meta information: what every DICOM file starts with."""
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = sop_class
    meta.MediaStorageSOPInstanceUID = sop_instance
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.ImplementationClassUID = PYDICOM_IMPLEMENTATION_UID
    ds = Dataset()
    ds.file_meta = meta
    ds.SpecificCharacterSet = "ISO_IR 192"   # UTF-8
    ds.SOPClassUID = sop_class
    ds.SOPInstanceUID = sop_instance
    for key, value in PATIENT.items():
        setattr(ds, key, value)
    ds.InstitutionName = "Riverside Clinic"
    ds.ReferringPhysicianName = "Lee^Sam^^Dr"
    ds.Manufacturer = "Health Data Guides (synthetic)"
    return ds


def study_tags(ds: Dataset, folder: str, day: date, accession: str, description: str) -> None:
    ds.StudyInstanceUID = uid(folder, "study")
    ds.StudyDate = ds.SeriesDate = ds.ContentDate = day.strftime("%Y%m%d")
    ds.StudyTime = ds.SeriesTime = ds.ContentTime = "093000"
    ds.AccessionNumber = accession
    ds.StudyID = accession[-4:]
    ds.StudyDescription = description
    ds.PatientAge = age_on(day)


def phantom(nodule_mm: float, rng: np.random.Generator) -> np.ndarray:
    """A chest, in Hounsfield units, as a (slices, rows, columns) array."""
    # Patient coordinates in mm (DICOM's LPS: x to the patient's left, y to the back, z up).
    xs = (np.arange(COLS) - COLS / 2 + 0.5) * SPACING
    ys = (np.arange(ROWS) - ROWS / 2 + 0.5) * SPACING
    zs = (np.arange(SLICES) - SLICES / 2 + 0.5) * THICKNESS
    z, y, x = np.meshgrid(zs, ys, xs, indexing="ij")

    hu = np.full(z.shape, -1000.0)                                   # air
    body = (x / 160) ** 2 + (y / 115) ** 2 <= 1
    hu[body] = -100                                                  # fat
    hu[(x / 148) ** 2 + (y / 103) ** 2 <= 1] = 40                    # muscle and soft tissue
    for side in (-1, 1):                                             # right lung at -x, left at +x
        lung = ((x - side * 62) / 50) ** 2 + ((y + 5) / 72) ** 2 + ((z - 15) / 125) ** 2 <= 1
        hu[lung] = -850
    hu[((x - 15) / 45) ** 2 + ((y + 15) / 40) ** 2 <= 1] = 45       # heart
    hu[(x / 18) ** 2 + ((y - 70) / 18) ** 2 <= 1] = 700              # spine
    hu[(x / 10) ** 2 + ((y + 95) / 6) ** 2 <= 1] = 600               # sternum
    nodule = (x + 70) ** 2 + (y + 10) ** 2 + (z - 12) ** 2 <= (nodule_mm / 2) ** 2
    hu[nodule] = 30                                                  # the nodule, in the right lung
    return hu + rng.normal(0, 12, hu.shape)


def write_ct(folder: str, day: date, accession: str, nodule_mm: float) -> None:
    rng = np.random.default_rng(int(day.strftime("%Y%m%d")))
    volume = phantom(nodule_mm, rng)
    stored = np.clip(np.round(volume - INTERCEPT), 0, 4095).astype(np.uint16)
    series_uid = uid(folder, "series", "1")
    frame_of_reference = uid(folder, "frame-of-reference")
    out = DATA / folder
    out.mkdir(parents=True)
    for i in range(SLICES):
        ds = base(CTImageStorage, uid(folder, "instance", str(i + 1)))
        study_tags(ds, folder, day, accession, "CT CHEST WITHOUT CONTRAST")
        ds.Modality = "CT"
        ds.SeriesInstanceUID = series_uid
        ds.SeriesNumber = 1
        ds.SeriesDescription = "Axial 5 mm"
        ds.BodyPartExamined = "CHEST"
        ds.StationName = "CT01"
        ds.FrameOfReferenceUID = frame_of_reference
        ds.PositionReferenceIndicator = ""
        ds.InstanceNumber = i + 1
        ds.ImageType = ["ORIGINAL", "PRIMARY", "AXIAL"]
        ds.BurnedInAnnotation = "NO"     # synthetic slices: no text in the pixels
        ds.AcquisitionNumber = 1
        ds.AcquisitionDate = ds.StudyDate
        ds.AcquisitionTime = ds.StudyTime
        ds.PatientPosition = "FFS"
        ds.KVP = 120
        ds.SliceThickness = THICKNESS
        z = (i - SLICES / 2 + 0.5) * THICKNESS
        ds.ImagePositionPatient = [-(COLS / 2 - 0.5) * SPACING, -(ROWS / 2 - 0.5) * SPACING, z]
        ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
        ds.SliceLocation = z
        ds.PixelSpacing = [SPACING, SPACING]
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        ds.Rows, ds.Columns = ROWS, COLS
        ds.BitsAllocated, ds.BitsStored, ds.HighBit = 16, 12, 11
        ds.PixelRepresentation = 0
        ds.RescaleIntercept = INTERCEPT
        ds.RescaleSlope = 1
        ds.RescaleType = "HU"
        ds.WindowCenter = [40, -600]
        ds.WindowWidth = [400, 1500]
        ds.WindowCenterWidthExplanation = ["SOFT TISSUE", "LUNG"]
        # A private block, as many scanners add: here, who ran the scan.
        block = ds.private_block(0x0011, "RIVERSIDE CLINIC", create=True)
        block.add_new(0x01, "LO", "Operator: Rahim Uddin")
        block.add_new(0x02, "DS", "3.2")
        ds.PixelData = stored[i].tobytes()
        ds.save_as(out / f"CT{i + 1:03d}.dcm", enforce_file_format=True)


def write_cr(folder: str, day: date, accession: str) -> None:
    out = DATA / folder
    out.mkdir(parents=True)
    size = 512
    yy, xx = np.mgrid[0:size, 0:size]
    pixels = np.full((size, size), 300.0)                                     # background
    chest = ((xx - 256) / 200) ** 2 + ((yy - 280) / 220) ** 2 <= 1
    pixels[chest] = 2600
    for side in (-1, 1):
        lung = ((xx - 256 - side * 95) / 75) ** 2 + ((yy - 250) / 150) ** 2 <= 1
        pixels[lung] = 1100
    pixels[((xx - 256) / 22) ** 2 + ((yy - 280) / 220) ** 2 <= 1] = 3400     # spine
    pixels[((xx - 286) / 70) ** 2 + ((yy - 330) / 65) ** 2 <= 1] = 2400      # heart
    pixels += np.random.default_rng(7).normal(0, 30, pixels.shape)
    # Text burned into the image, as some machines do: the patient's name and the date.
    label = Image.new("L", (size, size), 0)
    ImageDraw.Draw(label).text((14, 12), f"AHMED, FARAH  RV-1001  {day:%d %b %Y}".upper(), fill=255)
    text = np.array(label) > 0
    pixels[np.repeat(np.repeat(text[:256, :256], 2, 0), 2, 1)[:size, :size]] = 4000
    stored = np.clip(np.round(pixels), 0, 4095).astype(np.uint16)

    ds = base(ComputedRadiographyImageStorage, uid(folder, "instance", "1"))
    study_tags(ds, folder, day, accession, "XR CHEST PA")
    ds.Modality = "CR"
    ds.SeriesInstanceUID = uid(folder, "series", "1")
    ds.SeriesNumber = 1
    ds.SeriesDescription = "PA"
    ds.BodyPartExamined = "CHEST"
    ds.ViewPosition = "PA"
    ds.InstanceNumber = 1
    ds.ImageType = ["ORIGINAL", "PRIMARY"]
    ds.PatientOrientation = ["L", "F"]   # columns run to her left, rows to her feet
    ds.BurnedInAnnotation = "YES"
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.Rows = ds.Columns = size
    ds.BitsAllocated, ds.BitsStored, ds.HighBit = 16, 12, 11
    ds.PixelRepresentation = 0
    ds.ImagerPixelSpacing = [0.7, 0.7]
    ds.WindowCenter = 2048
    ds.WindowWidth = 4096
    ds.PixelData = stored.tobytes()
    ds.save_as(out / "CR001.dcm", enforce_file_format=True)


def main() -> None:
    if DATA.exists():
        shutil.rmtree(DATA)
    for folder, day, accession, nodule in CT_STUDIES:
        write_ct(folder, day, accession, nodule)
    write_cr("cr-2026-12", date(2026, 12, 17), "RV-A0958")
    files = sorted(DATA.rglob("*.dcm"))
    print(f"Wrote {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB, to {shown(DATA)}")


if __name__ == "__main__":
    main()

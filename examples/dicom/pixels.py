"""Part 7: from stored values to Hounsfield units, windows, a 3D volume, and a measurement.

    python3 pixels.py

Writes, to out/: the same slice in three windows, a coronal view built from the axial slices,
and the radiograph with its burned-in text. Prints the nodule's size in both CT studies.
"""
from pathlib import Path

import numpy as np
from PIL import Image
import pydicom

from common import DATA, OUT


def window(hu: np.ndarray, center: float, width: float) -> np.ndarray:
    """Map Hounsfield units to 8-bit grey: center - width/2 is black, center + width/2 is white."""
    low = center - width / 2
    return (np.clip((hu - low) / width, 0, 1) * 255).astype(np.uint8)


def load_series(folder: Path) -> tuple[np.ndarray, list[pydicom.Dataset]]:
    """Read a CT series into a (slices, rows, columns) array of Hounsfield units, ordered by
    position along the patient, not by file name or instance number."""
    slices = [pydicom.dcmread(f) for f in folder.glob("*.dcm")]
    # safety-ok: a sort key (slice position); no value is passed on
    slices.sort(key=lambda ds: float(ds.ImagePositionPatient[2]))
    # safety-ok: pixel arithmetic; the rescale values are not passed on
    volume = np.stack([ds.pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept) for ds in slices])
    return volume, slices


def nodule_size(volume: np.ndarray, slices: list[pydicom.Dataset]) -> dict:
    """Find solid tissue surrounded by lung, and measure it. A crude stand-in for a real
    segmentation tool: a voxel counts if it is solid and lung lies 8 pixels away from it in
    all four directions, which is true inside a small nodule and false at the chest wall."""
    # safety-ok: pixel geometry for an estimate rounded to 0.1 mm below
    spacing_row, spacing_col = (float(v) for v in slices[0].PixelSpacing)
    # safety-ok: pixel geometry for an estimate rounded to 0.1 mm below
    thickness = float(slices[0].SliceThickness)
    lung = volume < -400
    solid = volume > -300
    for shift, axis in [(8, 1), (-8, 1), (8, 2), (-8, 2)]:
        solid &= np.roll(lung, shift, axis=axis)
    z, y, x = np.nonzero(solid)
    widths_mm = [(x.max() - x.min() + 1) * spacing_col, (y.max() - y.min() + 1) * spacing_row]
    return {
        "voxels": int(solid.sum()),
        # safety-ok: a size computed from pixel counts, rounded; not a recorded decimal passed on
        "volume_mm3": round(float(solid.sum() * spacing_row * spacing_col * thickness), 1),
        # safety-ok: a size computed from pixel counts, rounded; not a recorded decimal passed on
        "diameter_mm": round(float(max(widths_mm)), 1),
        "slices": sorted({int(slices[i].InstanceNumber) for i in set(z.tolist())}),
        "center_voxel": [int(z.mean().round()), int(y.mean().round()), int(x.mean().round())],
        "mask": solid,
    }


def main() -> None:
    OUT.mkdir(exist_ok=True)
    volume, slices = load_series(DATA / "ct-2026-12")
    print(f"Volume: {volume.shape[0]} slices of {volume.shape[1]} x {volume.shape[2]}, "
          f"{volume.min():.0f} to {volume.max():.0f} HU")

    middle = volume[26]   # the slice through the nodule
    for name, center, width in [("soft-tissue", 40, 400), ("lung", -600, 1500), ("bone", 400, 1800)]:
        Image.fromarray(window(middle, center, width)).save(OUT / f"window-{name}.png")
    print("Saved three windows of one slice: out/window-soft-tissue.png, -lung.png, -bone.png")

    # A coronal view: one row of every slice. Slices are 5 mm apart and pixels 1.4 mm,
    # so stretch it to the right shape, and put the head at the top.
    coronal = window(volume[:, volume.shape[1] // 2 - 4, :], -600, 1500)[::-1]
    # safety-ok: the height of a picture, in pixels
    height = round(coronal.shape[0] * float(slices[0].SliceThickness) / float(slices[0].PixelSpacing[0]))
    Image.fromarray(coronal).resize((coronal.shape[1], height)).save(OUT / "coronal.png")
    print("Saved a coronal view built from the axial slices: out/coronal.png")

    cr = pydicom.dcmread(DATA / "cr-2026-12" / "CR001.dcm")
    print(f"Radiograph: BurnedInAnnotation = {cr.BurnedInAnnotation}")
    Image.fromarray((cr.pixel_array / 16).astype(np.uint8)).save(OUT / "radiograph.png")

    for folder in ("ct-2026-06", "ct-2026-12"):
        size = nodule_size(*load_series(DATA / folder))
        print(f"{folder}: nodule about {size['diameter_mm']} mm across, {size['volume_mm3']} mm3, "
              f"on slices {size['slices']}")


if __name__ == "__main__":
    main()

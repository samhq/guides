"""Part 6: check a CT image against the modules of the CT Image IOD (a small part of PS3.3).

    python3 iod_check.py [path]

Lists, module by module, the attributes this check knows about, with their type, and whether
the file has them. With no path, it checks slice 25 of the December CT, then a broken copy of it. Type 1: must be present with a value. Type 2: must be present, may be empty.
A real validator (such as dciodvfy from dicom3tools) knows every module, condition and value rule;
this one knows a few, to show how the standard is read.
"""
import sys

import pydicom

from common import DATA

# Module -> [(keyword, type)], from the CT Image IOD in PS3.3 (A.3) and the modules it uses.
CT_IMAGE_IOD = {
    "Patient (C.7.1.1)": [("PatientName", "2"), ("PatientID", "2"), ("PatientBirthDate", "2"), ("PatientSex", "2")],
    "General Study (C.7.2.1)": [("StudyInstanceUID", "1"), ("StudyDate", "2"), ("StudyTime", "2"),
                                ("ReferringPhysicianName", "2"), ("StudyID", "2"), ("AccessionNumber", "2")],
    "General Series (C.7.3.1)": [("Modality", "1"), ("SeriesInstanceUID", "1"), ("SeriesNumber", "2")],
    "Frame of Reference (C.7.4.1)": [("FrameOfReferenceUID", "1"), ("PositionReferenceIndicator", "2")],
    "General Equipment (C.7.5.1)": [("Manufacturer", "2")],
    "General Image (C.7.6.1)": [("InstanceNumber", "2")],
    "Image Plane (C.7.6.2)": [("PixelSpacing", "1"), ("ImageOrientationPatient", "1"), ("ImagePositionPatient", "1"),
                              ("SliceThickness", "2")],
    "Image Pixel (C.7.6.3)": [("SamplesPerPixel", "1"), ("PhotometricInterpretation", "1"), ("Rows", "1"),
                              ("Columns", "1"), ("BitsAllocated", "1"), ("BitsStored", "1"), ("HighBit", "1"),
                              ("PixelRepresentation", "1"), ("PixelData", "1C")],
    "CT Image (C.8.2.1)": [("ImageType", "1"), ("RescaleIntercept", "1"), ("RescaleSlope", "1"), ("KVP", "2"),
                           ("AcquisitionNumber", "2")],
    "SOP Common (C.12.1)": [("SOPClassUID", "1"), ("SOPInstanceUID", "1")],
}


def check(ds: pydicom.Dataset) -> list[str]:
    problems = []
    for module, attributes in CT_IMAGE_IOD.items():
        print(module)
        for keyword, kind in attributes:
            present = keyword in ds
            value = ds.data_element(keyword).value if present else None
            empty = value in (None, "", b"") or value == []
            if not present and kind in ("1", "2"):
                verdict = "MISSING"
            elif present and empty and kind == "1":
                verdict = "EMPTY, but type 1 needs a value"
            else:
                verdict = "ok"
            if verdict != "ok":
                problems.append(f"{keyword} (type {kind}): {verdict}")
            shown = "<pixels>" if keyword == "PixelData" and present else repr(value)[:40]
            print(f"   type {kind:2}  {keyword:28} {verdict:8} {shown if present else ''}")
    return problems


def main() -> None:
    given = len(sys.argv) > 1
    path = sys.argv[1] if given else DATA / "ct-2026-12" / "CT025.dcm"
    ds = pydicom.dcmread(path)
    print(f"{ds.SOPClassUID.name} ({ds.SOPClassUID})\n")
    problems = check(ds)
    print(f"\n{len(problems)} problems" + (": " + "; ".join(problems) if problems else ""))
    if given:
        return
    # What a validator says about a broken copy of the example CT: a type 1 attribute gone, a type 2 emptied.
    del ds.ImageOrientationPatient
    ds.PatientName = ""
    print("\nThe same file, without ImageOrientationPatient and with an empty PatientName:")
    problems = [p for p in check_quietly(ds)]
    print(f"{len(problems)} problems: " + "; ".join(problems))


def check_quietly(ds):
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        return check(ds)


if __name__ == "__main__":
    main()

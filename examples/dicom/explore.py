"""Part 5: data elements, value representations, sequences, private tags and transfer syntaxes.

    python3 explore.py
"""
import pydicom
from pydicom.dataset import Dataset
from pydicom.uid import JPEGLSLossless, RLELossless

from common import DATA, OUT

ds = pydicom.dcmread(DATA / "ct-2026-12" / "CT025.dcm")

# 1. Every data element has a tag, a keyword, a value representation (VR) and a value.
print("1. A few data elements")
for keyword in ["PatientName", "PatientBirthDate", "StudyInstanceUID", "SliceThickness",
                "ImageType", "PixelSpacing", "Rows", "WindowCenter"]:
    element = ds[keyword]
    print(f"   {element.tag}  {element.VR}  VM={element.VM}  {keyword:17} {element.value}")

# 2. The file meta information: group 0002, always Explicit VR Little Endian.
print("\n2. File meta information")
for element in ds.file_meta:
    print(f"   {element.tag}  {element.VR}  {element.keyword:28} {element.value}")

# 3. A sequence (VR SQ) holds a list of nested datasets. CT images often carry a procedure code.
print("\n3. A sequence")
code = Dataset()
code.CodeValue = "29252-4"
code.CodingSchemeDesignator = "LN"
code.CodeMeaning = "CT Chest WO contrast"
ds.ProcedureCodeSequence = [code]
print(f"   {ds['ProcedureCodeSequence'].tag}  SQ  ProcedureCodeSequence with {len(ds.ProcedureCodeSequence)} item:")
for element in ds.ProcedureCodeSequence[0]:
    print(f"      {element.tag}  {element.VR}  {element.keyword:22} {element.value}")

# 4. Private elements: odd group numbers, reserved by a "private creator" string.
print("\n4. Private elements")
for element in ds:
    if element.tag.is_private:
        print(f"   {element.tag}  {element.VR}  {element.name:40} {element.value}")
block = ds.private_block(0x0011, "RIVERSIDE CLINIC")
print(f"   Found by creator, not by number: {block[0x01].value}")

# 5. Transfer syntaxes: the same pixels, encoded three ways.
print("\n5. Transfer syntaxes")
OUT.mkdir(exist_ok=True)
original = ds.pixel_array.copy()
sizes = {}
for name, syntax in [("Explicit VR Little Endian", None), ("RLE Lossless", RLELossless), ("JPEG-LS Lossless", JPEGLSLossless)]:
    copy = pydicom.dcmread(DATA / "ct-2026-12" / "CT025.dcm")
    if syntax:
        copy.compress(syntax)
    path = OUT / f"CT025-{name.split()[0].lower()}.dcm"
    copy.save_as(path)
    again = pydicom.dcmread(path)
    same = (again.pixel_array == original).all()
    sizes[name] = path.stat().st_size
    print(f"   {name:26} {again.file_meta.TransferSyntaxUID}  {sizes[name]:>7} bytes  pixels identical: {same}")

"""Part 13: de-identify DICOM files for research, following PS3.15 Annex E.

    DEID_KEY=... python3 deidentify.py [--mask-burned-in] [folder ...]
    python3 deidentify.py --demo-key ...          use the published demo key (examples only)

Applies the Basic Application Level Confidentiality Profile, from the standard's own table of
attributes (Table E.1-1, in annex_e1.csv), at every level of nesting, with three of its options:
  - Retain Longitudinal Temporal Information with Modified Dates: every date for a patient
    moves back by the same number of days, so intervals between studies survive;
  - Retain Patient Characteristics: sex and age stay, because the research needs them;
  - Clean Structured Content: a report's content tree is kept, with the same rules applied
    inside it (names emptied, dates moved, UIDs replaced, free text removed).
It fails closed where the table leaves room: every date (DA, DT) it does not know is moved, and
every person's name (PN) it does not know is emptied, wherever it appears. UIDs are replaced
with new ones derived from the old ones and a secret key, so references between files (a SEG
pointing at its CT slices) still line up, and the same input always gives the same output.
Private elements are removed. Images whose pixels may show text (BurnedInAnnotation YES, or
absent) are refused, unless --mask-burned-in blanks the known area.

Writes to out/deid/. This is a teaching example, tested on the guide's synthetic files. A real
project should use a maintained tool, and check its output, as Part 13 explains.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import hmac
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pydicom
from pydicom.dataset import Dataset

from common import DATA, OUT

DEMO_KEY = b"healthdataguides-demo-key-do-not-use-for-real-data"

# PS3.15 Table E.1-1, read once: tag -> (Basic Profile action, and the action under each option).
# Action codes: D replace with a dummy value, Z replace with an empty value, X remove, K keep,
# C clean, U replace a UID; "X/Z" and the like leave the choice to the de-identifier.
def _load_table() -> tuple[dict, list]:
    exact, patterns = {}, []
    with open(Path(__file__).with_name("annex_e1.csv"), newline="") as f:
        for row in csv.DictReader(line for line in f if not line.startswith("#")):
            entry = (row["basic"], row["retain_patient_characteristics"], row["retain_modified_dates"])
            (patterns.append((row["tag"], entry)) if "x" in row["tag"] else exact.__setitem__(row["tag"], entry))
    return exact, patterns


TABLE, TABLE_PATTERNS = _load_table()
# Clean Structured Content: free text in a report's content tree is replaced, except for text
# items whose concept is known to hold no personal information.
SAFE_TEXT_CONCEPTS = {("DCM", "121013"),   # Device Observer Name: the software that made the report
                      ("DCM", "112039")}   # Tracking Identifier: a label such as "Nodule 1"
# The few attributes this tool treats more strictly than the table, or fills itself.
OVERRIDES = {
    "PatientName": "pseudonym",
    "PatientID": "pseudonym",
    "PatientBirthDate": "Z",         # emptied: age is kept instead
}
# UIDs that name a standard thing (a SOP class, a transfer syntax, a coding scheme) are kept:
# every UID under the DICOM root, and these attributes whatever their root, because a vendor's
# private SOP class or a coding scheme such as SNOMED CT's 2.16.840.1.113883.6.96 names a kind
# of thing, not a patient's object. Replacing them would corrupt the file.
STANDARD_UID_ROOT = "1.2.840.10008."
KEEP_UIDS = {"SOPClassUID", "ReferencedSOPClassUID", "MediaStorageSOPClassUID", "TransferSyntaxUID",
             "ReferencedTransferSyntaxUIDInFile", "CodingSchemeUID", "MappingResourceUID", "ContextUID",
             "ImplementationClassUID", "RelatedGeneralSOPClassUID", "OriginalSpecializedSOPClassUID",
             "ReferencedSOPClassUIDInFile", "SOPClassesInStudy"}
# Where the table allows a dummy value (D among its choices), use one for attributes that some
# IODs require (Type 1): an empty Device Serial Number makes a Segmentation invalid.
DUMMY_WHERE_ALLOWED = {"DeviceSerialNumber"}
SEGMENTATION = "1.2.840.10008.5.1.4.1.1.66.4"

# Where burned-in text is, for images we know: (SOP Class UID, rows, columns) -> rows to blank.
BURNED_IN_AREAS = {("1.2.840.10008.5.1.4.1.1.1", 512, 512): (0, 48)}


class Refused(Exception):
    pass


class Deidentifier:
    def __init__(self, key: bytes, mask_burned_in: bool = False):
        self.key = key
        self.mask_burned_in = mask_burned_in

    def _digest(self, *parts: str) -> bytes:
        return hmac.new(self.key, "\x1f".join(parts).encode(), hashlib.sha256).digest()

    def pseudonym(self, patient_id: str) -> str:
        # 16 hex characters, 64 bits: with 10 (40 bits), two of a million patients would get the
        # same pseudonym about as often as not, and their records would merge.
        return "RES-" + self._digest("patient", patient_id).hex()[:16].upper()

    def date_shift(self, patient_id: str) -> int:
        """Days to move this patient's dates back: between 30 and 394, the same for every file."""
        return 30 + int.from_bytes(self._digest("shift", patient_id)[:4], "big") % 365

    def new_uid(self, old: str) -> str:
        """A new UID for an old one: 2.25 and 128 bits of a keyed hash, so it cannot be reversed
        without the key, and the same old UID always gives the same new one."""
        return f"2.25.{int.from_bytes(self._digest('uid', old)[:16], 'big')}"

    def shift(self, value: str, days: int) -> str:
        """Move a DA (YYYYMMDD) or the date part of a DT (YYYYMMDDHHMMSS...) back by days."""
        if not value or len(value) < 8:
            return "" if value else value     # a partial date cannot be moved safely: empty it
        d = date(int(value[:4]), int(value[4:6]), int(value[6:8])) - timedelta(days=days)
        return d.strftime("%Y%m%d") + value[8:]

    @staticmethod
    def action_for(tag) -> tuple[str, str, str] | None:
        key = f"{tag.group:04x}{tag.element:04x}"
        if key in TABLE:
            return TABLE[key]
        for pattern, entry in TABLE_PATTERNS:
            if all(p == "x" or p == k for p, k in zip(pattern, key)):
                return entry
        return None

    def _apply_actions(self, ds: Dataset, pseudonym: str, days: int, seen: set[int]) -> None:
        """Apply the profile to this dataset and to every item nested in it: an institution's
        name inside a sequence identifies just as much as one at the top."""
        if id(ds) in seen:
            return
        seen.add(id(ds))
        for element in list(ds):
            if element.tag.is_private or element.tag.group == 0x0002:
                continue                     # private elements go later; file meta is handled apart
            what = self._decide(element)
            if what == "remove":
                del ds[element.tag]
            elif what == "empty":
                element.value = [] if element.VR == "SQ" else ""
            elif what == "pseudonym":
                element.value = pseudonym
            elif what == "dummy":
                element.value = {"PN": "ANONYMIZED", "DA": "", "DT": "", "TM": ""}.get(element.VR, "ANONYMIZED" if
                                 element.VR in ("LO", "SH", "ST", "LT", "UT", "UC", "CS", "AE") else element.value)
            elif what == "shift":
                values = element.value if element.VM > 1 else [element.value]
                shifted = [self.shift(str(v), days) for v in values]
                element.value = shifted if element.VM > 1 else shifted[0]
            if element.tag in ds and element.VR == "SQ":
                for item in element.value:
                    self._apply_actions(item, pseudonym, days, seen)
        if ds.get("ValueType") == "TEXT" and "TextValue" in ds:
            concept = ds.ConceptNameCodeSequence[0] if ds.get("ConceptNameCodeSequence") else None
            if not concept or (concept.CodingSchemeDesignator, concept.CodeValue) not in SAFE_TEXT_CONCEPTS:
                ds.TextValue = "REMOVED"     # TextValue is required in a TEXT item, so it cannot just go

    def _decide(self, element) -> str:
        if element.keyword in OVERRIDES:
            return {"Z": "empty"}.get(OVERRIDES[element.keyword], OVERRIDES[element.keyword])
        entry = self.action_for(element.tag)
        if entry is None:                    # not in the table: fail closed for dates and names
            if element.VR in ("DA", "DT"):
                return "shift"
            return "empty" if element.VR == "PN" else "keep"
        basic, patient_characteristics, modified_dates = entry
        if "D" in basic.split("/") and element.keyword in DUMMY_WHERE_ALLOWED:
            return "dummy"
        if patient_characteristics == "K":
            return "keep"                    # Retain Patient Characteristics
        if modified_dates == "C" and element.VR in ("DA", "DT"):
            return "shift"                   # Retain Longitudinal Temporal Information, Modified Dates
        if modified_dates == "C" and element.VR == "TM":
            return "keep"                    # times of day stay; whole days move
        if element.keyword == "ContentSequence":
            return "keep"                    # Clean Structured Content: the rules apply inside
        if "U" in basic and element.VR in ("UI", "SQ"):
            return "keep"                    # UIDs are replaced in a second pass, inside sequences too
        if basic == "K":
            return "keep"
        if basic == "D":
            return "dummy"
        if basic in ("X", "C") or element.VR == "SQ":
            return "remove"
        return "empty"                       # Z, and X/Z, Z/D, X/D, X/Z/D: empty is always allowed

    def _replace_uids(self, ds: Dataset, seen: set[int]) -> None:
        # A nested item can appear in more than one place (the same object, shared). Replace
        # each item's UIDs once, or a UID would be replaced twice and stop matching.
        if id(ds) in seen:
            return
        seen.add(id(ds))
        for element in ds:
            if element.VR == "SQ":
                for item in element.value:
                    self._replace_uids(item, seen)
            elif element.VR == "UI" and element.value and element.keyword not in KEEP_UIDS:
                values = element.value if element.VM > 1 else [element.value]
                new = [v if str(v).startswith(STANDARD_UID_ROOT) else self.new_uid(str(v)) for v in values]
                element.value = new if element.VM > 1 else new[0]

    def deidentify(self, original: Dataset) -> Dataset:
        """Return a de-identified copy; the dataset passed in is left as it was."""
        ds = copy.deepcopy(original)
        patient_id = str(ds.PatientID)
        # An image says whether its pixels show text. If it does not say, assume they might.
        # (A segmentation's pixels are a mask, not an image, and have no such attribute.)
        if ("PixelData" in ds and ds.SOPClassUID != SEGMENTATION
                and str(ds.get("BurnedInAnnotation", "")).upper() != "NO"):
            area = BURNED_IN_AREAS.get((ds.SOPClassUID, ds.Rows, ds.Columns))
            if not (self.mask_burned_in and area):
                raise Refused(f"{ds.SOPInstanceUID}: pixels may contain identifying text "
                              f"(BurnedInAnnotation {ds.get('BurnedInAnnotation', 'absent')})")
            pixels = ds.pixel_array.copy()
            pixels[area[0]:area[1], :] = 0
            ds.PixelData = pixels.tobytes()
            ds.BurnedInAnnotation = "NO"
            cleaned = True
        else:
            cleaned = False

        self._apply_actions(ds, self.pseudonym(patient_id), self.date_shift(patient_id), set())
        ds.remove_private_tags()
        self._replace_uids(ds, set())
        ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID

        # Say what was done, in the attributes PS3.15 defines for it.
        ds.PatientIdentityRemoved = "YES"
        ds.LongitudinalTemporalInformationModified = "MODIFIED"
        methods = [("113100", "Basic Application Confidentiality Profile"),
                   ("113104", "Clean Structured Content Option"),
                   ("113107", "Retain Longitudinal Temporal Information Modified Dates Option"),
                   ("113108", "Retain Patient Characteristics Option")]
        if cleaned:
            methods.append(("113101", "Clean Pixel Data Option"))
        ds.DeidentificationMethod = "Health Data Guides example de-identifier 1.0"
        items = []
        for code, meaning in methods:
            item = Dataset()
            item.CodeValue, item.CodingSchemeDesignator, item.CodeMeaning = code, "DCM", meaning
            items.append(item)
        ds.DeidentificationMethodCodeSequence = items
        return ds


def key_from(args) -> bytes:
    if args.demo_key:
        return DEMO_KEY
    key = os.environ.get("DEID_KEY")
    if not key:
        sys.exit("Set DEID_KEY to a long secret, or pass --demo-key to use the published demo key on example data.")
    return key.encode()


def main() -> None:
    parser = argparse.ArgumentParser(description="De-identify DICOM files (PS3.15 Annex E, Basic profile).")
    parser.add_argument("folders", nargs="*", type=Path, help="default: the three example studies, and Part 11's SEG and SR")
    parser.add_argument("--mask-burned-in", action="store_true", help="blank known burned-in text areas instead of refusing")
    parser.add_argument("--demo-key", action="store_true", help="use the published demo key (example data only)")
    args = parser.parse_args()
    tool = Deidentifier(key_from(args), mask_burned_in=args.mask_burned_in)
    folders = args.folders or [DATA / "ct-2026-06", DATA / "ct-2026-12", DATA / "cr-2026-12"]
    files = [f for folder in folders for f in sorted(folder.glob("*.dcm"))]
    files += sorted(OUT.glob("ct-2026-*-s*.dcm"))         # Part 11's SEG and SR, if made
    earlier = [p.name for p in (OUT / "deid").glob("*") if p.is_dir()]
    if earlier:
        print(f"  note: out/deid already holds {len(earlier)} pseudonym folder(s) from earlier runs; "
              "delete out/deid first to see only this run's output")
    written = refused = 0
    for f in files:
        ds = pydicom.dcmread(f)
        try:
            ds = tool.deidentify(ds)
        except Refused as reason:
            print(f"  refused {f.name}: {reason}")
            refused += 1
            continue
        target = OUT / "deid" / ds.PatientID / ds.StudyInstanceUID / f"{ds.Modality}-{ds.SOPInstanceUID[-12:]}.dcm"
        target.parent.mkdir(parents=True, exist_ok=True)
        ds.save_as(target, enforce_file_format=True)
        written += 1
    print(f"De-identified {written} files into out/deid; refused {refused}")


if __name__ == "__main__":
    main()

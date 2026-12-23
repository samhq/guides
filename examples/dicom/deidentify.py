"""Part 13: de-identify DICOM files for research, following PS3.15 Annex E.

    DEID_KEY=... python3 deidentify.py [--mask-burned-in] [folder ...]
    python3 deidentify.py --demo-key ...          use the published demo key (examples only)

Applies the Basic Application Level Confidentiality Profile to the attributes listed in
ACTIONS below, with two of its options:
  - Retain Longitudinal Temporal Information with Modified Dates: every date for a patient
    moves back by the same number of days, so intervals between studies survive;
  - Retain Patient Characteristics: sex and age stay, because the research needs them.
UIDs are replaced with new ones derived from the old ones and a secret key, so references
between files (a SEG pointing at its CT slices) still line up, and so the same input always
gives the same output. Private elements are removed. Images whose pixels may show text
(BurnedInAnnotation YES) are refused, unless --mask-burned-in blanks the known area.

Writes to out/deid/. A real project would use a maintained tool and the full Annex E table;
this one is small enough to read, and covers every attribute the guide's files contain.
"""
from __future__ import annotations

import argparse
import copy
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

# Action codes from PS3.15 Table E.1-1: D replace with a dummy value, Z replace with an empty
# or dummy value, X remove, K keep, U replace a UID, C clean (here: keep only if safe).
# The "with options" column is what this tool does with the two options above.
ACTIONS = {
    "PatientName": "D",              # replaced with the pseudonym
    "PatientID": "D",                # replaced with the pseudonym
    "PatientBirthDate": "Z",         # emptied; age is kept instead
    "PatientSex": "K",               # Retain Patient Characteristics
    "PatientAge": "K",               # Retain Patient Characteristics
    "AccessionNumber": "Z",
    "StudyID": "Z",
    "ReferringPhysicianName": "Z",
    "InstitutionName": "X",
    "StationName": "X",
    "OperatorsName": "X",
    "DeviceSerialNumber": "X",
    "StudyDate": "shift", "SeriesDate": "shift", "AcquisitionDate": "shift", "ContentDate": "shift",
    "InstanceCreationDate": "shift",
    "StudyTime": "K", "SeriesTime": "K", "AcquisitionTime": "K", "ContentTime": "K", "InstanceCreationTime": "K",
    "StudyDescription": "K",         # checked: the guide's descriptions hold no identifiers
    "SeriesDescription": "K",
}
# UIDs that name a standard thing (a SOP class, a transfer syntax, a coding scheme) are kept.
STANDARD_UID_ROOT = "1.2.840.10008."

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
        return "RES-" + self._digest("patient", patient_id).hex()[:10].upper()

    def date_shift(self, patient_id: str) -> int:
        """Days to move this patient's dates back: between 30 and 394, the same for every file."""
        return 30 + int.from_bytes(self._digest("shift", patient_id)[:4], "big") % 365

    def new_uid(self, old: str) -> str:
        """A new UID for an old one: 2.25 and 128 bits of a keyed hash, so it cannot be reversed
        without the key, and the same old UID always gives the same new one."""
        return f"2.25.{int.from_bytes(self._digest('uid', old)[:16], 'big')}"

    def shift(self, value: str, days: int) -> str:
        if not value:
            return value
        d = date(int(value[:4]), int(value[4:6]), int(value[6:8])) - timedelta(days=days)
        return d.strftime("%Y%m%d")

    def _apply_actions(self, ds: Dataset, pseudonym: str, days: int, seen: set[int]) -> None:
        """Apply ACTIONS to this dataset and to every item nested in it: an institution's name
        inside a sequence identifies just as much as one at the top."""
        if id(ds) in seen:
            return
        seen.add(id(ds))
        for keyword, action in ACTIONS.items():
            if keyword not in ds:
                continue
            if action == "D":
                setattr(ds, keyword, pseudonym)
            elif action == "Z":
                setattr(ds, keyword, "")
            elif action == "X":
                del ds[keyword]
            elif action == "shift":
                setattr(ds, keyword, self.shift(str(ds.data_element(keyword).value), days))
        for element in ds:
            if element.VR == "SQ":
                for item in element.value:
                    self._apply_actions(item, pseudonym, days, seen)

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
            elif element.VR == "UI" and element.value:
                values = element.value if element.VM > 1 else [element.value]
                new = [v if str(v).startswith(STANDARD_UID_ROOT) else self.new_uid(str(v)) for v in values]
                element.value = new if element.VM > 1 else new[0]

    def deidentify(self, original: Dataset) -> Dataset:
        """Return a de-identified copy; the dataset passed in is left as it was."""
        ds = copy.deepcopy(original)
        patient_id = str(ds.PatientID)
        if str(ds.get("BurnedInAnnotation", "NO")).upper() == "YES":
            area = BURNED_IN_AREAS.get((ds.SOPClassUID, ds.Rows, ds.Columns))
            if not (self.mask_burned_in and area):
                raise Refused(f"{ds.SOPInstanceUID}: pixels may contain identifying text (BurnedInAnnotation YES)")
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

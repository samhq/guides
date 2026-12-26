"""Part 13: de-identify DICOM files for research, following PS3.15 Annex E.

    DEID_KEY=... python3 deidentify.py [--mask-burned-in] [folder ...]
    python3 deidentify.py --demo-key ...          use the published demo key (examples only)

Applies the Basic Application Level Confidentiality Profile, from the standard's own table of
attributes (Table E.1-1, which annex_e1.py reads from NEMA's published PS3.15), at every level of
nesting, with three of its options:
  - Retain Longitudinal Temporal Information with Modified Dates: every date for a patient
    moves back by the same number of days, so intervals between studies survive;
  - Retain Patient Characteristics: sex and age stay, because the research needs them (ages
    over 90 years are written as 090Y, so that a very old patient does not stand out);
  - Clean Structured Content: a report's content tree is kept, with the same rules applied
    inside it (names replaced, dates moved, UIDs replaced, free text removed).
It fails closed: an attribute that is not in the table is kept only if it is on an allow-list of
attributes known to be safe (SAFE_OUTSIDE_TABLE: what the guide's CT, radiograph, SEG and SR
need, such as pixels, geometry and codes); anything else is removed, whatever it holds. Where
the table asks for a dummy value and the tool knows no safe one (a document, a URL, bytes), the
attribute is removed too. The file meta is rebuilt from the SOP class, the SOP instance and the
transfer syntax alone, and the preamble is zeroed. UIDs are replaced with new ones derived from the old ones and a secret key,
so references between files (a SEG pointing at its CT slices) still line up, and the same input
always gives the same output. The pseudonym and the date shift come from the patient ID and its
issuer, so the same ID from two hospitals gives two research subjects. Private elements are
removed. Images whose pixels may show text (BurnedInAnnotation YES, or absent) are refused,
unless --mask-burned-in blanks the known area. A file without a patient ID, a SOP class, a SOP
instance UID, a study UID, a modality or a transfer syntax is refused too.

Writes to out/deid/. This is a teaching example, tested on the guide's synthetic files. A real
project should use a maintained tool, and check its output, as Part 13 explains, which also
lists what this example does not do.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pydicom
from pydicom.dataset import Dataset, FileMetaDataset

import annex_e1
from common import DATA, OUT

DEMO_KEY = b"healthdataguides-demo-key-do-not-use-for-real-data"

# PS3.15 Table E.1-1, read once: tag -> (Basic Profile action, and the action under each option).
# Action codes: D replace with a dummy value, Z replace with an empty value, X remove, K keep,
# C clean, U replace a UID; "X/Z" and the like leave the choice to the de-identifier. annex_e1.py
# builds the table from NEMA's published copy of PS3.15, pinned to one edition.
try:
    TABLE, TABLE_PATTERNS = annex_e1.load()
except annex_e1.TableError as error:
    sys.exit(f"Table E.1-1: {error}")

# The allow-list: attributes that are not in Table E.1-1 and that this tool knows to be safe,
# because they describe the image, its geometry, codes, or the structure of the guide's own
# objects (a CT, a radiograph, a SEG and an SR), not a person. Every other attribute the table
# does not list is removed: a vendor's new attribute, a URL, a comment, a name in a field the
# table has never heard of. The list applies at every level of nesting. A few of these hold free
# text that names a thing (a code's meaning, a software name, a window preset, a segment's label):
# the lab writes them itself, but in real files a person may type anything there.
SAFE_OUTSIDE_TABLE = {
    # what the object is
    "SpecificCharacterSet", "SOPClassUID", "Modality", "ImageType", "ContentLabel", "SegmentationType",
    # the equipment and software, by make and model (serial numbers and station names are in the table)
    "Manufacturer", "ManufacturerModelName", "SoftwareVersions", "ContributingEquipmentSequence",
    "PurposeOfReferenceCodeSequence", "SegmentationAlgorithmIdentificationSequence", "AlgorithmFamilyCodeSequence",
    "AlgorithmName", "AlgorithmVersion", "SegmentAlgorithmType", "SegmentAlgorithmName",
    # how the pixels are stored and shown
    "PixelData", "SamplesPerPixel", "PhotometricInterpretation", "Rows", "Columns", "NumberOfFrames",
    "BitsAllocated", "BitsStored", "HighBit", "PixelRepresentation", "BurnedInAnnotation", "LossyImageCompression",
    "RescaleIntercept", "RescaleSlope", "RescaleType", "WindowCenter", "WindowWidth", "WindowCenterWidthExplanation",
    "PresentationLUTShape", "RecommendedDisplayCIELabValue",
    # how the image was taken, and where it lies in the body
    "BodyPartExamined", "KVP", "SliceThickness", "SpacingBetweenSlices", "PixelSpacing", "ImagerPixelSpacing",
    "PatientPosition", "ViewPosition", "PatientOrientation", "ImagePositionPatient", "ImageOrientationPatient",
    "PositionReferenceIndicator", "SliceLocation", "SpatialLocationsPreserved", "AnatomicRegionSequence",
    "SeriesNumber", "AcquisitionNumber", "InstanceNumber",
    # a multi-frame object's frames (the SEG)
    "SharedFunctionalGroupsSequence", "PerFrameFunctionalGroupsSequence", "PixelMeasuresSequence",
    "PlanePositionSequence", "PlaneOrientationSequence", "FrameContentSequence", "DimensionIndexValues",
    "DimensionOrganizationSequence", "DimensionIndexSequence", "DimensionIndexPointer", "FunctionalGroupPointer",
    "DimensionDescriptionLabel", "DerivationImageSequence", "DerivationCodeSequence",
    # segments
    "SegmentSequence", "SegmentNumber", "SegmentLabel", "TrackingID", "SegmentedPropertyCategoryCodeSequence",
    "SegmentedPropertyTypeCodeSequence", "SegmentsOverlap", "SegmentIdentificationSequence", "ReferencedSegmentNumber",
    # references to other objects (the UIDs in them are replaced)
    "ReferencedSeriesSequence", "ReferencedInstanceSequence", "ReferencedSOPSequence", "ReferencedSOPClassUID",
    "CurrentRequestedProcedureEvidenceSequence",
    # codes
    "CodeValue", "CodingSchemeDesignator", "CodeMeaning", "MappingResource",
    # a report's content tree (Clean Structured Content applies inside it)
    "ContentTemplateSequence", "TemplateIdentifier", "CompletionFlag", "VerificationFlag", "PreliminaryFlag",
    "PerformedProcedureCodeSequence", "RelationshipType", "ValueType", "ConceptNameCodeSequence",
    "ConceptCodeSequence", "ContinuityOfContent", "TextValue", "MeasuredValueSequence", "NumericValue",
    "FloatingPointValue", "MeasurementUnitsCodeSequence",
}
# Clean Structured Content: free text in a report's content tree is replaced, except for text
# items whose concept is known to hold no personal information in the lab's own reports.
SAFE_TEXT_CONCEPTS = {("DCM", "112039")}   # Tracking Identifier: a label such as "Nodule 1"
# Content items that PS3.15 Table E.3.4-1 removes under the Basic Profile and the options this
# tool uses, and that the rules by type below would otherwise keep (names, dates, UIDs and text
# are handled by type wherever they are).
REMOVED_CONCEPTS = {("DCM", "121031"),     # Subject Birth Date: removed, not moved
                    ("NCIt", "C54627"),    # Experience
                    ("DCM", "121000")}     # Unique Device Identifiers: kept only with Retain Device Identity
# The few attributes this tool treats more strictly than the table, or fills itself.
OVERRIDES = {
    "PatientName": "pseudonym",
    "PatientID": "pseudonym",
    "PatientBirthDate": "Z",         # emptied: age is kept instead
    "ContentDescription": "Z",       # free text a person may type, but a SEG needs it (Type 2): emptied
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
# The dummy values: text only. For any other VR (a PDF in Encapsulated Document, a URL, bytes) the
# tool knows no safe dummy, and an attribute whose action is D is removed instead.
DUMMIES = {vr: "ANONYMIZED" for vr in ("PN", "LO", "SH", "ST", "LT", "UT", "UC", "CS", "AE")}
SEGMENTATION = "1.2.840.10008.5.1.4.1.1.66.4"

# Modality is kept, but only as one of the standard's own terms (PS3.3 C.7.3.1.1.1, defined and
# retired terms, 2026e); any other text, which a person may have typed, becomes OT ("Other"). The
# output file's name uses it, so it must never be raw text from the file.
MODALITIES = set("""ANN AR ASMT AU BDUS BI BMD CFM CR CT CTPROTOCOL DMS DG DOC DX ECG EEG EMG EOG EPS ES FID
    GM HC HD IO IOL IVOCT IVUS KER KO LEN LS MG MR M3D NM OAM OCT OP OPM OPT OPTBSV OPTENF OPV OSS OT PA
    PLAN POS PR PT PX REG RESP RF RG RTDOSE RTIMAGE RTINTENT RTPLAN RTRAD RTRECORD RTSEGANN RTSTRUCT RWV
    SEG SM SMR SR SRF STAIN TEXTUREMAP TG US VA XA XAPROTOCOL XC
    AS CD CF CP CS DD DF DM DS EC FA FS LP MA MS OPR ST VF""".split())
# An age (VR AS) is three digits and D, W, M or Y (PS3.5); anything else cannot be checked, so it goes.
AGE_STRING = re.compile(r"\d{3}[DWMY]")
# Subject Age, a numeric item in a report's content tree, and the units it may be given in (in years).
SUBJECT_AGE = ("DCM", "121033")
YEARS_PER_UNIT = {"a": 1, "mo": 12, "wk": 52.1775, "d": 365.25, "h": 8766, "min": 525960}
# What the output path may hold: the pseudonym, and UIDs, which are digits and dots.
PSEUDONYM = re.compile(r"RES-[0-9A-F]{16}")
UID = re.compile(r"[0-9]+(\.[0-9]+)*")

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

    def pseudonym(self, patient_id: str, issuer: str) -> str:
        # The issuer is part of the key: RV-1001 from two hospitals is two people. 16 hex
        # characters, 64 bits: with 10 (40 bits), two of a million patients would get the same
        # pseudonym about as often as not, and their records would merge.
        return "RES-" + self._digest("patient", issuer, patient_id).hex()[:16].upper()

    def date_shift(self, patient_id: str, issuer: str) -> int:
        """Days to move this patient's dates back: between 30 and 394, the same for every file."""
        return 30 + int.from_bytes(self._digest("shift", issuer, patient_id)[:4], "big") % 365

    @staticmethod
    def cap_age(value) -> str | list[str] | None:
        """An age string (AS) such as 065Y, or several, with ages over 90 years written as 090Y:
        few people are that old, so an exact great age can point to one of them. An age that is
        not in the standard's form (091y, 91Y, 95) cannot be checked, so None: remove it."""
        values = list(value) if isinstance(value, (list, tuple, pydicom.multival.MultiValue)) else [value]
        capped = []
        for v in (str(v) for v in values):
            if v == "":
                capped.append(v)                 # an empty age (Type 2) holds nothing
            elif not AGE_STRING.fullmatch(v):
                return None
            else:
                capped.append("090Y" if v[3] == "Y" and int(v[:3]) > 90 else v)
        return capped if len(values) > 1 else capped[0]

    @staticmethod
    def _subject_age_kept(item: Dataset) -> bool:
        """Subject Age in a report: kept only if its number and unit can be read, and written as
        90 years if it is more. Anything else is removed."""
        from decimal import Decimal, InvalidOperation
        try:
            measured = item.MeasuredValueSequence[0]
            unit = str(measured.MeasurementUnitsCodeSequence[0].CodeValue)
            years = Decimal(str(measured.NumericValue)) / Decimal(str(YEARS_PER_UNIT[unit]))
        except (AttributeError, IndexError, KeyError, InvalidOperation):
            return False
        if years > 90:
            measured.NumericValue = "90"
            if "FloatingPointValue" in measured:
                del measured.FloatingPointValue
            units = measured.MeasurementUnitsCodeSequence[0]
            units.CodeValue, units.CodingSchemeDesignator, units.CodeMeaning = "a", "UCUM", "year"
        return True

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
            if element.tag.is_private:
                continue                     # private elements go later, all of them
            if element.tag.group in (0x0000, 0x0002):
                # Group 0000 is for network commands and 0002 for the file meta, which is
                # rebuilt: neither belongs in a dataset, and pydicom refuses to write the first.
                del ds[element.tag]
                continue
            what = self._decide(element)
            if what == "keep" and element.VR == "AS":
                capped = self.cap_age(element.value)
                what = "remove" if capped is None else what
                if capped is not None:
                    element.value = capped
            if what == "remove":
                del ds[element.tag]
            elif what == "empty":
                element.value = [] if element.VR == "SQ" else ""
            elif what == "pseudonym":
                element.value = pseudonym
            elif what == "dummy":
                element.value = DUMMIES[element.VR]
            elif what == "shift":
                values = element.value if element.VM > 1 else [element.value]
                shifted = [self.shift(str(v), days) for v in values]
                element.value = shifted if element.VM > 1 else shifted[0]
            if element.tag in ds and element.VR == "SQ":
                for item in element.value:
                    self._apply_actions(item, pseudonym, days, seen)
        if "TextValue" in ds and self._concept(ds) not in SAFE_TEXT_CONCEPTS:
            ds.TextValue = "REMOVED"         # TextValue is required in a TEXT item, so it cannot just go
        if "ContentSequence" in ds:
            ds.ContentSequence = [item for item in ds.ContentSequence if self._concept(item) not in REMOVED_CONCEPTS
                                  and (self._concept(item) != SUBJECT_AGE or self._subject_age_kept(item))]

    @staticmethod
    def _concept(item: Dataset) -> tuple[str, str] | None:
        """A content item's concept name, as (coding scheme, code value)."""
        if not item.get("ConceptNameCodeSequence"):
            return None
        code = item.ConceptNameCodeSequence[0]
        return (str(code.get("CodingSchemeDesignator", "")), str(code.get("CodeValue", "")))

    def _decide(self, element) -> str:
        if element.keyword in OVERRIDES:
            return {"Z": "empty"}.get(OVERRIDES[element.keyword], OVERRIDES[element.keyword])
        entry = self.action_for(element.tag)
        if entry is None:                    # not in the table: keep only what is known to be safe
            return "keep" if element.keyword in SAFE_OUTSIDE_TABLE else "remove"
        basic, patient_characteristics, modified_dates = entry
        if "D" in basic.split("/") and element.keyword in DUMMY_WHERE_ALLOWED:
            return self._dummy_or_remove(element)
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
            return self._dummy_or_remove(element)    # a dummy for text; a document, URL or bytes is removed
        if basic in ("X", "C", "X/D") or element.VR == "SQ":
            return "remove"                  # X/D: remove, since a dummy is used only where listed above
        return "empty"                       # Z, and X/Z, Z/D, X/Z/D: an empty value is among the choices

    @staticmethod
    def _dummy_or_remove(element) -> str:
        """D asks for a dummy value of the right VR. The tool has one only for text; a document,
        a URL, binary data or a number cannot be given one known to be safe, so it is removed,
        never kept. A sequence is kept and the same rules clean its items; a UID is kept here
        and replaced with a new one in the second pass."""
        if element.VR in DUMMIES:
            return "dummy"
        if element.VR in ("SQ", "UI"):
            return "keep"
        return "remove"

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
        for required in ("PatientID", "SOPClassUID", "SOPInstanceUID", "StudyInstanceUID", "Modality"):
            if not ds.get(required):
                raise Refused(f"{ds.get('SOPInstanceUID', 'a file')}: no {required}, so it cannot be de-identified consistently")
        patient_id, issuer = str(ds.PatientID), str(ds.get("IssuerOfPatientID", ""))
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

        self._apply_actions(ds, self.pseudonym(patient_id, issuer), self.date_shift(patient_id, issuer), set())
        ds.remove_private_tags()
        self._replace_uids(ds, set())
        if str(ds.Modality) not in MODALITIES:
            ds.Modality = "OT"

        # The file meta can hold AE titles, addresses, the sending program and private information,
        # and the preamble anything at all (PS3.15 E.1.1): rebuild one, and zero the other. pydicom
        # adds its own implementation UID and version name when it writes the file.
        transfer_syntax = getattr(getattr(original, "file_meta", None), "TransferSyntaxUID", None)
        if not transfer_syntax:
            raise Refused(f"{ds.SOPInstanceUID}: no transfer syntax in the file meta")
        ds.file_meta = FileMetaDataset()
        ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
        ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
        ds.file_meta.TransferSyntaxUID = transfer_syntax
        ds.preamble = bytes(128)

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


def read(path: Path) -> Dataset:
    """Read one file; a file that cannot be read as DICOM is refused, and the run goes on."""
    try:
        return pydicom.dcmread(path)
    except Exception as error:               # pydicom raises many kinds on a damaged file
        raise Refused(f"not a readable DICOM file ({type(error).__name__})") from error


def output_path(ds: Dataset) -> Path:
    """Where a de-identified file goes, built only from values checked to be safe in a path: the
    pseudonym, two UIDs (digits and dots) and a standard modality term. Never raw text."""
    parts = (str(ds.PatientID), str(ds.StudyInstanceUID), str(ds.SOPInstanceUID), str(ds.Modality))
    if not (PSEUDONYM.fullmatch(parts[0]) and UID.fullmatch(parts[1]) and UID.fullmatch(parts[2])
            and parts[3] in MODALITIES):
        raise Refused(f"{parts[2][:64]!r}: identifiers not fit for a file name")
    return OUT / "deid" / parts[0] / parts[1] / f"{parts[3]}-{parts[2][-12:]}.dcm"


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
    if not args.folders:
        files += sorted(OUT.glob("ct-2026-*-s*.dcm"))     # by default, Part 11's SEG and SR too, if made
    earlier = [p.name for p in (OUT / "deid").glob("*") if p.is_dir()]
    if earlier:
        print(f"  note: out/deid already holds {len(earlier)} pseudonym folder(s) from earlier runs; "
              "delete out/deid first to see only this run's output")
    written = refused = 0
    for f in files:
        try:
            ds = tool.deidentify(read(f))
            target = output_path(ds)
        except Refused as reason:
            print(f"  refused {f.name}: {reason}")
            refused += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        ds.save_as(target, enforce_file_format=True)
        written += 1
    print(f"De-identified {written} files into out/deid; refused {refused}")


if __name__ == "__main__":
    main()

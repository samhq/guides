"""Tests for Part 13's de-identifier. Needs the example studies: python3 generate.py first.

    python3 -m unittest -v test_deidentify
"""
import unittest
from datetime import date
from io import BytesIO

import numpy as np
import pydicom
from pydicom.dataset import Dataset

from common import DATA
from deidentify import Deidentifier, Refused

KEY = b"a test key, long enough"
IDENTIFIERS = ["Ahmed", "Farah", "RV-1001", "19610314", "RV-A0412", "RV-A0957", "Riverside", "Rahim", "Lee^Sam", "CT01"]
TEXT_VRS = ("PN", "LO", "SH", "ST", "LT", "UT", "DA", "DT", "CS", "AE", "UC", "UR")


def strings(ds):
    """Every text value in a dataset, nested sequences included."""
    for element in ds:
        if element.VR == "SQ":
            for item in element.value:
                yield from strings(item)
        elif element.VR in TEXT_VRS:
            yield str(element.value)


def values(ds):
    """Every value in a dataset that is not bytes, UIDs included, nested sequences and the file
    meta included."""
    for element in list(getattr(ds, "file_meta", [])) + list(ds):
        if element.VR == "SQ":
            for item in element.value:
                yield from values(item)
        elif not isinstance(element.value, (bytes, bytearray)):
            yield str(element.value)


def leftovers(ds, identifiers=IDENTIFIERS):
    """The identifiers still found anywhere in a dataset, ignoring case: "FARAH" is as much a
    leak as "Farah". To check a file of your own:
        from test_deidentify import leftovers; import pydicom
        print(leftovers(pydicom.dcmread("out/deid/.../CT-....dcm")))
    """
    text = (" ".join(strings(ds)) + " " + " ".join(strings(getattr(ds, "file_meta", [])))).lower()
    return [i for i in identifiers if i.lower() in text]


def ct(study="ct-2026-12", n=27):
    return pydicom.dcmread(DATA / study / f"CT{n:03d}.dcm")


class DeidentifyTest(unittest.TestCase):
    def setUp(self):
        self.tool = Deidentifier(KEY)

    def test_no_identifier_is_left(self):
        self.assertEqual(leftovers(self.tool.deidentify(ct())), [])

    def test_private_elements_are_removed(self):
        out = self.tool.deidentify(ct())
        self.assertFalse([e for e in out if e.tag.is_private])

    def test_patient_characteristics_are_kept(self):
        out = self.tool.deidentify(ct())
        self.assertEqual((out.PatientSex, out.PatientAge), ("F", "065Y"))
        self.assertEqual(out.PatientBirthDate, "")

    def test_the_same_input_gives_the_same_output(self):
        a, b = self.tool.deidentify(ct()), self.tool.deidentify(ct())
        self.assertEqual((a.PatientID, a.SOPInstanceUID, a.StudyDate), (b.PatientID, b.SOPInstanceUID, b.StudyDate))

    def test_another_key_gives_other_pseudonyms_and_uids(self):
        a, b = self.tool.deidentify(ct()), Deidentifier(b"another key").deidentify(ct())
        self.assertNotEqual(a.PatientID, b.PatientID)
        self.assertNotEqual(a.StudyInstanceUID, b.StudyInstanceUID)

    def test_uids_are_replaced_but_standard_ones_kept(self):
        original = ct()
        out = self.tool.deidentify(ct())
        for keyword in ("StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID"):
            self.assertNotEqual(out.data_element(keyword).value, original.data_element(keyword).value)
            self.assertTrue(str(out.data_element(keyword).value).startswith("2.25."))
            self.assertLessEqual(len(str(out.data_element(keyword).value)), 64)
        self.assertEqual(out.SOPClassUID, original.SOPClassUID)
        private_class = ct()
        private_class.SOPClassUID = "1.3.12.2.1107.5.9.1"          # a vendor's own SOP class
        self.assertEqual(self.tool.deidentify(private_class).SOPClassUID, "1.3.12.2.1107.5.9.1")
        self.assertEqual(out.file_meta.MediaStorageSOPInstanceUID, out.SOPInstanceUID)

    def test_slices_of_one_series_stay_together(self):
        a, b = self.tool.deidentify(ct(n=1)), self.tool.deidentify(ct(n=2))
        self.assertEqual(a.SeriesInstanceUID, b.SeriesInstanceUID)
        self.assertNotEqual(a.SOPInstanceUID, b.SOPInstanceUID)

    def test_dates_move_together_so_intervals_survive(self):
        june, december = self.tool.deidentify(ct("ct-2026-06")), self.tool.deidentify(ct("ct-2026-12"))
        as_date = lambda v: date(int(v[:4]), int(v[4:6]), int(v[6:]))
        self.assertEqual((as_date(december.StudyDate) - as_date(june.StudyDate)).days, 182)
        self.assertNotEqual(december.StudyDate, "20261217")
        self.assertEqual(december.LongitudinalTemporalInformationModified, "MODIFIED")

    def test_the_method_is_recorded(self):
        out = self.tool.deidentify(ct())
        self.assertEqual(out.PatientIdentityRemoved, "YES")
        codes = [item.CodeValue for item in out.DeidentificationMethodCodeSequence]
        self.assertEqual(codes, ["113100", "113104", "113107", "113108"])

    def test_burned_in_text_is_refused_by_default(self):
        with self.assertRaises(Refused):
            self.tool.deidentify(pydicom.dcmread(DATA / "cr-2026-12" / "CR001.dcm"))

    def test_burned_in_text_can_be_masked(self):
        original = pydicom.dcmread(DATA / "cr-2026-12" / "CR001.dcm")
        out = Deidentifier(KEY, mask_burned_in=True).deidentify(pydicom.dcmread(DATA / "cr-2026-12" / "CR001.dcm"))
        pixels = out.pixel_array
        self.assertTrue((pixels[:48] == 0).all())
        self.assertTrue(np.array_equal(pixels[48:], original.pixel_array[48:]))
        self.assertEqual(out.BurnedInAnnotation, "NO")
        self.assertIn("113101", [i.CodeValue for i in out.DeidentificationMethodCodeSequence])

    def test_seg_and_sr_keep_pointing_at_the_right_images(self):
        from pixels import load_series, nodule_size
        from reports import make_seg, make_sr, seg_sources
        volume, slices = load_series(DATA / "ct-2026-12")
        seg = make_seg(slices, nodule_size(volume, slices)["mask"], "ct-2026-12")
        sr = make_sr(slices, seg, nodule_size(volume, slices), "ct-2026-12")
        new_slices = {self.tool.deidentify(s).SOPInstanceUID for s in slices}
        new_seg, new_sr = self.tool.deidentify(seg), self.tool.deidentify(sr)
        self.assertTrue(seg_sources(new_seg) <= new_slices)
        evidence = {ref.ReferencedSOPInstanceUID for study in new_sr.CurrentRequestedProcedureEvidenceSequence
                    for series in study.ReferencedSeriesSequence for ref in series.ReferencedSOPSequence}
        self.assertIn(new_seg.SOPInstanceUID, evidence)
        self.assertTrue(evidence - {new_seg.SOPInstanceUID} <= new_slices)
        for ds in (new_seg, new_sr):
            self.assertEqual(leftovers(ds), [], ds.Modality)
        self.assertTrue(new_seg.DeviceSerialNumber)       # Type 1 in a Segmentation: a dummy, not empty

    def test_no_real_date_is_left_anywhere(self):
        """One real date beside its shifted twin gives away the shift for every date of the patient."""
        from pixels import load_series, nodule_size
        from reports import make_seg, make_sr
        volume, slices = load_series(DATA / "ct-2026-12")
        seg = make_seg(slices, nodule_size(volume, slices)["mask"], "ct-2026-12")
        sr = make_sr(slices, seg, nodule_size(volume, slices), "ct-2026-12")
        real = {"20261217", date.today().strftime("%Y%m%d")}   # the study date, and the day SEG and SR were made
        for ds in (slices[0], seg, sr):
            out = self.tool.deidentify(ds)
            dates = [v for v in strings(out) if v[:8].isdigit()]
            self.assertFalse([d for d in dates if d[:8] in real], ds.Modality)

    def test_attributes_the_guide_files_lack_are_handled_too(self):
        """Real files carry far more than the guide's: the table covers these."""
        original = ct()
        original.PatientAddress = "12 Kalibari Road"
        original.OtherPatientIDs = "NID-1961031400"
        original.PerformingPhysicianName = "Rahim^Karim"
        original.InstitutionAddress = "Riverside Clinic, Northbrook"
        original.ProtocolName = "CHEST FARAH AHMED"
        original.PatientComments = "Lives with daughter"
        original.AcquisitionDateTime = "20261217101500"
        original.add_new(0x00321032, "PN", "Lee^Sam")          # Requesting Physician
        out = self.tool.deidentify(original)
        for keyword in ("PatientAddress", "OtherPatientIDs", "InstitutionAddress", "ProtocolName", "PatientComments"):
            self.assertFalse(out.get(keyword), keyword)
        self.assertFalse(out.get("PerformingPhysicianName"))
        self.assertFalse(out.get((0x0032, 0x1032)) and out[0x00321032].value)
        self.assertNotEqual(str(out.AcquisitionDateTime)[:8], "20261217")
        self.assertEqual(str(out.AcquisitionDateTime)[8:], "101500")    # the time of day stays

    def test_free_text_in_a_report_is_cleaned(self):
        from pixels import load_series, nodule_size
        from reports import make_seg, make_sr
        volume, slices = load_series(DATA / "ct-2026-12")
        made = make_sr(slices, make_seg(slices, nodule_size(volume, slices)["mask"], "ct-2026-12"),
                       nodule_size(volume, slices), "ct-2026-12")
        from io import BytesIO
        from pydicom.dataset import Dataset
        buffer = BytesIO()
        made.save_as(buffer)                                      # a plain pydicom copy, as read from a file
        buffer.seek(0)
        sr = pydicom.dcmread(buffer)
        note = Dataset()
        note.RelationshipType, note.ValueType, note.TextValue = "CONTAINS", "TEXT", "Farah Ahmed says it hurts"
        concept = Dataset()
        concept.CodeValue, concept.CodingSchemeDesignator, concept.CodeMeaning = "121106", "DCM", "Comment"
        note.ConceptNameCodeSequence = [concept]
        sr.ContentSequence.append(note)
        texts = []
        def walk(ds):
            for item in ds.get("ContentSequence", []):
                if item.ValueType == "TEXT":
                    texts.append(item.TextValue)
                walk(item)
        walk(self.tool.deidentify(sr))
        self.assertIn("REMOVED", texts)
        self.assertIn("Nodule 1", texts)                          # a tracking label is kept
        self.assertFalse([t for t in texts if "Farah" in t])

    def test_descriptions_are_removed(self):
        """The Basic Profile removes free-text descriptions: they can name the patient."""
        out = self.tool.deidentify(ct())
        self.assertNotIn("StudyDescription", out)
        self.assertNotIn("SeriesDescription", out)

    def test_an_image_that_does_not_say_is_refused(self):
        original = ct()
        del original.BurnedInAnnotation
        with self.assertRaises(Refused):
            self.tool.deidentify(original)

    def test_a_name_in_capitals_is_found_and_removed(self):
        from pydicom.dataset import Dataset
        only = Dataset()
        only.StudyDescription = "CT CHEST - FARAH FOLLOW-UP"
        self.assertEqual(leftovers(only), ["Farah"])          # the check ignores case
        original = ct()
        original.StudyDescription = "CT CHEST - FARAH FOLLOW-UP"
        self.assertEqual(leftovers(self.tool.deidentify(original)), [])

    def test_pseudonyms_are_64_bits(self):
        self.assertEqual(len(self.tool.deidentify(ct()).PatientID), len("RES-") + 16)

    def test_pixels_are_not_changed_otherwise(self):
        self.assertTrue(np.array_equal(self.tool.deidentify(ct()).pixel_array, ct().pixel_array))

    # Fail closed: what the tool does not know is safe, it removes.

    def test_an_unknown_text_attribute_is_removed(self):
        """Public attributes in neither Table E.1-1 nor the allow-list go, and so do private ones."""
        original = ct()
        original.StageName = "Farah RV-1001"                     # (0008,2120) SH
        original.SequenceName = "FARAH AHMED"                     # (0018,0024) SH
        original.MaterialNotes = "Farah Ahmed, RV-1001"           # (0014,0046) LT
        block = original.private_block(0x0013, "RIVERSIDE NOTES", create=True)
        block.add_new(0x10, "LO", "Farah Ahmed RV-1001")
        item = Dataset()
        item.private_block(0x0013, "RIVERSIDE NOTES", create=True).add_new(0x10, "LO", "Farah Ahmed")
        original.ReferencedImageSequence = [item]                 # a private element inside a sequence
        out = self.tool.deidentify(original)
        for keyword in ("StageName", "SequenceName", "MaterialNotes"):
            self.assertNotIn(keyword, out)
        self.assertEqual(leftovers(out), [])

    def test_every_unknown_text_attribute_is_removed(self):
        """Every public text attribute pydicom knows, not in the table or the allow-list: none survives."""
        from pydicom.datadict import DicomDictionary
        from pydicom.tag import Tag
        from deidentify import SAFE_OUTSIDE_TABLE
        original, added = ct(), 0
        for tag, (vr, _vm, _name, _retired, keyword) in DicomDictionary.items():
            if (vr in TEXT_VRS and vr not in ("DA", "DT") and keyword and keyword not in original
                    and keyword not in SAFE_OUTSIDE_TABLE and Tag(tag).group not in (0x0000, 0x0002)
                    and Deidentifier.action_for(Tag(tag)) is None):
                value = {"CS": "FARAH", "UR": "https://riverside.example/Farah", "PN": "Ahmed^Farah"}.get(vr, "Farah RV-1001")
                original.add_new(tag, vr, value)
                added += 1
        self.assertGreater(added, 200)
        self.assertEqual(leftovers(self.tool.deidentify(original)), [])

    def test_a_url_holding_a_uid_is_removed(self):
        """A UID inside text is not replaced, so the text must go: here it would undo the new study UID."""
        original = ct()
        study = original.StudyInstanceUID
        original.RetrieveURL = f"https://pacs.riverside-clinic.example/dicom-web/studies/{study}"
        out = self.tool.deidentify(original)
        self.assertNotIn("RetrieveURL", out)
        self.assertFalse([v for v in values(out) if study in v or "riverside" in v.lower()])

    def test_the_file_meta_is_rebuilt(self):
        """PS3.15 E.1.1: the file meta and the preamble are replaced. AE titles, addresses and
        private information in them would otherwise survive."""
        original = ct()
        original.file_meta.SourceApplicationEntityTitle = "RIVERSIDE_CT1"
        original.file_meta.SendingApplicationEntityTitle = "RIVERSIDE_GW"
        original.file_meta.ReceivingApplicationEntityTitle = "RESEARCH"
        original.file_meta.SourcePresentationAddress = "dicom://ct01.riverside-clinic.example:104"
        original.file_meta.PrivateInformationCreatorUID = "1.2.826.0.1.3680043.10.999"
        original.file_meta.PrivateInformation = b"Farah Ahmed RV-1001 "
        original.file_meta.ImplementationVersionName = "RIVERSIDE_PACS"
        original.preamble = b"Farah Ahmed RV-1001".ljust(128, b"\x00")
        out = self.tool.deidentify(original)
        self.assertEqual(sorted(e.keyword for e in out.file_meta),
                         ["MediaStorageSOPClassUID", "MediaStorageSOPInstanceUID", "TransferSyntaxUID"])
        self.assertEqual(out.file_meta.TransferSyntaxUID, original.file_meta.TransferSyntaxUID)
        written = BytesIO()
        out.save_as(written, enforce_file_format=True)
        data = written.getvalue()
        self.assertEqual(data[:132], bytes(128) + b"DICM")
        for text in (b"RIVERSIDE", b"riverside", b"Farah", b"RESEARCH"):
            self.assertNotIn(text, data)
        self.assertEqual(pydicom.dcmread(BytesIO(data)).SOPInstanceUID, out.SOPInstanceUID)

    def test_an_encapsulated_pdf_is_removed(self):
        """D (a dummy) on a document: the tool has no safe dummy for a PDF, so the document goes.
        It must never pass through, as it did when D kept any value without a dummy."""
        from pydicom.uid import ExplicitVRLittleEndian
        doc = Dataset()
        doc.file_meta = pydicom.dataset.FileMetaDataset()
        doc.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        doc.SOPClassUID = "1.2.840.10008.5.1.4.1.1.104.1"       # Encapsulated PDF Storage
        doc.SOPInstanceUID, doc.StudyInstanceUID, doc.SeriesInstanceUID = "1.2.3.1", "1.2.3.2", "1.2.3.3"
        doc.PatientName, doc.PatientID, doc.Modality = "Ahmed^Farah", "RV-1001", "DOC"
        doc.MIMETypeOfEncapsulatedDocument = "application/pdf"
        doc.EncapsulatedDocument = b"%PDF-1.4\n(Report for Farah Ahmed RV-1001)\n%%EOF\n"
        out = self.tool.deidentify(doc)
        self.assertNotIn("EncapsulatedDocument", out)
        written = BytesIO()
        out.save_as(written, enforce_file_format=True)
        self.assertNotIn(b"Farah", written.getvalue())
        self.assertNotIn(b"RV-1001", written.getvalue())

    def test_a_dummy_that_cannot_be_made_is_a_removal(self):
        """Every attribute the table gives D and that holds bytes or a URL: none keeps its value."""
        from pydicom.datadict import DicomDictionary
        from pydicom.tag import Tag
        original, added = ct(), []
        for tag, (vr, _vm, _name, _retired, keyword) in DicomDictionary.items():
            entry = Deidentifier.action_for(Tag(tag))
            if entry and entry[0] == "D" and vr in ("OB", "OW", "UN", "UR") and keyword:
                original.add_new(tag, vr, f"https://pacs.riverside-clinic.example/{original.StudyInstanceUID}"
                                 if vr == "UR" else b"Farah Ahmed RV-1001 ")
                added.append(keyword)
        self.assertIn("EncapsulatedDocument", added)
        self.assertIn("SelectorURValue", added)
        out = self.tool.deidentify(original)
        self.assertEqual([k for k in added if k in out], [])
        self.assertFalse([v for v in values(out) if original.StudyInstanceUID in v])

    def test_remove_or_dummy_means_remove(self):
        """X/D in the table: remove, or a dummy where the IOD needs a value. Never just emptied."""
        original = ct()
        original.ProtocolName = "CHEST FARAH AHMED"                # X/D
        self.assertNotIn("ProtocolName", self.tool.deidentify(original))

    def test_the_guide_files_keep_what_the_table_does_not_remove(self):
        """The allow-list covers the guide's own objects: whatever a CT, a radiograph, a SEG or an
        SR holds outside the table is still there afterwards, so they stay valid."""
        from pixels import load_series, nodule_size
        from reports import make_seg, make_sr

        def outside_table(ds):
            found = set()
            for element in ds:
                if not element.tag.is_private and Deidentifier.action_for(element.tag) is None:
                    found.add(element.keyword)
                if element.VR == "SQ":
                    for item in element.value:
                        found |= outside_table(item)
            return found
        volume, slices = load_series(DATA / "ct-2026-12")
        seg = make_seg(slices, nodule_size(volume, slices)["mask"], "ct-2026-12")
        sr = make_sr(slices, seg, nodule_size(volume, slices), "ct-2026-12")
        cr = pydicom.dcmread(DATA / "cr-2026-12" / "CR001.dcm")
        masking = Deidentifier(KEY, mask_burned_in=True)
        for ds in (slices[0], cr, seg, sr):
            self.assertEqual(outside_table(ds) - outside_table(masking.deidentify(ds)), set(), ds.Modality)

    def test_a_report_loses_what_clean_structured_content_removes(self):
        """PS3.15 Table E.3.4-1, without the Retain Device Identity option: the device observer's
        name goes, and so do a subject's birth date and a person's experience, even as content items."""
        from pixels import load_series, nodule_size
        from reports import make_seg, make_sr
        volume, slices = load_series(DATA / "ct-2026-12")
        made = make_sr(slices, make_seg(slices, nodule_size(volume, slices)["mask"], "ct-2026-12"),
                       nodule_size(volume, slices), "ct-2026-12")
        buffer = BytesIO()
        made.save_as(buffer)
        buffer.seek(0)
        sr = pydicom.dcmread(buffer)

        def concept(value, scheme, meaning):
            code = Dataset()
            code.CodeValue, code.CodingSchemeDesignator, code.CodeMeaning = value, scheme, meaning
            return [code]
        born = Dataset()
        born.RelationshipType, born.ValueType, born.Date = "HAS OBS CONTEXT", "DATE", "19610314"
        born.ConceptNameCodeSequence = concept("121031", "DCM", "Subject Birth Date")
        experience = Dataset()
        experience.RelationshipType, experience.ValueType = "HAS OBS CONTEXT", "NUM"
        experience.ConceptNameCodeSequence = concept("C54627", "NCIt", "Experience")
        measured = Dataset()
        measured.NumericValue, measured.MeasurementUnitsCodeSequence = "12", concept("a", "UCUM", "year")
        experience.MeasuredValueSequence = [measured]
        sr.ContentSequence.extend([born, experience])

        items = []
        def walk(ds):
            for item in ds.get("ContentSequence", []):
                code = item.ConceptNameCodeSequence[0]
                items.append((code.CodeValue, item.get("TextValue")))
                walk(item)
        walk(self.tool.deidentify(sr))
        self.assertIn(("121013", "REMOVED"), items)               # Device Observer Name
        self.assertFalse([code for code, _ in items if code in ("121031", "C54627")])
        self.assertIn(("112039", "Nodule 1"), items)              # the tracking label stays


if __name__ == "__main__":
    unittest.main()

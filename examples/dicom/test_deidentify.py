"""Tests for Part 13's de-identifier. Needs the example studies: python3 generate.py first.

    python3 -m unittest -v test_deidentify
"""
import unittest
from datetime import date

import numpy as np
import pydicom

from common import DATA
from deidentify import Deidentifier, Refused

KEY = b"a test key, long enough"
IDENTIFIERS = ["Ahmed", "Farah", "RV-1001", "19610314", "RV-A0412", "RV-A0957", "Riverside", "Rahim", "Lee^Sam", "CT01"]


def strings(ds):
    """Every text value in a dataset, nested sequences included."""
    for element in ds:
        if element.VR == "SQ":
            for item in element.value:
                yield from strings(item)
        elif element.VR in ("PN", "LO", "SH", "ST", "LT", "UT", "DA", "CS", "AE", "UC"):
            yield str(element.value)


def ct(study="ct-2026-12", n=27):
    return pydicom.dcmread(DATA / study / f"CT{n:03d}.dcm")


class DeidentifyTest(unittest.TestCase):
    def setUp(self):
        self.tool = Deidentifier(KEY)

    def test_no_identifier_is_left(self):
        out = self.tool.deidentify(ct())
        text = " ".join(strings(out)) + " " + " ".join(strings(out.file_meta))
        for identifier in IDENTIFIERS:
            self.assertNotIn(identifier, text)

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
        self.assertEqual(codes, ["113100", "113107", "113108"])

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
            text = " ".join(strings(ds))
            for identifier in IDENTIFIERS:
                self.assertNotIn(identifier, text, ds.Modality)

    def test_pixels_are_not_changed_otherwise(self):
        self.assertTrue(np.array_equal(self.tool.deidentify(ct()).pixel_array, ct().pixel_array))


if __name__ == "__main__":
    unittest.main()

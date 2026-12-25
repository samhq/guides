"""Part 11: a segmentation (DICOM SEG) and a measurement report (DICOM SR, TID 1500) for the nodule.

    python3 reports.py

For each CT study: find the nodule (pixels.nodule_size), save its outline as a SEG, save its
size as a Structured Report that points at the SEG and the images, and store both in Orthanc
with STOW-RS. Then read the measurements back out of the two reports and compare them.
"""
from __future__ import annotations

import highdicom as hd
import numpy as np
import pydicom
from dicomweb_client.api import DICOMwebClient
from pydicom.sr.codedict import codes

from common import DATA, DICOMWEB, OUT, uid
from pixels import load_series, nodule_size

MANUFACTURER = dict(manufacturer="Health Data Guides", manufacturer_model_name="Nodule finder (example)",
                    software_versions="1.0", device_serial_number="1")
NODULE = hd.sr.CodedConcept("27925004", "SCT", "Nodule")          # SNOMED CT: nodule
LUNG = hd.sr.CodedConcept("3341006", "SCT", "Right lung")         # SNOMED CT: right lung structure


def make_seg(slices: list[pydicom.Dataset], mask: np.ndarray, folder: str) -> hd.seg.Segmentation:
    """A binary segmentation: one segment, the nodule, with a frame for each source slice it touches."""
    description = hd.seg.SegmentDescription(
        segment_number=1,
        segment_label="Nodule 1",
        segmented_property_category=codes.SCT.MorphologicallyAbnormalStructure,
        segmented_property_type=NODULE,
        algorithm_type=hd.seg.SegmentAlgorithmTypeValues.AUTOMATIC,
        algorithm_identification=hd.AlgorithmIdentificationSequence(
            name="Nodule finder (example)", version="1.0", family=codes.DCM.ArtificialIntelligence),
        tracking_uid=uid("nodule-1"),          # the same nodule in both studies: same tracking UID
        tracking_id="Nodule 1",
        anatomic_regions=[LUNG],
        display_color=hd.color.CIELabColor.from_string("orange"),   # the colour viewers draw it in
    )
    keep = [i for i in range(len(slices)) if mask[i].any()]
    return hd.seg.Segmentation(
        source_images=[slices[i] for i in keep],
        pixel_array=mask[keep].astype(np.uint8),
        segmentation_type=hd.seg.SegmentationTypeValues.BINARY,
        segment_descriptions=[description],
        series_instance_uid=uid(folder, "seg-series"),
        series_number=100,
        sop_instance_uid=uid(folder, "seg"),
        instance_number=1,
        series_description="Nodule segmentation",
        **MANUFACTURER,
    )


def make_sr(slices: list[pydicom.Dataset], seg: hd.seg.Segmentation, size: dict, folder: str) -> hd.sr.Comprehensive3DSR:
    """A TID 1500 measurement report: one volumetric finding, with its diameter and volume."""
    observer = hd.sr.ObserverContext(
        observer_type=codes.DCM.Device,
        observer_identifying_attributes=hd.sr.DeviceObserverIdentifyingAttributes(
            uid=uid("device", "nodule-finder"), name="Nodule finder (example)"))
    measurements = [
        hd.sr.Measurement(name=codes.SCT.Diameter, value=size["diameter_mm"], unit=codes.UCUM.Millimeter),
        hd.sr.Measurement(name=codes.SCT.Volume, value=size["volume_mm3"], unit=codes.UCUM.CubicMillimeter),
    ]
    finding = hd.sr.VolumetricROIMeasurementsAndQualitativeEvaluations(
        tracking_identifier=hd.sr.TrackingIdentifier(uid=uid("nodule-1"), identifier="Nodule 1"),
        referenced_segment=hd.sr.ReferencedSegment(sop_class_uid=seg.SOPClassUID, sop_instance_uid=seg.SOPInstanceUID,
                                                   segment_number=1, source_images=[
                                                       hd.sr.SourceImageForSegmentation.from_source_image(s)
                                                       for s in slices if s.SOPInstanceUID in seg_sources(seg)]),
        finding_type=NODULE,
        finding_sites=[hd.sr.FindingSite(anatomic_location=LUNG)],
        measurements=measurements,
    )
    report = hd.sr.MeasurementReport(
        observation_context=hd.sr.ObservationContext(observer_device_context=observer),
        procedure_reported=hd.sr.CodedConcept("29252-4", "LN", "CT Chest WO contrast"),
        imaging_measurements=[finding],
        title=codes.DCM.ImagingMeasurementReport,
    )
    return hd.sr.Comprehensive3DSR(
        evidence=[*slices, seg],
        content=report,
        series_instance_uid=uid(folder, "sr-series"),
        series_number=200,
        sop_instance_uid=uid(folder, "sr"),
        instance_number=1,
        series_description="Nodule measurements",
        manufacturer=MANUFACTURER["manufacturer"],
        is_complete=True,
        is_final=True,
    )


def seg_sources(seg: pydicom.Dataset) -> set[str]:
    return {ref.ReferencedSOPInstanceUID
            for series in seg.ReferencedSeriesSequence for ref in series.ReferencedInstanceSequence}


def read_measurements(sr: pydicom.Dataset) -> dict:
    """Read the measurements back out of a report, the way a viewer or a script would."""
    parsed = hd.sr.Comprehensive3DSR.from_dataset(sr)
    out = {}
    for group in parsed.content.get_volumetric_roi_measurement_groups():
        for m in group.get_measurements():
            out[m.name.meaning] = (m.value, m.unit.value)
    return out


def show_tree(items, depth: int = 1) -> None:
    """Print an SR's content tree: relationship, value type, concept name and value, nested."""
    for item in items:
        name = item.ConceptNameCodeSequence[0].CodeMeaning
        kind = item.ValueType
        value = {"CODE": lambda: item.ConceptCodeSequence[0].CodeMeaning,
                 "NUM": lambda: f"{item.MeasuredValueSequence[0].NumericValue} "
                                f"{item.MeasuredValueSequence[0].MeasurementUnitsCodeSequence[0].CodeValue}",
                 "TEXT": lambda: item.TextValue,
                 "UIDREF": lambda: item.UID[:24] + "...",
                 "IMAGE": lambda: "(a reference to an image or segment)"}.get(kind, lambda: "")()
        print("  " * depth + f"{item.get('RelationshipType', ''):15} {kind:9} {name}: {value}")
        if "ContentSequence" in item:
            show_tree(item.ContentSequence, depth + 1)


def main() -> None:
    client = DICOMwebClient(url=DICOMWEB)
    OUT.mkdir(exist_ok=True)
    results = {}
    for folder in ("ct-2026-06", "ct-2026-12"):
        volume, slices = load_series(DATA / folder)
        size = nodule_size(volume, slices)
        seg = make_seg(slices, size["mask"], folder)
        sr = make_sr(slices, seg, size, folder)
        seg.save_as(OUT / f"{folder}-seg.dcm")
        sr.save_as(OUT / f"{folder}-sr.dcm")
        response = client.store_instances([seg, sr])
        stored = len(response.get("ReferencedSOPSequence", []))
        results[folder] = read_measurements(pydicom.dcmread(OUT / f"{folder}-sr.dcm"))
        print(f"{folder}: SEG with {seg.NumberOfFrames} frame(s), SR {sr.SOPClassUID.name}; stored {stored} of 2")
        for name, (value, unit) in results[folder].items():
            print(f"    {name}: {value} {unit}")
    sr = pydicom.dcmread(OUT / "ct-2026-12-sr.dcm")
    print(f"\nThe December report's content tree:\n  {sr.ConceptNameCodeSequence[0].CodeMeaning} ({sr.ValueType})")
    show_tree(sr.ContentSequence)
    before, after = (results[f]["Diameter"][0] for f in ("ct-2026-06", "ct-2026-12"))
    print(f"Nodule 1 grew from {before} mm to {after} mm in six months")


if __name__ == "__main__":
    main()

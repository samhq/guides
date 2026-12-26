"""Part 14: scheduled workflow. An order becomes a worklist entry, the scanner picks it up,
reports the procedure with MPPS, and sends its images with the order's identifiers.

    python3 worklist.py
    python3 worklist.py --no-ris      the RIS is down: the scanner carries on without MPPS

1. The order: a FHIR ServiceRequest for a chest CT for a new patient, Nayeem Mahmud.
2. The RIS turns it into a modality worklist entry in Orthanc (Orthanc's worklist REST API).
3. The scanner (AE title CT01) asks for its worklist with C-FIND.
4. The scanner reports "in progress", then "completed", with MPPS (N-CREATE, N-SET) to the RIS.
   Orthanc does not accept MPPS, so the RIS here is a small pynetdicom service in this script.
5. The scanner sends the images (C-STORE). They carry the worklist's patient, accession number
   and Study Instance UID, so they match the order without anyone retyping anything.
6. On "completed", the RIS removes the worklist entry.
"""
from __future__ import annotations

import argparse
import time
from datetime import datetime

import pydicom
import requests
from pydicom.dataset import Dataset
from pynetdicom import AE, evt
from pynetdicom.sop_class import (
    CTImageStorage, ModalityPerformedProcedureStep, ModalityWorklistInformationFind,
)

from common import DATA, FHIR, ORTHANC, ORTHANC_AET, ORTHANC_HOST, ORTHANC_PORT, uid

SCANNER_AET = "CT01"
RIS_AET, RIS_PORT = "RIS", 11113
ACCESSION = "RV-A1001"
TODAY = datetime.now().strftime("%Y%m%d")


def place_order() -> dict:
    """1. The clinician's order, in FHIR. Conditional create: running again finds the same one."""
    patient = {"resourceType": "Patient", "identifier": [{"system": "http://riverside-clinic.example/mrn", "value": "RV-1002"}],
               "name": [{"family": "Mahmud", "given": ["Nayeem"]}], "gender": "male", "birthDate": "1958-09-02"}
    order = {"resourceType": "ServiceRequest", "status": "active", "intent": "order",
             "identifier": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": "ACSN"}]},
                             "system": "http://riverside-clinic.example/accession", "value": ACCESSION}],
             "code": {"coding": [{"system": "http://loinc.org", "code": "29252-4", "display": "CT Chest WO contrast"}]},
             "subject": {"reference": "urn:uuid:karim"}, "occurrenceDateTime": datetime.now().strftime("%Y-%m-%d"),
             "reasonCode": [{"text": "Persistent cough"}]}
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": [
        {"fullUrl": "urn:uuid:karim", "resource": patient,
         "request": {"method": "PUT", "url": "Patient?identifier=http://riverside-clinic.example/mrn|RV-1002"}},
        {"resource": order, "request": {"method": "PUT",
                                        "url": f"ServiceRequest?identifier=http://riverside-clinic.example/accession|{ACCESSION}"}},
    ]}
    r = requests.post(FHIR, json=bundle, headers={"Content-Type": "application/fhir+json"})
    r.raise_for_status()
    return order


def schedule(order: dict) -> str:
    """2. The RIS makes a worklist entry from the order. Returns its id in Orthanc."""
    for old in requests.get(f"{ORTHANC}/worklists/", params={"format": "Simplify"}).json():
        if old["Tags"].get("AccessionNumber") == ACCESSION:
            requests.delete(f"{ORTHANC}/worklists/{old['ID']}")
    body = {"Tags": {
        "PatientName": "Mahmud^Nayeem", "PatientID": "RV-1002", "PatientBirthDate": "19580902", "PatientSex": "M",
        "AccessionNumber": ACCESSION,
        "StudyInstanceUID": uid("worklist", ACCESSION, "study"),
        "RequestedProcedureID": "RP1001",
        "RequestedProcedureDescription": "CT CHEST WITHOUT CONTRAST",
        "ReferringPhysicianName": "Lee^Sam^^Dr",
        "ScheduledProcedureStepSequence": [{
            "ScheduledStationAETitle": SCANNER_AET,
            "Modality": "CT",
            "ScheduledProcedureStepStartDate": TODAY,
            "ScheduledProcedureStepStartTime": "140000",
            "ScheduledProcedureStepID": "SPS1001",
            "ScheduledProcedureStepDescription": "CT chest without contrast",
        }],
    }}
    r = requests.post(f"{ORTHANC}/worklists/create", json=body)
    r.raise_for_status()
    return r.json()["ID"]


def query_worklist() -> list[Dataset]:
    """3. The scanner's C-FIND: what is scheduled for me, today?"""
    query = Dataset()
    query.PatientName = query.PatientID = query.PatientBirthDate = query.PatientSex = ""
    query.AccessionNumber = query.StudyInstanceUID = query.RequestedProcedureID = query.RequestedProcedureDescription = ""
    step = Dataset()
    step.ScheduledStationAETitle = SCANNER_AET
    step.ScheduledProcedureStepStartDate = TODAY
    step.Modality = "CT"
    step.ScheduledProcedureStepID = step.ScheduledProcedureStepDescription = ""
    query.ScheduledProcedureStepSequence = [step]
    ae = AE(ae_title=SCANNER_AET)
    ae.add_requested_context(ModalityWorklistInformationFind)
    assoc = ae.associate(ORTHANC_HOST, ORTHANC_PORT, ae_title=ORTHANC_AET)
    items, final = [], None
    for status, identifier in assoc.send_c_find(query, ModalityWorklistInformationFind):
        if status and status.Status in (0xFF00, 0xFF01):
            items.append(identifier)
        elif status:
            final = status.Status
    assoc.release()
    if final != 0x0000:
        raise SystemExit(f"Worklist query failed with status 0x{final:04X}")
    return items


class Ris:
    """4 and 6. A tiny RIS that accepts MPPS, and removes the worklist entry when a step completes."""

    def __init__(self, worklist_id: str):
        self.worklist_id = worklist_id
        self.steps: dict[str, Dataset] = {}
        self.events: list[str] = []
        ae = AE(ae_title=RIS_AET)
        ae.add_supported_context(ModalityPerformedProcedureStep)
        # Only the scanner in this script calls the RIS, so it listens on this computer alone.
        self.server = ae.start_server(("localhost", RIS_PORT), block=False, evt_handlers=[
            (evt.EVT_N_CREATE, self.on_create), (evt.EVT_N_SET, self.on_set)])

    def on_create(self, event):
        step = event.attribute_list
        self.steps[event.request.AffectedSOPInstanceUID] = step
        self.events.append(f"N-CREATE {step.PerformedProcedureStepStatus}")
        return 0x0000, step

    def on_set(self, event):
        step = self.steps[event.request.RequestedSOPInstanceUID]
        step.update(event.modification_list)
        self.events.append(f"N-SET {step.PerformedProcedureStepStatus}")
        if step.PerformedProcedureStepStatus == "COMPLETED":
            requests.delete(f"{ORTHANC}/worklists/{self.worklist_id}")
            self.events.append("worklist entry removed")
        return 0x0000, step


def perform(item: Dataset, use_ris: bool = True) -> tuple[list[Dataset], list[int], str]:
    """4 and 5. The scanner: MPPS in progress, acquire (here: relabel the example slices with
    the worklist's values), MPPS completed with the series it made, then C-STORE to the PACS.
    If the RIS cannot be reached, the scanner carries on: the images matter more than MPPS."""
    mpps_uid = uid("mpps", ACCESSION)
    series_uid = uid("worklist", ACCESSION, "series")
    started = datetime.now()
    step = item.ScheduledProcedureStepSequence[0]

    assoc = None
    if use_ris:
        ae = AE(ae_title=SCANNER_AET)
        ae.add_requested_context(ModalityPerformedProcedureStep)
        assoc = ae.associate("localhost", RIS_PORT, ae_title=RIS_AET)
    mpps = "sent"
    if assoc is None or not assoc.is_established:
        mpps = "not sent: the RIS could not be reached"
        assoc = None
    attrs = Dataset()
    # The N-CREATE: PS3.4 F.7.2 lists what must be present. Type 2 attributes are sent empty
    # when the scanner has no value; a real scanner fills more of them.
    attrs.PatientName, attrs.PatientID = item.PatientName, item.PatientID
    attrs.PatientBirthDate, attrs.PatientSex = item.PatientBirthDate, item.PatientSex
    attrs.ReferencedPatientSequence = []
    attrs.PerformedProcedureStepID = "PPS1001"
    attrs.PerformedStationAETitle = SCANNER_AET
    attrs.PerformedStationName = "CT ROOM 1"
    attrs.PerformedLocation = "Imaging room 1"
    attrs.PerformedProcedureStepStartDate = started.strftime("%Y%m%d")
    attrs.PerformedProcedureStepStartTime = started.strftime("%H%M%S")
    attrs.PerformedProcedureStepStatus = "IN PROGRESS"
    attrs.PerformedProcedureStepDescription = step.ScheduledProcedureStepDescription
    attrs.PerformedProcedureTypeDescription = ""
    attrs.ProcedureCodeSequence = []
    attrs.PerformedProcedureStepEndDate = attrs.PerformedProcedureStepEndTime = ""
    attrs.PerformedProtocolCodeSequence = []
    attrs.Modality = "CT"
    attrs.StudyID = "1001"
    ssa = Dataset()                       # which scheduled step this performs
    ssa.StudyInstanceUID = item.StudyInstanceUID
    ssa.AccessionNumber = item.AccessionNumber
    ssa.RequestedProcedureID = item.RequestedProcedureID
    ssa.RequestedProcedureDescription = item.RequestedProcedureDescription
    ssa.ScheduledProcedureStepID = step.ScheduledProcedureStepID
    ssa.ScheduledProcedureStepDescription = step.ScheduledProcedureStepDescription
    ssa.ScheduledProtocolCodeSequence = []
    ssa.ReferencedStudySequence = []
    ssa.PlacerOrderNumberImagingServiceRequest = ssa.FillerOrderNumberImagingServiceRequest = ""
    attrs.ScheduledStepAttributesSequence = [ssa]
    attrs.PerformedSeriesSequence = []
    if assoc:
        assoc.send_n_create(attrs, ModalityPerformedProcedureStep, mpps_uid)

    # The scanner ties each image to its scheduled step with the Request Attributes Sequence:
    # that, not the patient's name, is how Scheduled Workflow matches images to the order.
    request = Dataset()
    request.RequestedProcedureID = item.RequestedProcedureID
    request.ScheduledProcedureStepID = step.ScheduledProcedureStepID
    request.ScheduledProcedureStepDescription = step.ScheduledProcedureStepDescription
    request.AccessionNumber = item.AccessionNumber
    images = []
    for i, f in enumerate(sorted((DATA / "ct-2026-12").glob("*.dcm"))[:10]):
        ds = pydicom.dcmread(f)
        ds.PatientName, ds.PatientID = item.PatientName, item.PatientID
        ds.PatientBirthDate, ds.PatientSex = item.PatientBirthDate, item.PatientSex
        ds.PatientAge = ""
        ds.AccessionNumber, ds.StudyInstanceUID = item.AccessionNumber, item.StudyInstanceUID
        ds.StudyDate = ds.SeriesDate = ds.ContentDate = ds.AcquisitionDate = started.strftime("%Y%m%d")
        ds.StudyDescription = item.RequestedProcedureDescription
        ds.SeriesInstanceUID = series_uid
        ds.SOPInstanceUID = ds.file_meta.MediaStorageSOPInstanceUID = uid("worklist", ACCESSION, "instance", str(i))
        # A new acquisition has its own frame of reference and study ID: copying Farah's would
        # tell software that Nayeem's images share her coordinate system.
        ds.FrameOfReferenceUID = uid("worklist", ACCESSION, "frame-of-reference")
        ds.StudyID = "1001"
        ds.RequestAttributesSequence = [request]
        images.append(ds)

    done = Dataset()
    done.PerformedProcedureStepStatus = "COMPLETED"
    done.PerformedProcedureStepEndDate = datetime.now().strftime("%Y%m%d")
    done.PerformedProcedureStepEndTime = datetime.now().strftime("%H%M%S")
    series = Dataset()
    series.SeriesInstanceUID = series_uid
    series.SeriesDescription = "Axial 5 mm"
    series.RetrieveAETitle = ORTHANC_AET
    series.PerformingPhysicianName = ""
    series.ProtocolName = "Chest routine"
    series.OperatorsName = ""
    series.ReferencedNonImageCompositeSOPInstanceSequence = []
    series.ReferencedImageSequence = []
    for ds in images:
        ref = Dataset()
        ref.ReferencedSOPClassUID, ref.ReferencedSOPInstanceUID = ds.SOPClassUID, ds.SOPInstanceUID
        series.ReferencedImageSequence.append(ref)
    done.PerformedSeriesSequence = [series]
    if assoc:
        assoc.send_n_set(done, ModalityPerformedProcedureStep, mpps_uid)
        assoc.release()

    ae = AE(ae_title=SCANNER_AET)
    ae.add_requested_context(CTImageStorage)
    assoc = ae.associate(ORTHANC_HOST, ORTHANC_PORT, ae_title=ORTHANC_AET)
    statuses = [assoc.send_c_store(ds).Status for ds in images]
    assoc.release()
    return images, statuses, mpps


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-ris", action="store_true", help="leave the RIS off, as if it were down")
    args = parser.parse_args()
    order = place_order()
    print(f"1. Order: ServiceRequest for {order['code']['coding'][0]['display']}, accession {ACCESSION}")
    worklist_id = schedule(order)
    print(f"2. Worklist entry created in Orthanc: {worklist_id}")
    items = query_worklist()
    print(f"3. C-FIND from {SCANNER_AET}: {len(items)} scheduled")
    for item in items:
        print(f"     {item.PatientName}  {item.PatientID}  {item.AccessionNumber}  "
              f"{item.ScheduledProcedureStepSequence[0].ScheduledProcedureStepDescription}")
    item = next(i for i in items if i.AccessionNumber == ACCESSION)
    ris = None if args.no_ris else Ris(worklist_id)
    try:
        images, statuses, mpps = perform(item, use_ris=ris is not None)
        time.sleep(0.3)
    finally:
        if ris:
            ris.server.shutdown()
    print(f"4. MPPS at the RIS: {', '.join(ris.events) if ris else mpps}")
    print(f"5. C-STORE: {statuses.count(0)} of {len(images)} images stored")
    found = requests.post(f"{ORTHANC}/tools/find", json={"Level": "Study", "Query": {"AccessionNumber": ACCESSION},
                                                          "Expand": True}).json()
    tags = found[0]["MainDicomTags"] if found else {}
    print(f"   Orthanc has accession {tags.get('AccessionNumber')} with Study Instance UID "
          f"{'matching' if tags.get('StudyInstanceUID') == item.StudyInstanceUID else 'NOT matching'} the worklist")
    remaining = [w for w in requests.get(f"{ORTHANC}/worklists/", params={"format": "Simplify"}).json()
                 if w["Tags"].get("AccessionNumber") == ACCESSION]
    print(f"6. Worklist entries left for {ACCESSION}: {len(remaining)}")
    if remaining:
        print("   With no MPPS \"completed\", nobody removed it. Run worklist.py again (it replaces the entry),\n"
              f"   or delete it: curl -X DELETE {ORTHANC}/worklists/{remaining[0]['ID']}")


if __name__ == "__main__":
    main()

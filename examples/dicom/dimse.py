"""Part 8: classic DICOM networking (DIMSE) with pynetdicom, against Orthanc.

    python3 dimse.py

1. C-ECHO: is Orthanc there, and will it talk to us?
2. C-STORE: send the June CT and the radiograph.
3. C-FIND: which studies does Orthanc hold for patient RV-1001?
4. C-MOVE: ask Orthanc to send the June CT to us. Orthanc opens a second association, back to
   our own storage service, which runs in this script on port 11112.
5. C-GET: the same, over the one association we opened.
"""
from __future__ import annotations

import time
from pathlib import Path

import pydicom
from pydicom.dataset import Dataset
from pynetdicom import AE, StoragePresentationContexts, evt
from pynetdicom.sop_class import (
    Comprehensive3DSRStorage, CTImageStorage, ComputedRadiographyImageStorage,
    PatientRootQueryRetrieveInformationModelGet, SegmentationStorage,
    StudyRootQueryRetrieveInformationModelFind, StudyRootQueryRetrieveInformationModelMove, Verification,
)

# Every kind of object the guide's studies hold: the CTs, the radiograph, and Part 11's SEG and SR.
STORED_KINDS = (CTImageStorage, ComputedRadiographyImageStorage, SegmentationStorage, Comprehensive3DSRStorage)

from common import DATA, ORTHANC_AET, ORTHANC_HOST, ORTHANC_PORT, OUR_AET, OUR_PORT


def associate(*contexts, roles=None):
    """Open an association with Orthanc, proposing these abstract syntaxes."""
    ae = AE(ae_title=OUR_AET)
    for context in contexts:
        ae.add_requested_context(context)
    assoc = ae.associate(ORTHANC_HOST, ORTHANC_PORT, ae_title=ORTHANC_AET, ext_neg=roles)
    if not assoc.is_established:
        raise SystemExit(f"Could not associate with {ORTHANC_AET} at {ORTHANC_HOST}:{ORTHANC_PORT}")
    return assoc


def echo() -> int:
    assoc = associate(Verification)
    status = assoc.send_c_echo()
    assoc.release()
    return status.Status


def store(files: list[Path]) -> list[int]:
    assoc = associate(CTImageStorage, ComputedRadiographyImageStorage)
    statuses = [assoc.send_c_store(pydicom.dcmread(f)).Status for f in files]
    assoc.release()
    return statuses


def find_studies(patient_id: str) -> list[Dataset]:
    query = Dataset()
    query.QueryRetrieveLevel = "STUDY"
    query.PatientID = patient_id
    # Empty attributes are "return keys": please fill these in.
    query.StudyInstanceUID = query.StudyDate = query.StudyDescription = query.AccessionNumber = ""
    query.ModalitiesInStudy = query.NumberOfStudyRelatedInstances = ""
    assoc = associate(StudyRootQueryRetrieveInformationModelFind)
    matches = []
    for status, identifier in assoc.send_c_find(query, StudyRootQueryRetrieveInformationModelFind):
        if status and status.Status in (0xFF00, 0xFF01):    # pending: one match
            matches.append(identifier)
    assoc.release()
    return sorted(matches, key=lambda d: d.StudyDate)


def move_study(study_uid: str) -> tuple[int, int]:
    """C-MOVE: Orthanc sends the study to the AE title we name (LEARNER), which it must know."""
    received = []

    def on_store(event):
        received.append(event.dataset.SOPInstanceUID)
        return 0x0000

    scp = AE(ae_title=OUR_AET)
    scp.supported_contexts = StoragePresentationContexts
    # With examples/dicom/docker-compose.yml, Orthanc opens this second association from its own
    # container, to host.docker.internal, not to this computer's loopback address, so this
    # receiver listens on every interface (in the workbench, Orthanc shares localhost with you).
    # It accepts only stores, and only while the C-MOVE runs.
    server = scp.start_server(("0.0.0.0", OUR_PORT), block=False, evt_handlers=[(evt.EVT_C_STORE, on_store)])
    try:
        query = Dataset()
        query.QueryRetrieveLevel = "STUDY"
        query.StudyInstanceUID = study_uid
        assoc = associate(StudyRootQueryRetrieveInformationModelMove)
        final = None
        for status, _ in assoc.send_c_move(query, OUR_AET, StudyRootQueryRetrieveInformationModelMove):
            if status:
                final = status.Status
        assoc.release()
        time.sleep(0.5)
    finally:
        server.shutdown()
    return final, len(received)


def get_study(study_uid: str) -> tuple[int, int]:
    """C-GET: Orthanc sends the instances back over our own association. We must offer to
    receive them: a storage context for each kind of object in the study, with us in the SCP role.
    Leave one out, and Orthanc cannot send those instances: after Part 11, a SEG and an SR."""
    from pynetdicom.pdu_primitives import SCP_SCU_RoleSelectionNegotiation

    received = []
    roles = []
    for sop_class in STORED_KINDS:
        role = SCP_SCU_RoleSelectionNegotiation()
        role.sop_class_uid = sop_class
        role.scp_role = True
        role.scu_role = False
        roles.append(role)

    def on_store(event):
        received.append(event.dataset.SOPInstanceUID)
        return 0x0000

    ae = AE(ae_title=OUR_AET)
    ae.add_requested_context(PatientRootQueryRetrieveInformationModelGet)
    for sop_class in STORED_KINDS:
        ae.add_requested_context(sop_class)
    assoc = ae.associate(ORTHANC_HOST, ORTHANC_PORT, ae_title=ORTHANC_AET, ext_neg=roles,
                         evt_handlers=[(evt.EVT_C_STORE, on_store)])
    query = Dataset()
    query.QueryRetrieveLevel = "STUDY"
    query.PatientID = "RV-1001"
    query.StudyInstanceUID = study_uid
    final = None
    for status, _ in assoc.send_c_get(query, PatientRootQueryRetrieveInformationModelGet):
        if status:
            final = status.Status
    assoc.release()
    return final, len(received)


def main() -> None:
    print(f"1. C-ECHO: status 0x{echo():04X}")
    files = sorted((DATA / "ct-2026-06").glob("*.dcm")) + [DATA / "cr-2026-12" / "CR001.dcm"]
    statuses = store(files)
    print(f"2. C-STORE: sent {len(files)} instances, {statuses.count(0)} stored (status 0x0000)")
    studies = find_studies("RV-1001")
    print(f"3. C-FIND: {len(studies)} studies for RV-1001")
    for s in studies:
        print(f"     {s.StudyDate}  {s.AccessionNumber}  {s.ModalitiesInStudy}  {s.StudyDescription}"
              f"  ({s.NumberOfStudyRelatedInstances} instances)")
    june = next((s for s in studies if s.StudyDate == "20260618"), None)
    if june is None:
        print("4. C-MOVE and 5. C-GET: skipped, because C-FIND found no June study to fetch.\n"
              "   (An empty answer is not an error in DICOM: check the AE title and the query.)")
        return
    status, count = move_study(june.StudyInstanceUID)
    print(f"4. C-MOVE: final status 0x{status:04X}, {count} instances received by {OUR_AET}")
    status, count = get_study(june.StudyInstanceUID)
    print(f"5. C-GET:  final status 0x{status:04X}, {count} instances received")


if __name__ == "__main__":
    main()

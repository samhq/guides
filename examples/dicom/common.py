"""Settings and small helpers shared by the DICOM guide's examples."""
from __future__ import annotations

import os
from pathlib import Path

import uuid

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"          # generate.py writes the example studies here
OUT = HERE / "out"            # labs write pictures and other output here


def shown(path: Path) -> str:
    """A path as the guide prints it: from the top of the repository, the same on any machine."""
    try:
        return str(Path(path).resolve().relative_to(HERE.parent.parent))
    except ValueError:
        return str(path)

# Orthanc: its REST API, its DICOMweb root, and its classic DICOM address.
ORTHANC = os.environ.get("ORTHANC_URL", "http://localhost:8042")
DICOMWEB = f"{ORTHANC}/dicom-web"
ORTHANC_HOST = os.environ.get("ORTHANC_HOST", "localhost")
ORTHANC_PORT = int(os.environ.get("ORTHANC_DICOM_PORT", "4242"))
ORTHANC_AET = "ORTHANC"

# This computer, as a DICOM node. Orthanc knows it as LEARNER (see docker-compose.yml).
OUR_AET = os.environ.get("LEARNER_AET", "LEARNER")
OUR_PORT = int(os.environ.get("LEARNER_PORT", "11112"))

FHIR = os.environ.get("FHIR_BASE", "http://localhost:8080/fhir")


NAMESPACE = uuid.UUID("5d0f3c1e-6a43-4c2e-9a7e-2f6d0b1c9e11")


def uid(*parts: str) -> str:
    """A UID that is always the same for the same parts. It is "2.25." followed by a UUID
    written as one decimal number, which needs no registered root (PS3.5 Annex B.2). The UUID
    is a name-based one (version 5), so the same parts give the same UID on every run."""
    return f"2.25.{uuid.uuid5(NAMESPACE, '/'.join(parts)).int}"

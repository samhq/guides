"""Part 10: what a web viewer asks the archive for, step by step, the way OHIF does over DICOMweb.

    python3 viewer.py

Prints the OHIF address of the December CT, then makes the same kinds of request OHIF makes
to open it, timing each: the study list, the series, every instance's metadata, and the
pixels of one slice, then of the whole series.
"""
import time

import requests

from common import DICOMWEB, ORTHANC

JSON = {"Accept": "application/dicom+json"}
FRAMES = {"Accept": 'multipart/related; type="application/octet-stream"; transfer-syntax=*'}


def timed(label: str, method, *args, **kwargs):
    start = time.perf_counter()
    response = method(*args, **kwargs)
    response.raise_for_status()
    ms = (time.perf_counter() - start) * 1000
    print(f"   {label:52} {response.status_code}  {len(response.content):>9} bytes  {ms:6.0f} ms")
    return response


def main() -> None:
    study = requests.get(f"{DICOMWEB}/studies", params={"AccessionNumber": "RV-A0957"}, headers=JSON).json()[0]
    study_uid = study["0020000D"]["Value"][0]
    print(f"Open the December CT in OHIF:\n   {ORTHANC}/ohif/viewer?StudyInstanceUIDs={study_uid}\n")

    print("What the viewer asks for:")
    timed("1. study list (QIDO-RS /studies)", requests.get, f"{DICOMWEB}/studies",
          params={"limit": 25, "includefield": "00081030,00080060"}, headers=JSON)
    series = timed("2. the study's series (QIDO-RS .../series)", requests.get,
                   f"{DICOMWEB}/studies/{study_uid}/series", headers=JSON).json()
    ct = next(s for s in series if s["00080060"]["Value"][0] == "CT")
    series_uid = ct["0020000E"]["Value"][0]
    metadata = timed("3. every instance's metadata (WADO-RS .../metadata)", requests.get,
                     f"{DICOMWEB}/studies/{study_uid}/series/{series_uid}/metadata", headers=JSON).json()
    # Stack the slices by position along the patient's long axis, not by InstanceNumber (Part 7).
    # safety-ok: a sort key (slice position); no value is passed on
    metadata.sort(key=lambda m: float(m["00200032"]["Value"][2]))
    middle = metadata[len(metadata) // 2]["00080018"]["Value"][0]
    timed("4. the pixels of the slice on screen (.../frames/1)", requests.get,
          f"{DICOMWEB}/studies/{study_uid}/series/{series_uid}/instances/{middle}/frames/1", headers=FRAMES)
    start = time.perf_counter()
    total = 0
    for m in metadata:
        sop = m["00080018"]["Value"][0]
        r = requests.get(f"{DICOMWEB}/studies/{study_uid}/series/{series_uid}/instances/{sop}/frames/1", headers=FRAMES)
        r.raise_for_status()
        total += len(r.content)
    print(f"   {'5. then the rest, slice by slice, to scroll through':52} 200  {total:>9} bytes  "
          f"{(time.perf_counter() - start) * 1000:6.0f} ms ({len(metadata)} requests)")
    page = requests.get(f"{ORTHANC}/ohif/")
    print(f"\nOHIF itself: {ORTHANC}/ohif/ -> {page.status_code}, {len(page.content)} bytes of HTML")


if __name__ == "__main__":
    main()

"""Part 9: DICOMweb against Orthanc: store (STOW-RS), search (QIDO-RS) and retrieve (WADO-RS).

    python3 dicomweb_lab.py

Uses dicomweb-client for most calls, and plain HTTP (requests) where it helps to see the
request itself. Every call goes through one requests session, so a setting such as a user and
password (Part 15) applies to all of them. Writes a rendered PNG and the metadata of one instance
to out/.
"""
import json

import pydicom
import requests
from dicomweb_client.api import DICOMwebClient

from common import DATA, DICOMWEB, OUT

session = requests.Session()                 # every request, the client's and our own, goes through this
client = DICOMwebClient(url=DICOMWEB, session=session)
OUT.mkdir(exist_ok=True)

# 1. STOW-RS: store the December CT. One POST, a multipart body of DICOM files.
files = sorted((DATA / "ct-2026-12").glob("*.dcm"))
response = client.store_instances([pydicom.dcmread(f) for f in files])
stored = response.get("ReferencedSOPSequence", [])
failed = response.get("FailedSOPSequence", [])
print(f"1. STOW-RS: {len(files)} instances sent, {len(stored)} stored, {len(failed)} failed")

# 2. QIDO-RS: search for studies. The answer is DICOM JSON: tags as keys, VR and Value inside.
r = session.get(f"{DICOMWEB}/studies", params={"PatientID": "RV-1001", "includefield": "StudyDescription"},
                 headers={"Accept": "application/dicom+json"})
studies = r.json()
print(f"2. QIDO-RS: GET /studies?PatientID=RV-1001 -> {r.status_code}, {len(studies)} studies")
for s in sorted(studies, key=lambda s: s["00080020"]["Value"][0]):
    print(f"     {s['00080020']['Value'][0]}  {s['00080050']['Value'][0]}  {s['00081030']['Value'][0]}")
december = next(s for s in studies if s["00080020"]["Value"][0] == "20261217" and "CT" in s["00080061"]["Value"])
study_uid = december["0020000D"]["Value"][0]
print("   One study in DICOM JSON, three of its attributes:")
print("     " + json.dumps({k: december[k] for k in ("00080020", "00100010", "0020000D")}))

# 3. Search further down: the study's series, then a series' instances.
series = client.search_for_series(study_uid)
ct = next(s for s in series if s["00080060"]["Value"][0] == "CT")    # after Part 11 there are SEG and SR series too
series_uid = ct["0020000E"]["Value"][0]
instances = client.search_for_instances(study_uid, series_uid, fields=["InstanceNumber"])
instances.sort(key=lambda i: i["00200013"]["Value"][0])
print(f"3. QIDO-RS: {len(series)} series; {len(instances)} instances in the CT series")
instance_uid = instances[26]["00080018"]["Value"][0]           # instance 27: the nodule

# 4. WADO-RS metadata: every attribute except the bulk data, as DICOM JSON.
metadata = client.retrieve_instance_metadata(study_uid, series_uid, instance_uid)
(OUT / "instance-metadata.json").write_text(json.dumps(metadata, indent=1))
pixel_data = metadata.get("7FE00010", {})
print(f"4. WADO-RS metadata: {len(metadata)} attributes; pixel data given as {list(pixel_data)}")

# 5. WADO-RS frames: just the pixels, for one frame, in the transfer syntax we ask for.
#    Say which: Orthanc refuses a frames request whose Accept header names none.
frames = client.retrieve_instance_frames(study_uid, series_uid, instance_uid, frame_numbers=[1],
                                         media_types=(("application/octet-stream", "1.2.840.10008.1.2.1"),))
print(f"5. WADO-RS frames: frame 1 is {len(frames[0])} bytes (256 x 256 x 2 = {256 * 256 * 2})")

# 6. WADO-RS rendered: a picture a browser can show, windowed by the server.
url = f"{DICOMWEB}/studies/{study_uid}/series/{series_uid}/instances/{instance_uid}/rendered"
r = session.get(url, params={"window": "-600,1500,linear"}, headers={"Accept": "image/png"})
(OUT / "rendered.png").write_bytes(r.content)
print(f"6. WADO-RS rendered: {r.status_code}, {r.headers['Content-Type']}, {len(r.content)} bytes -> out/rendered.png")

# 7. WADO-RS instance: the whole DICOM file back.
ds = client.retrieve_instance(study_uid, series_uid, instance_uid)
print(f"7. WADO-RS instance: {ds.SOPClassUID.name}, {ds.PatientName}, instance {ds.InstanceNumber}")

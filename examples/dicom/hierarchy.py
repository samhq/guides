"""Part 4: the patient, study, series and instance hierarchy of the example files, and their UIDs.

    python3 hierarchy.py
"""
from collections import defaultdict
from common import DATA
import pydicom

tree = defaultdict(lambda: defaultdict(list))
for f in sorted(DATA.rglob("*.dcm")):
    ds = pydicom.dcmread(f, stop_before_pixels=True)
    tree[(ds.PatientID, str(ds.PatientName))][(ds.StudyInstanceUID, ds.StudyDate, ds.AccessionNumber)].append(
        (ds.SeriesInstanceUID, ds.Modality, ds.SeriesDescription))

for (pid, name), studies in tree.items():
    print(f"Patient {pid} {name}")
    for (study_uid, date, accession), instances in sorted(studies.items(), key=lambda s: s[0][1:]):
        print(f"  Study {date} {accession}  {study_uid}")
        for series in sorted(set(instances)):
            count = instances.count(series)
            print(f"    Series {series[1]} {series[2]!r}: {count} instances  {series[0]}")

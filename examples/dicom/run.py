"""Check every hands-on example in the DICOM guide, in order, against Orthanc and HAPI FHIR.

    python3 run.py

Runs each lab as the guide does (python3 <lab>.py), then checks what it printed and what it
left in Orthanc, in the FHIR server and in out/. Starts by removing the example patients from
Orthanc, so it can be run again and again. Prints one line per check; exits non-zero on a failure.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
import unittest
from decimal import Decimal

import pydicom
import requests

from common import DATA, DICOMWEB, FHIR, HERE, ORTHANC, OUT

passed = failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    passed, failed = (passed + 1, failed) if ok else (passed, failed + 1)
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  {detail}"))


def lab(script: str, *args: str) -> str:
    print(f"\n{script} {' '.join(args)}".rstrip())
    result = subprocess.run([sys.executable, script, *args], cwd=HERE, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        check(f"{script} runs", False, result.stderr[-1500:])
        return ""
    return result.stdout


def wait(url: str, name: str) -> None:
    for _ in range(120):
        try:
            if requests.get(url, timeout=5).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    sys.exit(f"{name} is not answering at {url}")


def reset() -> None:
    """Remove the example patients and worklist entries from Orthanc."""
    for patient_id in ("RV-1001", "RV-1002"):
        for found in requests.post(f"{ORTHANC}/tools/find", json={"Level": "Patient", "Query": {"PatientID": patient_id}}).json():
            requests.delete(f"{ORTHANC}/patients/{found}").raise_for_status()
    for item in requests.get(f"{ORTHANC}/worklists/", params={"format": "Simplify"}).json():
        requests.delete(f"{ORTHANC}/worklists/{item['ID']}")


def qido(path: str, **params) -> list[dict]:
    r = requests.get(f"{DICOMWEB}/{path}", params=params, headers={"Accept": "application/dicom+json"})
    r.raise_for_status()
    return r.json() if r.content else []


def decimal_kept() -> bool:
    """The standard decimal test: give the December SR's diameter the value 1.10, and the JSON
    that fhir_imaging.py sends must say 1.10, as the SR does."""
    import simplejson
    from fhir_imaging import measured
    sr = pydicom.dcmread(OUT / "ct-2026-12-sr.dcm")
    items = list(sr.ContentSequence)
    while items:
        item = items.pop()
        if item.ValueType == "NUM" and item.ConceptNameCodeSequence[0].CodeMeaning == "Diameter":
            item.MeasuredValueSequence[0].NumericValue = "1.10"
        items.extend(item.get("ContentSequence", []))
    return simplejson.dumps({"value": measured(sr, "Diameter")}, use_decimal=True) == '{"value": 1.10}'


def main() -> None:
    wait(f"{ORTHANC}/system", "Orthanc")
    wait(f"{FHIR}/metadata", "The FHIR server")
    reset()

    out = lab("generate.py")
    check("generate.py writes 97 files", "Wrote 97 files" in out, out)

    out = lab("first_file.py")
    check("first_file.py reads the patient and saves a PNG",
          "Ahmed^Farah RV-1001" in out and (OUT / "first.png").read_bytes()[:4] == b"\x89PNG", out)

    out = lab("hierarchy.py")
    check("hierarchy.py: one patient, three studies, three series", out.count("  Study ") == 3 and out.count("Series ") == 3, out)

    out = lab("iod_check.py")
    check("iod_check.py: the CT passes, the broken copy fails on its type 1 attribute",
          "\n0 problems" in out and "1 problems: ImageOrientationPatient (type 1): MISSING" in out, out)

    out = lab("explore.py")
    check("explore.py: three transfer syntaxes, identical pixels", out.count("pixels identical: True") == 3, out)
    check("explore.py finds the private element by its creator", "Operator: Rahim Uddin" in out, out)

    out = lab("pixels.py")
    sizes = re.findall(r"nodule about ([\d.]+) mm", out)
    check("pixels.py measures the nodule: 5.6 mm in June, 8.4 mm in December", sizes == ["5.6", "8.4"], out)

    out = lab("dimse.py")
    check("C-ECHO succeeds", "C-ECHO: status 0x0000" in out, out)
    check("C-STORE stores 49 instances", "sent 49 instances, 49 stored" in out, out)
    check("C-FIND finds 2 studies", "C-FIND: 2 studies" in out, out)
    check("C-MOVE delivers 48 instances to LEARNER", "C-MOVE: final status 0x0000, 48 instances received" in out, out)
    check("C-GET delivers 48 instances", "C-GET:  final status 0x0000, 48 instances received" in out, out)

    out = lab("dicomweb_lab.py")
    check("STOW-RS stores 48 instances", "48 instances sent, 48 stored, 0 failed" in out, out)
    check("QIDO-RS finds 3 studies", "-> 200, 3 studies" in out, out)
    attributes = len(pydicom.dcmread(DATA / "ct-2026-12" / "CT027.dcm"))
    check(f"WADO-RS metadata gives all {attributes} attributes of the slice", f"metadata: {attributes} attributes" in out, out)
    check("WADO-RS frames returns one raw frame", "frame 1 is 131072 bytes" in out, out)
    check("WADO-RS rendered returns a PNG", (OUT / "rendered.png").read_bytes()[:4] == b"\x89PNG", out)

    out = lab("viewer.py")
    check("viewer.py: every viewer request succeeds, and OHIF is served", "/ohif/ -> 200" in out and "(48 requests)" in out, out)

    out = lab("reports.py")
    check("reports.py stores a SEG and an SR for each CT", out.count("stored 2 of 2") == 2, out)
    check("the reports read back: the nodule grew from 5.6 to 8.4 mm", "grew from 5.6 mm to 8.4 mm" in out, out)
    check("the SR's content tree has the finding, its site and both measurements",
          all(t in out for t in ("Finding: Nodule", "Finding Site: Right lung", "Diameter: 8.4 mm", "Volume: 313.6 mm3")), out)
    december = qido("studies", AccessionNumber="RV-A0957")[0]["0020000D"]["Value"][0]
    modalities = sorted(s["00080060"]["Value"][0] for s in qido(f"studies/{december}/series"))
    check("the December study now has CT, SEG and SR series", modalities == ["CT", "SEG", "SR"], str(modalities))

    out = lab("fhir_imaging.py")
    check("fhir_imaging.py's transaction succeeds", "Transaction: 11 entries" in out, out)
    studies = requests.get(f"{FHIR}/ImagingStudy", params={"patient.identifier": "http://riverside-clinic.example/mrn|RV-1001"},
                           headers={"Cache-Control": "no-cache"}).json().get("entry", [])
    counts = sorted((s["resource"]["started"], s["resource"]["numberOfInstances"]) for s in studies)
    check("three ImagingStudy resources with the right instance counts",
          counts == [("2026-06-18", 50), ("2026-12-17", 1), ("2026-12-17", 50)], str(counts))
    check("the DiagnosticReport carries the measurement", "now 8.4 mm" in out, out)
    nodules = requests.get(f"{FHIR}/Observation", params={"code": "http://snomed.info/sct|27925004", "_include": "Observation:has-member"},
                           headers={"Cache-Control": "no-cache"}).json(parse_float=Decimal).get("entry", [])
    found = {e["resource"]["code"]["coding"][0]["code"]: e["resource"] for e in nodules}
    check("the nodule is a group Observation, part of the study, with its diameter as a member",
          "27925004" in found and found["27925004"].get("partOf")
          and found.get("81827009", {}).get("valueQuantity", {}).get("value") == Decimal("8.4"),
          str(list(found)))
    effective = found.get("27925004", {}).get("effectiveDateTime", "")
    check("a study time with no known time zone becomes a date alone, not a time in UTC",
          effective == "2026-12-17", effective)
    check("a measured 1.10 goes to FHIR as 1.10, not through a float", decimal_kept(), "")

    print("\ntest_deidentify")
    suite = unittest.defaultTestLoader.loadTestsFromName("test_deidentify")
    result = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(suite)
    check(f"the de-identifier's {result.testsRun} tests pass", result.wasSuccessful(),
          "; ".join(str(f[0]) for f in result.failures + result.errors))
    out = lab("deidentify.py", "--demo-key")
    check("deidentify.py refuses the radiograph with burned-in text", "refused 1" in out and "De-identified 100" in out, out)
    out = lab("deidentify.py", "--demo-key", "--mask-burned-in")
    check("with --mask-burned-in, it de-identifies all 101", "De-identified 101 files" in out, out)

    out = lab("worklist.py", "--no-ris")
    check("with the RIS down, the scanner still stores its images, and the entry stays",
          "not sent: the RIS could not be reached" in out and "10 of 10 images stored" in out
          and "Worklist entries left for RV-A1001: 1" in out, out)
    out = lab("worklist.py")
    check("the scanner finds its worklist entry", "C-FIND from CT01: 1 scheduled" in out, out)
    check("MPPS goes in progress, then completed", "N-CREATE IN PROGRESS, N-SET COMPLETED, worklist entry removed" in out, out)
    check("the images match the worklist's study", "10 of 10 images stored" in out and "matching the worklist" in out, out)
    check("the worklist entry is gone", "Worklist entries left for RV-A1001: 0" in out, out)

    out = lab("tls.py")
    check("TLS with the right certificate is accepted", "certificate:       accepted" in out, out)
    check("no certificate, a stranger's, or plain TCP are refused", out.count("refused") == 3, out)

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

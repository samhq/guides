"""The FHIR guide's "HL7 v2 to FHIR": lab results and registrations from the district hospital, in HL7 v2.

    python3 v2/run.py [FHIR base URL, default http://localhost:8080/fhir]

Parses the two example messages, converts them to FHIR, then starts the MLLP listener,
sends both messages to it as the hospital would, and checks what reached the FHIR server.
Exits non-zero if a check fails. It removes what an earlier run left first.
"""
import pathlib
import sys
import time
from decimal import Decimal

import requests

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mllp  # noqa: E402
from hl7v2 import parse, v2_datetime  # noqa: E402
from to_fhir import CLINIC_NUMBER, to_fhir  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
PORT = 2575
MRN = "https://northbrook-dh.example/sid/mrn"
FRESH = {"Accept": "application/fhir+json", "Cache-Control": "no-cache"}
failures = 0


def step(title):
    print(f"\n== {title}")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def search(path):
    r = requests.get(f"{BASE}/{path}", headers=FRESH, timeout=60)
    r.raise_for_status()
    return [e["resource"] for e in r.json(parse_float=Decimal).get("entry", [])]


def message(name):
    with open(HERE / "messages" / name, newline="") as f:     # newline="" keeps the carriage returns
        return f.read()


def wait_for_server():
    for _ in range(72):
        try:
            if requests.get(f"{BASE}/metadata", timeout=10).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    sys.exit(f"no FHIR server at {BASE}")


def remove_earlier_run():
    removed = 0
    for who in (f"{CLINIC_NUMBER}|CN-000318", f"{MRN}|DH-77812"):
        for kind in ("DiagnosticReport", "Observation", "Encounter"):   # reports point at results
            for r in search(f"{kind}?subject:Patient.identifier={who}&_count=200&_elements=id"):
                requests.delete(f"{BASE}/{kind}/{r['id']}", timeout=60).raise_for_status()
                removed += 1
        for r in search(f"Patient?identifier={who}&_elements=id"):
            requests.delete(f"{BASE}/Patient/{r['id']}", timeout=60).raise_for_status()
            removed += 1
    return removed


def main():
    wait_for_server()
    step("Setup: remove what an earlier run left")
    print(f"     {remove_earlier_run()} resources removed")

    step("Parse: what a v2 message holds")
    adt, oru = parse(message("adt_a04.hl7")), parse(message("oru_r01.hl7"))
    check("message type and control id from MSH-9 and MSH-10", (adt.type, adt.control_id) == ("ADT^A04", "DH20261221-0042"),
          f"{adt.type} {adt.control_id}")
    check("PID-3 has two repetitions: the hospital's number and the clinic's",
          [r[0] for r in adt["PID"].repeats(3)] == ["DH-77812", "CN-000318"])
    check("PID-5 components: family name, given name, prefix",
          (adt["PID"].get(5, 1, 1), adt["PID"].get(5, 1, 2), adt["PID"].get(5, 1, 5)) == ("Sultana", "Shirin", "Mrs"))
    note = oru.segments("NTE")[0].get(3)
    check("escape sequences are decoded (\\T\\ is the & character)", "haemolysed & result" in note, note)
    check("v2 dates become FHIR dates", v2_datetime("19680517") == "1968-05-17" and
          v2_datetime("20261222081000+0600") == "2026-12-22T08:10:00+06:00")

    step("Convert: v2 to FHIR transaction Bundles")
    a = to_fhir(adt)
    kinds = [e["resource"]["resourceType"] for e in a["entry"]]
    check("ADT^A04 becomes a Patient, a Practitioner and an Encounter", kinds == ["Patient", "Practitioner", "Encounter"], ", ".join(kinds))
    patient = a["entry"][0]
    check("the patient is created only if the clinic number is new (ifNoneExist)",
          patient["request"]["ifNoneExist"] == f"identifier={CLINIC_NUMBER}|CN-000318")
    check("PID-8 F maps to gender female (table 0001)", patient["resource"]["gender"] == "female")
    check("PV1-2 O maps to Encounter class AMB (table 0004)", a["entry"][2]["resource"]["class"]["code"] == "AMB")
    o = to_fhir(oru)
    obs = [e["resource"] for e in o["entry"] if e["resource"]["resourceType"] == "Observation"]
    k = next(x for x in obs if x["code"]["coding"][0]["code"] == "2823-3")
    check("ORU^R01 becomes a DiagnosticReport and three Observations", len(obs) == 3 and
          o["entry"][-1]["resource"]["resourceType"] == "DiagnosticReport")
    check("potassium: value, UCUM unit, range and the H flag (table 0078)",
          k["valueQuantity"] == {"value": Decimal("5.6"), "unit": "mmol/L", "system": "http://unitsofmeasure.org", "code": "mmol/L"}
          and k["referenceRange"][0]["high"]["value"] == Decimal("5.1") and k["interpretation"][0]["coding"][0]["code"] == "H")
    c = next(x for x in obs if x["code"]["coding"][0]["code"] == "2160-0")
    check("creatinine keeps the precision the lab sent: 1.10, not 1.1",
          str(c["valueQuantity"]["value"]) == "1.10", repr(c["valueQuantity"]["value"]))
    check("results and the report are conditional updates on the lab's identifiers",
          [e["request"]["method"] for e in o["entry"][1:]] == ["PUT"] * 4, o["entry"][1]["request"]["url"])
    check("the NTE after potassium becomes its note", k.get("note", [{}])[0].get("text", "").startswith("Potassium repeated"))

    step("Send: the hospital sends both messages over MLLP")
    server = mllp.serve(BASE, PORT)
    try:
        for name in ("adt_a04.hl7", "oru_r01.hl7"):
            reply = parse(mllp.send(message(name), port=PORT))
            check(f"{name}: ACK with MSA-1 AA", reply["MSA"].get(1) == "AA",
                  f"{reply['MSA'].get(1)} for {reply['MSA'].get(2)}")

        step("Read back from the FHIR server")
        patients = search(f"Patient?identifier={CLINIC_NUMBER}|CN-000318")
        check("one patient, with both identifiers", len(patients) == 1 and len(patients[0]["identifier"]) == 2)
        pid = patients[0]["id"]
        reports = search(f"DiagnosticReport?subject=Patient/{pid}&_include=DiagnosticReport:result")
        report = next(r for r in reports if r["resourceType"] == "DiagnosticReport")
        check("the report and its three results", len(report["result"]) == 3 and len(reports) == 4,
              f"DiagnosticReport/{report['id']}, {report['code']['coding'][0]['display']}")
        high = search(f"Observation?subject=Patient/{pid}&code=http://loinc.org|2823-3")  # safety-ok: checks what the listener stored, in every status
        check("the high potassium can be found by code", len(high) == 1 and high[0]["valueQuantity"]["value"] == Decimal("5.6"))
        stored = search(f"Observation?subject=Patient/{pid}&code=http://loinc.org|2160-0")  # safety-ok: checks what the listener stored, in every status
        check("the server returns creatinine as 1.10", str(stored[0]["valueQuantity"]["value"]) == "1.10")
        check("the encounter", len(search(f"Encounter?subject=Patient/{pid}")) == 1)

        step("Send the lab message again (a resend after a lost ACK)")
        reply = parse(mllp.send(message("oru_r01.hl7"), port=PORT))
        check("accepted again", reply["MSA"].get(1) == "AA")
        again = search(f"Observation?subject=Patient/{pid}&code=http://loinc.org|2823-3")  # safety-ok: checks what the listener stored, in every status
        check("still one report and three results, potassium unchanged at version 1",
              len(search(f"DiagnosticReport?subject=Patient/{pid}")) == 1 and
              len(search(f"Observation?subject=Patient/{pid}")) == 3 and again[0]["meta"]["versionId"] == "1")  # safety-ok: checks what the listener stored, in every status

        step("The lab corrects the potassium (OBX-11 C)")
        corrected = (message("oru_r01.hl7").replace("DHL20261222-0117", "DHL20261222-0131")
                     .replace("||5.6|mmol/L^mmol/L^UCUM|3.5-5.1|H|||F|", "||5.2|mmol/L^mmol/L^UCUM|3.5-5.1|H|||C|")
                     .replace("20261222142500+0600|||F", "20261222163000+0600|||C"))
        reply = parse(mllp.send(corrected, port=PORT))
        check("accepted", reply["MSA"].get(1) == "AA")
        k2 = search(f"Observation?subject=Patient/{pid}&code=http://loinc.org|2823-3")[0]  # safety-ok: checks what the listener stored, in every status
        check("the same Observation now says 5.2, corrected, version 2",
              (k2["id"], k2["valueQuantity"]["value"], k2["status"], k2["meta"]["versionId"]) ==
              (high[0]["id"], Decimal("5.2"), "corrected", "2"),
              f"Observation/{k2['id']}: {k2['valueQuantity']['value']} {k2['status']}, version {k2['meta']['versionId']}")
        check("the report says corrected too, and there are still three results",
              search(f"DiagnosticReport?subject=Patient/{pid}")[0]["status"] == "corrected" and
              len(search(f"Observation?subject=Patient/{pid}")) == 3)  # safety-ok: checks what the listener stored, in every status

        step("Messages the clinic cannot process")
        bad = message("oru_r01.hl7").replace("DHL20261222-0117", "DHL20261222-0118").replace(
            "|5.6|mmol/L", "|5,6|mmol/L")
        reply = parse(mllp.send(bad, port=PORT))
        check("a value that is not a number: AE, with the reason in ERR",
              reply["MSA"].get(1) == "AE" and "not a number" in reply["ERR"].get(7), reply["ERR"].get(7))
        stranger = message("adt_a04.hl7").replace("NORTHBROOK DH^MR~", "SOUTHFIELD^MR~").replace("-0042", "-0043")
        reply = parse(mllp.send(stranger, port=PORT))
        check("an identifier from an unknown hospital: AE", reply["MSA"].get(1) == "AE", reply["ERR"].get(7))
        unverified = message("oru_r01.hl7").replace("-0117", "-0132").replace("|3.5-5.1|H|||F|", "|3.5-5.1|H|||R|")
        reply = parse(mllp.send(unverified, port=PORT))
        check("a result status the mappings leave unmapped (R, not verified): AE",
              reply["MSA"].get(1) == "AE", reply["ERR"].get(7))
        update = message("adt_a04.hl7").replace("ADT^A04^ADT_A01", "ADT^A08^ADT_A01").replace("-0042", "-0044")
        reply = parse(mllp.send(update, port=PORT))
        check("a message type the clinic does not take (ADT^A08): AR, error 200",
              reply["MSA"].get(1) == "AR" and reply["ERR"].get(3, 1, 1) == "200", reply["ERR"].get(7))
        k3 = search(f"Observation?subject=Patient/{pid}&code=http://loinc.org|2823-3")[0]  # safety-ok: checks what the listener stored, in every status
        check("nothing from the failed messages was stored",
              len(search(f"Observation?subject=Patient/{pid}")) == 3 and len(search(f"Encounter?subject=Patient/{pid}")) == 1  # safety-ok: checks what the listener stored, in every status
              and k3["meta"]["versionId"] == "2")
    finally:
        server.shutdown()
        server.server_close()

    print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

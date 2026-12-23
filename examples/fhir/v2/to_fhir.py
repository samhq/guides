"""Turns HL7 v2 messages into FHIR transaction Bundles (FHIR guide, Part 25).

    bundle = to_fhir(parse(text))

Handles ADT^A04 (register an outpatient) and ORU^R01 (lab results), following the HL7
Version 2 to FHIR implementation guide (1.0.0) for the fields they use. The transactions use
conditional creates on identifiers, so sending the same message twice does not duplicate data.
"""
import uuid

from hl7v2 import v2_datetime

CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
CLINIC_ORDERS = "https://healthdataguides.com/ig/clinic/sid/order"

# v2 assigning authorities and namespaces (PID-3.4, OBR-3.2, ...) and the identifier
# systems they stand for. Agreeing this table is part of every interface project.
AUTHORITIES = {
    ("NORTHBROOK DH", "MR"): "https://northbrook-dh.example/sid/mrn",
    ("RIVERSIDE", "MR"): CLINIC_NUMBER,
    ("NORTHBROOK DH", "VN"): "https://northbrook-dh.example/sid/visit",
    ("NORTHBROOK DH", "ORDER"): "https://northbrook-dh.example/sid/lab-order",
    ("RIVERSIDE", "ORDER"): CLINIC_ORDERS,
    ("NORTHBROOK DH", "STAFF"): "https://northbrook-dh.example/sid/staff",
}

# Code system abbreviations used in v2 coded fields (CWE-3), and their FHIR URIs.
CODE_SYSTEMS = {"LN": "http://loinc.org", "UCUM": "http://unitsofmeasure.org", "SCT": "http://snomed.info/sct"}

# Vocabulary maps from the v2-to-FHIR guide's ConceptMaps (the codes these messages use).
SEX = {"F": "female", "M": "male", "O": "other", "U": "unknown"}                     # table 0001
PATIENT_CLASS = {"O": "AMB", "I": "IMP", "E": "EMER"}                                  # table 0004
RESULT_STATUS = {"F": "final", "P": "preliminary", "C": "corrected", "R": "registered",
                 "I": "registered", "D": "entered-in-error", "W": "entered-in-error"}  # table 0085
REPORT_STATUS = {"F": "final", "P": "preliminary", "C": "corrected", "R": "partial", "I": "registered"}  # table 0123
INTERPRETATION = {"N": "N", "H": "H", "L": "L", "HH": "HH", "LL": "LL", "A": "A"}       # table 0078
V3_INTERPRETATION = "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation"


class MappingError(Exception):
    """A message that cannot be turned into FHIR. The listener answers it with an AE."""


def system_for(authority, kind):
    try:
        return AUTHORITIES[(authority, kind)]
    except KeyError:
        raise MappingError(f"unknown assigning authority {authority!r} for {kind}") from None


def coding(cwe):
    """A v2 CWE (code^text^system) as a FHIR Coding."""
    code, text, system = (cwe + ["", "", ""])[:3]
    if system not in CODE_SYSTEMS:
        raise MappingError(f"unknown code system {system!r} for code {code}")
    return {"system": CODE_SYSTEMS[system], "code": code, "display": text}


def entry(resource, if_none_exist=None):
    e = {"fullUrl": f"urn:uuid:{uuid.uuid4()}", "resource": resource,
         "request": {"method": "POST", "url": resource["resourceType"]}}
    if if_none_exist:
        e["request"]["ifNoneExist"] = if_none_exist
    return e


def patient_entry(msg):
    """PID to Patient. The patient is created only if no record has one of its identifiers
    yet: a hospital message should not overwrite the clinic's own record."""
    pid = msg["PID"]
    identifiers = []
    for rep in pid.repeats(3):                      # PID-3: identifier ^^^ authority ^ type
        value, authority, kind = rep[0], (rep + [""] * 5)[3], (rep + [""] * 5)[4]
        identifiers.append({"system": system_for(authority, kind), "value": value,
                            "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": kind}]}})
    if pid.get(8) and pid.get(8) not in SEX:
        raise MappingError(f"PID-8 sex code {pid.get(8)!r} is not mapped")
    patient = {
        "resourceType": "Patient",
        "identifier": identifiers,
        "name": [{"family": pid.get(5, 1, 1), "given": [g for g in (pid.get(5, 1, 2), pid.get(5, 1, 3)) if g],
                  **({"prefix": [pid.get(5, 1, 5)]} if pid.get(5, 1, 5) else {})}],
        "gender": SEX.get(pid.get(8), "unknown"),
        "birthDate": v2_datetime(pid.get(7)),
    }
    if pid.get(11):
        patient["address"] = [{"line": [pid.get(11, 1, 1)], "city": pid.get(11, 1, 3),
                               "postalCode": pid.get(11, 1, 5), "country": pid.get(11, 1, 6)}]
    # Match on the clinic's own number if the message carries it, else on the first identifier.
    key = next((i for i in identifiers if i["system"] == CLINIC_NUMBER), identifiers[0])
    return entry(patient, f"identifier={key['system']}|{key['value']}")


def practitioner_entry(xcn, authority="NORTHBROOK DH"):
    """An XCN (id^family^given^^^prefix) as a Practitioner, created if new."""
    system = system_for(authority, "STAFF")
    prac = {"resourceType": "Practitioner", "identifier": [{"system": system, "value": xcn[0]}],
            "name": [{"family": xcn[1], "given": [xcn[2]], "prefix": [xcn[5]] if len(xcn) > 5 and xcn[5] else []}]}
    return entry(prac, f"identifier={system}|{xcn[0]}")


def adt_a04(msg):
    """Register an outpatient: Patient and Encounter (and the attending doctor)."""
    pv1 = msg["PV1"]
    patient = patient_entry(msg)
    entries = [patient]
    encounter = {
        "resourceType": "Encounter",
        "status": "arrived",
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                  "code": PATIENT_CLASS[pv1.get(2)]},
        "subject": {"reference": patient["fullUrl"]},
        "period": {"start": v2_datetime(pv1.get(44))},
    }
    visit = pv1.repeats(19)
    if visit:
        system = system_for(visit[0][3], "VN")
        encounter["identifier"] = [{"system": system, "value": visit[0][0]}]
    if pv1.repeats(7):
        doctor = practitioner_entry(pv1.repeats(7)[0])
        entries.append(doctor)
        encounter["participant"] = [{"individual": {"reference": doctor["fullUrl"]},
                                     "type": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "ATND"}]}]}]
    entries.append(entry(encounter, f"identifier={encounter['identifier'][0]['system']}|{visit[0][0]}" if visit else None))
    return entries


def observation(obx, notes, patient_ref, report_id):
    value_type, set_id = obx.get(2), obx.get(1)
    obs = {
        "resourceType": "Observation",
        "identifier": [{"system": report_id["system"], "value": f"{report_id['value']}-{set_id}"}],
        "status": RESULT_STATUS[obx.get(11)],
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}],
        "code": {"coding": [coding(obx.repeats(3)[0])]},
        "subject": {"reference": patient_ref},
        "effectiveDateTime": v2_datetime(obx.get(14)),
    }
    if value_type == "NM":
        try:
            number = float(obx.get(5))
        except ValueError:
            raise MappingError(f"OBX-5 {obx.get(5)!r} is not a number") from None
        unit = obx.repeats(6)[0] if obx.repeats(6) else [""]
        obs["valueQuantity"] = {"value": number, "unit": unit[0]}
        if len(unit) > 2 and unit[2] == "UCUM":
            obs["valueQuantity"].update({"system": "http://unitsofmeasure.org", "code": unit[0]})
    elif value_type in ("ST", "TX", "FT"):
        obs["valueString"] = obx.get(5)
    elif value_type in ("CWE", "CE"):
        obs["valueCodeableConcept"] = {"coding": [coding(obx.repeats(5)[0])]}
    else:
        raise MappingError(f"OBX-2 value type {value_type} is not handled here")
    if obx.get(7):
        rr = {"text": obx.get(7)}
        low, _, high = obx.get(7).partition("-")
        unit = obs.get("valueQuantity", {})
        try:
            rr["low"] = {**{k: v for k, v in unit.items() if k != "value"}, "value": float(low)}
            rr["high"] = {**{k: v for k, v in unit.items() if k != "value"}, "value": float(high)}
        except ValueError:
            pass                                      # keep the text only
        obs["referenceRange"] = [rr]
    if obx.get(8):
        if obx.get(8) not in INTERPRETATION:
            raise MappingError(f"OBX-8 flag {obx.get(8)!r} is not mapped")
        obs["interpretation"] = [{"coding": [{"system": V3_INTERPRETATION, "code": INTERPRETATION[obx.get(8)]}]}]
    if notes:
        obs["note"] = [{"text": n} for n in notes]
    return obs


def oru_r01(msg):
    """Lab results: Patient, a DiagnosticReport for the OBR, an Observation per OBX.
    An NTE belongs to the segment just before it."""
    patient = patient_entry(msg)
    obr = msg["OBR"]
    filler = obr.repeats(3)[0]                        # the lab's own order number
    report_id = {"system": system_for(filler[1], "ORDER"), "value": filler[0]}
    entries, results = [patient], []
    segments = [s for s in msg._segments if s.name in ("OBX", "NTE")]
    for i, seg in enumerate(segments):
        if seg.name != "OBX":
            continue
        notes = []
        for nxt in segments[i + 1:]:
            if nxt.name != "NTE":
                break
            notes.append(nxt.get(3))
        obs = observation(seg, notes, patient["fullUrl"], report_id)
        e = entry(obs, f"identifier={report_id['system']}|{obs['identifier'][0]['value']}")
        results.append(e)
    placer = obr.repeats(2)[0] if obr.repeats(2) else None
    report = {
        "resourceType": "DiagnosticReport",
        "identifier": [report_id],
        "status": REPORT_STATUS[obr.get(25)],
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "LAB"}]}],
        "code": {"coding": [coding(obr.repeats(4)[0])]},
        "subject": {"reference": patient["fullUrl"]},
        "effectiveDateTime": v2_datetime(obr.get(7)),
        "issued": v2_datetime(obr.get(22)),
        "result": [{"reference": e["fullUrl"]} for e in results],
    }
    if placer:
        report["basedOn"] = [{"identifier": {"system": system_for(placer[1], "ORDER"), "value": placer[0]}}]
    entries += results
    entries.append(entry(report, f"identifier={report_id['system']}|{report_id['value']}"))
    return entries


HANDLERS = {"ADT^A04": adt_a04, "ORU^R01": oru_r01}


def to_fhir(msg):
    if msg.type not in HANDLERS:
        raise MappingError(f"message type {msg.type} is not handled")
    return {"resourceType": "Bundle", "type": "transaction", "entry": HANDLERS[msg.type](msg)}

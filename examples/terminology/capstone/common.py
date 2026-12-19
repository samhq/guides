"""Shared helpers for the capstone scripts."""
import csv
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # for tx.py

OUT = HERE / "out"
EXPECTED = HERE / "expected"
ICD11 = "http://id.who.int/icd/release/11/mms"
CLASSIFICATION_CODE = "classificationCode"


def load(path):
    return json.loads((HERE / path).read_text())


def save(path, data):
    path = HERE / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def valuesets():
    return {p.stem: json.loads(p.read_text()) for p in sorted((HERE / "valuesets").glob("*.json"))}


def clinic_codes():
    with open(HERE / "local" / "clinic-codes.csv", newline="") as f:
        return list(csv.DictReader(f))


def classification_code(contains):
    """ICD-11 expansions use the entity id as the code and carry the short code (such as JA24.1) in an extension (R4's form of the R5 expansion property classificationCode)."""
    for ext in contains.get("extension", []):
        parts = {e["url"]: next(v for k, v in e.items() if k.startswith("value")) for e in ext.get("extension", [])}
        if parts.get("code") == CLASSIFICATION_CODE:
            return parts.get("value")
    for prop in contains.get("property", []):  # the same information, in the FHIR R5 form
        if prop.get("code") == CLASSIFICATION_CODE:
            return prop.get("valueCode")
    return None


def code_list(expansion):
    """Reduce an expansion to {system: sorted codes}, the form kept in expected/codes.json.

    For ICD-11 both the entity id and the short code are listed, because records use either."""
    codes = {}
    for c in expansion["expansion"].get("contains", []):
        found = codes.setdefault(c["system"], set())
        found.add(c["code"])
        if c["system"] == ICD11 and classification_code(c):
            found.add(classification_code(c))
    return {system: sorted(found) for system, found in sorted(codes.items())}


def short(system):
    return {
        "http://snomed.info/sct": "SNOMED CT",
        "http://loinc.org": "LOINC",
        "http://hl7.org/fhir/sid/icd-10": "ICD-10",
        ICD11: "ICD-11",
        "http://hl7.org/fhir/sid/cvx": "CVX",
        "http://www.whocc.no/atc": "ATC",
    }.get(system, "local" if "riverside-clinic" in system else system)

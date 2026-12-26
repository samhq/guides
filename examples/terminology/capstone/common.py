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


def used_versions(expansion):
    """{system: version} from the expansion's used-codesystem parameters."""
    out = {}
    for p in expansion["expansion"].get("parameter", []):
        if p["name"] == "used-codesystem":
            system, _, version = (p.get("valueUri") or p.get("valueString") or "").partition("|")
            out[system] = version
    return out


def code_list(expansion):
    """Reduce an expansion to {system: sorted codes}, the form kept in expected/codes.json.

    ICD-11 entries keep code, title and URI together, as WHO's ICD-11 licence asks: the short code
    (such as JA24.1), the entity id the server uses as the code (479404771), the title, and the
    entity's URI in the release that was expanded. Records use either the short code or the entity id."""
    release = used_versions(expansion).get(ICD11)
    codes, icd11 = {}, {}
    for c in expansion["expansion"].get("contains", []):
        if c["system"] == ICD11:
            icd11[c["code"]] = {"code": classification_code(c) or c["code"], "entity": c["code"],
                                "title": c.get("display"),
                                "uri": f"http://id.who.int/icd/release/11/{release}/mms/{c['code']}" if release else None}
        else:
            codes.setdefault(c["system"], set()).add(c["code"])
    out = {system: sorted(found) for system, found in codes.items()}
    if icd11:
        out[ICD11] = sorted(icd11.values(), key=lambda e: e["code"])
    return dict(sorted(out.items()))


def members(entries):
    """The codes a list from code_list() accepts: for ICD-11, both the short code and the entity id."""
    found = set()
    for e in entries:
        found |= {e["code"], e["entity"]} if isinstance(e, dict) else {e}
    return found


SNOMED = "http://snomed.info/sct"
NOT_CHECKED = "not checked offline (SNOMED CT: run online)"
ABOUT = ("Codes only, written by expand.py --update-expected. No SNOMED CT codes: which concepts a SNOMED CT "
         "rule takes in comes from SNOMED CT's hierarchy, which is outside the free Global Patient Set, so this "
         "file keeps only the size of each SNOMED CT part (_snomed_counts), and the offline checks answer "
         "'" + NOT_CHECKED + "' for every SNOMED CT code. Each ICD-11 entry keeps its code, entity id, "
         "title and URI together, as WHO's ICD-11 licence asks.")


def published(all_codes):
    """What expected/codes.json keeps: every code, except SNOMED CT, of which it keeps only the count."""
    kept = {"_about": ABOUT, "_snomed_counts": {}}
    for vs_id, codes in all_codes.items():
        kept[vs_id] = {}
        for system, found in codes.items():
            if system == SNOMED:
                kept["_snomed_counts"][vs_id] = len(found)
            else:
                kept[vs_id][system] = found
    return kept


def short(system):
    return {
        "http://snomed.info/sct": "SNOMED CT",
        "http://loinc.org": "LOINC",
        "http://hl7.org/fhir/sid/icd-10": "ICD-10",
        ICD11: "ICD-11",
        "http://hl7.org/fhir/sid/cvx": "CVX",
        "http://www.whocc.no/atc": "ATC",
    }.get(system, "local" if "riverside-clinic" in system else system)

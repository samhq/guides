"""Helpers for International Patient Summary documents (FHIR guide, "Patient summaries: IPS").

    portable(bundle)    a copy whose entries refer to each other by urn:uuid, not server URLs
    to_ips2(bundle)     a copy that says "no information" and "none known" the IPS 2.0 way
    summarize(bundle)   the patient and each section's entries, as short lines of text
    to_html(bundle)     the document's own narrative as one HTML page, as a person would read it
"""
import copy
import html
import uuid

IPS_BUNDLE = "http://hl7.org/fhir/uv/ips/StructureDefinition/Bundle-uv-ips"
SCT = "http://snomed.info/sct"
EMPTY_REASON = "http://terminology.hl7.org/CodeSystem/list-empty-reason"
# IPS 1.x had its own code system for missing data. IPS 2.0 removed it: a required section with
# nothing to say has no entries and an emptyReason, and "none known" is a SNOMED CT code.
# HAPI FHIR 9.0.0's generator still writes the 1.x codes, so receivers meet both.
ABSENT_1X = "http://hl7.org/fhir/uv/ips/CodeSystem/absent-unknown-uv-ips"
NO_INFO_1X = {"no-allergy-info", "no-medication-info", "no-problem-info"}
NONE_KNOWN = {   # IPS 1.x code -> SNOMED CT code and preferred term
    "no-known-allergies": ("716186003", "No known allergy"),
    "no-known-medications": ("787481004", "No known medications"),
    "no-known-problems": ("160245001", "No current problems or disability"),
}
NONE_KNOWN_SCT = {code for code, _ in NONE_KNOWN.values()}


def portable(bundle):
    """A document travels: its references must not depend on the server that made it.
    Gives every entry a urn:uuid fullUrl and points every reference at those."""
    doc = copy.deepcopy(bundle)
    new_ids = {}
    for e in doc["entry"]:
        r, new = e["resource"], f"urn:uuid:{uuid.uuid4()}"
        if r.get("id"):
            new_ids[f"{r['resourceType']}/{r['id']}"] = new
        new_ids[e["fullUrl"]] = new
        e["fullUrl"] = new

    def fix(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "reference" and isinstance(value, str) and value in new_ids:
                    node[key] = new_ids[value]
                else:
                    fix(value)
        elif isinstance(node, list):
            for value in node:
                fix(value)

    fix(doc)
    return doc


def concept_of(resource):
    return (resource.get("code") or resource.get("medicationCodeableConcept") or
            resource.get("vaccineCode") or {})


def to_ips2(bundle):
    """Rewrite IPS 1.x statements of missing data in the IPS 2.0 form. An entry that says there
    is no information is removed, and its section gets emptyReason "unavailable". An entry that
    says there are none known gets the SNOMED CT code for that. Returns (bundle, changes)."""
    doc = copy.deepcopy(bundle)
    composition = doc["entry"][0]["resource"]
    drop, changes = set(), []
    for section in composition.get("section", []):
        keep = []
        for ref in section.get("entry", []):
            resource = resolve(doc, ref["reference"])
            coding = (concept_of(resource).get("coding") or [{}])[0]
            if coding.get("system") == ABSENT_1X and coding.get("code") in NO_INFO_1X:
                drop.add(ref["reference"])
                changes.append(f"{section['title']}: {coding['code']} -> emptyReason unavailable")
                continue
            if coding.get("system") == ABSENT_1X and coding.get("code") in NONE_KNOWN:
                code, term = NONE_KNOWN[coding["code"]]
                concept_of(resource)["coding"] = [{"system": SCT, "code": code, "display": term}]
                changes.append(f"{section['title']}: {coding['code']} -> SNOMED CT {code} {term}")
            keep.append(ref)
        if section.get("entry") and not keep:
            del section["entry"]
            section["emptyReason"] = {"coding": [{"system": EMPTY_REASON, "code": "unavailable",
                                                  "display": "Unavailable"}],
                                      "text": "No information available"}
        elif keep:
            section["entry"] = keep
    doc["entry"] = [e for e in doc["entry"] if e["fullUrl"] not in drop]
    return doc, changes


def resolve(bundle, reference):
    return next(e["resource"] for e in bundle["entry"] if e["fullUrl"] == reference or
                f"{e['resource']['resourceType']}/{e['resource'].get('id')}" == reference)


def label(resource):
    """A short description of a section entry."""
    concept = concept_of(resource)
    coding = (concept.get("coding") or [{}])[0]
    text = coding.get("display") or concept.get("text") or coding.get("code", "?")
    if coding.get("system") == ABSENT_1X or (coding.get("system") == SCT and coding.get("code") in NONE_KNOWN_SCT):
        text = f"[{text}]"   # a statement about missing data, not a finding
    if "valueQuantity" in resource:
        q = resource["valueQuantity"]
        text += f": {q['value']} {q.get('unit', '')}"
    values = [str(c.get("valueQuantity", {}).get("value")) for c in resource.get("component", [])]
    if values:
        text += ": " + "/".join(values)
    return text


def summarize(bundle):
    composition = bundle["entry"][0]["resource"]
    patient = resolve(bundle, composition["subject"]["reference"])
    name = patient["name"][0]
    lines = [f"{composition.get('title')}: {' '.join(name.get('given', []))} {name.get('family')}, "
             f"born {patient.get('birthDate')}"]
    for section in composition.get("section", []):
        entries = [label(resolve(bundle, e["reference"])) for e in section.get("entry", [])]
        if entries:
            lines.append(f"  {section['title']}: " + "; ".join(entries))
        else:
            reason = section.get("emptyReason", {})
            why = reason.get("text") or (reason.get("coding") or [{}])[0].get("code")
            lines.append(f"  {section['title']}: (empty" + (f": {why})" if why else ")"))
    return lines


def to_html(bundle):
    composition = bundle["entry"][0]["resource"]
    parts = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{html.escape(composition['title'])}</title>",
             "<style>body{font-family:system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}"
             "table{border-collapse:collapse;width:100%;margin-bottom:1.5rem}td,th{border:1px solid #ccc;padding:.3rem .5rem;text-align:left}"
             "h2{margin-top:2rem}</style></head><body>",
             f"<h1>{html.escape(composition['title'])}</h1>"]
    for section in composition.get("section", []):
        parts.append(f"<h2>{html.escape(section['title'])}</h2>")
        parts.append(section.get("text", {}).get("div", "<p>(no narrative)</p>"))
    parts.append("</body></html>")
    return "\n".join(parts)

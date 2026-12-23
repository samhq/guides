"""Helpers for International Patient Summary documents (FHIR guide, Part 26).

    portable(bundle)    a copy whose entries refer to each other by urn:uuid, not server URLs
    summarize(bundle)   the patient and each section's entries, as short lines of text
    to_html(bundle)     the document's own narrative as one HTML page, as a person would read it
"""
import copy
import html
import uuid

IPS_BUNDLE = "http://hl7.org/fhir/uv/ips/StructureDefinition/Bundle-uv-ips"
ABSENT = "http://hl7.org/fhir/uv/ips/CodeSystem/absent-unknown-uv-ips"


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


def resolve(bundle, reference):
    return next(e["resource"] for e in bundle["entry"] if e["fullUrl"] == reference or
                f"{e['resource']['resourceType']}/{e['resource'].get('id')}" == reference)


def label(resource):
    """A short description of a section entry."""
    concept = (resource.get("code") or resource.get("medicationCodeableConcept") or
               resource.get("vaccineCode") or {})
    coding = (concept.get("coding") or [{}])[0]
    text = coding.get("display") or concept.get("text") or coding.get("code", "?")
    if coding.get("system") == ABSENT:
        text = f"[{text}]"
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
        lines.append(f"  {section['title']}: " + ("; ".join(entries) if entries else "(empty)"))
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

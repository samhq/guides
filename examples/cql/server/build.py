"""Build the FHIR resources the CQL guide's server labs load (Part 3 and Part 15, Step 7):
the three value sets, the two libraries, the Measure, and one transaction Bundle per test patient.

    python3 server/build.py        # from examples/cql; writes server/out/

The libraries are made from the same .cql files the local tests run, so the server and the
local engine always evaluate the same logic.
"""
import base64
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
CQL = HERE.parent
OUT = HERE / "out"
BASE = "http://example.org/fhir"
PATIENTS = ["amina", "tariq", "purnima", "zahid", "nadia", "salma"]


def write(name, resource):
    (OUT / f"{name}.json").write_text(json.dumps(resource, indent=2) + "\n")


DISPLAYS = {"44054006": "Type 2 diabetes mellitus", "E11": "Type 2 diabetes mellitus",
            "185349003": "Encounter for check up", "103735009": "Palliative care"}


def value_sets():
    # The value sets of Part 15, Step 5: the same codes the local tests use, with an expansion
    # included, so the server does not need SNOMED CT or ICD-10 loaded to know what is in them.
    sources = {"diabetes": "data/valuesets-diabetes.json", "office-visit": "data/valuesets.json",
               "palliative-care": "data/valuesets.json"}
    for vid, title in [("diabetes", "Diabetes"), ("office-visit", "Office visit"), ("palliative-care", "Palliative care")]:
        url = f"{BASE}/ValueSet/{vid}"
        codes = json.loads((CQL / sources[vid]).read_text())[url][""]
        concepts = [{"system": c["system"], "code": c["code"], "display": DISPLAYS[c["code"]]} for c in codes]
        write(f"ValueSet-{vid}", {
            "resourceType": "ValueSet", "id": vid, "url": url, "version": "1.0.0", "name": title.replace(" ", ""),
            "title": title, "status": "active",
            "compose": {"include": [{"system": c["system"], "concept": [{"code": c["code"], "display": c["display"]}]}
                                    for c in concepts]},
            "expansion": {"timestamp": "2026-12-24T00:00:00Z", "total": len(concepts), "contains": concepts},
        })


def library(name):
    data = base64.b64encode((CQL / "libraries" / f"{name}.cql").read_bytes()).decode("ascii")
    write(f"Library-{name}", {
        "resourceType": "Library", "id": name, "url": f"{BASE}/Library/{name}", "version": "1.0.0",
        "name": name, "status": "draft",
        "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/library-type", "code": "logic-library"}]},
        "content": [{"contentType": "text/cql", "data": data}],
    })


def population(pid, code, expression):
    return {"id": pid,
            "code": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/measure-population", "code": code}]},
            "criteria": {"language": "text/cql-identifier", "expression": expression}}


def measure():
    write("Measure-diabetes-hba1c-poor-control", {
        "resourceType": "Measure", "id": "diabetes-hba1c-poor-control",
        "url": f"{BASE}/Measure/diabetes-hba1c-poor-control", "version": "1.0.0",
        "name": "DiabetesHbA1cPoorControl", "title": "Diabetes: HbA1c poor control (> 9%)", "status": "draft",
        "library": [f"{BASE}/Library/DiabetesHbA1cPoorControl"],
        "scoring": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/measure-scoring", "code": "proportion"}]},
        "improvementNotation": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/measure-improvement-notation", "code": "decrease"}]},
        "group": [{"id": "main", "population": [
            population("initial-population", "initial-population", "Initial Population"),
            population("denominator", "denominator", "Denominator"),
            population("denominator-exclusion", "denominator-exclusion", "Denominator Exclusion"),
            population("numerator", "numerator", "Numerator"),
        ], "stratifier": [{"id": "age-group",
                           "code": {"text": "Age group at the start of the period"},
                           "criteria": {"language": "text/cql-identifier", "expression": "Age Group"}}]}],
    })


def transaction(patient):
    collection = json.loads((CQL / "data" / f"{patient}.json").read_text())
    write(f"{patient}-transaction", {
        "resourceType": "Bundle", "type": "transaction",
        "entry": [{"resource": e["resource"],
                   "request": {"method": "PUT", "url": f"{e['resource']['resourceType']}/{e['resource']['id']}"}}
                  for e in collection["entry"]],
    })


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    value_sets()
    for name in ["DiabetesCare", "DiabetesHbA1cPoorControl"]:   # the server has its own FHIRHelpers
        library(name)
    measure()
    for p in PATIENTS:
        transaction(p)
    print("\n".join(sorted(f.name for f in OUT.iterdir())))

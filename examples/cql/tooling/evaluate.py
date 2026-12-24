"""Part 18, option 1 in Python: ask a FHIR server to run CQL, and read its answers carefully.

    python3 tooling/evaluate.py [FHIR base, default http://localhost:8080/fhir]

Run python3 server/run.py first, so the libraries, the Measure and the patients are on the server.
A server answers 200 even when evaluation failed: the failure is a parameter named
"evaluation error", or an OperationOutcome contained in a MeasureReport. Check for both.
"""
import sys

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
FHIR = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"}

params = {"resourceType": "Parameters", "parameter": [
    {"name": "subject", "valueString": "Patient/amina-01"},
    {"name": "expression", "valueString": "Poor Control"},
    {"name": "expression", "valueString": "Average HbA1c"},
]}
r = requests.post(f"{BASE}/Library/DiabetesCare/$evaluate", json=params, headers=FHIR, timeout=120)
r.raise_for_status()
for p in r.json().get("parameter", []):
    if p["name"] == "evaluation error":
        sys.exit(f"the server could not evaluate the library: {p}")
    value = next((v for k, v in p.items() if k.startswith("value")), p.get("resource"))
    print(p["name"], value)

report = requests.get(f"{BASE}/Measure/diabetes-hba1c-poor-control/$evaluate-measure", headers=FHIR, timeout=300,
                      params={"periodStart": "2026-01-01", "periodEnd": "2026-12-31", "reportType": "population"}).json()
problems = [i.get("diagnostics") for c in report.get("contained", []) if c["resourceType"] == "OperationOutcome"
            for i in c.get("issue", [])]
if problems:
    sys.exit(f"the measure did not evaluate cleanly: {problems[0]}")
counts = {p["code"]["coding"][0]["code"]: p["count"] for p in report["group"][0]["population"]}
print("counts", counts)
print("score as reported", report["group"][0].get("measureScore", {}).get("value"))
eligible = counts["denominator"] - counts.get("denominator-exclusion", 0)
print("score from the counts", round(counts["numerator"] / eligible, 3))

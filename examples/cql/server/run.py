"""The CQL guide's server labs: Part 3 ($cql) and Part 15, Steps 7 and 8 ($evaluate-measure, $data-requirements, $care-gaps), on HAPI FHIR.

    python3 server/run.py [FHIR base URL, default http://localhost:8080/fhir]

Builds the resources (server/build.py), loads them, evaluates, and checks the results against
what the guide's own engine computes locally. The server needs clinical reasoning switched on,
and, on HAPI 9.0.0, the CQL compiler's date range optimisation switched off (the workbench's
cql profile does both; see Part 15, "Known limits of HAPI 9.0.0"). Safe to run more than once.
"""
import datetime
import json
import pathlib
import subprocess
import sys

import requests

HERE = pathlib.Path(__file__).resolve().parent
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
# Cache-Control: no-cache, because HAPI reuses the result of an identical search for a minute by default,
# so a question asked before a load would otherwise keep its old answer (Part 15, "Known limits of HAPI 9.0.0").
JSON = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json", "Cache-Control": "no-cache"}
session = requests.Session()
session.trust_env = False   # the server is local: never send it through a proxy
failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def cql(expression, subject="Patient/amina-01"):
    body = {"resourceType": "Parameters", "parameter": [
        {"name": "subject", "valueString": subject}, {"name": "expression", "valueString": expression}]}
    r = session.post(f"{BASE}/$cql", json=body, headers=JSON, timeout=120)
    r.raise_for_status()
    return r.json()["parameter"][0]


def report(**params):
    params = {"periodStart": "2026-01-01", "periodEnd": "2026-12-31", **params}
    r = session.get(f"{BASE}/Measure/diabetes-hba1c-poor-control/$evaluate-measure", params=params, headers=JSON, timeout=300)
    r.raise_for_status()
    rep = r.json()
    counts = {p["code"]["coding"][0]["code"]: p.get("count") for p in rep["group"][0]["population"]}
    errors = [i.get("diagnostics", "") for c in rep.get("contained", []) if c["resourceType"] == "OperationOutcome"
              for i in c.get("issue", [])]
    return rep, counts, errors


subprocess.run([sys.executable, str(HERE / "build.py")], check=True, stdout=subprocess.DEVNULL)
out = HERE / "out"

print("== Load the value sets, libraries and Measure (PUT, so a second run replaces them)")
for name in ["ValueSet-diabetes", "ValueSet-office-visit", "ValueSet-palliative-care", "Library-DiabetesCare",
             "Library-DiabetesHbA1cPoorControl", "Measure-diabetes-hba1c-poor-control"]:
    rtype, rid = name.split("-", 1)
    r = session.put(f"{BASE}/{rtype}/{rid}", data=(out / f"{name}.json").read_bytes(), headers=JSON, timeout=60)
    check(f"PUT {rtype}/{rid}", r.status_code in (200, 201), str(r.status_code))

print("\n== Load the six test patients (one transaction Bundle each)")
for patient in ["amina", "tariq", "purnima", "zahid", "nadia", "salma"]:
    r = session.post(BASE, data=(out / f"{patient}-transaction.json").read_bytes(), headers=JSON, timeout=60)
    check(f"POST {patient}-transaction.json", r.status_code == 200, str(r.status_code))

print("\n== Part 3: one expression with $cql")
today = datetime.date.today()
age = today.year - 1988 - ((today.month, today.day) < (4, 12))
result = cql("AgeInYears()")
print("    ", json.dumps(result))
check("AgeInYears() for Amina, born 1988-04-12", result.get("valueInteger") == age, f"{result.get('valueInteger')} (expected {age} today)")
result = cql("Patient.birthDate")
check("Patient.birthDate", result.get("valueDate") == "1988-04-12", json.dumps(result))

print("\n== Part 15, Step 7: the measure for one patient")
rep, counts, errors = report(subject="Patient/amina-01")
print("    ", counts, "score", rep["group"][0].get("measureScore"))
check("no evaluation errors", not errors, errors[0][:150] if errors else "")
check("Amina is in the denominator and the numerator", counts == {"initial-population": 1, "denominator": 1,
                                                                 "denominator-exclusion": 0, "numerator": 1})

print("\n== Part 15, Step 7: the measure for everyone")
rep, counts, errors = report(reportType="population")
score = rep["group"][0].get("measureScore", {}).get("value")
print("    ", counts, "score", score)
check("no evaluation errors", not errors, errors[0][:150] if errors else "")
check("4 in the denominator, 1 excluded, 2 in the numerator, as the local run found",
      counts == {"initial-population": 4, "denominator": 4, "denominator-exclusion": 1, "numerator": 2})
check("HAPI 9.0.0 reports 1 - 2/3 as the score, because improvementNotation is decrease",
      score is not None and abs(score - 1 / 3) < 1e-9, str(score))
strata = {s.get("value", {}).get("text"): {p["code"]["coding"][0]["code"]: p.get("count") for p in s.get("population", [])}
          for s in rep["group"][0].get("stratifier", [{}])[0].get("stratum", [])}
print("     strata", json.dumps(strata))
print("     period", json.dumps(rep.get("period")))
check("HAPI 9.0.0 returns the stratifier as one empty stratum (a known limit; the local run has the strata)",
      list(strata) == [None] and not any(strata[None].values()), json.dumps(strata))

print("\n== Part 15, Step 8: what the measure needs ($data-requirements)")
r = session.get(f"{BASE}/Measure/diabetes-hba1c-poor-control/$data-requirements",
                params={"periodStart": "2026-01-01", "periodEnd": "2026-12-31"}, headers=JSON, timeout=300)
r.raise_for_status()
needs = r.json()
types = sorted({d["type"] for d in needs.get("dataRequirement", [])})
value_sets = sorted({c["valueSet"] for d in needs.get("dataRequirement", []) for c in d.get("codeFilter", []) if "valueSet" in c})
print("     types", types)
print("     value sets", value_sets)
check("a module-definition Library listing the data the measure reads",
      needs.get("resourceType") == "Library" and types == ["Condition", "Encounter", "Observation", "Patient", "Procedure"]
      and len(value_sets) == 3, needs.get("resourceType"))

print("\n== Part 15, Step 8: who has a gap ($care-gaps)")
r = session.put(f"{BASE}/Organization/default", json={"resourceType": "Organization", "id": "default", "name": "Example clinic"},
                headers=JSON, timeout=60)
check("PUT Organization/default (HAPI's default gaps-report author)", r.status_code in (200, 201), str(r.status_code))
gaps = {}
for pid in ["amina-01", "tariq-02", "zahid-04", "salma-06"]:
    r = session.get(f"{BASE}/Measure/$care-gaps", headers=JSON, timeout=300, params={
        "periodStart": "2026-01-01", "periodEnd": "2026-12-31", "subject": f"Patient/{pid}",
        "status": ["open-gap", "closed-gap"], "measureId": "diabetes-hba1c-poor-control"})
    r.raise_for_status()
    issues = [e["resource"] for p in r.json().get("parameter", []) for e in p["resource"].get("entry", [])
              if e["resource"]["resourceType"] == "DetectedIssue"]
    gaps[pid] = [i["modifierExtension"][0]["valueCodeableConcept"]["coding"][0]["code"] for i in issues]
print("    ", json.dumps(gaps))
check("open gaps for the two patients in poor control; closed for Tariq (controlled) and Salma (excluded)",
      gaps == {"amina-01": ["open-gap"], "tariq-02": ["closed-gap"], "zahid-04": ["open-gap"], "salma-06": ["closed-gap"]})

print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

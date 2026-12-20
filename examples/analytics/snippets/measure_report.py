"""Write the November 2026 MCV1 results as a FHIR MeasureReport (summary), stratified by district.

    python3 snippets/measure_report.py

Reads the cohort table built by build.py and writes data/out/measurereport_mcv1_2026-11.json.
"""
import json
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
POP = "http://terminology.hl7.org/CodeSystem/measure-population"


def population(code, count):
    return {"code": {"coding": [{"system": POP, "code": code}]}, "count": count}


con = duckdb.connect(str(HERE / "data" / "analytics.duckdb"), read_only=True)
n, d = con.execute("SELECT count(*) FILTER (WHERE has_mcv1), count(*) FROM cohort_mcv1 WHERE period = '2026-11'").fetchone()
strata = []
for district, sn, sd in con.execute("""SELECT district, count(*) FILTER (WHERE has_mcv1), count(*) FROM cohort_mcv1
                                        WHERE period = '2026-11' GROUP BY district ORDER BY district""").fetchall():
    strata.append({
        "value": {"text": district},
        "population": [population("initial-population", sd), population("denominator", sd), population("numerator", sn)],
        "measureScore": {"value": round(sn / sd, 4)},
    })

report = {
    "resourceType": "MeasureReport",
    "status": "complete",
    "type": "summary",
    "measure": "https://healthdataguides.com/analytics/Measure/mcv1-coverage|1.0.0",
    "date": "2026-12-01",
    "period": {"start": "2026-11-01", "end": "2026-11-30"},
    "group": [{
        "population": [population("initial-population", d), population("denominator", d), population("numerator", n)],
        "measureScore": {"value": round(n / d, 4)},
        "stratifier": [{"code": [{"text": "district"}], "stratum": strata}],
    }],
}
out = HERE / "data" / "out" / "measurereport_mcv1_2026-11.json"
out.write_text(json.dumps(report, indent=2) + "\n")
print(f"wrote {out.relative_to(HERE)}: {len(strata)} strata")
g = report["group"][0]
print(json.dumps({k: g[k] for k in ("population", "measureScore")}, indent=2))
print(json.dumps(strata[0], indent=2))

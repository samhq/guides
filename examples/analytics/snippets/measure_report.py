"""Write the November 2026 MCV1 results as a FHIR MeasureReport (summary), stratified by district.

    python3 snippets/measure_report.py

Reads the tables built by build.py and writes data/out/measurereport_mcv1_2026-11.json. The
populations follow the CQL library (cql/MCV1Coverage.cql): the initial population is every child
aged 12 to 23 months on 30 November 2026, and the denominator leaves out those who had died by
then, as the SQL cohort does.
"""
import json
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
POP = "http://terminology.hl7.org/CodeSystem/measure-population"


def population(code, count):
    return {"code": {"coding": [{"system": POP, "code": code}]}, "count": count}


con = duckdb.connect(str(HERE / "data" / "analytics.duckdb"), read_only=True)
# Initial population: the age test alone, dead or alive (the CQL's "Initial Population").
initial = dict(con.execute("""SELECT district, count(*) FROM stg_patient
                              WHERE birth_date + INTERVAL 12 MONTH <= DATE '2026-11-30'
                                AND birth_date + INTERVAL 24 MONTH > DATE '2026-11-30'
                              GROUP BY district""").fetchall())
# Denominator and numerator: the SQL cohort, which keeps only children alive on that day.
counts = con.execute("""SELECT district, count(*) FILTER (WHERE has_mcv1), count(*) FROM cohort_mcv1
                        WHERE period = '2026-11' GROUP BY district ORDER BY district""").fetchall()
n, d, i = sum(c[1] for c in counts), sum(c[2] for c in counts), sum(initial.values())
strata = []
for district, sn, sd in counts:
    strata.append({
        "value": {"text": district},
        "population": [population("initial-population", initial[district]), population("denominator", sd),
                       population("numerator", sn)],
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
        "population": [population("initial-population", i), population("denominator", d), population("numerator", n)],
        "measureScore": {"value": round(n / d, 4)},
        "stratifier": [{"code": [{"text": "district"}], "stratum": strata}],
    }],
}
out = HERE / "data" / "out" / "measurereport_mcv1_2026-11.json"
out.write_text(json.dumps(report, indent=2) + "\n")
print(f"wrote {out.relative_to(HERE)}: {len(strata)} strata")
print(f"initial-population  {i}\ndenominator         {d}\nnumerator           {n}\nmeasureScore        {round(n / d, 4)}")
first = strata[0]
print(f'stratum "{first["value"]["text"]}": ' + ", ".join(f'{p["code"]["coding"][0]["code"]} {p["count"]}' for p in first["population"])
      + f', measureScore {first["measureScore"]["value"]}')

"""Step 3: data quality checks, run on the views before any indicator is trusted.

    python3 quality.py                        # the clean synthetic data
    python3 quality.py --views data/views_faulty   # the copy with known faults
    python3 quality.py --details              # also list the district-months flagged

Each check counts the records (or district-months) that fail it, and compares the share
with a threshold. The dimensions follow WHO's Data Quality Review: completeness and
timeliness, internal consistency, and outliers. Exits with status 1 if any check with the
action "stop" fails, so a pipeline can stop before building indicators from bad data.
"""
import argparse
import csv
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent

CHECKS = [
    # (dimension, name, SQL returning (failing, total), maximum failing share in percent, action)
    # action "stop": the fault would make indicators wrong, so the pipeline stops.
    # action "warn": report it, and let the models handle it (or a person decide).
    ("completeness", "patients with a birth date", """
        SELECT count(*) FILTER (WHERE birth_date IS NULL), count(*) FROM v_patient""", 0.1, "warn"),
    ("completeness", "patients whose city maps to a district", """
        SELECT count(*) FILTER (WHERE g.county IS NULL), count(*)
        FROM v_patient AS p LEFT JOIN geography AS g USING (city)""", 0.1, "warn"),
    ("completeness", "district-months with immunizations received", """
        SELECT count(*) FILTER (WHERE records = 0), count(*) FROM monthly""", 0.0, "stop"),
    ("timeliness", "immunizations recorded within 30 days", """
        SELECT count(*) FILTER (WHERE recorded_at > occurred_at + INTERVAL 30 DAY),
               count(*) FILTER (WHERE recorded_at IS NOT NULL)
        FROM v_immunization""", 5.0, "warn"),
    ("consistency", "doses given before birth", """
        SELECT count(*) FILTER (WHERE CAST(i.occurred_at AS DATE) < p.birth_date), count(*)
        FROM v_immunization AS i JOIN v_patient AS p USING (patient_id)""", 0.0, "stop"),
    ("consistency", "doses given after death", """
        SELECT count(*) FILTER (WHERE i.occurred_at > p.deceased_at), count(*)
        FROM v_immunization AS i JOIN v_patient AS p USING (patient_id)""", 0.0, "stop"),
    ("consistency", "duplicate doses (same child, vaccine and day)", """
        SELECT coalesce(sum(n - 1), 0), (SELECT count(*) FROM v_immunization)
        FROM (SELECT count(*) AS n FROM v_immunization
              GROUP BY patient_id, cvx_code, CAST(occurred_at AS DATE) HAVING count(*) > 1)""", 0.0, "stop"),
    ("consistency", "blood pressure readings out of range", """
        SELECT count(*) FILTER (WHERE systolic_mmhg NOT BETWEEN 50 AND 300
                                   OR diastolic_mmhg NOT BETWEEN 20 AND 200
                                   OR diastolic_mmhg >= systolic_mmhg), count(*)
        FROM v_blood_pressure""", 0.0, "warn"),
    ("outliers", "district-months with an outlying number of immunizations", """
        SELECT count(*) FILTER (WHERE abs(z) > 3.5), count(*) FROM monthly_z""", 0.0, "warn"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--views", default="data/views")
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    views = HERE / args.views

    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    for v in ["patient", "immunization", "blood_pressure"]:
        con.execute(f"CREATE VIEW v_{v} AS SELECT * FROM read_parquet('{views / (v + '.parquet')}')")
    con.execute(f"CREATE TABLE geography AS SELECT city, county FROM read_csv('{HERE / 'geography.csv'}', header = true)")
    con.execute("""CREATE TABLE months AS SELECT strftime(CAST(range AS DATE), '%Y-%m') AS period
                   FROM range(DATE '2026-01-01', DATE '2026-12-01', INTERVAL 1 MONTH)""")
    # Immunization records received per district and month, for districts with at least
    # 100 patients, children and adults together (smaller ones have months with no
    # immunizations by chance).
    con.execute("""CREATE TABLE monthly AS
        WITH big AS (SELECT g.county AS district FROM v_patient AS p JOIN geography AS g USING (city)
                     GROUP BY ALL HAVING count(*) >= 100),
        counts AS (SELECT g.county AS district, strftime(i.occurred_at, '%Y-%m') AS period, count(*) AS n
                   FROM v_immunization AS i JOIN v_patient AS p USING (patient_id) JOIN geography AS g USING (city)
                   GROUP BY ALL)
        SELECT b.district, m.period, coalesce(c.n, 0) AS records
        FROM big AS b CROSS JOIN months AS m LEFT JOIN counts AS c USING (district, period)""")

    # Modified z-score of each district-month (Iglewicz and Hoaglin):
    # 0.6745 * (x - median) / MAD, where MAD is the median absolute deviation from the median.
    # Beyond 3.5 (either way) is called an outlier.
    con.execute("""CREATE TABLE monthly_z AS
        WITH stats AS (SELECT district, median(records) AS med FROM monthly GROUP BY district),
        spread AS (SELECT m.district, s.med, median(abs(m.records - s.med)) AS mad
                   FROM monthly AS m JOIN stats AS s USING (district) GROUP BY ALL)
        SELECT m.*, sp.med, sp.mad, round(0.6745 * (m.records - sp.med) / nullif(sp.mad, 0), 1) AS z  -- no spread: no score
        FROM monthly AS m JOIN spread AS sp USING (district)""")

    stops = warns = empty = 0
    results = []
    print(f"{'dimension':<13} {'check':<56} {'failing':>8} {'of':>7} {'%':>6}  result")
    for dimension, name, sql, limit, action in CHECKS:
        bad, total = con.execute(sql).fetchone()
        share = 100.0 * bad / total if total else 0.0
        if total == 0:
            result, empty = "n/a", empty + 1  # nothing to check is not a pass
        elif share <= limit:
            result = "ok"
        elif action == "stop":
            result, stops = "STOP", stops + 1
        else:
            result, warns = "warn", warns + 1
        print(f"{dimension:<13} {name:<56} {bad:>8} {total:>7} {share:>6.2f}  {result}")
        results.append((dimension, name, bad, total, result))
    print(f"\n{stops} stopping, {warns} warnings, {len(CHECKS) - stops - warns - empty} ok"
          + (f", {empty} with nothing to check." if empty else "."))
    out = HERE / "data" / "out" / f"quality_{views.name}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dimension", "check", "failing", "total", "result"])
        w.writerows(results)
    if args.details:
        print("\nDistrict-months flagged (no records, or modified z-score beyond 3.5):")
        for d, p, n, med, z in con.execute("""SELECT district, period, records, med, z FROM monthly_z
                                             WHERE records = 0 OR abs(z) > 3.5 ORDER BY district, period""").fetchall():
            print(f"  {d:<18} {p}  {n:>4} records (median {med:g}), z = {z:+.1f}")
    return 1 if stops else 0


if __name__ == "__main__":
    sys.exit(main())

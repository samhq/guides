"""Answers to the capstone's "Things to try" 1 to 3, on the capstone's database.

    python3 snippets/capstone_exercises.py      (after run.py)

1. MCV2 on 30 November 2026: children alive on that day, in two age groups, with two
   measles-containing doses given at or after 9 months of age and at least 28 days apart.
2. Cells of the MCV1 table by district, month and sex that fail the release rule (fewer than 5
   vaccinated, or fewer than 5 not vaccinated), against district and month alone.
3. Adults aged 18 to 85, alive on 30 November 2026, whose latest reading in the 12 months to that
   day was 140/90 or more, and how many of them have no essential hypertension in staging.
"""
import duckdb

con = duckdb.connect("data/analytics.duckdb", read_only=True)
con.execute("SET TimeZone = 'UTC'")

for low, high in ((24, 36), (48, 60)):
    with_mcv2, children = con.execute(f"""
        WITH children AS (
            SELECT patient_id, birth_date FROM stg_patient
            WHERE birth_date + INTERVAL {low} MONTH <= DATE '2026-11-30'
              AND birth_date + INTERVAL {high} MONTH > DATE '2026-11-30'
              AND (deceased_on IS NULL OR deceased_on > DATE '2026-11-30')),
        doses AS (
            SELECT d.patient_id, d.given_on FROM stg_measles_dose AS d JOIN children AS c USING (patient_id)
            WHERE d.given_on >= c.birth_date + INTERVAL 9 MONTH AND d.given_on <= DATE '2026-11-30')
        SELECT count(DISTINCT a.patient_id), (SELECT count(*) FROM children)
        FROM doses AS a JOIN doses AS b ON a.patient_id = b.patient_id AND b.given_on >= a.given_on + 28
    """).fetchall()[0]
    print(f"1. MCV2, aged {low} to {high - 1} months: {with_mcv2} of {children}")

by_sex, failing_sex = con.execute("""
    SELECT count(*), count(*) FILTER (WHERE vaccinated < 5 OR total - vaccinated < 5)
    FROM (SELECT period, district, gender, count(*) FILTER (WHERE has_mcv1) AS vaccinated, count(*) AS total
          FROM cohort_mcv1 GROUP BY ALL)
""").fetchall()[0]
cells, failing = con.execute("""
    SELECT count(*), count(*) FILTER (WHERE numerator < 5 OR denominator - numerator < 5) FROM indicator_mcv1
""").fetchall()[0]
print(f"2. by district, month and sex: {failing_sex} of {by_sex} cells fail; by district and month: {failing} of {cells}")

high_bp, undiagnosed = con.execute("""
    WITH adults AS (
        SELECT patient_id FROM stg_patient
        WHERE birth_date + INTERVAL 18 YEAR <= DATE '2026-11-30'
          AND birth_date + INTERVAL 86 YEAR > DATE '2026-11-30'
          AND (deceased_on IS NULL OR deceased_on > DATE '2026-11-30')),
    latest AS (
        SELECT b.patient_id, b.systolic_mmhg, b.diastolic_mmhg
        FROM stg_blood_pressure AS b JOIN adults USING (patient_id)
        WHERE b.measured_at >= DATE '2025-12-01' AND b.measured_at < DATE '2026-12-01'
        QUALIFY row_number() OVER (PARTITION BY b.patient_id ORDER BY b.measured_at DESC, b.observation_id) = 1)
    SELECT count(*), count(*) FILTER (WHERE patient_id NOT IN (SELECT patient_id FROM stg_hypertension))
    FROM latest WHERE systolic_mmhg >= 140 OR diastolic_mmhg >= 90
""").fetchall()[0]
print(f"3. latest reading 140/90 or more: {high_bp} adults, {undiagnosed} of them with no essential hypertension")

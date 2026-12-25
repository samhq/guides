"""Build a prediction table from the guide's views: one row per adult, as of an index date.

Features use only what was known before the index date. The label is whether the adult's first
blood pressure reading in the following year was uncontrolled (systolic 140 or more, or
diastolic 90 or more, unless another target is given). Run from examples/analytics, after run.py has made data/views/.
"""
from __future__ import annotations

import duckdb

VIEWS = "data/views"
HYPERTENSION, PREDIABETES, OBESITY = "59621000", "714628002", "162864005"

FEATURES = ["age", "female", "last_systolic", "last_diastolic", "max_systolic_year",
            "readings_year", "days_since_last", "hypertension", "prediabetes", "obesity"]


def table(con: duckdb.DuckDBPyConnection, index_date: str, leaky: bool = False,
          target: tuple[int, int] = (140, 90)) -> list[dict]:
    """Rows for adults with a reading in the year before index_date and one in the year after.

    leaky=True adds mean_systolic_all, which averages every reading the patient has, including
    the one being predicted: the classic leak. target sets the systolic and diastolic thresholds
    of "uncontrolled".
    """
    sys_limit, dia_limit = target
    sql = f"""
    WITH bp AS (
      SELECT patient_id, measured_at::DATE AS day, systolic_mmhg AS sys, diastolic_mmhg AS dia
      FROM read_parquet('{VIEWS}/blood_pressure.parquet') WHERE status = 'final'),
    before AS (
      SELECT * FROM bp WHERE day < DATE '{index_date}' AND day >= DATE '{index_date}' - INTERVAL 1 YEAR),
    after AS (
      SELECT * FROM bp WHERE day >= DATE '{index_date}' AND day < DATE '{index_date}' + INTERVAL 1 YEAR),
    label AS (
      SELECT patient_id, arg_min(sys, day) AS next_sys, arg_min(dia, day) AS next_dia FROM after GROUP BY 1),
    hist AS (
      SELECT patient_id,
             arg_max(sys, day) AS last_systolic, arg_max(dia, day) AS last_diastolic,
             max(sys) AS max_systolic_year, count(*) AS readings_year,
             DATE '{index_date}' - max(day) AS days_since_last
      FROM before GROUP BY 1),
    dx AS (
      SELECT patient_id,
             max((snomed_code = '{HYPERTENSION}')::INT) AS hypertension,
             max((snomed_code = '{PREDIABETES}')::INT) AS prediabetes,
             max((snomed_code = '{OBESITY}')::INT) AS obesity
      FROM read_parquet('{VIEWS}/condition.parquet')
      WHERE onset_at::DATE < DATE '{index_date}' GROUP BY 1),
    allmean AS (SELECT patient_id, avg(sys) AS mean_systolic_all FROM bp GROUP BY 1)
    SELECT p.patient_id,
           date_diff('year', p.birth_date, DATE '{index_date}') AS age,
           (p.gender = 'female')::INT AS female,
           h.last_systolic, h.last_diastolic, h.max_systolic_year, h.readings_year, h.days_since_last,
           coalesce(dx.hypertension, 0) AS hypertension, coalesce(dx.prediabetes, 0) AS prediabetes,
           coalesce(dx.obesity, 0) AS obesity,
           m.mean_systolic_all,
           (l.next_sys >= {sys_limit} OR l.next_dia >= {dia_limit})::INT AS uncontrolled_next
    FROM read_parquet('{VIEWS}/patient.parquet') p
    JOIN hist h USING (patient_id) JOIN label l USING (patient_id)
    LEFT JOIN dx USING (patient_id) JOIN allmean m USING (patient_id)
    WHERE date_diff('year', p.birth_date, DATE '{index_date}') >= 18
      AND (p.deceased_at IS NULL OR p.deceased_at::DATE >= DATE '{index_date}')
    ORDER BY p.patient_id
    """
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    if not leaky:
        for r in rows:
            del r["mean_systolic_all"]
    return rows

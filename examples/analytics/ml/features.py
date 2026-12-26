"""Build a prediction table from the capstone's tables: one row per adult, as of an index date.

Features use only what was known before the index date. The label is whether the adult's first
blood pressure reading in the following year was uncontrolled (systolic 140 or more, or
diastolic 90 or more, unless another target is given). Readings come from the staging table
stg_blood_pressure (final, amended and corrected, plausible readings only), with the
observation_id breaking ties between readings taken at the same time, as in the guide's Part 4.
Dates are taken in UTC, as everywhere in the guide, so the table is the same in every time zone.
Run from examples/analytics, after run.py has made data/analytics.duckdb and data/views/.
"""
from __future__ import annotations

import duckdb

DATABASE = "data/analytics.duckdb"
VIEWS = "data/views"
HYPERTENSION, PREDIABETES, OBESITY = "59621000", "714628002", "162864005"

FEATURES = ["age", "female", "last_systolic", "last_diastolic", "max_systolic_year",
            "readings_year", "days_since_last", "hypertension", "prediabetes", "obesity"]


def connect() -> duckdb.DuckDBPyConnection:
    """The capstone's database, read-only, with dates taken in UTC."""
    con = duckdb.connect(DATABASE, read_only=True)
    con.execute("SET TimeZone = 'UTC'")
    return con


def _rows(con: duckdb.DuckDBPyConnection, index_date: str, target: tuple[int, int]) -> list[dict]:
    """Every adult alive on index_date with a reading in the year before it, labelled or not.

    uncontrolled_next is None for an adult with no reading in the year after: whether someone
    will come back is not known on the index date.
    """
    sys_limit, dia_limit = target
    sql = f"""
    WITH bp AS (
      SELECT observation_id, patient_id, measured_at, CAST(measured_at AS DATE) AS day,
             systolic_mmhg AS sys, diastolic_mmhg AS dia
      FROM stg_blood_pressure),
    before AS (
      SELECT * FROM bp WHERE day < DATE '{index_date}' AND day >= DATE '{index_date}' - INTERVAL 1 YEAR),
    after AS (
      SELECT * FROM bp WHERE day >= DATE '{index_date}' AND day < DATE '{index_date}' + INTERVAL 1 YEAR),
    label AS (
      SELECT patient_id, sys AS next_sys, dia AS next_dia FROM after
      QUALIFY row_number() OVER (PARTITION BY patient_id ORDER BY measured_at, observation_id) = 1),
    latest AS (
      SELECT patient_id, sys AS last_systolic, dia AS last_diastolic FROM before
      QUALIFY row_number() OVER (PARTITION BY patient_id ORDER BY measured_at DESC, observation_id) = 1),
    hist AS (
      SELECT patient_id, max(sys) AS max_systolic_year, count(*) AS readings_year,
             DATE '{index_date}' - max(day) AS days_since_last
      FROM before GROUP BY 1),
    dx AS (
      -- by onset date: the condition view has no recorded date (see the guide's Part 16)
      SELECT patient_id,
             max((snomed_code = '{HYPERTENSION}')::INT) AS hypertension,
             max((snomed_code = '{PREDIABETES}')::INT) AS prediabetes,
             max((snomed_code = '{OBESITY}')::INT) AS obesity
      FROM read_parquet('{VIEWS}/condition.parquet')
      WHERE CAST(onset_at AS DATE) < DATE '{index_date}' GROUP BY 1),
    allmean AS (SELECT patient_id, avg(sys) AS mean_systolic_all FROM bp GROUP BY 1)
    SELECT p.patient_id,
           date_sub('year', p.birth_date, DATE '{index_date}') AS age,
           (p.gender = 'female')::INT AS female,
           l.last_systolic, l.last_diastolic, h.max_systolic_year, h.readings_year, h.days_since_last,
           coalesce(dx.hypertension, 0) AS hypertension, coalesce(dx.prediabetes, 0) AS prediabetes,
           coalesce(dx.obesity, 0) AS obesity,
           m.mean_systolic_all,
           CASE WHEN n.patient_id IS NOT NULL
                THEN (n.next_sys >= {sys_limit} OR n.next_dia >= {dia_limit})::INT END AS uncontrolled_next
    FROM stg_patient p
    JOIN hist h USING (patient_id) JOIN latest l USING (patient_id) JOIN allmean m USING (patient_id)
    LEFT JOIN label n USING (patient_id) LEFT JOIN dx USING (patient_id)
    WHERE p.birth_date + INTERVAL 18 YEAR <= DATE '{index_date}'
      AND (p.deceased_on IS NULL OR p.deceased_on > DATE '{index_date}')  -- alive all day, as in Part 4
    ORDER BY p.patient_id
    """
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def table(con: duckdb.DuckDBPyConnection, index_date: str, leaky: bool = False,
          target: tuple[int, int] = (140, 90)) -> list[dict]:
    """Rows for adults with a reading in the year before index_date and one in the year after.

    leaky=True keeps mean_systolic_all, which averages every reading the patient has, including
    the one being predicted: the classic leak. target sets the systolic and diastolic thresholds
    of "uncontrolled".
    """
    rows = [r for r in _rows(con, index_date, target) if r["uncontrolled_next"] is not None]
    if not leaky:
        for r in rows:
            del r["mean_systolic_all"]
    return rows


def left_out(con: duckdb.DuckDBPyConnection, index_date: str) -> tuple[int, int]:
    """(adults with a reading in the year before index_date, those of them with none in the year after)."""
    rows = _rows(con, index_date, (140, 90))
    return len(rows), sum(r["uncontrolled_next"] is None for r in rows)

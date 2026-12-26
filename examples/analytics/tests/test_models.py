"""Tests for the SQL models, on small hand-made data where we know every answer.

    python3 tests/test_models.py

Each test writes a few rows as the view Parquet files, runs models/*.sql on them in a
temporary folder, and checks the cohort and indicator tables. The cases are the edges
where indicator logic usually goes wrong: birthdays on the last day of the month, doses
given too early, deaths, readings exactly at 140/90, and readings just outside the window.
"""
import os
import sys
import tempfile
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from build import build  # noqa: E402

VIEWS = {
    "patient": "patient_id VARCHAR, gender VARCHAR, birth_date DATE, deceased_at TIMESTAMPTZ, city VARCHAR, state VARCHAR, postal_code VARCHAR",
    "immunization": "immunization_id VARCHAR, patient_id VARCHAR, status VARCHAR, cvx_code VARCHAR, occurred_at TIMESTAMPTZ, recorded_at TIMESTAMPTZ",
    "condition": "condition_id VARCHAR, patient_id VARCHAR, snomed_code VARCHAR, clinical_status VARCHAR, onset_at TIMESTAMPTZ, abated_at TIMESTAMPTZ",
    "blood_pressure": "observation_id VARCHAR, patient_id VARCHAR, status VARCHAR, measured_at TIMESTAMPTZ, systolic_mmhg DECIMAL(18, 3), diastolic_mmhg DECIMAL(18, 3)",
}


def run_models(rows):
    """rows: {view: [tuple, ...]}. Returns a connection with the models built."""
    tmp = tempfile.mkdtemp()
    os.chdir(tmp)
    Path("data/views").mkdir(parents=True)
    Path("geography.csv").write_text("city,county\nTestville,Test County\n")
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    for view, schema in VIEWS.items():
        con.execute(f"CREATE TABLE {view} ({schema})")
        for r in rows.get(view, []):
            con.execute(f"INSERT INTO {view} VALUES ({', '.join('?' * len(r))})", r)
        con.execute(f"COPY {view} TO 'data/views/{view}.parquet' (FORMAT parquet)")
    build(con, HERE / "models")
    return con


def child(pid, birth, deceased=None):
    return (pid, "female", birth, deceased, "Testville", "MA", "00000")


def dose(pid, when, code="03", status="completed"):
    return (f"imm-{pid}-{when}", pid, status, code, f"{when} 10:00:00+00", None)


def mcv1(con, period):
    return {r[0]: r[1] for r in con.execute(
        "SELECT patient_id, has_mcv1 FROM cohort_mcv1 WHERE period = ? ORDER BY 1", [period]).fetchall()}


def test_mcv1_age_window():
    con = run_models({"patient": [
        child("turns-1-on-last-day", "2025-11-30"),   # first birthday 30 Nov: in
        child("turns-1-next-month", "2025-12-01"),    # first birthday 1 Dec: not yet
        child("turns-2-on-last-day", "2024-11-30"),   # second birthday 30 Nov: out
        child("aged-23-months", "2024-12-01"),        # second birthday 1 Dec: still in
    ]})
    assert set(mcv1(con, "2026-11")) == {"turns-1-on-last-day", "aged-23-months"}


def test_mcv1_dose_rules():
    con = run_models({
        "patient": [child(p, "2025-06-15") for p in ["mmr", "mmrv", "too-early", "after-month", "not-done", "dtap-only"]],
        "immunization": [
            dose("mmr", "2026-06-20"),
            dose("mmrv", "2026-07-01", code="94"),
            dose("too-early", "2026-03-01"),            # aged 8 months: does not count
            dose("after-month", "2026-12-02"),          # after the end of November
            dose("not-done", "2026-06-20", status="not-done"),
            dose("dtap-only", "2026-06-20", code="20"), # not a measles vaccine
        ],
    })
    assert mcv1(con, "2026-11") == {"after-month": False, "dtap-only": False, "mmr": True,
                                     "mmrv": True, "not-done": False, "too-early": False}


def test_mcv1_deaths():
    con = run_models({"patient": [
        child("died-in-october", "2025-06-15", "2026-10-10 00:00:00+00"),
        child("died-in-december", "2025-06-15", "2026-12-10 00:00:00+00"),
    ]})
    assert set(mcv1(con, "2026-11")) == {"died-in-december"}
    assert set(mcv1(con, "2026-10")) == {"died-in-december"}  # died 10 Oct: not alive on 31 Oct
    assert set(mcv1(con, "2026-09")) == {"died-in-october", "died-in-december"}


def adult(pid, birth="1970-01-01"):
    return (pid, "male", birth, None, "Testville", "MA", "00000")


def htn(pid, onset="2020-01-01", abated=None):
    return (f"c-{pid}", pid, "59621000", "active", f"{onset} 00:00:00+00",
            f"{abated} 00:00:00+00" if abated else None)


def bp(pid, when, sys_, dia):
    return (f"bp-{pid}-{when}", pid, "final", f"{when} 09:00:00+00", sys_, dia)


def htn_cohort(con, period):
    return {r[0]: (r[1], r[2]) for r in con.execute(
        "SELECT patient_id, has_reading, controlled FROM cohort_hypertension WHERE period = ? ORDER BY 1",
        [period]).fetchall()}


def test_hypertension_control():
    people = ["controlled", "exactly-140", "latest-counts", "old-reading", "no-reading", "ended", "too-young"]
    con = run_models({
        "patient": [adult(p) for p in people if p != "too-young"] + [adult("too-young", "2010-01-01")],
        "condition": [htn(p) for p in people if p != "ended"] + [htn("ended", abated="2026-06-01")],
        "blood_pressure": [
            bp("controlled", "2026-11-05", 128, 82),
            bp("exactly-140", "2026-11-05", 140, 85),       # 140 is not below 140
            bp("latest-counts", "2026-03-01", 150, 95),
            bp("latest-counts", "2026-10-01", 130, 80),     # the most recent reading decides
            bp("old-reading", "2025-11-30", 120, 70),       # 30 Nov 2025: outside the 12 months
            bp("ended", "2026-11-05", 120, 70),
            bp("too-young", "2026-11-05", 120, 70),
        ],
    })
    assert htn_cohort(con, "2026-11") == {
        "controlled": (True, True), "exactly-140": (True, False), "latest-counts": (True, True),
        "no-reading": (False, False), "old-reading": (False, False),
    }
    row = con.execute("SELECT numerator, denominator, no_reading FROM indicator_hypertension WHERE period = '2026-11'").fetchone()
    assert row == (2, 3, 2), row


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"ok   {t.__name__}")
    print(f"\n{len(tests)} tests passed.")

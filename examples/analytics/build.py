"""Step 4: build the models, from staging tables to cohorts to indicators.

    python3 build.py

Runs models/*.sql in order against data/analytics.duckdb, then writes the indicator
tables to data/out/ as CSV.
"""
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DB = HERE / "data" / "analytics.duckdb"
OUT = HERE / "data" / "out"


def connect(path=DB):
    con = duckdb.connect(str(path))
    con.execute("SET TimeZone = 'UTC'")
    return con


def build(con, models_dir=HERE / "models"):
    for sql in sorted(models_dir.glob("*.sql")):
        con.execute(sql.read_text())


def main():
    import os
    os.chdir(HERE)  # the models read data/views/*.parquet and geography.csv by relative path
    OUT.mkdir(parents=True, exist_ok=True)
    con = connect()
    build(con)
    for table in ["stg_patient", "stg_measles_dose", "stg_hypertension", "stg_blood_pressure",
                  "cohort_mcv1", "cohort_hypertension", "indicator_mcv1", "indicator_hypertension"]:
        n = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"{table:<24} {n:>7} rows")
    for table in ["indicator_mcv1", "indicator_hypertension"]:
        con.execute(f"COPY {table} TO '{OUT / (table + '.csv')}' (HEADER)")


if __name__ == "__main__":
    main()

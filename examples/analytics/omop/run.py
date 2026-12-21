"""Run the OMOP examples: fetch the samples, load them, run every query, run the ETL from the
capstone's views into OMOP, and run the data quality checks on both databases.

    python3 omop/run.py       # needs data/views from the capstone (python3 run.py)

Outputs go to data/omop/out/; omop/verify.py compares them with omop/expected/.
"""
import csv
import subprocess
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
OMOP = DATA / "omop"
OUT = OMOP / "out"


def write_csv(rel, name):
    OUT.mkdir(parents=True, exist_ok=True)
    cols = [d[0] for d in rel.description]
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rel.fetchall())
    print(f"  wrote {name}.csv")


def statements(sql):
    """Split a SQL file into statements, ignoring comment-only lines."""
    body = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))
    return [s.strip() for s in body.split(";") if s.strip()]


def connect(path, read_only=False):
    con = duckdb.connect(str(path), read_only=read_only)
    con.execute("set TimeZone = 'UTC'")
    return con


def run_queries():
    dbs = {"gibleed": connect(OMOP / "gibleed.duckdb", read_only=True),
           "vocab": connect(OMOP / "vocab.duckdb", read_only=True)}
    for f in sorted((HERE / "sql").glob("*.sql")):
        sql = f.read_text()
        db = next(l.split(":", 1)[1].strip() for l in sql.splitlines() if l.startswith("-- database:"))
        stmts = statements(sql)
        con = dbs[db]
        for s in stmts[:-1]:
            con.execute(s)
        write_csv(con.execute(stmts[-1]), f.stem)


def run_etl():
    db = OMOP / "capstone_cdm.duckdb"
    db.unlink(missing_ok=True)
    con = connect(db)
    con.execute(f"attach '{OMOP / 'vocab.duckdb'}' as vocab (read_only)")
    views = DATA / "views"
    for f in sorted((HERE / "etl").glob("0*.sql")):
        print(f"  {f.name}")
        for s in statements(f.read_text().replace("${views}", str(views))):
            con.execute(s)
    report = (HERE / "etl" / "report.sql").read_text()
    for block in report.split("-- output:")[1:]:
        name, sql = block.split("\n", 1)
        write_csv(con.execute(statements(sql)[0]), name.strip())
    con.execute("create or replace view concept as select * from vocab.concept")
    return con


def run_checks(con, name):
    write_csv(con.execute(statements((HERE / "checks.sql").read_text())[0]), name)


if __name__ == "__main__":
    if not (DATA / "views" / "patient.parquet").exists():
        sys.exit("data/views is missing: run the capstone first (python3 run.py)")
    for script in ("fetch.py", "load.py"):
        subprocess.run([sys.executable, str(HERE / script)], check=True)
    print("queries:")
    run_queries()
    print("etl:")
    cdm = run_etl()
    print("checks:")
    run_checks(cdm, "checks_capstone")
    run_checks(connect(OMOP / "gibleed.duckdb", read_only=True), "checks_gibleed")

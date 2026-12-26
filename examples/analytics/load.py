"""Step 2: flatten the FHIR data into tables with SQL-on-FHIR views, and store them as Parquet.

    python3 load.py                 # use viewrun.py, the small runner in this folder
    python3 load.py --runner pysof  # use pysof, an independent implementation, instead
    python3 load.py --source data/faulty --out data/views_faulty   # the copy with faults (Part 7)

Each ViewDefinition in views/ runs over the NDJSON files it needs. The rows are typed
from each column's FHIR type and written to data/views/<view>.parquet, sorted, so the
files are the same on every run.
"""
import argparse
import json
import tempfile
from decimal import Decimal
from pathlib import Path

import duckdb

import viewrun

HERE = Path(__file__).resolve().parent

# Which files each view reads.
SOURCES = {
    "patient": ["children/fhir/Patient.ndjson", "adults/fhir/Patient.ndjson"],
    "immunization": ["children/fhir/Immunization.ndjson"],
    "condition": ["adults/fhir/Condition.ndjson"],
    "blood_pressure": ["adults/fhir/Observation.ndjson"],
}

# FHIR decimals are stored exactly, as DECIMAL with this many places; a value with more places is
# refused (see exact()), never rounded. Three places is a choice for this data set: Synthea writes
# blood pressures with at most three. Other Synthea quantities have four or more, so a view over one
# of them needs a larger number here.
DECIMAL_PLACES = 3

# FHIR column types to SQL types.
SQL_TYPES = {
    "id": "VARCHAR", "string": "VARCHAR", "code": "VARCHAR", "uri": "VARCHAR",
    "date": "DATE", "dateTime": "TIMESTAMPTZ", "instant": "TIMESTAMPTZ",
    "decimal": f"DECIMAL(18, {DECIMAL_PLACES})", "integer": "INTEGER", "boolean": "BOOLEAN",
}


def columns(view):
    """(name, FHIR type) for every column, in order."""
    out = []

    def walk(sel):
        out.extend((c["name"], c.get("type", "string")) for c in sel.get("column", []))
        for child in sel.get("select", []):
            walk(child)
        if sel.get("unionAll"):
            walk(sel["unionAll"][0])

    walk(view)
    return out


def decimal_columns(view):
    """Names of the view's columns of FHIR type decimal."""
    return {name for name, fhir_type in columns(view) if fhir_type == "decimal"}


def exact(row, decimals):
    """Check the decimal columns of a row: refuse a value with more places than the column keeps,
    instead of rounding it. pysof writes some decimals as text ("120.0"); those become Decimal."""
    for name in decimals:
        value = row.get(name)
        if isinstance(value, str):
            value = row[name] = Decimal(value)
        if isinstance(value, Decimal) and value.as_tuple().exponent < -DECIMAL_PLACES:
            raise ValueError(f"{name} = {value} has more than {DECIMAL_PLACES} decimal places")
    return row


def run_view(view, files, runner, rows_file):
    decimals = decimal_columns(view)
    with open(rows_file, "w") as out:
        for f in files:
            if runner == "pysof":
                import pysof
                part = rows_file + ".part"
                pysof.process_ndjson_to_file(view, str(f), part, "ndjson")
                for line in open(part):
                    out.write(viewrun.dumps(exact(json.loads(line, parse_float=Decimal), decimals)) + "\n")
            else:
                for row in viewrun.run_ndjson(view, f):
                    out.write(viewrun.dumps(exact(row, decimals)) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runner", choices=["viewrun", "pysof"], default="viewrun")
    parser.add_argument("--source", default="data/synthea", help="folder with children/ and adults/")
    parser.add_argument("--out", default="data/views", help="folder for the Parquet files")
    args = parser.parse_args()
    SYNTHEA, OUT = HERE / args.source, HERE / args.out

    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    with tempfile.TemporaryDirectory() as tmp:
        for name, files in SOURCES.items():
            view = json.loads((HERE / "views" / f"{name}.json").read_text())
            rows_file = f"{tmp}/{name}.ndjson"
            run_view(view, [SYNTHEA / f for f in files], args.runner, rows_file)
            cols = columns(view)
            spec = ", ".join(f"'{n}': '{SQL_TYPES[t]}'" for n, t in cols)
            names = ", ".join(n for n, _ in cols)
            target = OUT / f"{name}.parquet"
            con.execute(f"""
                COPY (SELECT {names} FROM read_json('{rows_file}', format = 'newline_delimited',
                                                    columns = {{{spec}}})
                      ORDER BY ALL)
                TO '{target}' (FORMAT parquet)
            """)
            n = con.execute(f"SELECT count(*) FROM '{target}'").fetchone()[0]
            size = sum((SYNTHEA / f).stat().st_size for f in files)
            print(f"{name:<15} {n:>7} rows   {size / 1e6:7.1f} MB of NDJSON -> {target.stat().st_size / 1e6:5.2f} MB of Parquet")


if __name__ == "__main__":
    main()

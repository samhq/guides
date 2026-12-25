"""Step 6: two extracts of the MCV1 cohort, one pseudonymised and one generalised.

    python3 deidentify.py               # reads the key from ANALYTICS_PSEUDONYM_KEY
    python3 deidentify.py --demo-key    # synthetic data only: a published demonstration key
    python3 deidentify.py --demo-key --shift-days 180   # a wider date-shift window (default 15)

The rows are the children aged 12 to 23 months at the end of November 2026.

data/out/extract_pseudonymised.csv, for a named researcher under a data sharing agreement:
- The patient id is replaced by a keyed hash (HMAC-SHA256) of it. Without the key, nobody
  can link a row back to the source system, or re-create the pseudonym from a known id.
- Every date of a child is moved by the same number of days (between -15 and +15 by default,
  derived from the key), so intervals such as the age at vaccination stay exact.
- Names, street addresses, identifiers and free text never enter it.
This is still personal data: the script measures how many children it leaves unique, and
how many someone who knows a child's true details could still single out.

data/out/publish/extract_generalised.csv, for wider sharing:
- No dates, pseudonyms or place.
- The script first measures k-anonymity with place, step by step, to show how far
  generalisation gets. Place is not released in any case: the district tables are published
  too, and any grouping of districts in an extract can be subtracted from them
  (snippets/extract_vs_table.py, and Part 10 of the guide).
- Without place, it releases the most detailed version in which every combination of the
  released columns appears at least K times and every group of children who share their
  quasi-identifiers has at least two different vaccination outcomes (l-diversity, l = 2).

There is no silent fallback key: without ANALYTICS_PSEUDONYM_KEY the script stops, unless
--demo-key is given. The demonstration key is published in this file, so pseudonyms made
with it can be rebuilt by anyone: fine for synthetic data, never for real data.
"""
import datetime as dt
import hashlib
import hmac
import os
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DB = HERE / "data" / "analytics.duckdb"
OUT = HERE / "data" / "out"
PUBLISH = OUT / "publish"
K = 5
DEMO_KEY = "demo-key-for-synthetic-data-only"
# The date-shift window, in days either way: a parameter, not a constant of the method.
SHIFT = int(sys.argv[sys.argv.index("--shift-days") + 1]) if "--shift-days" in sys.argv else 15


def pseudonym(key: bytes, patient_id: str) -> str:
    return hmac.new(key, patient_id.encode(), hashlib.sha256).hexdigest()[:16]


def shift_days(key: bytes, patient_id: str) -> int:
    """A per-patient offset in days, from -SHIFT to +SHIFT, that only the key holder can reproduce."""
    digest = hmac.new(key, b"date-shift:" + patient_id.encode(), hashlib.sha256).digest()
    return int.from_bytes(digest[:4], "big") % (2 * SHIFT + 1) - SHIFT


def k_report(con, table, qi):
    cols = ", ".join(qi)
    smallest, classes, small_rows, rows = con.execute(f"""
        WITH c AS (SELECT {cols}, count(*) AS k FROM {table} GROUP BY ALL)
        SELECT min(k), count(*), sum(k) FILTER (WHERE k < {K}), sum(k) FROM c""").fetchone()
    return smallest, classes, small_rows or 0, rows


def age_band(months):
    if months is None:
        return "not yet vaccinated"
    return "9-14 months" if months <= 14 else "15-23 months"


def k_l(con, table, qi, sensitive="mcv1_age_band"):
    """Smallest group on the quasi-identifiers, smallest group on all released columns,
    and the smallest number of different outcomes within a quasi-identifier group."""
    cols = ", ".join(qi)
    k_qi, = con.execute(f"SELECT min(n) FROM (SELECT count(*) AS n FROM {table} GROUP BY {cols})").fetchone()
    k_all, = con.execute(f"SELECT min(n) FROM (SELECT count(*) AS n FROM {table} GROUP BY {cols}, {sensitive})").fetchone()
    l, = con.execute(f"SELECT min(n) FROM (SELECT count(DISTINCT {sensitive}) AS n FROM {table} GROUP BY {cols})").fetchone()
    return k_qi, k_all, l


def main():
    key_text = os.environ.get("ANALYTICS_PSEUDONYM_KEY")
    if not key_text:
        if "--demo-key" not in sys.argv:
            sys.exit("ANALYTICS_PSEUDONYM_KEY is not set. Generate a key with\n"
                     "  python3 -c \"import secrets; print(secrets.token_hex(32))\"\n"
                     "and keep it away from the data, or pass --demo-key for synthetic data only.")
        print("Using the published demonstration key (--demo-key): synthetic data only\n")
        key_text = DEMO_KEY
    key = key_text.encode()

    con = duckdb.connect(str(DB), read_only=True)
    rows = con.execute("""
        SELECT c.patient_id, p.gender, p.birth_date, c.district,
               (SELECT min(d.given_on) FROM stg_measles_dose AS d
                WHERE d.patient_id = c.patient_id AND d.given_on >= p.birth_date + INTERVAL 9 MONTH
                  AND d.given_on <= DATE '2026-11-30') AS mcv1_on
        FROM cohort_mcv1 AS c JOIN stg_patient AS p USING (patient_id)
        WHERE c.period = '2026-11'
        ORDER BY c.patient_id""").fetchall()

    truth = []
    for pid, sex, born, district, mcv1 in rows:
        shift = dt.timedelta(days=shift_days(key, pid))
        months = ((mcv1.year - born.year) * 12 + mcv1.month - born.month - (mcv1.day < born.day)) if mcv1 else None
        truth.append((pseudonym(key, pid), sex, born, district, mcv1, born + shift,
                      mcv1 + shift if mcv1 else None, months, age_band(months)))

    mem = duckdb.connect()
    mem.execute("""CREATE TABLE t (pseudo_id VARCHAR, sex VARCHAR, born DATE, district VARCHAR, mcv1_on DATE,
                                   birth_date DATE, mcv1_given_on DATE, months INTEGER, mcv1_age_band VARCHAR)""")
    mem.executemany("INSERT INTO t VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", truth)
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLISH.mkdir(parents=True, exist_ok=True)
    total = len(truth)

    # Extract 1: pseudonymised.
    target = OUT / "extract_pseudonymised.csv"
    mem.execute(f"""COPY (SELECT pseudo_id, sex, birth_date, district, mcv1_given_on
                          FROM t ORDER BY pseudo_id) TO '{target}' (HEADER)""")
    unique_true, = mem.execute("""SELECT count(*) FROM (SELECT 1 FROM t GROUP BY sex, born, district
                                  HAVING count(*) = 1)""").fetchone()
    # Someone who knows a child's true sex, birth date and district looks for rows whose
    # shifted birth date is within SHIFT days of it (the window is assumed known). With the
    # vaccination date too, the interval between the two dates must also match exactly,
    # because shifting keeps it.
    single, median_set = mem.execute(f"""
        WITH c AS (SELECT a.pseudo_id, count(*) AS n FROM t AS a JOIN t AS b
                   ON b.sex = a.sex AND b.district = a.district AND abs(b.birth_date - a.born) <= {SHIFT}
                   GROUP BY a.pseudo_id)
        SELECT count(*) FILTER (WHERE n = 1), median(n) FROM c""").fetchone()
    single_v, = mem.execute(f"""
        WITH c AS (SELECT a.pseudo_id, count(*) AS n FROM t AS a JOIN t AS b
                   ON b.sex = a.sex AND b.district = a.district AND abs(b.birth_date - a.born) <= {SHIFT}
                  AND ((a.mcv1_on IS NULL AND b.mcv1_given_on IS NULL)
                       OR b.mcv1_given_on - b.birth_date = a.mcv1_on - a.born)
                   GROUP BY a.pseudo_id)
        SELECT count(*) FILTER (WHERE n = 1) FROM c""").fetchone()
    pct = lambda n: f"{n} ({100 * n / total:.0f}%)"
    print(f"Pseudonymised extract: {total} rows, {target.relative_to(HERE)}")
    print(f"  unique on true (sex, birth date, district):              {pct(unique_true)}")
    print(f"  singled out, knowing true sex, birth date and district:  {pct(single)}"
          f"  (median {median_set:g} candidate rows)")
    print(f"  singled out, knowing the vaccination date too:           {pct(single_v)}\n")

    # Extract 2: generalised. First, k-anonymity with place, on the true birth dates.
    region = ("CASE WHEN district IN ('Berkshire County', 'Franklin County', 'Hampshire County', 'Hampden County') THEN 'West' "
              "WHEN district IN ('Barnstable County', 'Dukes County', 'Nantucket County', 'Plymouth County', 'Bristol County') "
              "THEN 'South-east' WHEN district = 'Worcester County' THEN 'Central' ELSE 'Metro and north-east' END")
    steps = [
        ("sex, birth month, district", "strftime(born, '%Y-%m')", "district"),
        ("sex, birth quarter, district", "strftime(born, '%Y') || '-Q' || quarter(born)", "district"),
        ("sex, birth year, district", "strftime(born, '%Y')", "district"),
        ("sex, birth year, region", "strftime(born, '%Y')", region),
    ]
    print(f"Generalised extract: k-anonymity with place, {total} rows (K = {K}), true birth dates")
    print(f"  {'quasi-identifiers':<30} {'groups':>7} {'smallest':>9} {'rows in groups < K':>19}")
    for label, birth_expr, place_expr in steps:
        smallest, groups, small, _ = k_report(
            mem, f"(SELECT sex, {birth_expr} AS b, {place_expr} AS a FROM t)", ["sex", "b", "a"])
        print(f"  {label:<30} {groups:>7} {smallest:>9} {small:>12} ({100 * small / total:.0f}%)")
    print("  Place is not released: the district tables are published, and any grouping of")
    print("  districts in an extract can be subtracted from them (see snippets/extract_vs_table.py).\n")

    # Without place: the most detailed candidate that passes both tests.
    mem.execute("CREATE TABLE g AS SELECT sex, strftime(born, '%Y') AS birth_year, mcv1_age_band FROM t")
    candidates = [("sex, birth year", ["sex", "birth_year"]), ("sex", ["sex"])]
    print(f"Without place (outcome column: age at MCV1 in bands, or not yet vaccinated)")
    print(f"  {'quasi-identifiers':<30} {'k (QIs)':>8} {'k (all columns)':>16} {'l':>4}")
    chosen = None
    for label, qi in candidates:
        k_qi, k_all, l = k_l(mem, "g", qi)
        ok = k_all >= K and l >= 2
        print(f"  {label:<30} {k_qi:>8} {k_all:>16} {l:>4}  {'passes' if ok else 'fails'}")
        if ok and chosen is None:
            chosen = (label, qi)
    label, qi = chosen
    target = PUBLISH / "extract_generalised.csv"
    mem.execute(f"COPY (SELECT {', '.join(qi)}, mcv1_age_band FROM g ORDER BY ALL) TO '{target}' (HEADER)")
    print(f"\nReleased with {label} and the outcome column, {total} rows: {target.relative_to(HERE)}")


if __name__ == "__main__":
    main()

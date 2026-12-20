"""Why the generalised extract has no place column: an extract and a table, subtracted.

    python3 snippets/extract_vs_table.py      (after run.py)

Suppose the generalised extract had kept region (sex, birth year, region: k >= 2, and 5
with a few rows left out). Each of its rows is one child, so counting rows by region gives
the number of children, and vaccinated children, in each region. The district table is
published too. A region total minus its visible districts gives back its hidden districts.
"""
import csv
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
REGIONS = {
    "Metro and north-east": ["Essex County", "Middlesex County", "Norfolk County", "Suffolk County"],
    "South-east": ["Barnstable County", "Bristol County", "Dukes County", "Nantucket County", "Plymouth County"],
    "West": ["Berkshire County", "Franklin County", "Hampden County", "Hampshire County"],
    "Central": ["Worcester County"],
}

# What a region column in the extract would have given away: rows counted by region.
con = duckdb.connect(str(HERE / "data" / "analytics.duckdb"), read_only=True)
by_district = {d: (n, t) for d, n, t in con.execute("""
    SELECT district, count(*) FILTER (WHERE has_mcv1), count(*) FROM cohort_mcv1
    WHERE period = '2026-11' GROUP BY district""").fetchall()}

# What the published table shows for November.
published = {r["district"]: r for r in csv.DictReader(open(HERE / "data/out/publish/release_mcv1.csv"))
             if r["period"] == "2026-11"}

for region, districts in REGIONS.items():
    n = sum(by_district.get(d, (0, 0))[0] for d in districts)
    t = sum(by_district.get(d, (0, 0))[1] for d in districts)
    visible = [d for d in districts if published[d]["vaccinated"] != "suppressed"]
    hidden = [d for d in districts if d not in visible]
    vn = sum(int(published[d]["vaccinated"]) for d in visible)
    vt = sum(int(published[d]["children"]) for d in visible)
    if not hidden:
        continue
    names = " + ".join(d.removesuffix(" County") for d in hidden)
    print(f"{region}: extract {n}/{t}, visible districts {vn}/{vt}")
    print(f"  -> {names} = {n - vn}/{t - vt} vaccinated, {t - vt - (n - vn)} not")

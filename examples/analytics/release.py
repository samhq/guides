"""Step 7: aggregate tables meant for publication, by district and month.

    python3 release.py

Reads indicator_mcv1 and indicator_hypertension, and writes data/out/publish/release_mcv1.csv
and data/out/publish/release_hypertension.csv, each with a total row for the state in every
month. Only files in data/out/publish/ are meant to leave the controlled setting.

- Primary suppression: a district-month fails if fewer than THRESHOLD people are in the
  numerator, or fewer than THRESHOLD are not (children not vaccinated; adults not
  controlled). Either small number could point to individual people, and 0% or 100% tells
  you about every person in the group.
- Consistent suppression: a district that fails in any month is hidden in every month.
  Hiding a district only in the months it fails lets a reader guess the hidden value from
  the months around it, and shows that the threshold was failed.
- Secondary suppression: the state total is published, so the hidden districts of a month,
  taken together, can be worked out by subtraction. If that group fails the same test, the
  visible district with the smallest denominator is hidden too (in every month), and so on
  until every month's group passes.
- Hidden cells show no numbers at all, not even the percentage, which would let the
  numerator be worked out from the denominator.
- Hypertension: adults with no reading in the past year are not published. They are a few
  people per district, and even the state total is below THRESHOLD in most months; hiding
  it only in those months would let a reader estimate it from the months around them
  (cohort size changes little). They stay in the internal indicator table.

Also writes data/out/bad_example_rounded_mcv1.csv, a deliberately naive alternative for
comparison: every count rounded to the nearest 5, nothing hidden, and the percentage
computed from the true counts. Part 10 of the guide shows how that percentage undoes the
rounding. It is kept out of publish/ on purpose: never publish a table like it.
"""
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DB = HERE / "data" / "analytics.duckdb"
OUT = HERE / "data" / "out"
PUBLISH = OUT / "publish"
THRESHOLD = 5


def percent(numerator, denominator):
    """One decimal place, halves rounded up, as DuckDB's round() does in indicator_*.csv."""
    return str((Decimal(100 * numerator) / Decimal(denominator)).quantize(Decimal("0.1"), ROUND_HALF_UP))


def fails(numerator, denominator):
    """True if a count, or what it leaves out, is too small to publish."""
    return numerator < THRESHOLD or denominator - numerator < THRESHOLD


def choose_hidden(cells):
    """cells: {(period, district): (numerator, denominator)}. Returns the districts to hide
    all year, the cells that failed primary suppression, and the districts added by the
    secondary step."""
    primary = {key for key, (n, d) in cells.items() if fails(n, d)}
    hidden = {district for _, district in primary}
    periods = sorted({p for p, _ in cells})
    secondary = []
    changed = True
    while changed:
        changed = False
        for period in periods:
            month = {d: v for (p, d), v in cells.items() if p == period}
            num = sum(month[d][0] for d in hidden)
            den = sum(month[d][1] for d in hidden)
            visible = sorted((v[1], d) for d, v in month.items() if d not in hidden)
            if hidden and visible and fails(num, den):
                extra = visible[0][1]          # the smallest visible district this month
                hidden.add(extra)
                secondary.append(extra)
                changed = True
                break                          # start again: the new district is hidden every month
    return hidden, primary, secondary


def release(con, indicator, labels):
    rows = con.execute(f"SELECT period, district, numerator, denominator FROM {indicator}").fetchall()
    cells = {(r[0], r[1]): (r[2], r[3]) for r in rows}
    hidden, primary, secondary = choose_hidden(cells)

    num, den = labels
    name = indicator.removeprefix("indicator_")
    target = PUBLISH / f"release_{name}.csv"
    out = []
    for period in sorted({p for p, _ in cells}):
        month = [r for r in rows if r[0] == period]
        for r in sorted(month, key=lambda r: r[1]):
            if r[1] in hidden:
                line = [period, r[1], "suppressed", "suppressed", "suppressed"]
            else:
                line = [period, r[1], str(r[2]), str(r[3]), percent(r[2], r[3])]
            out.append(line)
        n, d = sum(r[2] for r in month), sum(r[3] for r in month)
        out.append([period, "Massachusetts (total)", str(n), str(d), percent(n, d)])
    header = ["period", "district", num, den, "percent"]
    with open(target, "w") as f:
        for line in [header] + out:
            f.write(",".join(line) + "\n")

    n_cells = len(cells)
    n_hidden = sum(1 for _, d in cells if d in hidden)
    print(f"{name}: {len(hidden)} of 14 districts hidden all year "
          f"({', '.join(sorted(d.removesuffix(' County') for d in hidden))})")
    print(f"  {n_hidden} of {n_cells} district-months hidden: {len(primary)} failed the threshold, "
          f"{n_hidden - len(primary)} hidden for consistency"
          + (f" (secondary suppression added {', '.join(s.removesuffix(' County') for s in secondary)})" if secondary else "")
          + f" -> {target.relative_to(HERE)}")
    return target


def main():
    PUBLISH.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    mcv1 = release(con, "indicator_mcv1", ("vaccinated", "children"))
    htn = release(con, "indicator_hypertension", ("controlled", "with_reading"))

    rounded = OUT / "bad_example_rounded_mcv1.csv"
    con.execute(f"""COPY (
        SELECT period, district, CAST(round(numerator / 5) * 5 AS INTEGER) AS vaccinated_rounded,
               CAST(round(denominator / 5) * 5 AS INTEGER) AS children_rounded,
               round(100.0 * numerator / denominator, 1) AS percent
        FROM indicator_mcv1 ORDER BY period, district) TO '{rounded}' (HEADER)""")
    print(f"naive rounded table, a bad example for Part 10 (not for publication) -> {rounded.relative_to(HERE)}")

    for target in (mcv1, htn):
        print(f"\n{target.name}, November 2026:")
        for row in con.execute(f"SELECT * FROM read_csv('{target}', all_varchar = true) WHERE period = '2026-11'").fetchall():
            print("  " + f"{row[1]:<24}" + "".join(f"{v:>12}" for v in row[2:]))


if __name__ == "__main__":
    main()

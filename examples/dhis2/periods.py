"""Turn a date into a DHIS2 period code: the answer to "Things to try" 3 in Part 4 of the DHIS2 guide.

    python3 periods.py

monthly() and weekly() are the ones on the page; quarterly() and financial_july() are the
exercise. The formats are from the DHIS2 2.43 API documentation, "Date and period format":
yyyyMM, yyyyWn, yyyyQn, and yyyyJuly for a financial year from July to the next June. They hold
for an instance whose system calendar is ISO 8601 (GET /api/system/info?fields=calendar).
"""
from datetime import date


def monthly(d: date) -> str:
    return f"{d.year}{d.month:02d}"               # 2026-11-03 -> "202611"


def weekly(d: date) -> str:
    iso_year, iso_week, _ = d.isocalendar()       # ISO year can differ from d.year
    return f"{iso_year}W{iso_week}"                # 2026-11-03 -> "2026W45"


def quarterly(d: date) -> str:
    return f"{d.year}Q{(d.month - 1) // 3 + 1}"    # 2026-11-03 -> "2026Q4"


def financial_july(d: date) -> str:
    # Named after the year it starts in: July 2026 to June 2027 is "2026July".
    start_year = d.year if d.month >= 7 else d.year - 1
    return f"{start_year}July"


assert monthly(date(2026, 11, 3)) == "202611"
assert weekly(date(2026, 11, 3)) == "2026W45"
assert weekly(date(2027, 1, 1)) == "2026W53"
assert quarterly(date(2026, 11, 3)) == "2026Q4"
assert financial_july(date(2026, 7, 1)) == "2026July"
assert financial_july(date(2027, 6, 30)) == "2026July"
print("all period checks pass")

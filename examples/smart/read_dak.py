"""Print parts of the WHO immunizations DAK spreadsheets in a readable form.

Usage (from a clone of WorldHealthOrganization/smart-immunizations at v1.0.0):
  python3 read_dak.py dictionary "Date of birth" "Vaccine type" "Live vaccine"
  python3 read_dak.py table "IMMZ.D2.DT.Measles.Ongoing transmission"
  python3 read_dak.py schedule "IMMZ.D18.S.Measles.Ongoing transmission schedule"
  python3 read_dak.py indicator IMMZ.IND.12

Needs openpyxl (pip install openpyxl). Paths are relative to the IG clone.
"""
import sys
import openpyxl

DICTIONARY = "input/L2/IMMZ DAK_core data dictionary.xlsx"
LOGIC = "input/decision-logic/IMMZ DAK_decision-support logic.xlsx"
INDICATORS = "input/L2/IMMZ DAK_indicators.xlsx"


def cells(row):
    return [" ".join(str(c).split()) if c is not None else "" for c in row]


def filled(row):
    return [c for c in row if c]


def dictionary(labels):
    wb = openpyxl.load_workbook(DICTIONARY, read_only=True, data_only=True)
    wanted = {l.lower() for l in labels}
    for ws in wb.worksheets:
        rows = [cells(r) for r in ws.iter_rows(values_only=True)]
        header = next((r for r in rows if "Data element ID" in r), None)
        if not header:
            continue
        for r in rows:
            row = dict(zip(header, r))
            if row.get("Data element label", "").lower() in wanted:
                print(f"{row['Data element ID']}  {row['Data element label']}  ({ws.title})")
                for key in ["Description and definition", "Data type", "Input options", "Input option",
                            "Required", "Linkages to decision-support tables", "Linkages to aggregate indicators"]:
                    if row.get(key):
                        print(f"  {key}: {row[key].replace(chr(10), ' ')[:160]}")
                options = []
                for r2 in rows[rows.index(r) + 1:]:
                    nxt = dict(zip(header, r2))
                    if "input option" not in nxt.get(header[4], "").lower():
                        break
                    options.append(nxt.get("Data element label", ""))
                if options:
                    print(f"  Options: {', '.join(options)}")
                print()


def table(decision_id):
    wb = openpyxl.load_workbook(LOGIC, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = [cells(r) for r in ws.iter_rows(values_only=True)]
        for i, r in enumerate(rows):
            if filled(r)[:2] == ["Decision ID", decision_id]:
                print(f"{decision_id}  (sheet {ws.title})")
                # The column headings are on the first row with "Output" and "Reference(s)" (it
                # starts with "Inputs" in most tables, "Potential contraindications" in D5). A
                # scheduling table can sit to the right on the same rows: stop at "Reference(s)".
                head = next((h for h in rows[i:i + 10] if "Output" in h and "Reference(s)" in h), None)
                if head is None:
                    sys.exit(f"{decision_id}: no heading row with 'Output' and 'Reference(s)'; open sheet {ws.title} by hand")
                last = head.index("Reference(s)")
                for r2 in rows[i + 1:]:
                    f = filled(r2[: last + 1])
                    if filled(r2)[:1] == ["Decision ID"]:
                        return
                    if f:
                        print("  " + " | ".join(c[:70] for c in f))
                return
    sys.exit(f"{decision_id} not found")


def schedule(schedule_id):
    """A scheduling table: it shares rows with a decision table, to the right of it."""
    wb = openpyxl.load_workbook(LOGIC, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = [cells(r) for r in ws.iter_rows(values_only=True)]
        for i, r in enumerate(rows):
            if "Schedule ID" in r and schedule_id in r:
                start = r.index("Schedule ID")
                print(f"{schedule_id}  (sheet {ws.title})")
                for r2 in rows[i + 1:]:
                    if "Schedule ID" in r2 or filled(r2)[:1] == ["Decision ID"]:
                        return
                    f = filled(r2[start:])
                    if f:
                        print("  " + " | ".join(c[:60] for c in f))
                return
    sys.exit(f"{schedule_id} not found")


def indicator(code):
    wb = openpyxl.load_workbook(INDICATORS, read_only=True, data_only=True)
    rows = [cells(r) for r in wb["Indicator table"].iter_rows(values_only=True)]
    # Two header rows: names, then "Description"/"Computation" under numerator and denominator.
    top = next(i for i, r in enumerate(rows) if "Indicator ID" in r)
    names, subs, header, current = rows[top], rows[top + 1], [], ""
    for name, sub in zip(names, subs):
        current = name or current
        header.append(f"{current} {sub}".strip() if sub else current)
    col = names.index("Indicator ID")
    for r in rows[top + 2:]:
        if r[col] == code:
            for k, v in zip(header, r):
                if k and v:
                    print(f"{k}: {v}")


USAGE = """usage, from a clone of the immunizations IG:
  python3 read_dak.py dictionary "<label>" ["<label>" ...]
  python3 read_dak.py table "<decision table id>"
  python3 read_dak.py schedule "<schedule id>"
  python3 read_dak.py indicator <indicator id>"""

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("dictionary", "table", "schedule", "indicator"):
        sys.exit(USAGE)
    kind, *args = sys.argv[1:]
    {"dictionary": dictionary, "table": lambda a: table(a[0]), "schedule": lambda a: schedule(a[0]),
     "indicator": lambda a: indicator(a[0])}[kind](args)

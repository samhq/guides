"""A first look at the district's registrations: what is there, and what is missing.

    python3 data/explore.py
"""
import csv
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
rows = list(csv.DictReader(open(OUT / "records.csv", newline="")))
truth = list(csv.DictReader(open(OUT / "truth.csv", newline="")))

print(f"{len(rows)} registrations")
print(f"with a national ID   {sum(bool(r['national_id']) for r in rows):5}")
print(f"with a phone number  {sum(bool(r['phone']) for r in rows):5}")
print(f"no family name       {sum(not r['family'] for r in rows):5}  (the whole name in one box)")
print(f"born on 1 January    {sum(r['birth_date'][5:] == '01-01' for r in rows):5}")
spellings = Counter(w for r in rows for w in f"{r['given']} {r['family']}".split() if w.lower().startswith(("akt", "akht")))
print(f"spellings of Akter   {dict(spellings.most_common())}")

per_person = Counter(t["person_id"] for t in truth)
print(f"\nfrom truth.csv: {len(per_person)} people; registrations per person {dict(sorted(Counter(per_person.values()).items()))}")
same_place = Counter((t["person_id"], t["facility"]) for t in truth)
print(f"people registered twice at the same facility: {sum(1 for n in same_place.values() if n > 1)}")
pairs = sum(n * (n - 1) // 2 for n in per_person.values())
print(f"pairs of registrations that are the same person: {pairs} (out of {len(rows) * (len(rows) - 1) // 2:,} pairs)")

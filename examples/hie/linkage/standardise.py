"""Make registrations comparable: the first step of every record-linkage job.

Clerks wrote the same names in different ways. Before comparing two records, put both into one
form: lower case, no punctuation, no honorifics, and the commonest romanisation differences folded
together. Nothing here decides whether two records match; it only removes differences that never
mean two different people.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = HERE.parent / "data" / "out" / "records.csv"
TRUTH = HERE.parent / "data" / "out" / "truth.csv"

# Words that come before a name and say nothing about who the person is.
PREFIXES = {"md", "mohammad", "mohammed", "muhammad", "mohd", "mst", "mosammat"}

# Romanised Bengali is written many ways. Fold the commonest pairs into one spelling.
FOLDS = [("ee", "i"), ("oo", "u"), ("kh", "k"), ("q", "k"), ("z", "j"), ("w", "o"), ("sh", "s"), ("ou", "u")]


def fold(word: str) -> str:
    for old, new in FOLDS:
        word = word.replace(old, new)
    word = re.sub(r"ah$", "a", word)               # "Mollah" and "Molla"
    return re.sub(r"(.)\1", r"\1", word)        # doubled letters: "uddin" and "udin" are one name


def tokens(name: str) -> list[str]:
    words = re.findall(r"[a-z]+", name.lower())
    return [w for w in words if w not in PREFIXES]


def standardise(row: dict) -> dict:
    """One registration in comparable form. The original fields stay alongside."""
    name = tokens(f"{row['given']} {row['family']}")
    first = name[0] if name else ""
    last = name[-1] if len(name) > 1 else ""
    phone = re.sub(r"\D", "", row["phone"])
    return {
        **row,
        "first": fold(first),
        "last": fold(last),
        "name": " ".join(fold(w) for w in name),
        "dob": row["birth_date"],
        "phone": phone[-10:] if phone else "",        # the same number, with or without the 0
        "nid": row["national_id"],
        "village": fold(re.sub(r"[^a-z]", "", row["village"].lower())),
    }


def load(path: Path = RECORDS) -> list[dict]:
    with open(path, newline="") as f:
        return [standardise(row) for row in csv.DictReader(f)]


if __name__ == "__main__":
    records = load()
    for row in records[:3] + [r for r in records if r["local_id"] in ("CN-000512", "DH-80431")]:
        print(f"{row['given']!r:28} {row['family']!r:14} -> first={row['first']!r:12} last={row['last']!r:10} village={row['village']!r}")

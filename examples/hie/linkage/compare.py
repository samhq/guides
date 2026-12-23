"""Compare two standardised registrations, field by field, and say how closely each field agrees.

Each field gets a level: 0 means "disagrees", higher numbers mean closer agreement, and None means
one side is empty, which is no evidence either way. Fellegi-Sunter weights (in by_hand.py) are
then attached to each level.
"""
from __future__ import annotations

from datetime import date


def jaro(a: str, b: str) -> float:
    """Jaro similarity: 1.0 for identical strings, 0.0 for nothing in common."""
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    window = max(len(a), len(b)) // 2 - 1
    used_a, used_b = [False] * len(a), [False] * len(b)
    matches = 0
    for i, ch in enumerate(a):
        for j in range(max(0, i - window), min(len(b), i + window + 1)):
            if not used_b[j] and b[j] == ch:
                used_a[i] = used_b[j] = True
                matches += 1
                break
    if not matches:
        return 0.0
    a_matched = [ch for ch, used in zip(a, used_a) if used]
    b_matched = [ch for ch, used in zip(b, used_b) if used]
    transpositions = sum(x != y for x, y in zip(a_matched, b_matched)) / 2
    return (matches / len(a) + matches / len(b) + (matches - transpositions) / matches) / 3


def jaro_winkler(a: str, b: str, boost: float = 0.1) -> float:
    """Jaro, raised for strings that start the same way: names differ more at the end."""
    j = jaro(a, b)
    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return j + prefix * boost * (1 - j)


def name_level(a: str, b: str) -> int | None:
    if not a or not b:
        return None
    if a == b:
        return 3
    score = jaro_winkler(a, b)
    return 2 if score >= 0.92 else 1 if score >= 0.8 else 0


def dob_level(a: str, b: str) -> int | None:
    if not a or not b:
        return None
    if a == b:
        return 4
    x, y = date.fromisoformat(a), date.fromisoformat(b)
    if (x.year, x.month, x.day) == (y.year, y.day, y.month):
        return 3                                   # day and month swapped
    if x.year == y.year:
        return 2                                   # same year: often "only the year was known"
    if abs(x.year - y.year) <= 2:
        return 1                                   # an age that was guessed
    return 0


def exact_level(a: str, b: str) -> int | None:
    if not a or not b:
        return None
    return 1 if a == b else 0


def village_level(a: str, b: str) -> int | None:
    if not a or not b:
        return None
    return 1 if a == b or jaro_winkler(a, b) >= 0.9 else 0


FIELDS = {
    # field: (how to compare, number of agreement levels including 0)
    "first": (name_level, 4),
    "last": (name_level, 4),
    "dob": (dob_level, 5),
    "sex": (exact_level, 2),
    "phone": (exact_level, 2),
    "nid": (exact_level, 2),
    "village": (village_level, 2),
}


def compare(a: dict, b: dict) -> dict:
    return {field: how(a[field], b[field]) for field, (how, _levels) in FIELDS.items()}


if __name__ == "__main__":
    for x, y in [("nasrin", "nasreen"), ("akter", "akhter"), ("hossain", "hussain"), ("rahman", "rahim"), ("kamal", "jamal")]:
        print(f"{x:8} {y:8} Jaro-Winkler {jaro_winkler(x, y):.3f}")

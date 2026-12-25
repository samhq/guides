"""How sure is a percentage? Wilson 95% intervals for November's MCV1 coverage.

    python3 snippets/intervals.py      (after run.py)

Reads data/out/indicator_mcv1.csv, the internal table (before suppression), and prints each
district's coverage with its interval, widest first, then the state.
"""
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
Z = 1.96  # 95%


def wilson(numerator, denominator):
    """Wilson score interval for a proportion, as percentages."""
    if denominator == 0:
        return None
    p = numerator / denominator
    centre = (p + Z * Z / (2 * denominator)) / (1 + Z * Z / denominator)
    half = Z * math.sqrt(p * (1 - p) / denominator + Z * Z / (4 * denominator ** 2)) / (1 + Z * Z / denominator)
    return 100 * (centre - half), 100 * (centre + half)


rows = [r for r in csv.DictReader(open(HERE / "data" / "out" / "indicator_mcv1.csv")) if r["period"] == "2026-11"]
results = []
for r in rows:
    n, d = int(r["numerator"]), int(r["denominator"])
    if d:
        low, high = wilson(n, d)
        results.append((high - low, r["district"], n, d, 100 * n / d, low, high))
n = sum(int(r["numerator"]) for r in rows)
d = sum(int(r["denominator"]) for r in rows)

print(f"{'district':<22} {'children':>8} {'coverage':>9}   95% interval")
for width, district, num, den, pct, low, high in sorted(results, reverse=True):
    print(f"{district:<22} {num:>3} of {den:<4} {pct:>6.1f}%   {low:5.1f} to {high:5.1f}  (width {width:.0f} points)")
low, high = wilson(n, d)
print(f"{'Massachusetts':<22} {n:>3} of {d:<4} {100 * n / d:>6.1f}%   {low:5.1f} to {high:5.1f}  (width {high - low:.0f} points)")

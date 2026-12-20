"""Differential privacy in outline: the Laplace mechanism on November's MCV1 counts.

    python3 snippets/dp_demo.py      (after run.py)

For teaching only. The noise here is drawn with Python's random module, and floating-point
Laplace sampling like this is known to leak (Mironov 2012). Real releases should use a
vetted library such as OpenDP.
"""
import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
rng = random.Random(2026)


def laplace(scale):
    # The difference of two exponentials with mean `scale` is Laplace(0, scale).
    return rng.expovariate(1 / scale) - rng.expovariate(1 / scale)


rows = [r for r in csv.DictReader(open(HERE / "data/out/indicator_mcv1.csv")) if r["period"] == "2026-11"]

# One child changes each count by at most 1 (sensitivity 1), and each child is in one
# district only, so the noisy counts for all districts together cost epsilon. Numerator
# and denominator are two releases, so the table costs 2 x epsilon in total.
for epsilon in (1.0, 0.1):
    print(f"epsilon = {epsilon} per count (noise scale {1 / epsilon:g}), table total {2 * epsilon:g}")
    print(f"  {'district':<20} {'true':>9} {'noisy':>9} {'true %':>7} {'noisy %':>8}")
    for r in rows:
        num, den = int(r["numerator"]), int(r["denominator"])
        n = max(0, round(num + laplace(1 / epsilon)))
        d = max(1, round(den + laplace(1 / epsilon)))
        print(f"  {r['district']:<20} {f'{num}/{den}':>9} {f'{n}/{d}':>9} {100 * num / den:>7.1f} {min(100, 100 * n / d):>8.1f}")
    print()

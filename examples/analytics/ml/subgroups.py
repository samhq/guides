"""Check the model in subgroups: the answer to the 'Something to write' step.

Run from examples/analytics, after ml/train.py:

    python3 ml/subgroups.py

"events" is the number of patients in the group who did become uncontrolled. An AUROC from a few
dozen events is uncertain: compare groups with care.
"""
import csv

from sklearn.metrics import roc_auc_score

rows = list(csv.DictReader(open("data/out/ml/predictions.csv")))
groups = {
    "female": lambda r: r["female"] == "1",
    "male": lambda r: r["female"] == "0",
    "age 18-44": lambda r: int(r["age"]) < 45,
    "age 45-64": lambda r: 45 <= int(r["age"]) < 65,
    "age 65+": lambda r: int(r["age"]) >= 65,
}
print(f"{'group':<10} {'patients':>8} {'events':>6} {'AUROC':>6} {'predicted':>10} {'observed':>9}")
for name, keep in groups.items():
    g = [r for r in rows if keep(r)]
    y = [int(r["observed"]) for r in g]
    p = [float(r["predicted"]) for r in g]  # safety-ok: model scores written by train.py, not values from health data
    print(f"{name:<10} {len(g):8d} {sum(y):6d} {roc_auc_score(y, p):6.3f} {sum(p) / len(p):10.1%} {sum(y) / len(y):9.1%}")

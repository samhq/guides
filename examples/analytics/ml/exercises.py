"""Compute the answers to the 'Things to try' in the machine learning part, so CI checks them.

    python3 ml/exercises.py
"""
import sys
from pathlib import Path

import duckdb
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import FEATURES, table  # noqa: E402
from train import TEST_INDEX, TRAIN_INDEX, at_threshold, labels, logistic, matrix  # noqa: E402

con = duckdb.connect()
train, test = table(con, TRAIN_INDEX), table(con, TEST_INDEX)
lr = logistic().fit(matrix(train, FEATURES), labels(train))
p = lr.predict_proba(matrix(test, FEATURES))[:, 1]
for t in (0.3, 0.5):
    n, sens, ppv = at_threshold(labels(test), p, t)
    print(f"1. threshold {t:.0%}: {n} flagged, sensitivity {sens:.1%}, PPV {ppv:.1%}")

strict_train, strict_test = table(con, TRAIN_INDEX, target=(130, 80)), table(con, TEST_INDEX, target=(130, 80))
refit = logistic().fit(matrix(strict_train, FEATURES), labels(strict_train))
q = refit.predict_proba(matrix(strict_test, FEATURES))[:, 1]
print(f"2. retrained on 130/80: predicted {q.mean():.1%}, observed {labels(strict_test).mean():.1%}, "
      f"AUROC {roc_auc_score(labels(strict_test), q):.3f}")

no_bp = [f for f in FEATURES if f not in ("last_systolic", "last_diastolic", "max_systolic_year")]
m = logistic().fit(matrix(train, no_bp), labels(train))
print(f"3. without the three blood pressure features: AUROC "
      f"{roc_auc_score(labels(test), m.predict_proba(matrix(test, no_bp))[:, 1]):.3f}")

from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from train import attack_advantage, member  # noqa: E402

members = [r for r in train if member(r["patient_id"])]
others = [r for r in train if not member(r["patient_id"])]
for name, model in (("500 trees", RandomForestClassifier(n_estimators=500, random_state=0)),
                    ("min_samples_leaf=50", RandomForestClassifier(n_estimators=200, min_samples_leaf=50, random_state=0))):
    model.fit(matrix(members, FEATURES), labels(members))
    adv, cm, co = attack_advantage(model, members, others)
    print(f"4. random forest, {name}: confidence {cm:.3f} on members, {co:.3f} on others; attack advantage {adv:.3f}")

"""Train, evaluate and package a model that predicts uncontrolled blood pressure.

Run from examples/analytics, after run.py has made data/analytics.duckdb and data/views/:

    python3 ml/train.py

Each numbered step matches the section with the same number in the analytics guide's machine
learning part; step 6, subgroups, is a separate script (ml/subgroups.py). The data is
synthetic (Synthea), and the model is for teaching, not for clinical use. Writes, in data/out/ml/:
predictions.csv, model-card.md, risk-assessment.json and card.json.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import FEATURES, connect, left_out, table  # noqa: E402

OUT = Path("data/out/ml")
TRAIN_INDEX, TEST_INDEX = "2025-01-01", "2026-01-01"
THRESHOLD = 0.30


def matrix(rows: list[dict], cols: list[str]) -> np.ndarray:
    # safety-ok: model input; scikit-learn computes in binary floats, and no value is written back to a record
    return np.array([[float(r[c]) for c in cols] for r in rows])


def labels(rows: list[dict]) -> np.ndarray:
    return np.array([r["uncontrolled_next"] for r in rows])


def logistic() -> object:
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))


def at_threshold(y: np.ndarray, p: np.ndarray, t: float) -> tuple[int, float, float]:
    flagged = p >= t
    sensitivity = flagged[y == 1].mean()
    ppv = y[flagged].mean() if flagged.any() else float("nan")  # safety-ok: a rate, not a value from health data
    return int(flagged.sum()), sensitivity, ppv


def psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """Population stability index of one feature, with bins cut at the expected deciles."""
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(np.clip(actual, edges[0], edges[-1]), edges)[0] / len(actual)
    e, a = np.clip(e, 1e-4, None), np.clip(a, 1e-4, None)
    return float(np.sum((a - e) * np.log(a / e)))  # safety-ok: a statistic, not a value from health data


def member(patient_id: str) -> bool:
    """A fixed 70/30 split of patients, from a hash of the id."""
    return int(hashlib.sha256(patient_id.encode()).hexdigest(), 16) % 10 < 7


def attack_advantage(model, members, others) -> tuple[float, float, float]:
    """How well 'confident on the true label' tells training patients from others (TPR - FPR)."""
    def confidence(rows):
        p = model.predict_proba(matrix(rows, FEATURES))
        return p[np.arange(len(rows)), labels(rows)]
    cm, co = confidence(members), confidence(others)
    best = max((cm >= t).mean() - (co >= t).mean() for t in np.unique(np.concatenate([cm, co])))
    return float(best), float(cm.mean()), float(co.mean())  # safety-ok: model scores, not values from health data


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = connect()

    print("1. The prediction tables")
    train = table(con, TRAIN_INDEX, leaky=True)
    test = table(con, TEST_INDEX, leaky=True)
    for name, rows, index in (("train", train, TRAIN_INDEX), ("test", test, TEST_INDEX)):
        seen, gone = left_out(con, index)
        print(f"  {name}: {len(rows)} adults as of {index}, "
              f"{labels(rows).mean():.1%} uncontrolled at their next reading")
        print(f"    left out: {gone} of the {seen} adults with a reading in the year before have none in the year after")
    y_train, y_test = labels(train), labels(test)

    print("\n2. A leak")
    for name, cols in (("honest features", FEATURES), ("plus mean of all readings", FEATURES + ["mean_systolic_all"])):
        m = logistic().fit(matrix(train, cols), y_train)
        p = m.predict_proba(matrix(test, cols))[:, 1]
        print(f"  {name:<28} AUROC {roc_auc_score(y_test, p):.3f}")

    print("\n3. How you split")
    cv = cross_val_predict(logistic(), matrix(train, FEATURES), y_train,
                           cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    lr = logistic().fit(matrix(train, FEATURES), y_train)
    p_lr = lr.predict_proba(matrix(test, FEATURES))[:, 1]
    print(f"  random 5-fold cross-validation on {TRAIN_INDEX[:4]}   AUROC {roc_auc_score(y_train, cv):.3f}")
    print(f"  trained on {TRAIN_INDEX[:4]}, tested on {TEST_INDEX[:4]}         AUROC {roc_auc_score(y_test, p_lr):.3f}")

    print("\n4. Three models on the test year")
    rule = np.array([1.0 if r["last_systolic"] >= 140 or r["last_diastolic"] >= 90 else 0.0 for r in test])
    hgb = HistGradientBoostingClassifier(random_state=0).fit(matrix(train, FEATURES), y_train)
    p_hgb = hgb.predict_proba(matrix(test, FEATURES))[:, 1]
    print(f"  {'model':<30} {'AUROC':>6} {'Brier':>6} {'flagged':>8} {'sensitivity':>12} {'PPV':>6}")
    for name, p, t in (("last reading uncontrolled", rule, 0.5), ("logistic regression", p_lr, THRESHOLD),
                       ("gradient boosting", p_hgb, THRESHOLD)):
        n, sens, ppv = at_threshold(y_test, p, t)
        print(f"  {name:<30} {roc_auc_score(y_test, p):6.3f} {brier_score_loss(y_test, p):6.3f} "
              f"{n:8d} {sens:12.1%} {ppv:6.1%}")
    print(f"  (models flag a patient at a predicted risk of {THRESHOLD:.0%} or more)")

    print("\n5. Calibration of the logistic regression, by fifth of predicted risk")
    order = np.argsort(p_lr, kind="stable")
    print(f"  {'fifth':<6} {'patients':>8} {'predicted':>10} {'observed':>9}")
    for i, idx in enumerate(np.array_split(order, 5), start=1):
        print(f"  {i:<6} {len(idx):8d} {p_lr[idx].mean():10.1%} {y_test[idx].mean():9.1%}")

    print("\n6. Subgroups: run python3 ml/subgroups.py after this script")

    print("\n7. Drift")
    drift = psi(matrix(train, ["last_systolic"])[:, 0], matrix(test, ["last_systolic"])[:, 0])
    print(f"  population stability index of last_systolic, {TRAIN_INDEX[:4]} to {TEST_INDEX[:4]}: {drift:.3f}")
    stricter = table(con, TEST_INDEX, target=(130, 80))
    y_strict = labels(stricter)
    p_strict = lr.predict_proba(matrix(stricter, FEATURES))[:, 1]
    print(f"  target 140/90: predicted {p_lr.mean():.1%}, observed {y_test.mean():.1%}")
    print(f"  target 130/80: predicted {p_strict.mean():.1%}, observed {y_strict.mean():.1%}, "
          f"AUROC {roc_auc_score(y_strict, p_strict):.3f}")

    print("\n8. What a model remembers")
    members = [r for r in train if member(r["patient_id"])]
    others = [r for r in train if not member(r["patient_id"])]
    print(f"  trained on {len(members)} patients; {len(others)} held back")
    for name, model in (("logistic regression", logistic()),
                        ("random forest, fully grown", RandomForestClassifier(n_estimators=200, random_state=0))):
        model.fit(matrix(members, FEATURES), labels(members))
        adv, cm, co = attack_advantage(model, members, others)
        print(f"  {name:<28} confidence {cm:.3f} on members, {co:.3f} on others; attack advantage {adv:.3f}")

    print("\n9. Packaging the result")
    with open(OUT / "predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "female", "age", "predicted", "observed"])
        for r, p in zip(test, p_lr):
            w.writerow([r["patient_id"], r["female"], r["age"], f"{p:.4f}", r["uncontrolled_next"]])
    top = int(np.argmax(p_lr))
    who, risk = test[top]["patient_id"], round(float(p_lr[top]), 3)  # safety-ok: a model score, not a value from health data
    assessment = {
        "resourceType": "RiskAssessment",
        "status": "final",
        "subject": {"reference": f"Patient/{who}"},
        "occurrenceDateTime": TEST_INDEX,
        "method": {"text": "Logistic regression, analytics guide teaching model v1 (synthetic data, not for clinical use)"},
        "prediction": [{
            "outcome": {"text": "Uncontrolled blood pressure (140/90 or more) at the next reading"},
            # R4 defines a decimal probability as a percentage (max 100): a risk of 0.999 is 99.9.
            "probabilityDecimal": round(risk * 100, 1),
            "whenRange": {"high": {"value": 1, "unit": "year", "system": "http://unitsofmeasure.org", "code": "a"}},
        }],
    }
    (OUT / "risk-assessment.json").write_text(json.dumps(assessment, indent=2) + "\n")
    shown = "over 95%" if risk > 0.95 else f"{risk:.0%}"
    card = {
        "summary": f"High chance ({shown}) of uncontrolled blood pressure at the next visit",
        "indicator": "info",
        "detail": "From a teaching model trained on synthetic data. Review the readings before acting.",
        "source": {"label": "Analytics guide teaching model v1"},
    }
    (OUT / "card.json").write_text(json.dumps(card, indent=2) + "\n")
    (OUT / "model-card.md").write_text(model_card(train, test, y_test, p_lr, left_out(con, TEST_INDEX)))
    from fhir.resources.R4B.riskassessment import RiskAssessment
    RiskAssessment.model_validate(assessment)
    print(f"  highest predicted risk in {TEST_INDEX[:4]}: {risk:.3f}")
    print(f"  wrote {OUT}/predictions.csv, model-card.md, risk-assessment.json (valid against the R4B model) and card.json")


def model_card(train, test, y_test, p, test_left_out) -> str:
    n, sens, ppv = at_threshold(y_test, p, THRESHOLD)
    seen, gone = test_left_out
    return f"""# Model card: uncontrolled blood pressure at the next reading (teaching model v1)

- **Intended use:** teaching. Not validated for clinical use.
- **Population:** adults alive on the index date with a blood pressure reading in the year before it and one in the year after, in Synthea's synthetic Massachusetts records. The label needs a later reading, so only adults who came back are included.
- **Prediction:** probability that the first reading after the index date is 140/90 or more.
- **Features:** {", ".join(FEATURES)}; all from before the index date.
- **Training data:** {len(train)} adults, index date {TRAIN_INDEX}.
- **Evaluation:** {len(test)} adults, index date {TEST_INDEX} (a later year; the records end on 30 November 2026, so its year after has 11 months).
- **Performance:** AUROC {roc_auc_score(y_test, p):.3f}; Brier score {brier_score_loss(y_test, p):.3f}; at {THRESHOLD:.0%}, {n} flagged, sensitivity {sens:.1%}, PPV {ppv:.1%}.
- **Known limits:** evaluated only on adults who came back: {gone} of the {seen} adults with a reading in the year before {TEST_INDEX} had none in the year after and are not covered; synthetic data, whose blood pressure changes less from visit to visit than real patients' does; subgroup results rest on few events (see ml/subgroups.py); the label depends on the 140/90 target and moves if the target changes.
- **Monitoring:** recompute calibration and the population stability index of each feature every month; retrain or withdraw if they drift.
"""


if __name__ == "__main__":
    main()

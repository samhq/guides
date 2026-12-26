---
title: "Machine learning on health data"
description: "Build a prediction model from the pipeline's tables, then test it honestly: leaks, splits, baselines, calibration, subgroups, drift, what a model remembers, delivery to clinicians, and the law."
sidebar:
  order: 16
  label: "16. Machine learning"
---

An indicator counts what happened. A **prediction model** estimates what will happen to one person: the chance that this adult's blood pressure will be uncontrolled at their next visit, so the clinic can call them in first. The same tables that feed indicators can train such a model, and the same mistakes that spoil an indicator spoil a model, only more quietly: a model that is wrong still produces a confident number.

This part builds a small model from the guide's synthetic records and spends most of its time on the questions that decide whether a model is any use: did it see the future, is it better than a simple rule, are its probabilities true, does it work for everyone, will it still work next year, and what does it reveal about the people it was trained on. Then it turns the prediction into something a clinician can see, and looks at the rules that apply. It assumes nothing about machine learning beyond what it explains.

## Where machine learning fits

A **model** here is a function that takes facts about a person, the **features** (age, the last blood pressure reading, recorded diagnoses), and returns a probability of an **outcome**. **Training** chooses the function's parameters from past examples whose outcome is known, the **labels**. The model then scores new people whose outcome is not yet known.

Three kinds of logic meet in health systems, and it helps to keep them apart:

| | Written by | Example | Checked by |
|---|---|---|---|
| A rule | people, from a guideline | "two readings at or above 140/90 and no treatment: warn" ([CDS Hooks guide](../../cds-hooks/what-is-cds-hooks/)) | reading it, and tests |
| An indicator | people, as a definition | "share of adults whose last reading was below 140/90" ([Part 6](../indicators/)) | reproducing the count |
| A prediction model | learned from data | "34% chance the next reading is uncontrolled" | evaluation on data it has not seen |

A model's logic cannot be read the way a rule's can, so everything you know about it comes from how it was evaluated. That is why this part is mostly about evaluation.

## Setting up

The lab uses the capstone's views, so run the capstone first ([Part 11](../capstone/)). The workbench has **scikit-learn** 1.10.0, the standard Python library for this kind of model. From the `examples/analytics` folder:

```bash
python3 ml/train.py
```

It takes a few seconds. Its steps are numbered like the sections below, and each section shows its step's output; step 6, subgroups, is a script you write yourself, so `train.py` only points to it. Every number comes from the synthetic data and fixed seeds, so your run prints the same on the workbench image, which CI checks.

## 1. A prediction table

A model trains on a **prediction table**: one row per person, with the features as columns and the label in the last. The hard part is time. Every row needs an **index date**, the moment the prediction would have been made, and every feature must come only from before it. The label comes from after it.

`ml/features.py` builds the table in DuckDB, from the capstone's database and views. For an index date of 1 January 2025:

- **Who:** adults alive on the index date (their 18th birthday on or before it, the way [Part 4](../modelling/#time-windows-and-periods) writes age edges) with a blood pressure reading in the year before it and one in the year after.
- **Features**, from the year before: age in completed years, sex, the last systolic and diastolic readings, the highest systolic, the number of readings, days since the last one; and, from any time before, whether essential hypertension (SNOMED CT `59621000`), prediabetes (`714628002`) or obesity (`162864005`, Body mass index 30+ - obesity) had begun.
- **Label:** was the first reading after the index date 140/90 or more?

The readings come from [Part 4](../modelling/#staging-one-clean-row-per-thing)'s staging table, `stg_blood_pressure` (final, amended and corrected readings within plausible limits), and when two readings have the same time, `observation_id` decides which is first or last, as it does there. Dates are taken in UTC, as everywhere in the guide, so the table is the same in every time zone. Diagnoses are taken by the date they began (`onset_at`), because the condition view has no date on which a diagnosis was recorded. That is a limit to remember: in real records a diagnosis is often recorded after it began, sometimes at the very visit the label comes from (the first leak in section 2), so a real feature should use the date it was recorded.

The core of it is two date conditions, one on each side of the index:

```sql
before AS (SELECT * FROM bp WHERE day <  DATE '2025-01-01' AND day >= DATE '2025-01-01' - INTERVAL 1 YEAR),
after  AS (SELECT * FROM bp WHERE day >= DATE '2025-01-01' AND day <  DATE '2025-01-01' + INTERVAL 1 YEAR),
```

The same query with an index date of 1 January 2026 gives a second table, from a later year, for testing:

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
1. The prediction tables
  train: 1067 adults as of 2025-01-01, 19.5% uncontrolled at their next reading
    left out: 166 of the 1233 adults with a reading in the year before have none in the year after
  test: 986 adults as of 2026-01-01, 18.1% uncontrolled at their next reading
    left out: 263 of the 1249 adults with a reading in the year before have none in the year after
...
```

Look at the "left out" lines. The label needs a reading in the year after, so the tables keep only adults who came back: of the 1,249 adults with a reading in 2025, 263 had none in 2026 and are not in the test table. Whether someone will come back is not known on the index date, so the choice of who is in the table uses information from the future, the very thing section 2 warns about in features. Everything evaluated below applies only to people who came back, and in real data whether someone comes back can depend on their health, so the people left out may differ from those kept. A clinic that scores every adult on 1 January also scores people this evaluation never covered. The records also end on 30 November 2026, so the test table's year after has only 11 months, against 12 for training.

Many people are in both tables, a year apart. That is realistic: a model in use scores the same patients again every year.

## 2. Leakage

**Leakage** is information in the features that would not exist at the moment of prediction. It is the most common way a model looks better in development than it is. Step 2 adds one leaky feature, the mean of all the patient's systolic readings, which includes the very reading being predicted:

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
2. A leak
  honest features              AUROC 0.916
  plus mean of all readings    AUROC 0.937
...
```

(AUROC, explained in step 4, measures how well a model ranks people; higher is better.) The leaky model looks better, and would be worse in use, because when it runs for real the future readings do not exist yet. Here the gain is small, because the synthetic readings change so little from year to year; in real data a leak can turn a useless model into an apparently excellent one.

Leaks that real projects have shipped:

- **Codes recorded because of the outcome.** A hypertension diagnosis added at the visit where the high reading was taken, or a test ordered because a clinician already suspected the disease.
- **An off-by-one at the index date.** `day <= index` instead of `day < index` lets the reading of the index day in, and that reading may be the label.
- **Whole-history statistics**, like the one above: means, maximums or counts computed over all of a patient's data, built once for a dashboard and reused.
- **Fields that are filled in later.** A discharge diagnosis is in yesterday's record but was not known on the day of admission.

The defence is in the structure: compute every feature from a query that takes the index date as a parameter and cannot see past it, as `features.py` does, and ask of each feature "would this value exist, in this form, at the moment the prediction is made?"

## 3. How you split

A model must be judged on people it did not train on. **Cross-validation** splits one table into five parts, trains on four and tests on the fifth, five times. **Temporal validation** trains on one period and tests on a later one, which is how the model will be used.

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
3. How you split
  random 5-fold cross-validation on 2025   AUROC 0.932
  trained on 2025, tested on 2026         AUROC 0.916
...
```

The later year is harder than a random slice of the same year, and it is the honest number. Two more rules:

- **Split by person, not by row.** If a table has several rows per patient (one per visit, say), a random split puts the same person in training and test, and the model is tested partly on people it memorised. Group the rows by patient before splitting. The test table here holds many of the training patients again, a year later: temporal validation in the same population tests the model on new outcomes, not on new people, and is not external validation (the next rule).
- **Validate where it will run.** A model built at one hospital is tested at another before anyone there relies on it (**external validation**). The best-known warning is a sepsis model used in hundreds of US hospitals: an independent study at one academic health system found an AUROC of 0.63, far below what the developer had reported (Wong and others, 2021).

## 4. Is it better than a rule?

Before any model, write down the simplest thing a clinician would do: here, "the last reading was uncontrolled, so the next one will be". A model is worth its complexity only if it beats that.

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
4. Three models on the test year
  model                           AUROC  Brier  flagged  sensitivity    PPV
  last reading uncontrolled       0.844  0.097      186        75.3%  72.0%
  logistic regression             0.916  0.075      208        77.0%  65.9%
  gradient boosting               0.912  0.083      190        74.2%  69.5%
  (models flag a patient at a predicted risk of 30% or more)
...
```

The columns:

- **AUROC** (area under the receiver operating characteristic curve): the chance that the model gives a randomly chosen patient who became uncontrolled a higher score than one who did not. 0.5 is a coin toss, 1 is perfect. It measures ranking only, not whether the probabilities are right.
- **Brier score**: the mean squared difference between the predicted probability and what happened (0 or 1). Lower is better. It rewards probabilities that are both well ranked and true.
- **Flagged, sensitivity, PPV**: what happens at a **threshold**, the risk above which the clinic acts. Sensitivity is the share of patients who did become uncontrolled that the model flagged; **PPV** (positive predictive value) is the share of flagged patients who did.

The two models work differently. **Logistic regression** gives each feature a weight, adds up the weighted features and a constant, the **intercept**, and turns the sum into a probability between 0 and 1; training chooses the weights and the intercept. **Gradient boosting** is built from **decision trees**. A tree asks a series of yes-or-no questions about the features (is the last systolic reading 142 or more? is the patient over 60?) and ends in **leaves**, each holding some of the training patients; a new patient's probability comes from the outcomes of the training patients in the leaf it reaches. Gradient boosting builds many small trees one after another, each correcting the errors of those before it. A **random forest**, which section 8 uses, instead averages many trees, each grown on a random sample of the patients. Trees can find thresholds and combinations of features that a weighted sum cannot, but a tree grown until each leaf holds one or two patients has, in effect, memorised them. **Regularisation** penalises a model for complexity (large weights, deep trees), so that it learns patterns rather than individual patients; scikit-learn's logistic regression applies it by default.

Logistic regression, the oldest method here, ranks far better than the rule and as well as gradient boosting. That is common for tabular health data with a few strong features: try the simple model first. At the 30% threshold it finds slightly more of the patients who will be uncontrolled, at the cost of more false alarms (lower PPV). Where to put the threshold is not a statistical question: it depends on what a flag costs (a phone call, or an alert a busy clinician must read) and what a miss costs. The CDS Hooks guide's part on [safe cards](../../cds-hooks/designing-safe-cards/) is about that cost. **Decision curve analysis** puts it in numbers, weighing true against false positives at each threshold (Vickers and Elkin, 2006).

## 5. Calibration

A model is **calibrated** when its probabilities come true at the stated rate: of all the patients given 20%, about 20% become uncontrolled. AUROC says nothing about it, and a clinician reading "68%" assumes it. Step 5 sorts the test patients by predicted risk, cuts them into fifths, and compares:

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
5. Calibration of the logistic regression, by fifth of predicted risk
  fifth  patients  predicted  observed
  1           198       0.1%      1.5%
  2           197       0.9%      1.0%
  3           197       4.5%      4.1%
  4           197      17.8%     15.7%
  5           197      68.9%     68.0%
...
```

Close in absolute terms, so this model's probabilities can be shown as probabilities. But the lowest fifth is under-predicted: 0.1% against 1.5% (3 of 198 patients), small in points but about sixteen times in proportion (1.52% against 0.096% before rounding), and a table of fifths hides what happens to the few patients at either end. A model that ranks well but is miscalibrated can be **recalibrated** on recent local data without retraining (refit two numbers on the model's scores, taken as log-odds: an intercept, which moves every prediction up or down, and a slope, which spreads the predictions out or pulls them together), and must be before its numbers are shown to anyone. Calibration is the property most often lost when a model moves to a new place or a new year (Van Calster and others, 2019).

## 6. Subgroups

A model that works on average can fail for a group. Check **discrimination** (how well the model ranks patients, which AUROC measures) and calibration separately for the groups that matter: sex, age, place, and any group the health system has failed before.

**Something to write.** `train.py` saved each test patient's prediction in `data/out/ml/predictions.csv`, with columns `patient_id`, `female`, `age`, `predicted` and `observed`. Write `ml/my_subgroups.py`, about 20 lines, that reads it and prints, for women, men and three age bands (18 to 44, 45 to 64, 65 and over), the number of patients, the number of **events** (patients who did become uncontrolled), the AUROC (`sklearn.metrics.roc_auc_score`), the mean predicted risk and the observed rate. The answer is `ml/subgroups.py`:

```bash
python3 ml/subgroups.py
```

<!-- check-output dir=examples/analytics run="python3 ml/subgroups.py" -->
```text
group      patients events  AUROC  predicted  observed
female          487     80  0.909      15.4%     16.4%
male            499     98  0.921      21.4%     19.6%
age 18-44       220     43  0.846      21.5%     19.5%
age 45-64       420    100  0.929      22.7%     23.8%
age 65+         346     35  0.924      11.3%     10.1%
```

Read the events column before the AUROC. The model seems to rank adults under 45 less well (0.846) than older adults, but that figure rests on 43 events, too few to tell a real difference from chance: how sure a figure can be depends on the number of events, not the number of patients. A clinic that wanted to use the model for young adults would need more data before concluding anything, and the model card says so. The model also slightly over-predicts for men and under-predicts for women, by one or two points on about 500 patients each: too small to be sure of here, but the kind of gap to keep measuring, because it grows when a model moves to a population with a different mix.

Leaving sex out of the features does not make a model fair: other features carry the same information, and calibration can get worse for both groups. What helps is measuring, as here, and then deciding with the people affected what gap is acceptable. A label that measures the wrong thing does more harm than any feature: a widely used US algorithm predicted health care *costs* as a stand-in for health *needs*, and because less was spent on Black patients with the same needs, it under-rated their needs (Obermeyer and others, 2019).

## 7. Drift

A model describes the world as it was in its training data. When the world changes, the model does not notice. **Drift** has two kinds: the inputs change (a new population, a new device, a new data entry form), or the meaning of the outcome changes (a new guideline, a new code).

**Watching the inputs.** The **population stability index** (PSI) compares a feature's distribution now with its distribution in training: it cuts the training values into tenths and adds up how much each tenth's share has moved. A common rule of thumb from credit scoring, not a standard, reads below 0.1 as stable and above 0.25 as a large shift.

**Watching the outcome.** Step 7 also asks what happens if, in 2026, the programme adopts a stricter target of 130/80, so "uncontrolled" means something new:

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
7. Drift
  population stability index of last_systolic, 2025 to 2026: 0.036
  target 140/90: predicted 18.4%, observed 18.1%
  target 130/80: predicted 18.4%, observed 52.1%, AUROC 0.930
...
```

The inputs are stable (PSI 0.036) and the ranking is as good as ever (AUROC 0.930), yet the model now predicts 18% where 52% happen. Monitoring that watched only AUROC would see nothing wrong. Watch calibration too: every month, compare the mean predicted risk with the observed rate, overall and in each subgroup, and recompute each feature's PSI. Decide in advance what gap means "recalibrate", what means "retrain", and what means "switch it off".

## 8. What a model remembers

A trained model is derived from personal data, and it can give some of it back. In a **membership inference** attack, someone with access to the model guesses whether a given person was in the training data, which can reveal, for example, that they attended a particular clinic (Shokri and others, 2017). The simplest version uses the fact that models are more confident about people they trained on.

Step 8 trains two models on 70% of the 2025 patients, chosen by a hash of the patient id so that the split is the same on every run, holds back the other 30%, and measures how well "the model is confident about this person's true outcome" separates the two groups. The **attack advantage** is the best true-positive rate (the share of training patients the attack picks out: its sensitivity, in section 4's terms) minus false-positive rate (the share of held-back patients it wrongly picks out) over all thresholds: 0 means the attacker learns nothing, 1 means they always know.

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
8. What a model remembers
  trained on 758 patients; 309 held back
  logistic regression          confidence 0.845 on members, 0.854 on others; attack advantage 0.015
  random forest, fully grown   confidence 0.939 on members, 0.848 on others; attack advantage 0.163
...
```

The logistic regression, with one weight for each of its ten features and an intercept, has nearly nothing to remember. Its attack advantage of 0.015 is the best of many thresholds tried on the same patients, so a value a little above zero is expected by chance: this one cannot be told apart from zero. The fully grown random forest has memorised its training patients, and the attack separates them from the others far better than chance. What follows for anyone training on health data:

- **De-identifying the training data does not make the model anonymous.** The keyed hashes and date shifts of [Part 9](../de-identification/) protect the extract; a model trained on it can still reveal who was in it. Under the GDPR, pseudonymised data is personal data for anyone who can link it back (Recital 26), and the European Data Protection Board considers that AI models trained with personal data cannot, in all cases, be considered anonymous (Opinion 28/2024).
- **Prefer simpler, regularised models** when they perform as well, as here; limit who can query a model and how often; never publish a model's per-patient outputs.
- **Differentially private training** (adding calibrated noise during training) gives a formal guarantee, at a cost in accuracy; the idea is the same as in [Part 10](../releasing-aggregates/).
- **Federated learning**, where the model travels to each site's data instead of the data travelling, reduces copying but is not by itself a privacy guarantee: the model updates can leak too.
- Models that generate text, trained on clinical notes, can repeat passages of those notes word for word (Carlini and others, 2021). Treat such a model as you would the notes.

## 9. Getting a prediction to a clinician

A probability in a CSV file helps nobody. Step 9 packages the model's output three ways:

<!-- check-output dir=examples/analytics run="python3 ml/train.py" -->
```text
...
9. Packaging the result
  highest predicted risk in 2026: 0.999
  wrote data/out/ml/predictions.csv, model-card.md, risk-assessment.json (valid against the R4B model) and card.json
```

**As FHIR.** FHIR's `RiskAssessment` resource records a prediction about a patient: when it was made, by which method, and the probability of each outcome over a period. `risk-assessment.json`, valid against the R4B model of the `fhir.resources` library:

```json
{
  "resourceType": "RiskAssessment",
  "status": "final",
  "subject": { "reference": "Patient/7dedf038-e9e3-d2fa-37e0-ad32b71bf78e" },
  "occurrenceDateTime": "2026-01-01",
  "method": { "text": "Logistic regression, analytics guide teaching model v1 (synthetic data, not for clinical use)" },
  "prediction": [{
    "outcome": { "text": "Uncontrolled blood pressure (140/90 or more) at the next reading" },
    "probabilityDecimal": 99.9,
    "whenRange": { "high": { "value": 1, "unit": "year", "system": "http://unitsofmeasure.org", "code": "a" } }
  }]
}
```

(Shown here with some lines joined.) R4 and R4B define a decimal probability as a percentage, with a maximum of 100, so the model's 0.999 is written 99.9. Written as 0.999, it would mean 0.999%, and the check against the R4B model would not notice. Tell every system that receives these records which scale you use. This record names its model only in the text of `method`; a real one would also identify it in a form a system can act on: `performer` can reference a `Device` resource that carries the model's name and version, and `basis` can reference the readings the prediction used. Storing predictions this way keeps a record of what the model said and when, which you need when someone later asks why a patient was, or was not, called in.

**As a card.** At the point of care, the prediction reaches the clinician as a CDS Hooks card, from a service that scores the patient when the chart opens. The [CDS Hooks guide](../../cds-hooks/cards/) builds such services; `card.json` is the card's content:

```json
{
  "summary": "High chance (over 95%) of uncontrolled blood pressure at the next visit",
  "indicator": "info",
  "detail": "From a teaching model trained on synthetic data. Review the readings before acting.",
  "source": { "label": "Analytics guide teaching model v1" }
}
```

Three choices in it are deliberate. The indicator is `info`, not `warning`: a prediction is not a finding. The summary says "over 95%" instead of "99.9%", because no model is that precise about one person. And the source names the model and its version, so a clinician, or an auditor, can find the model card.

**As a model card.** `model-card.md` is a one-page description of the model for the people who decide whether to use it: intended use, population, features, training and test data, performance, known limits and how it is monitored (Mitchell and others, 2019). For a published study, the **TRIPOD+AI** checklist (2024) lists what a report of a prediction model must contain, for regression and machine learning alike.

## 10. Rules and law

What follows is a summary checked in December 2026, not legal advice. Wherever medical devices are regulated, software that predicts something about a patient may be a medical device, depending on its intended use, and the country's device rules then apply to it, whatever else the law says about AI.

- **United States.** The Food and Drug Administration regulates device software. Its *Clinical Decision Support Software* guidance (January 2026) says which decision support software is outside the device definition; the CDS Hooks guide's part on [safe cards](../../cds-hooks/designing-safe-cards/#regulation) summarises it. For AI-enabled devices, the FDA's final guidance on **predetermined change control plans** (August 2025) lets a manufacturer describe in advance how a model will be changed, and it issued a draft guidance on the whole lifecycle of AI-enabled device software in January 2025.
- **European Union.** The **AI Act**, Regulation (EU) 2024/1689, classes as high-risk an AI system that is a product, or a safety component of a product, covered by the laws in its Annex I, which include the Medical Device Regulation (EU) 2017/745 and the In Vitro Diagnostic Medical Devices Regulation (EU) 2017/746, when that product needs a third-party conformity assessment. High-risk systems must meet requirements on risk management, data governance, technical documentation, human oversight, and accuracy and robustness (Articles 9 to 15). In health, this route covers AI in medical devices only; Annex III of the Act lists other high-risk uses, some of them in health. Regulation (EU) 2026/1744, in force since 27 July 2026, set the date from which those requirements apply to AI in medical devices at **2 August 2028**. The GDPR applies to the training data throughout.
- **India.** The Indian Council of Medical Research's *Ethical guidelines for application of artificial intelligence in biomedical research and healthcare* (2023) are addressed to everyone involved in research on AI in biomedical research and health care, from developers and researchers to clinicians, ethics committees, sponsors and funders.
- **Africa.** The African Union's Executive Council endorsed a Continental Artificial Intelligence Strategy in July 2024.
- **Everywhere.** WHO's *Ethics and governance of artificial intelligence for health* (2021) sets out six principles, starting with protecting human autonomy.

Whatever the law, the evaluation in this part is what a regulator, an ethics committee or a ministry will ask to see.

## What this part does not do

It evaluates the model only on adults who came back for a reading within the year (section 1); adults who did not are not covered. It uses tabular data and two classic methods. It does not cover deep learning, image models (the DICOM guide's [in production](../../dicom/in-production/) part covers imaging AI), large language models, or causal inference: a prediction model says who is likely to become uncontrolled, not what would happen if the clinic treated them differently. Its data is synthetic, and real blood pressure varies far more between visits, so expect real models to score lower.

## Things to try

For the first three, copy the script to `ml/train_copy.py` (it must stay in `ml/`, beside `features.py`), change and run the copy, then run `python3 ml/train.py` again: the copy writes over the files in `data/out/ml/`, and the original puts them back.

1. In the copy, change `THRESHOLD` from `0.30` to `0.50` and run it. What happens to the logistic regression's flagged count, sensitivity and PPV?

   <details><summary>What you should see</summary>

   146 flagged instead of 208, sensitivity 63.5% instead of 77.0%, and PPV 77.4% instead of 65.9%. A higher threshold flags fewer people: more of those flagged really do become uncontrolled, and more of those who become uncontrolled are missed. The AUROC and the calibration table do not change, because they do not depend on a threshold. (`python3 ml/exercises.py` prints both thresholds.)

   </details>

2. Step 7 showed the 140/90 model failing on a 130/80 target. Retrain it on 130/80 labels: in the copy, build both tables with `table(con, ..., target=(130, 80))`, then compare the mean predicted risk with the observed rate on 2026. They are on the first line of step 7, whose label still says `target 140/90` because it is fixed text; the AUROC is on step 3's `trained on 2025, tested on 2026` line.

   <details><summary>What you should see</summary>

   Predicted 49.8%, observed 52.1%, AUROC 0.932. Retrained on the new definition, the model's probabilities are close to true again. The ranking hardly changed through all of this; the meaning of the numbers did. That is why a change of target is a reason to retrain, even when nothing else looks wrong.

   </details>

3. How much of the model is the last few readings? Remove `last_systolic`, `last_diastolic` and `max_systolic_year` from the features and evaluate on 2026. `FEATURES` comes from `features.py`: leave that file as it is (the original script uses it too) and, in the copy, add a line after the import, `FEATURES = [f for f in FEATURES if f not in ("last_systolic", "last_diastolic", "max_systolic_year")]`. The AUROC is on step 3's second line.

   <details><summary>What you should see</summary>

   AUROC 0.665: still better than chance (age, sex and recorded diagnoses carry some information), but far worse than 0.916. In this data, the best predictor of the next reading is the last one, which is also why the simple rule in step 4 does so well. A model whose skill rests on one feature is only as reliable as the way that feature is measured.

   </details>

4. In step 8, the random forest's attack advantage is 0.163. Without running anything, which change would you expect to bring it down: more trees, or a minimum of 50 patients in every leaf (`min_samples_leaf=50`)? Then try it.

   <details><summary>What you should see</summary>

   The leaf size. With 500 trees the advantage is 0.171, about the same as before: a fully grown tree ends in leaves that hold one or two patients each, so it can recall those patients' outcomes, and more such trees remember just as much. With `min_samples_leaf=50` it falls to 0.033 (confidence 0.794 on members, 0.789 on others): each prediction is now an average over at least 50 people, so no single patient stands out. `python3 ml/exercises.py` prints both.

   </details>

## Sources

- scikit-learn 1.10, user guide: logistic regression, gradient boosting, cross-validation, model evaluation and probability calibration ([scikit-learn.org](https://scikit-learn.org/stable/user_guide.html)).
- HL7 FHIR R4, `RiskAssessment` ([hl7.org/fhir/R4/riskassessment.html](https://hl7.org/fhir/R4/riskassessment.html)), including `performer` and `basis`, and `Device.version` ([hl7.org/fhir/R4/device-definitions.html](https://hl7.org/fhir/R4/device-definitions.html)); the scale of `prediction.probability[x]` (a decimal is a percentage, maximum 100) in the R4 and R4B definitions ([R4](https://hl7.org/fhir/R4/riskassessment-definitions.html), [R4B](https://hl7.org/fhir/R4B/riskassessment-definitions.html)), checked 25 December 2026; HL7, CDS Hooks 2.0.1, cards ([cds-hooks.hl7.org](https://cds-hooks.hl7.org/)).
- Kaufman S, Rosset S, Perlich C, Stitelman O. Leakage in data mining: formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data* 2012;6(4):15. doi:10.1145/2382577.2382579.
- Wong A, Otles E, Donnelly JP, et al. External validation of a widely implemented proprietary sepsis prediction model in hospitalized patients. *JAMA Internal Medicine* 2021;181(8):1065–1070. doi:10.1001/jamainternmed.2021.2626.
- Vickers AJ, Elkin EB. Decision curve analysis: a novel method for evaluating prediction models. *Medical Decision Making* 2006;26(6):565–574. doi:10.1177/0272989X06295361.
- Van Calster B, McLernon DJ, van Smeden M, Wynants L, Steyerberg EW. Calibration: the Achilles heel of predictive analytics. *BMC Medicine* 2019;17:230. doi:10.1186/s12916-019-1466-7.
- Obermeyer Z, Powers B, Vogeli C, Mullainathan S. Dissecting racial bias in an algorithm used to manage the health of populations. *Science* 2019;366(6464):447–453. doi:10.1126/science.aax2342.
- Shokri R, Stronati M, Song C, Shmatikov V. Membership inference attacks against machine learning models. *IEEE Symposium on Security and Privacy* 2017:3–18. doi:10.1109/SP.2017.41.
- Carlini N, Tramèr F, Wallace E, et al. Extracting training data from large language models. *30th USENIX Security Symposium* 2021:2633–2650 ([usenix.org](https://www.usenix.org/conference/usenixsecurity21/presentation/carlini-extracting)).
- Mitchell M, Wu S, Zaldivar A, et al. Model cards for model reporting. *Proceedings of FAT\* 2019*:220–229. doi:10.1145/3287560.3287596.
- Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ* 2024;385:e078378. doi:10.1136/bmj-2023-078378.
- US FDA, *Clinical Decision Support Software*, guidance, January 2026 ([fda.gov](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)); *Marketing Submission Recommendations for a Predetermined Change Control Plan for Artificial Intelligence-Enabled Device Software Functions*, final guidance, August 2025 ([fda.gov](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/marketing-submission-recommendations-predetermined-change-control-plan-artificial)); *Artificial Intelligence-Enabled Device Software Functions: Lifecycle Management and Marketing Submission Recommendations*, draft guidance, January 2025 ([fda.gov](https://fda.gov/regulatory-information/search-fda-guidance-documents/artificial-intelligence-enabled-device-software-functions-lifecycle-management-and-marketing)); all checked 26 December 2026.
- Regulation (EU) 2024/1689, the Artificial Intelligence Act, Article 6 and Annexes I and III ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)); Regulation (EU) 2026/1744 (Digital Omnibus on AI), the amended Article 113 of the AI Act (dates of application) and its own Article 4 (entry into force) ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2026/1744/oj)); both read 26 December 2026.
- European Data Protection Board, *Opinion 28/2024 on certain data protection aspects related to the processing of personal data in the context of AI models*, adopted 17 December 2024 ([edpb.europa.eu](https://edpb.europa.eu/system/files/2024-12/edpb_opinion_202428_ai-models_en.pdf)), read 26 December 2026.
- Indian Council of Medical Research, *Ethical guidelines for application of artificial intelligence in biomedical research and healthcare*, 2023 ([icmr.gov.in](https://www.icmr.gov.in/ethical-guidelines-for-application-of-artificial-intelligence-in-biomedical-research-and-healthcare)), read 26 December 2026.
- African Union, *Continental Artificial Intelligence Strategy*, endorsed by the Executive Council at its 45th Ordinary Session, July 2024 ([au.int](https://au.int/en/node/44004)), read 26 December 2026.
- World Health Organization, *Ethics and governance of artificial intelligence for health: WHO guidance*, 28 June 2021 ([who.int](https://who.int/publications/i/item/9789240029200)).
- Results of `ml/train.py`, `ml/subgroups.py` and `ml/exercises.py` on the guide's synthetic data, 26 December 2026.

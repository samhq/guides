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

The script runs eight numbered steps, one per section below, in about three seconds; each section shows its step's output. Every number comes from the synthetic data and a fixed seed, so your run prints the same.

## 1. A prediction table

A model trains on a **prediction table**: one row per person, with the features as columns and the label in the last. The hard part is time. Every row needs an **index date**, the moment the prediction would have been made, and every feature must come only from before it. The label comes from after it.

`ml/features.py` builds the table in DuckDB from the views. For an index date of 1 January 2025:

- **Who:** adults alive on the index date with a blood pressure reading in the year before it and one in the year after.
- **Features**, from the year before: age, sex, the last systolic and diastolic readings, the highest systolic, the number of readings, days since the last one; and, from any time before, whether essential hypertension (SNOMED CT `59621000`), prediabetes (`714628002`) or obesity (`162864005`, Body mass index 30+ - obesity) was recorded.
- **Label:** was the first reading after the index date 140/90 or more?

The core of it is two date conditions, one on each side of the index:

```sql
before AS (SELECT * FROM bp WHERE day <  DATE '2025-01-01' AND day >= DATE '2025-01-01' - INTERVAL 1 YEAR),
after  AS (SELECT * FROM bp WHERE day >= DATE '2025-01-01' AND day <  DATE '2025-01-01' + INTERVAL 1 YEAR),
```

The same query with an index date of 1 January 2026 gives a second table, from a later year, for testing:

```text
1. The prediction tables
  train: 1096 adults as of 2025-01-01, 19.3% uncontrolled at their next reading
  test: 1004 adults as of 2026-01-01, 18.2% uncontrolled at their next reading
```

Many people are in both tables, a year apart. That is realistic: a model in use scores the same patients again every year.

## 2. Leakage

**Leakage** is information in the features that would not exist at the moment of prediction. It is the most common way a model looks better in development than it is. Step 2 adds one leaky feature, the mean of all the patient's systolic readings, which includes the very reading being predicted:

```text
2. A leak
  honest features              AUROC 0.915
  plus mean of all readings    AUROC 0.937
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

```text
3. How you split
  random 5-fold cross-validation on 2025   AUROC 0.929
  trained on 2025, tested on 2026         AUROC 0.915
```

The later year is harder than a random slice of the same year, and it is the honest number. Two more rules:

- **Split by person, not by row.** If a table has several rows per patient (one per visit, say), a random split puts the same person in training and test, and the model is tested partly on people it memorised. Group the rows by patient before splitting.
- **Validate where it will run.** A model built at one hospital is tested at another before anyone there relies on it (**external validation**). The best-known warning is a sepsis model used in hundreds of US hospitals: an independent study at one academic health system found an AUROC of 0.63, far below what the developer had reported (Wong and others, 2021).

## 4. Is it better than a rule?

Before any model, write down the simplest thing a clinician would do: here, "the last reading was uncontrolled, so the next one will be". A model is worth its complexity only if it beats that.

```text
4. Three models on the test year
  model                           AUROC  Brier  flagged  sensitivity    PPV
  last reading uncontrolled       0.843  0.098      189        74.9%  72.5%
  logistic regression             0.915  0.076      211        76.5%  66.4%
  gradient boosting               0.914  0.084      196        73.2%  68.4%
  (models flag a patient at a predicted risk of 30% or more)
```

The columns:

- **AUROC** (area under the receiver operating characteristic curve): the chance that the model gives a randomly chosen patient who became uncontrolled a higher score than one who did not. 0.5 is a coin toss, 1 is perfect. It measures ranking only, not whether the probabilities are right.
- **Brier score**: the mean squared difference between the predicted probability and what happened (0 or 1). Lower is better. It rewards probabilities that are both well ranked and true.
- **Flagged, sensitivity, PPV**: what happens at a **threshold**, the risk above which the clinic acts. Sensitivity is the share of patients who did become uncontrolled that the model flagged; **PPV** (positive predictive value) is the share of flagged patients who did.

Logistic regression, the oldest method here, ranks far better than the rule and as well as gradient boosting, a more flexible method. That is common for tabular health data with a few strong features: try the simple model first. At the 30% threshold it finds slightly more of the patients who will be uncontrolled, at the cost of more false alarms (lower PPV). Where to put the threshold is not a statistical question: it depends on what a flag costs (a phone call, or an alert a busy clinician must read) and what a miss costs. The CDS Hooks guide's part on [safe cards](../../cds-hooks/designing-safe-cards/) is about that cost. **Decision curve analysis** puts it in numbers, weighing true against false positives at each threshold (Vickers and Elkin, 2006).

## 5. Calibration

A model is **calibrated** when its probabilities come true at the stated rate: of all the patients given 20%, about 20% become uncontrolled. AUROC says nothing about it, and a clinician reading "68%" assumes it. Step 5 sorts the test patients by predicted risk, cuts them into fifths, and compares:

```text
5. Calibration of the logistic regression, by fifth of predicted risk
  fifth  patients  predicted  observed
  1           201       0.1%      1.5%
  2           201       0.9%      1.0%
  3           201       4.5%      4.0%
  4           201      17.7%     16.4%
  5           200      68.6%     68.5%
```

Close in every fifth, so this model's probabilities can be shown as probabilities. A model that ranks well but is miscalibrated can be **recalibrated** on recent local data without retraining (refit an intercept and slope on its scores), and must be before its numbers are shown to anyone. Calibration is the property most often lost when a model moves to a new place or a new year (Van Calster and others, 2019).

## 6. Subgroups

A model that works on average can fail for a group. Check discrimination and calibration separately for the groups that matter: sex, age, place, and any group the health system has failed before.

**Something to write.** `train.py` saved each test patient's prediction in `data/out/ml/predictions.csv`, with columns `patient_id`, `female`, `age`, `predicted` and `observed`. Write `ml/my_subgroups.py`, about 20 lines, that reads it and prints, for women, men and three age bands (18 to 44, 45 to 64, 65 and over), the number of patients, the AUROC (`sklearn.metrics.roc_auc_score`), the mean predicted risk and the observed rate. The answer is `ml/subgroups.py`:

```bash
python3 ml/subgroups.py
```

```text
group      patients  AUROC  predicted  observed
female          498  0.907      15.1%     16.7%
male            506  0.922      21.5%     19.8%
age 18-44       225  0.831      20.1%     19.1%
age 45-64       419  0.931      23.4%     25.1%
age 65+         360  0.922      11.4%      9.7%
```

Two findings. The model ranks adults under 45 clearly worse (0.831) than older adults; a clinic that used it for young adults should know that, and the model card says it. And it slightly over-predicts for men and under-predicts for women, which is the kind of gap that grows when a model moves to a population with a different mix.

Leaving sex out of the features does not make a model fair: other features carry the same information, and calibration can get worse for both groups. What helps is measuring, as here, and then deciding with the people affected what gap is acceptable. A label that measures the wrong thing does more harm than any feature: a widely used US algorithm predicted health care *costs* as a stand-in for health *needs*, and because less was spent on Black patients with the same needs, it under-rated their needs (Obermeyer and others, 2019).

## 7. Drift

A model describes the world as it was in its training data. When the world changes, the model does not notice. **Drift** has two kinds: the inputs change (a new population, a new device, a new data entry form), or the meaning of the outcome changes (a new guideline, a new code).

**Watching the inputs.** The **population stability index** (PSI) compares a feature's distribution now with its distribution in training: it cuts the training values into tenths and adds up how much each tenth's share has moved. A common rule of thumb from credit scoring, not a standard, reads below 0.1 as stable and above 0.25 as a large shift.

**Watching the outcome.** Step 6 also asks what happens if, in 2026, the programme adopts a stricter target of 130/80, so "uncontrolled" means something new:

```text
6. Drift
  population stability index of last_systolic, 2025 to 2026: 0.037
  target 140/90: predicted 18.3%, observed 18.2%
  target 130/80: predicted 18.3%, observed 52.3%, AUROC 0.929
```

The inputs are stable (PSI 0.037) and the ranking is as good as ever (AUROC 0.929), yet the model now predicts 18% where 52% happen. Monitoring that watched only AUROC would see nothing wrong. Watch calibration too: every month, compare the mean predicted risk with the observed rate, overall and in each subgroup, and recompute each feature's PSI. Decide in advance what gap means "recalibrate", what means "retrain", and what means "switch it off".

## 8. What a model remembers

A trained model is derived from personal data, and it can give some of it back. In a **membership inference** attack, someone with access to the model guesses whether a given person was in the training data, which can reveal, for example, that they attended a particular clinic (Shokri and others, 2017). The simplest version uses the fact that models are more confident about people they trained on.

Step 7 trains two models on 70% of the 2025 patients, holds back the other 30%, and measures how well "the model is confident about this person's true outcome" separates the two groups. The **attack advantage** is the best true-positive rate minus false-positive rate over all thresholds: 0 means the attacker learns nothing, 1 means they always know.

```text
7. What a model remembers
  trained on 779 patients; 317 held back
  logistic regression          confidence 0.845 on members, 0.855 on others; attack advantage 0.015
  random forest, fully grown   confidence 0.939 on members, 0.845 on others; attack advantage 0.170
```

The logistic regression, with ten parameters, has nearly nothing to remember. The fully grown random forest has memorised its training patients, and the attack separates them from the others far better than chance. What follows for anyone training on health data:

- **De-identifying the training data does not make the model anonymous.** The keyed hashes and date shifts of [Part 9](../de-identification/) protect the extract; a model trained on it can still reveal who was in it. Under the GDPR, pseudonymised data is personal data for anyone who can link it back (Recital 26), and a model is not automatically outside that.
- **Prefer simpler, regularised models** when they perform as well, as here; limit who can query a model and how often; never publish a model's per-patient outputs.
- **Differentially private training** (adding calibrated noise during training) gives a formal guarantee, at a cost in accuracy; the idea is the same as in [Part 10](../releasing-aggregates/).
- **Federated learning**, where the model travels to each site's data instead of the data travelling, reduces copying but is not by itself a privacy guarantee: the model updates can leak too.
- Models that generate text, trained on clinical notes, can repeat passages of those notes word for word (Carlini and others, 2021). Treat such a model as you would the notes.

## 9. Getting a prediction to a clinician

A probability in a CSV file helps nobody. Step 8 packages the model's output three ways:

```text
8. Packaging the result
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
  }],
  "note": [{ "text": "Model card: data/out/ml/model-card.md" }]
}
```

(Shown here with some lines joined.) R4 and R4B define a decimal probability as a percentage, with a maximum of 100, so the model's 0.999 is written 99.9. Written as 0.999, it would mean 0.999%, and the check against the R4B model would not notice. Tell every system that receives these records which scale you use. Storing predictions this way keeps a record of what the model said and when, which you need when someone later asks why a patient was, or was not, called in.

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

What follows is a summary checked in December 2026, not legal advice. Software that predicts something about a patient may be a regulated medical device, depending on its intended use and on whether a clinician can check its reasoning.

- **United States.** The Food and Drug Administration regulates device software, and its *Clinical Decision Support Software* guidance (revised January 2026) says which decision support is outside the device definition: among other conditions, a clinician must be able to review the basis of the recommendation independently, which a model's score rarely allows. For AI-enabled devices, its final guidance on **predetermined change control plans** (first issued December 2024; the current version is dated August 2025) lets a manufacturer describe in advance how a model will be retrained, and a draft guidance on the whole lifecycle of AI-enabled device software (January 2025) was still a draft in December 2026.
- **European Union.** The **AI Act**, Regulation (EU) 2024/1689, treats AI that is, or is part of, a medical device needing a notified body as high-risk, with duties on data governance, documentation, human oversight, accuracy and monitoring. The **Digital Omnibus on AI**, Regulation (EU) 2026/1744, in force since 27 July 2026, moved those duties for medical devices from 2 August 2027 to **2 August 2028**. The Medical Device Regulation applies meanwhile, and the GDPR applies to the training data throughout.
- **India.** The Indian Council of Medical Research's *Ethical guidelines for application of artificial intelligence in biomedical research and healthcare* (2023) set out principles for developers, clinicians and ethics committees. They are guidelines, not law.
- **Brazil.** Bill 2,338/2023, a general AI law with obligations for high-risk systems, was approved by the Federal Senate in December 2024 and was still before the Chamber of Deputies in August 2026. Medical device rules apply to software that is a device.
- **Africa.** The African Union endorsed a Continental Artificial Intelligence Strategy in 2024; several countries, Rwanda among them, have national AI policies. Health-specific rules are mostly still to come.
- **Everywhere.** WHO's *Ethics and governance of artificial intelligence for health* (2021) sets out six principles, starting with protecting human autonomy, that many national policies build on.

Whatever the law, the evaluation in this part is what a regulator, an ethics committee or a ministry will ask to see.

## What this part does not do

It uses tabular data and two classic methods. It does not cover deep learning, image models (the DICOM guide's [in production](../../dicom/in-production/) part covers imaging AI), large language models, or causal inference: a prediction model says who is likely to become uncontrolled, not what would happen if the clinic treated them differently. Its data is synthetic, and real blood pressure varies far more between visits, so expect real models to score lower.

## Things to try

1. Change `THRESHOLD` in `ml/train.py` from `0.30` to `0.50` (work on a copy, or undo it afterwards with `git checkout ml/train.py`) and run it again. What happens to the logistic regression's flagged count, sensitivity and PPV?

   <details><summary>What you should see</summary>

   147 flagged instead of 211, sensitivity 62.8% instead of 76.5%, and PPV 78.2% instead of 66.4%. A higher threshold flags fewer people: more of those flagged really do become uncontrolled, and more of those who become uncontrolled are missed. The AUROC and the calibration table do not change, because they do not depend on a threshold. (`python3 ml/exercises.py` prints both thresholds.)

   </details>

2. Step 6 showed the 140/90 model failing on a 130/80 target. Retrain it on 130/80 labels: in a copy of `train.py`, build both tables with `table(con, ..., target=(130, 80))`, then compare the mean predicted risk with the observed rate on 2026.

   <details><summary>What you should see</summary>

   Predicted 49.9%, observed 52.3%, AUROC 0.931. Retrained on the new definition, the model's probabilities are close to true again. The ranking hardly changed through all of this; the meaning of the numbers did. That is why a change of target is a reason to retrain, even when nothing else looks wrong.

   </details>

3. How much of the model is the last few readings? Remove `last_systolic`, `last_diastolic` and `max_systolic_year` from the features and evaluate on 2026.

   <details><summary>What you should see</summary>

   AUROC 0.663: still better than chance (age, sex and recorded diagnoses carry some information), but far worse than 0.915. In this data, the best predictor of the next reading is the last one, which is also why the simple rule in step 4 does so well. A model whose skill rests on one feature is only as reliable as the way that feature is measured.

   </details>

4. In step 7, the random forest's attack advantage is 0.170. Without running anything, which change would you expect to bring it down: more trees, or a minimum of 50 patients in every leaf (`min_samples_leaf=50`)? Then try it.

   <details><summary>What you should see</summary>

   The leaf size. With 500 trees the advantage is 0.169, the same as before: a fully grown tree ends in leaves that hold one or two patients each, so it can recall those patients' outcomes, and more such trees remember just as much. With `min_samples_leaf=50` it falls to 0.032 (confidence 0.798 on members, 0.794 on others): each prediction is now an average over at least 50 people, so no single patient stands out. `python3 ml/exercises.py` prints both.

   </details>

## Sources

- scikit-learn 1.10, user guide: logistic regression, gradient boosting, cross-validation, model evaluation and probability calibration ([scikit-learn.org](https://scikit-learn.org/stable/user_guide.html)).
- HL7 FHIR R4, `RiskAssessment` ([hl7.org/fhir/R4/riskassessment.html](https://hl7.org/fhir/R4/riskassessment.html)); the scale of `prediction.probability[x]` (a decimal is a percentage, maximum 100) in the R4 and R4B definitions ([R4](https://hl7.org/fhir/R4/riskassessment-definitions.html), [R4B](https://hl7.org/fhir/R4B/riskassessment-definitions.html)), checked 25 December 2026; HL7, CDS Hooks 2.0.1, cards ([cds-hooks.hl7.org](https://cds-hooks.hl7.org/)).
- Kaufman S, Rosset S, Perlich C, Stitelman O. Leakage in data mining: formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data* 2012;6(4):15. doi:10.1145/2382577.2382579.
- Wong A, Otles E, Donnelly JP, et al. External validation of a widely implemented proprietary sepsis prediction model in hospitalized patients. *JAMA Internal Medicine* 2021;181(8):1065–1070. doi:10.1001/jamainternmed.2021.2626.
- Vickers AJ, Elkin EB. Decision curve analysis: a novel method for evaluating prediction models. *Medical Decision Making* 2006;26(6):565–574. doi:10.1177/0272989X06295361.
- Van Calster B, McLernon DJ, van Smeden M, Wynants L, Steyerberg EW. Calibration: the Achilles heel of predictive analytics. *BMC Medicine* 2019;17:230. doi:10.1186/s12916-019-1466-7.
- Obermeyer Z, Powers B, Vogeli C, Mullainathan S. Dissecting racial bias in an algorithm used to manage the health of populations. *Science* 2019;366(6464):447–453. doi:10.1126/science.aax2342.
- Shokri R, Stronati M, Song C, Shmatikov V. Membership inference attacks against machine learning models. *IEEE Symposium on Security and Privacy* 2017:3–18. doi:10.1109/SP.2017.41.
- Carlini N, Tramèr F, Wallace E, et al. Extracting training data from large language models. *30th USENIX Security Symposium* 2021:2633–2650 ([usenix.org](https://www.usenix.org/conference/usenixsecurity21/presentation/carlini-extracting)).
- Mitchell M, Wu S, Zaldivar A, et al. Model cards for model reporting. *Proceedings of FAT\* 2019*:220–229. doi:10.1145/3287560.3287596.
- Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ* 2024;385:e078378. doi:10.1136/bmj-2023-078378.
- US FDA, *Clinical Decision Support Software*, guidance, January 2026 ([fda.gov](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)); *Marketing Submission Recommendations for a Predetermined Change Control Plan for Artificial Intelligence-Enabled Device Software Functions*, final guidance ([fda.gov](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/marketing-submission-recommendations-predetermined-change-control-plan-artificial)); *Artificial Intelligence-Enabled Device Software Functions: Lifecycle Management and Marketing Submission Recommendations*, draft guidance, January 2025 ([fda.gov](https://fda.gov/regulatory-information/search-fda-guidance-documents/artificial-intelligence-enabled-device-software-functions-lifecycle-management-and-marketing)); all checked 25 December 2026.
- Regulation (EU) 2024/1689, the Artificial Intelligence Act ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)); on Regulation (EU) 2026/1744, the Digital Omnibus on AI, and its dates for medical devices, QLE, *AI Act's Digital Omnibus is now law* ([qle.be](https://www.qle.be/the-qle-regulatory-brief/ai-acts-digital-omnibus-is-now-law-ai-medical-devices-get-until-2-august-2028-but-notified-bodies-face-a-28-january-2028-deadline)), checked 25 December 2026.
- Indian Council of Medical Research, *Ethical guidelines for application of artificial intelligence in biomedical research and healthcare*, 2023 ([icmr.gov.in](https://www.icmr.gov.in/ethical-guidelines-for-application-of-artificial-intelligence-in-biomedical-research-and-healthcare)).
- On Brazil's Bill 2,338/2023: Legal 500, *Country Comparative Guides 2026: Brazil, Artificial Intelligence* ([legal500.com](https://www.legal500.com/guides/chapter/brazil-artificial-intelligence/)), status as at 10 August 2026.
- On the African Union's Continental AI Strategy (2024) and national policies: Hardian Health, *International AI healthcare regulation* ([hardianhealth.com](https://www.hardianhealth.com/insights/global-ai-healthcare-regulation)).
- World Health Organization, *Ethics and governance of artificial intelligence for health: WHO guidance*, 28 June 2021 ([who.int](https://who.int/publications/i/item/9789240029200)).
- Results of `ml/train.py`, `ml/subgroups.py` and `ml/exercises.py` on the guide's synthetic data, 25 December 2026.

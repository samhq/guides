---
title: "Record linkage by hand"
description: "Probabilistic record linkage from first principles, in plain Python: standardising, blocking, comparison levels, Jaro-Winkler, m and u probabilities, Fellegi-Sunter weights, a prior, a threshold, clusters, and the vetoes no score should outvote."
sidebar:
  order: 7
  label: "7. Record linkage by hand"
---

This part matches the district's 3,177 registrations with nothing but Python's standard library, so that every step of probabilistic record linkage is in front of you. [Part 8](../record-linkage-with-splink/) then does the same with a library, and [Part 9](../the-client-registry/) runs it inside a live client registry.

The method is **Fellegi-Sunter**, named after the two statisticians who set it out in 1969, and still the basis of most record-linkage software. The code is in `examples/hie/linkage/`:

| File | Step |
|---|---|
| `standardise.py` | make records comparable |
| `compare.py` | compare two records, field by field |
| `by_hand.py` | blocking, the model, scoring, threshold, clusters |
| `evaluate.py` | precision and recall against `truth.csv` |

## 1. Standardise

Before comparing, remove differences that never mean two different people:

```python
PREFIXES = {"md", "mohammad", "mohammed", "muhammad", "mohd", "mst", "mosammat"}
FOLDS = [("ee", "i"), ("oo", "u"), ("kh", "k"), ("q", "k"), ("z", "j"), ("w", "o"), ("sh", "s"), ("ou", "u"), ("ah", "a")]

def fold(word: str) -> str:
    for old, new in FOLDS:
        word = word.replace(old, new)
    return re.sub(r"(.)\1", r"\1", word)        # doubled letters: "uddin" and "udin" are one name
```

Each registration gets a lower-case **first** name (the first word that is not a name prefix such as "Md."), a **last** name (the last word of the whole name, whichever box it was typed in: Arif Rahman typed in one box still gets `rahman`), a phone number without its leading zero, and a folded village name:

```bash
python3 linkage/standardise.py
```

```text
'Arif Rahman'                ''             -> first='arif'       last='rahman'   village='gopalpur'
'Pradip'                     'Ghosh'        -> first='pradip'     last='ghos'     village='hatkola'
'Shirin'                     'Khatun'       -> first='sirin'      last='katun'    village='gopalpur'
'Nasrin'                     'Akter'        -> first='nasrin'     last='akter'    village='kalibari'
'Nasreen'                    'Akhter'       -> first='nasrin'     last='akter'    village='kalibari'
```

The folds are crude: "Ghosh" becomes "ghos" and "Khatun" becomes "katun". That does no harm, because every record is folded the same way; it would only matter if two different names folded into one. Folding is a choice about your population's names. A list made for Bangladeshi romanisation would be wrong for Swahili or Spanish names.

Nasreen Akhter and Nasrin Akter now agree exactly on both names.

## 2. Compare, with levels

Two records rarely agree or disagree completely. So each field is compared at several **levels**:

| Field | Levels, from disagree (0) up |
|---|---|
| first, last | 0 different · 1 Jaro-Winkler ≥ 0.80 · 2 Jaro-Winkler ≥ 0.92 · 3 the same |
| birth date | 0 more than 2 years apart · 1 within 2 years · 2 same year · 3 day and month swapped · 4 the same |
| sex, phone, national ID | 0 different · 1 the same |
| village | 0 different · 1 the same, or Jaro-Winkler ≥ 0.90 |

If either record has no value, the level is `None`: no evidence either way. A missing national ID is not a disagreement.

**Jaro-Winkler** is a string similarity made for names. It counts the letters two strings share within a small window, allows for letters swapped, and gives extra credit to strings that start the same way, since names vary more at the end than the start. `compare.py` implements it in 30 lines:

```bash
python3 linkage/compare.py
```

```text
nasrin   nasreen  Jaro-Winkler 0.910
akter    akhter   Jaro-Winkler 0.956
hossain  hussain  Jaro-Winkler 0.914
rahman   rahim    Jaro-Winkler 0.876
kamal    jamal    Jaro-Winkler 0.867
```

Similarity is not identity: Kamal and Jamal are different names, and score nearly as high as Nasrin and Nasreen. That is why closeness is a level with its own weight, not a yes.

## 3. Block

3,177 records make 5,045,076 pairs. Comparing them all is slow at this size and impossible at a national one, and nearly all of them are obviously different people. **Blocking** compares only pairs that share something. A pair is a candidate if any of these rules puts it in the same block:

```python
BLOCKING_RULES = {
    "same phone": lambda r: r["phone"],
    "same national ID": lambda r: r["nid"],
    "same birth date": lambda r: r["dob"],
    "same first name, sex and birth year": lambda r: r["first"] and f"{r['first']}|{r['sex']}|{r['dob'][:4]}",
    "same last name, village and sex": lambda r: r["last"] and f"{r['last']}|{r['village']}|{r['sex']}",
}
```

Each rule catches matches the others miss: a phone number survives a misspelled name; a birth date survives a changed phone. A true pair that no rule catches can never be matched, so blocking sets a ceiling on recall. The script reports it:

```text
3177 records make 5,045,076 possible pairs. Blocking:
  same phone                                758 pairs
  same national ID                          301 pairs
  same birth date                          1382 pairs
  same first name, sex and birth year      1884 pairs
  same last name, village and sex          6435 pairs
  all rules together                       8203 pairs, 0.16% of all; they include 1385 of the 1418 true pairs (97.7%)
```

0.16% of the pairs, holding 97.7% of the matches. The 33 lost pairs differ in everything the rules look at.

## 4. The model: m and u

For each field and level, Fellegi-Sunter needs two probabilities:

- **u**: how often this level happens between two records of **different** people. Two random people share a birth date about 2 times in 10,000 pairs; a phone number, a little less often; the sex, half the time.
- **m**: how often it happens between two records of the **same** person. The same person's two records share a phone about 63% of the time, because numbers change.

The **weight** of a level is log₂(m / u), in bits. Agreement on a phone: log₂(0.630 / 0.00016) ≈ +11.9 bits, strong evidence. Agreement on sex: log₂(0.998 / 0.503) ≈ +1 bit, weak. Disagreement on sex: log₂(0.002 / 0.497) ≈ −8.2 bits, strong evidence against. A pair's score is the sum of its fields' weights.

**u is easy**: almost every random pair is two different people, so comparing 50,000 random pairs measures it.

**m is the hard part**, because measuring it seems to need pairs you already know are matches. `by_hand.py` uses **anchors**: pairs that share a national ID are almost certainly the same person, and the ID was typed separately from the name, birth date and phone, so their agreement on those fields is a fair sample of m. For the national ID's own m it uses the opposite anchor: pairs that agree exactly on both names, birth date and sex.

```python
anchors = [v for v in vectors.values() if v["nid"] == 1]
m = level_frequencies(anchors)
name_anchors = [v for v in vectors.values() if v["first"] == 3 and v["last"] == 3 and v["dob"] == 4 and v["sex"] == 1]
m["nid"] = level_frequencies(name_anchors)["nid"]
weights = {f: [math.log2(m[f][lv] / u[f][lv]) for lv in range(len(u[f]))] for f in FIELDS}
```

No labels were used. Run it:

```bash
python3 linkage/by_hand.py
```

```text
m measured on 301 pairs sharing a national ID (576 name anchors for the ID itself)

field     level:  m       u        weight (bits)
first        0   0.002  0.97779   -9.21
first        1   0.074  0.01025   +2.86
first        2   0.018  0.00103   +4.14
first        3   0.906  0.01093   +6.37
last         0   0.028  0.95931   -5.10
last         1   0.130  0.00863   +3.92
last         2   0.074  0.00239   +4.96
last         3   0.767  0.02967   +4.69
dob          0   0.005  0.94100   -7.57
dob          1   0.209  0.04629   +2.18
dob          2   0.232  0.01249   +4.22
dob          3   0.035  0.00001  +11.76
dob          4   0.519  0.00021  +11.27
sex          0   0.002  0.49744   -8.23
sex          1   0.998  0.50256   +0.99
phone        0   0.370  0.99984   -1.43
phone        1   0.630  0.00016  +11.93
nid          0   0.058  0.99963   -4.12
nid          1   0.942  0.00037  +11.31
village      0   0.078  0.94953   -3.61
village      1   0.922  0.05047   +4.19
```

Read a few rows. An exact birth date is worth over 11 bits; the same year only, about 4. A last name counts for less than a first name, because many women share "Akter" (its u is nearly three times the first name's). For the same reason a close last name (+4.96) scores slightly above an exact one (+4.69): exact agreement on a common surname is frequent between random people (u 0.030), and agreement that is close but not exact is rare (u 0.002). A swapped day and month scores slightly higher than an exact date: an artefact of very small numbers (u of 0.00001 is about one random pair in 100,000). Real models often merge such rare levels, or cap their weights.

## 5. The prior and the threshold

A score says how much more likely the evidence is for a match than for a non-match. To turn it into a probability you also need the **prior**: how likely two random records are to match before looking at them. Roughly, it is the number of matching pairs over the number of pairs, and you do not know the first number. `by_hand.py` estimates it from a strict rule (same national ID, or same first name, birth date and sex), assuming that rule finds about 60% of the matches:

```text
prior: about 0.000299 (-11.7 bits); a pair is more likely a match than not above 11.7 bits
```

So a pair needs about 11.7 bits of evidence just to reach even odds. A score and the prior together give the match probability:

```text
probability = 1 / (1 + 2^-(score + prior bits))
```

With the prior at −11.7 bits, a score of 14 bits gives 1 / (1 + 2^−2.3), about 0.83. Then pick a **threshold**. The script shows what each choice would give, measured against `truth.csv`:

```text
threshold (bits)  probability
    6              0.019           precision 0.800  recall 0.976  (1384 right, 347 wrong, 34 missed)
   10              0.234           precision 0.897  recall 0.974  (1381 right, 159 wrong, 37 missed)
   14              0.831           precision 0.981  recall 0.968  (1372 right, 27 wrong, 46 missed)
   18              0.987           precision 0.989  recall 0.925  (1312 right, 14 wrong, 106 missed)
   22              0.999           precision 0.998  recall 0.819  (1161 right, 2 wrong, 257 missed)
```

This table is the whole trade-off in five lines. Raise the threshold and false matches fall, but missed matches rise. There is no right answer, only a choice about which mistake costs more. A common design uses **two** thresholds: join automatically above the upper one, reject below the lower one, and send the pairs in between to a person. [Part 9](../the-client-registry/) does exactly that.

## 6. Vetoes

The script picks 13.7 bits, a match probability of about 0.8:

```text
chosen threshold 13.7 bits (match probability 0.80)
accepted pairs                     precision 0.981  recall 0.968  (1372 right, 27 wrong, 46 missed)
accepted pairs, after the vetoes   precision 0.986  recall 0.955  (1354 right, 19 wrong, 64 missed)
```

Who are the 27 wrong pairs? Listing them against `truth.csv`: six are planted fathers and sons, with birth years decades apart, and they score among the highest. The other 21 are twins and namesakes with the same or a near birth date, such as the twins Jahangir and Rafiqul Sarker, born the same day, and three Shahana Hossains; with these the evidence really is ambiguous, and only a person who knows the family can tell them apart. The fathers and sons are a flaw the model can be taught about. Take Selim Haque, born 1980 (CN-317907), and his son Selim Hoque, born 2004, at the district hospital (DH-56813): first name +6.4, last name (close) +3.9, phone +11.9, village +4.2, sex +1.0, birth date −7.6. Total: 19.8 bits, well above the threshold.

The model is wrong because of an assumption it makes: that fields are **independent** evidence. For two random people, sharing a name, a phone and a village are three separate coincidences, and the scores rightly add up. For a father and the son named after him, they are one fact (same family), counted three times.

The fix is a **veto**: evidence no score may outvote.

```python
def vetoed(vector: dict) -> bool:
    return vector["dob"] == 0 or vector["sex"] == 0 or vector["nid"] == 0
```

Birth dates more than two years apart, different sexes, or two different national IDs, and the pair is not joined, whatever its score. The vetoes remove 26 accepted pairs: 8 wrong ones, and 18 true pairs whose birth date or sex a clerk got badly wrong. Precision rises from 0.981 to 0.986. A veto is a hard rule inside a soft model, so keep them few, and check each against data.

## 7. Clusters

Accepted pairs are not yet people. If A matches B and B matches C, the three are one person, even if A and C were never compared. **Clustering** joins pairs into groups; `evaluate.py` uses union-find, which does this in a few lines:

```text
after clustering                   precision 0.979  recall 0.968  (1372 right, 29 wrong, 46 missed)
clusters: 2028 for 2000 real people; sizes {1: 1113, 2: 696, 3: 206, 4: 12, 6: 1}
```

Recall rises, because clustering finds pairs through a third record. Precision falls a little, because one wrong pair now drags whole groups together: this is **chaining**, and in a large population it can grow clusters of dozens of people.

Compare the numbers with the vetoes': 19 wrong pairs before clustering, 29 after. Did clustering undo the vetoes? Partly, and not in the way you might fear. The script counts the pairs inside a cluster that veto each other:

```text
pairs inside a cluster that veto each other: 7
clusters that respect the vetoes   precision 0.979  recall 0.958  (1358 right, 29 wrong, 60 missed)
joins refused because they would break a veto: 7
```

All 7 are the same person: records with a mistyped birth year or sex, which a third record ties back together. Here clustering repairs the vetoes' collateral damage. The 10 extra wrong pairs come from chaining between records that do not veto each other, and none of the vetoed fathers and sons ends up in one cluster. The second line is clustering that refuses any join that would put two vetoing records together (joining the strongest pairs first): it keeps those 7 true pairs apart, loses 14 true pairs, and saves no false one. On other data the balance can tip the other way, which is why some systems check vetoes at cluster level. Against chaining itself, registries use a stricter bar for joining two existing clusters than for adding one record to a cluster, which is roughly what [Part 9](../the-client-registry/) does.

## Nasrin's pair

```text
CN-000512 'Nasrin Akter' and DH-80431 'Nasreen Akhter': +39.5 bits
  first    level 3     +6.37
  last     level 3     +4.69
  dob      level 4     +11.27
  sex      level 1     +0.99
  phone    level 1     +11.93
  nid      level None
  village  level 1     +4.19
```

39.5 bits, from six fields. The national ID adds nothing: the clinic did not record it. A breakdown like this, a **waterfall**, is what a person reviewing a doubtful pair needs to see: not just a score, but where it came from.

## What you have built

A complete probabilistic linkage, trained without labels: precision 0.98 and recall 0.97 after clustering, on data with the mistakes real registrations have. The analytics guide meets the same duplicates from the other side, when records are turned into tables for analysis ([Why health data is hard](../../analytics/why-health-data-is-hard/)); and when two organisations must link records without showing each other names, they compare keyed hashes of standardised fields instead, as its [de-identification part](../../analytics/de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt) shows. Keyed hashes match only exact values, so the standardising in step 1 matters even more there. Two things it lacks are what libraries add: a principled way to estimate m without hand-picked anchors, and speed at millions of records. [Part 8](../record-linkage-with-splink/) brings both.

## Things to try

1. In `linkage/by_hand.py`, change the chosen threshold from `-prior_bits + 2` to `18` and run it again. Predict first: will precision after clustering rise or fall, and recall? Undo the change with `git checkout linkage/by_hand.py` afterwards (from `examples/hie`).

   <details><summary>What you should see</summary>

   ```text
chosen threshold 18.0 bits (match probability 0.99)
accepted pairs                     precision 0.989  recall 0.925  (1312 right, 14 wrong, 106 missed)
accepted pairs, after the vetoes   precision 0.992  recall 0.915  (1297 right, 10 wrong, 121 missed)
after clustering                   precision 0.990  recall 0.932  (1321 right, 13 wrong, 97 missed)
```

Precision rises (13 wrong pairs after clustering instead of 29) and recall falls (97 missed instead of 46). Clustering still recovers some true pairs through a third record, which is why recall after clustering (0.932) is above the accepted pairs' (0.915). A registry would join automatically above a threshold like this one, and send the pairs between 13.7 and 18 bits to a person.

   </details>

2. Write a function that prints the waterfall for any two registrations, given their local IDs, using `compare()` and the model's weights, as the script does for Nasrin. Use it on the father and son, CN-317907 and DH-56813.

   <details><summary>What you should see</summary>

   For example, in `linkage/`, next to `by_hand.py`:

```python
import by_hand as b
from compare import FIELDS, compare
from standardise import load

records = load()
by_id = {r["record_id"]: r for r in records}
by_local = {r["local_id"]: r for r in records}
vectors = {p: compare(by_id[p[0]], by_id[p[1]]) for p in b.block(records)}
model = b.train(records, vectors, len(records) * (len(records) - 1) // 2)

def waterfall(a: str, c: str) -> None:
    v = compare(by_local[a], by_local[c])
    print(f"{a} and {c}: {b.score(model, v):+.1f} bits{'  (vetoed)' if b.vetoed(v) else ''}")
    for f in FIELDS:
        print(f"  {f:8} level {v[f]!s:4}  {'' if v[f] is None else f'{model['weights'][f][v[f]]:+.2f}'}")

waterfall("CN-317907", "DH-56813")
```

<!-- check-output dir=examples/hie run="python3 exercises.py record-linkage-by-hand 2 --in linkage" -->
```text
  same phone                                758 pairs
  same national ID                          301 pairs
  same birth date                          1382 pairs
  same first name, sex and birth year      1884 pairs
  same last name, village and sex          6435 pairs
CN-317907 and DH-56813: +19.8 bits  (vetoed)
  first    level 3     +6.37
  last     level 1     +3.92
  dob      level 0     -7.57
  sex      level 1     +0.99
  phone    level 1     +11.93
  nid      level None
  village  level 1     +4.19
```

The first five lines are `block()` reporting its rules, as `by_hand.py` prints them. The waterfall shows the problem at a glance: the shared phone (+11.9) alone outweighs a birth date 24 years out (−7.6), and only the veto keeps father and son apart.

   </details>

3. Why does a swapped day and month (`dob` level 3) score slightly higher than an exact birth date (level 4)? Would you keep that in a real registry?

   <details><summary>What you should see</summary>

   Because both levels are very rare between random records, so their u-probabilities are tiny and noisy (0.00001 against 0.00021): one or two chance agreements more or less moves the weight by a few bits. It does not mean a swapped date is better evidence. A real model would merge the two levels, or cap the weights of rare levels, so that a handful of pairs cannot set them.

   </details>

## Sources

- Fellegi, I. P. and Sunter, A. B., "A Theory for Record Linkage", *Journal of the American Statistical Association* 64 (1969), 1183–1210.
- Christen, P., *Data Matching* (Springer, 2012), for blocking, comparison levels and clustering.
- The guide's own runs of `examples/hie/linkage/by_hand.py`, 25 December 2026.

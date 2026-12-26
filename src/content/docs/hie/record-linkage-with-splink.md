---
title: "Record linkage with Splink"
description: "The same linkage with Splink 5 on DuckDB: settings, blocking rules, comparison levels, u by random sampling, m by expectation maximisation, prediction, clustering and vetoes, compared with the hand-built model."
sidebar:
  order: 8
  label: "8. Record linkage with Splink"
---

[Part 7](../record-linkage-by-hand/) built Fellegi-Sunter linkage line by line. Real projects use a library, for three reasons: speed on millions of records, a principled way to learn m without hand-picked anchors, and tools for checking the result. This part redoes Part 7 with **Splink**.

Splink is an open-source (MIT) record-linkage library from the UK Ministry of Justice's analytical services. It implements the Fellegi-Sunter model, learns its parameters without labels, and generates SQL that runs on DuckDB on a laptop, or on Spark or AWS Athena for very large datasets (it can also use SQLite and PostgreSQL). This guide uses Splink 5.0.0 with DuckDB 2.0.1; both are in the workbench.

The script is `linkage/with_splink.py`. It reads the same standardised records as Part 7 (from `standardise.py`), so the two methods differ only in the model.

## Settings

A Splink model is a settings object: how to block, and how to compare.

```python
settings = SettingsCreator(
    link_type="dedupe_only",
    unique_id_column_name="record_id",
    blocking_rules_to_generate_predictions=[
        block_on("phone"),
        block_on("nid"),
        block_on("dob"),
        block_on("first", "sex", "substr(dob, 1, 4)"),
        block_on("last", "village", "sex"),
    ],
    comparisons=[
        cl.NameComparison("first", jaro_winkler_thresholds=[0.92, 0.8]),
        cl.NameComparison("last", jaro_winkler_thresholds=[0.92, 0.8]),
        cl.DateOfBirthComparison("dob", input_is_string=True, datetime_metrics=["year", "year"], datetime_thresholds=[1, 2]),
        cl.ExactMatch("sex"),
        cl.ExactMatch("phone"),
        cl.ExactMatch("nid"),
        cl.JaroWinklerAtThresholds("village", [0.9]),
    ],
)
```

- **`link_type="dedupe_only"`**: find duplicates within one table. Splink can also link two or more tables (`link_only`), or both.
- **The blocking rules** are Part 7's, written as column names. Splink turns them into SQL joins.
- **The comparisons** come from Splink's library and give levels like Part 7's: a name is the same, close (Jaro-Winkler above 0.92), loosely close (above 0.8), or different. For birth dates they differ. Splink's levels are the same, one character different, within a year, within two years, or further apart; Part 7's are the same, day and month swapped, the same year, within two years, or further apart. So the birth-date veto (`gamma_dob = 0`) is not quite the same either: 1980 and 1990 are one character apart, so Splink does not veto them, while Part 7 does. Each comparison also has a null level for missing values, which counts as no evidence.

Empty fields must be NULL, not empty strings, or Splink would treat two empty phone numbers as agreeing. The script turns `""` into NULL when it loads the records into DuckDB.

Splink 5 changed how data reaches the linker: tables are registered with the database API first, and the linker receives the registered table.

```python
db = DuckDBAPI(connection=con)
linker = Linker(db.register("records"), settings)
```

## Training

Three steps, one per kind of parameter:

```python
linker.training.estimate_probability_two_random_records_match(
    [block_on("nid"), block_on("first", "dob", "sex")], recall=0.6)
linker.training.estimate_u_using_random_sampling(max_pairs=5_000_000, seed=7)
linker.training.estimate_parameters_using_expectation_maximisation(block_on("dob"))
linker.training.estimate_parameters_using_expectation_maximisation(block_on("phone"))
```

1. **The prior**, from strict rules and a guess at how many matches they find: exactly what Part 7 did.
2. **u**, from random pairs: also Part 7's method, on up to five million pairs.
3. **m**, by **expectation maximisation** (EM). EM starts from rough values for m and u, uses them to score the candidate pairs, treats the scores as provisional answers to "is this a match?", recomputes m from those answers, and repeats until the values stop changing. It needs no labels and no anchors.

Each EM run takes its pairs from one blocking rule, and cannot learn the m of the fields in that rule: all those pairs agree on them by construction. So the script runs EM twice. Blocking on birth date learns m for everything but birth date; blocking on phone learns birth date's m (and everything but phone's).

The learned model is saved to `out/linkage/splink_model.json`, a plain JSON file you can read, keep in version control, and load later to score new records without training again.

## Run it

```bash
python3 linkage/with_splink.py
```

```text
m for exact agreement, learned by EM: first 0.917, last 0.762, dob 0.540, sex 0.993, phone 0.629, nid 0.920, village 0.900
Splink kept 1889 pairs above probability 0.01
  probability >= 0.1               precision 0.819  recall 0.975  (1383 right, 306 wrong, 35 missed)
  probability >= 0.5               precision 0.961  recall 0.965  (1368 right, 56 wrong, 50 missed)
  probability >= 0.8               precision 0.979  recall 0.959  (1360 right, 29 wrong, 58 missed)
  probability >= 0.95              precision 0.984  recall 0.951  (1349 right, 22 wrong, 69 missed)
  probability >= 0.99              precision 0.991  recall 0.910  (1291 right, 12 wrong, 127 missed)
clusters at 0.8                    precision 0.961  recall 0.968  (1373 right, 56 wrong, 45 missed)
clusters: 2016 for 2000 real people
clusters at 0.8, with the vetoes   precision 0.980  recall 0.951  (1348 right, 28 wrong, 70 missed)

CN-000512 and DH-80431: match weight +26.3 bits, probability 1.0000
```

Blocking produced the same 8,203 candidate pairs as in Part 7; the script asks Splink only for pairs with a match probability above 0.01 (`predict(threshold_match_probability=0.01)`), which leaves 1,889.

Nasrin's pair scores +26.3 bits here and +39.5 in Part 7. The two numbers are on different scales: Splink's **match weight** already includes the prior (about −11.7 bits, as in Part 7), and its birth-date levels weigh an exact date differently. Add Part 7's prior to its 39.5 and you get 27.8, close to Splink's 26.3. Both say "certainly the same person".

The first line is worth comparing with Part 7, where m came from hand-picked anchors:

| Field (exact agreement) | m from anchors, Part 7 | m from EM, Splink |
|---|---|---|
| first name | 0.906 | 0.917 |
| last name | 0.767 | 0.762 |
| birth date | 0.519 | 0.540 |
| sex | 0.998 | 0.993 |
| phone | 0.630 | 0.629 |
| national ID | 0.942 | 0.920 |
| village | 0.922 | 0.900 |

(Part 7's village level counts close spellings as agreement; Splink's exact level does not, which explains most of that row's gap.)

Two different methods, one with labels from a rule of thumb and one with none at all, land close to each other. When they disagree a lot, at least one of them is wrong, and that is worth knowing before trusting either.

The precision and recall lines show the same trade-off as Part 7's thresholds table, in probabilities instead of bits. After clustering at 0.8, Splink joins more pairs than the hand-built model and makes more false matches, because Part 7 applied vetoes and Splink knows nothing of them. The last cluster line adds them.

## Vetoes in Splink

Splink keeps each pair's comparison levels in its predictions, as columns named `gamma_<field>`; level 0 is "all other comparisons", the furthest apart. The vetoes are one SQL filter before clustering:

```python
con.execute(f"""create or replace table vetoed_pairs as select * from {pairs.physical_name}
    where gamma_dob <> 0 and gamma_sex <> 0 and gamma_nid <> 0""")
vetoed = db.register("vetoed_pairs")
clusters = linker.clustering.cluster_pairwise_predictions_at_threshold(vetoed, threshold_match_probability=0.8)
```

With the vetoes, Splink reaches the hand-built model's precision, with slightly lower recall. The library did not make the matching better. It made it faster, reproducible, and independent of anchors you had to choose.

## What Splink adds beyond this

Things the script does not use, but that a real linkage project would:

- **Term frequency adjustments.** Agreement on "Rakib" should count for more than agreement on "Md." or "Akter". Splink can weight each value by how common it is.
- **Charts.** With the optional `altair` package, Splink draws the model's weights, each pair's **waterfall** (how its score was built up, like Nasrin's in Part 7), and the distribution of scores.
- **Labelled pairs.** When people review pairs, their decisions can train m directly (`estimate_m_from_pairwise_labels`) and measure accuracy.
- **Scale.** The same settings run on Spark or Athena for hundreds of millions of records.

The [Splink documentation](https://moj-analytical-services.github.io/splink/) covers each, with worked examples.

## A model is not a service

Both linkages so far are batch jobs: read every record, write clusters, finish. An exchange needs something else. Records arrive one at a time, all day, and each must be matched as it arrives, against everyone already known. A registered person needs a lasting identifier that does not change when the batch is run again. Someone must be able to look at a doubtful pair and decide, and that decision must stick.

That is a **client registry**. [Part 9](../the-client-registry/) runs one, and brings this part's model back as the data steward's assistant.

## Things to try

1. Ask Splink for every candidate pair, with `threshold_match_probability=None` in the script's `predict()` call. How many pairs does it score? Undo the change with `git checkout linkage/with_splink.py` (from `examples/hie`).

   <details><summary>What you should see</summary>

   8203 pairs: exactly the candidates Part 7's blocking rules produced, because the rules are the same. The precision and recall lines do not change, since every threshold they test is above 0.01: the 6,314 extra pairs are ones Splink is sure are different people. Keeping them costs memory and time and tells you nothing, which is why the script filters at 0.01.

   </details>

2. Write the SQL that lists the pairs Splink joined at 0.8 that the birth-date veto would remove, with both records' names and birth dates. Run it on `pairs` (the predictions) joined twice to `records`.

   <details><summary>What you should see</summary>

   For example, added to the script after the predictions:

```python
rows = con.execute(f"""select l.local_id, l.first, l.last, l.dob, r.local_id, r.first, r.last, r.dob,
           round(p.match_probability, 3)
    from {pairs.physical_name} p
    join records l on l.record_id = p.record_id_l
    join records r on r.record_id = p.record_id_r
    where p.match_probability >= 0.8 and p.gamma_dob = 0
    order by p.match_probability desc""").fetchall()
```

(The `records` table holds the standardised fields, so the names are `first` and `last`, in lower case.) It finds 21 pairs. Most are the same person with a birth year a clerk got two years wrong, such as `('CN-178363', 'rakib', 'alam', '1999-01-03', 'DH-14952', 'rakib', 'alam', '2001-01-03', 1.0)`. Part 7 calls that pair within two years, because it compares the years; Splink measures the time between the dates, with a year of 365.25 days, so its "within two years" ends at 730.5 days, and 3 January 1999 to 3 January 2001 is 731 days, because 2000 had a 29 February. A few are the planted fathers and sons, such as `habibur akand`, born 1968 and 1999. That is the veto's trade-off in one list: it stops the fathers and sons, and costs the true pairs around them.

   </details>

3. Splink's EM gives a birth date's exact agreement an m of 0.540, while the national ID's is 0.920. What does that say about the district's birth dates?

   <details><summary>What you should see</summary>

   That only about half of the true pairs agree exactly on birth date: one or both registrations have an estimated date (1 January), a guessed year, or swapped day and month. National IDs, when both records have one, almost always agree. So a birth date that is close but not exact is common among true pairs, and the model gives the middle levels positive weight: one character different +6.36 bits, within a year +3.12, within two years +0.69 (in `out/linkage/splink_model.json`, each weight is log₂ of m over u). A birth date more than two years out is another matter: true pairs rarely have one (m 0.026), so it costs −5.17 bits, more than a disagreeing national ID (−3.64, m 0.080). Part 7's table says the same (−7.57 against −4.12).

   </details>

## Sources

- UK Ministry of Justice, [Splink documentation](https://moj-analytical-services.github.io/splink/), Splink 5.0.0 (released 28 September 2026), checked 24 December 2026.
- [DuckDB](https://duckdb.org/) 2.0.1, checked 24 December 2026.
- The guide's own runs of `examples/hie/linkage/with_splink.py`, 25 December 2026.

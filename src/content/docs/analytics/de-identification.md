---
title: "De-identification"
description: "Techniques for record-level data: keyed-hash pseudonyms and why a plain hash fails, date shifting, generalisation and suppression, removing free text, k-anonymity measured step by step and its limits, re-identification risk, and differential privacy in outline. Two extracts of the capstone cohort, one pseudonymised and one generalised."
sidebar:
  order: 9
  label: "9. De-identification"
---

Sometimes aggregates are not enough. A researcher needs one row per child to study the age at vaccination; an evaluation team needs to follow patients over time. **De-identification** is the set of techniques that reduce the chance that records can be linked back to the people in them, while keeping them useful.

Two words are worth keeping apart:

- **Pseudonymised** data has its direct identifiers replaced by codes, so that only someone holding extra information (a key or a lookup table) can link a record back. It is still personal data, and it can usually still be re-identified through its quasi-identifiers ([Part 8](../privacy-principles/#identifiers-quasi-identifiers-and-sensitive-attributes)).
- **De-identified** or **anonymised** data has been treated until the risk of identifying anyone is very small, by a standard you can state and measure. That is a judgement about risk in a context (who receives the data, and what else they know), not a property of any one technique.

This part builds the capstone's `deidentify.py`, which writes one extract of each kind for the children in November's MCV1 cohort: 570 rows.

```bash
python3 deidentify.py --demo-key
```

`--demo-key` uses a demonstration key published in the script: anyone can rebuild pseudonyms made with it, which is fine for synthetic data and never for real data. Without that flag, the script reads its key from the `ANALYTICS_PSEUDONYM_KEY` environment variable and stops if it is not set; it never falls back to the demonstration key on its own. For real data, generate a key once and keep it in a secrets manager or a file only the pipeline can read, not in your shell history:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

## Start with what you leave out

The safest identifier is the one you never extract. Neither extract contains a name, street address, telephone number, identity number, medical record number or note: the views never read them ([Part 3](../sql-on-fhir/), [Part 8](../privacy-principles/#minimisation)). Everything below deals with what remains: the patient id the pipeline needs for joins, and the quasi-identifiers the analysis needs.

## Keyed hashes: pseudonyms that cannot be rebuilt

Rows need a stable code so a researcher can tell one child from another, and so a second extract next year can be linked to the first. The obvious idea, replacing the id with its hash, does not work. A hash function is public and fast, so anyone who can list the possible ids can hash them all and look the released hashes up. Identifiers are often short numbers, which makes the list easy to write.

`snippets/hash_attack.py` shows how easy. Synthea gives its patients fake US social security numbers, all starting with 999; the script releases one as a plain SHA-256 hash, then tries every number from 999-00-0000 to 999-99-9999:

```text
$ python3 snippets/hash_attack.py
released plain hash: 8d0adcb17744d9d5 ...
plain hash reversed: 999-93-8227 after 938,228 guesses in 0.7 s
all 10^9 nine-digit numbers at that rate: about 13 minutes on one CPU core
keyed hash of the id:       524b10f38bc8b356 ...
attacker's hash, wrong key: 93208dafcdbe42b3 ...  (no match, so nothing to look up)
```

Your timings will differ, and the keyed hash changes on every run because the script makes a new random key each time. The search above is plain Python on one core; a graphics card is thousands of times faster. Adding a fixed “salt” string does not help if the salt travels with the code or leaks once.

The fix is a **keyed hash**: HMAC, defined in RFC 2104, mixes a secret key into the hash. Without the key nobody can compute the pseudonym of a known id, so there is nothing to look up. With it, the same id always gives the same pseudonym:

```python
def pseudonym(key: bytes, patient_id: str) -> str:
    return hmac.new(key, patient_id.encode(), hashlib.sha256).hexdigest()[:16]
```

Sixteen hex characters (64 bits) make a collision between two of a few million patients very unlikely; use more if you pseudonymise far more people.

The key is now the most sensitive thing in the pipeline:

- **Generate it randomly** (at least 32 bytes), never from a word or a project name.
- **Keep it apart from the data** and from the analysts: in a secrets manager or with a named custodian, read from the environment at run time, never in code or in the repository.
- **Choose its scope on purpose.** One key per project means two projects' extracts cannot be linked to each other, which is usually what you want. Reusing one key everywhere makes every extract linkable.
- **Know what losing it means.** Anyone with the key and the source ids can reverse every pseudonym ever made with it. Rotating the key protects new extracts, but changes every pseudonym, so plan linkage before you rotate.

## Date shifting

Dates are quasi-identifiers, and health analysis needs them: the age at vaccination, the time between diagnosis and treatment. **Date shifting** moves every date of one patient by the same random number of days, so intervals within a patient stay exact while the calendar dates no longer match any outside record exactly.

`deidentify.py` derives the shift from the key, so it is the same every run and only the key holder can reproduce it:

```python
def shift_days(key: bytes, patient_id: str) -> int:
    """A per-patient offset in days, from -15 to +15, that only the key holder can reproduce."""
    digest = hmac.new(key, b"date-shift:" + patient_id.encode(), hashlib.sha256).digest()
    return int.from_bytes(digest[:4], "big") % 31 - 15
```

The result is the pseudonymised extract:

```text
$ head -4 data/out/extract_pseudonymised.csv
pseudo_id,sex,birth_date,district,mcv1_given_on
0034e56b1d142d28,female,2025-04-30,Middlesex County,2026-07-08
006c2428945a0e8f,female,2025-02-27,Norfolk County,2026-05-07
009d0ee86eb8f0ef,male,2025-07-16,Norfolk County,2026-09-23
```

Know what shifting costs and what it does not protect:

- **Calendar analysis breaks.** Counts by week or month, seasonality, and events shared between patients (an outbreak, a campaign day) all blur, because each patient moves differently. A birth date near the end of a month can move into the next month, or the next year.
- **A window is still a clue.** Someone who knows a child's true birth date knows the shifted date lies within 15 days of it. That narrows the search a lot. The window is a parameter, not part of the method (`--shift-days`): research data sets commonly shift by up to a year, which hides more and breaks more calendar analysis. For a cohort of children aged one to two, a year-wide window would blur the age band itself, which is why this one is narrow.
- **Intervals are exact, so they are keys too.** Shifting keeps the age at vaccination exactly. Someone who knows both a child's birth date and vaccination date can look for a row with the same interval, which narrows the search further.
- **It is still a date.** HIPAA's Safe Harbor method removes all elements of dates except the year, so shifted dates on their own do not meet it ([Part 8](../privacy-principles/#hipaa-united-states)).

How much does shifting protect? The script measures it two ways:

```text
Pseudonymised extract: 570 rows, data/out/extract_pseudonymised.csv
  unique on true (sex, birth date, district):              505 (89%)
  singled out, knowing true sex, birth date and district:  74 (13%)  (median 3 candidate rows)
  singled out, knowing the vaccination date too:           90 (16%)
```

These two counts depend on the key, because the key decides each child's shift: run it with a key of your own and you get slightly different numbers (with `--demo-key` you get the ones above). The 89% does not change, because it is measured on true dates. To run with your own key without typing it on the command line, read it from a file only you can read, for that one command: `ANALYTICS_PSEUDONYM_KEY="$(cat ~/.secrets/analytics-key)" python3 deidentify.py`.

Without shifting, 89% of the children would be the only one with their sex, birth date and district: anyone who knew those three things would find them. With shifting, someone who knows them finds a single matching row for 74 children (13%), and a short list of two to five rows for most of the others. Knowing the vaccination date too, and matching the exact interval, singles out 90.

So shifting helps a lot, and it is not enough. Someone who knows a child well can often narrow the extract to a handful of rows, and sometimes to one; and a short list of rows can reveal a lot if they agree (all vaccinated, say). This extract is personal data, fit only for a named researcher, under an agreement, in a controlled setting ([Part 8](../privacy-principles/#governance)).

## Generalisation and suppression

To share more widely, reduce the detail of the quasi-identifiers themselves:

- **Generalisation** replaces a value with a broader one: a birth date with a month, quarter or year; a village with a district or region; an age with a five-year band; a rare diagnosis with its part.
- **Suppression** removes what generalisation cannot protect: a whole column, or the few rows that stay unusual (**local suppression**).

The second extract, for wider sharing, has no dates and no pseudonyms. The script first measures how far generalising birth date and place gets, step by step, on the true birth dates; the outcome, the age at vaccination, is computed from the true dates before anything is dropped.

## k-anonymity

A table is **k-anonymous** if every combination of quasi-identifiers that appears in it appears at least *k* times. Each group of identical rows is an **equivalence class**; if the smallest has *k* rows, anyone who knows a person's quasi-identifiers can narrow them down to no fewer than *k* rows. The capstone uses *k* = 5.

```text
Generalised extract: k-anonymity with place, 570 rows (K = 5), true birth dates
  quasi-identifiers               groups  smallest  rows in groups < K
  sex, birth month, district         226         1          384 (67%)
  sex, birth quarter, district       109         1          155 (27%)
  sex, birth year, district           43         1           37 (6%)
  sex, birth year, region             16         2           14 (2%)
```

Read the table from the top. Birth month and district leave two in three children in groups smaller than five. Each coarsening helps, but even birth year and one of four regions leave 14 children in groups of two or three. All 14 were born in 2024: the cohort is children aged 12 to 23 months at the end of November 2026, so only those born in December 2024 fall in it (41 of 570), and outside the largest region they are spread thin. Leaving those 14 rows out would reach *k* = 5.

The four regions group the state's fourteen counties: *West* (Berkshire, Franklin, Hampshire, Hampden), *South-east* (Barnstable, Dukes, Nantucket, Plymouth, Bristol), *Central* (Worcester) and *Metro and north-east* (the other four: Essex, Middlesex, Norfolk, Suffolk).

The measurement is a single query, worth keeping in every pipeline that releases records. In general form, for a table `gen` with the quasi-identifiers `sex`, `birth_period` and `area`:

```sql
WITH classes AS (SELECT sex, birth_period, area, count(*) AS k FROM gen GROUP BY ALL)
SELECT min(k), count(*), sum(k) FILTER (WHERE k < 5), sum(k) FROM classes;
```

### Why the released extract has no place

The capstone does not release place at all, even by region, because the district tables of [Part 10](../releasing-aggregates/) are published too. Each row of the extract is one child, so counting rows by region gives each region's children and vaccinated children. Subtract the region's visible districts in the published table and its hidden districts come back. `snippets/extract_vs_table.py` does it:

```text
$ python3 snippets/extract_vs_table.py
Metro and north-east: extract 257/305, visible districts 201/245
  -> Suffolk = 56/60 vaccinated, 4 not
...
```

Suffolk is the district the table hides because 4 children are unvaccinated: a k-anonymous extract and a suppressed table, each checked on its own, give it back together. Releases have to be checked together.

### Without place: k, and l

Without place, the script looks for the most detailed version that passes two tests, measured on **every released column**, not only the ones called quasi-identifiers. The outcome, the age at MCV1, is released in bands (9 to 14 months, 15 to 23 months, not yet vaccinated; only the first and last occur here, since Synthea gives the dose at 12 to 14 months), because exact months would put the few children vaccinated at 12 or 13 months in groups of two and three.

```text
Without place (outcome column: age at MCV1 in bands, or not yet vaccinated)
  quasi-identifiers               k (QIs)  k (all columns)    l
  sex, birth year                      18               18    1  fails
  sex                                 271               42    2  passes

Released with sex and the outcome column, 570 rows: data/out/publish/extract_generalised.csv
```

Sex and birth year pass *k*: the smallest group has 18 children. But it fails the second test, **l-diversity** (in its simplest form, *distinct* l-diversity): each group of children who share their quasi-identifiers should have at least *l* different outcomes (here *l* = 2). The girls born in 2024, and the boys, were all vaccinated, so knowing a child was born in December 2024 tells you they were vaccinated, whichever row is theirs. Only sex alone passes. Note what distinct l-diversity does not measure: proportions. A group of 42 children with 41 vaccinated and one not passes with *l* = 2, yet tells you a child in it was almost certainly vaccinated. t-closeness, below, looks at proportions.

Look at what is left: sex and an outcome band, which is a table of four counts written out as 570 rows. For this cohort, a record-level file fit for wider sharing carries almost nothing an aggregate table does not. That is the usual trade: a small population, or many quasi-identifiers, leaves you choosing between detail and safety. The honest choices are to release less detail, keep the detailed data in a controlled setting and bring the analyst to it, or release aggregates instead ([Part 10](../releasing-aggregates/)).

### What k-anonymity does not protect

k-anonymity limits **identity disclosure** (which row is this person?) but not everything:

- **Attribute disclosure.** If all the children in a group share an outcome, knowing a child is in the group tells you their outcome, without knowing which row is theirs, as with the children born in 2024 above. l-diversity guards against the simplest case; related measures such as t-closeness compare each group's distribution with the whole table's.
- **Choice of quasi-identifiers.** k is measured only over the columns you call quasi-identifiers. Leave one out (the age at vaccination could be one, for someone who knows when a child was vaccinated) and the guarantee does not cover it. Measuring the smallest group over every released column, as the capstone does, is the safe habit.
- **Several releases.** Two k-anonymous releases of overlapping data, generalised differently, can be combined to narrow groups below *k*.
- **High-dimensional data.** With many attributes, such as long sequences of visits or diagnoses, nearly everyone is unique, and generalising enough to reach *k* destroys the data.

## Free text

Clinical notes, comments and free-text fields are the hardest data to de-identify. They contain names of patients, relatives and staff, places, dates, rare events and descriptions that no pattern can catch reliably. Automated tools that find and remove identifiers in text exist, and help, but none catches everything.

The safe default for analytics is the one the capstone follows: **leave free text out**. If a field matters, code it at source (a reason for not vaccinating as a coded value rather than a comment), or extract the structured fact you need (“mentions a fall”) in a controlled setting and release only that.

Medical images have the same problem in another form: names and dates can be burned into the pixels, and a head scan can be rendered as a face. The [DICOM guide's de-identification part](../../dicom/de-identification/) applies this part's keyed pseudonyms and date shifting to imaging, and shows where the pixels need separate handling.

## Re-identification risk

The tests above are rules of thumb. A fuller assessment asks who might try to re-identify people, what they already know, and what else is available to link to:

- **Prosecutor**: someone who knows a specific person is in the data, such as a neighbour or a relative. The smallest group size matters most.
- **Journalist**: someone who wants to identify anyone at all, to show it can be done, and does not know whether a given person is in the data. So the risk is measured against the whole population the data came from, not just the sample: a record that is unique in the extract matters only if it is also rare in the population. Unusual records matter most.
- **Marketer**: someone who wants to match as many records as possible to an outside list. The average group size matters most.

Formal guidance builds on this. NIST SP 800-188 (2023) describes de-identification for government datasets, including setting a risk threshold, a disclosure review board, and testing by attempted re-identification. HIPAA's Expert Determination method asks a qualified person to document that the risk is very small for the anticipated recipients ([Part 8](../privacy-principles/#hipaa-united-states)). Both treat de-identification as a decision about a specific release, reviewed and recorded, not a one-off script.

Two more options are worth knowing:

- **Synthetic data** generated to mimic real data, as Synthea's does here. A model trained on real records can still leak them, so synthetic data from real data needs its own risk assessment.
- **Controlled access** instead of release: the data stays in a trusted research environment, analysts work inside it, and only checked outputs leave ([Part 8](../privacy-principles/#the-five-safes)).

## Differential privacy, in outline

The techniques so far protect against the attacks someone thought of. **Differential privacy** gives a mathematical guarantee instead: the published result changes very little whether or not any single person's data was included, so it reveals little about any one person, whatever the attacker already knows.

It works by adding calibrated random noise to results. For a count, one person changes the answer by at most 1 (the **sensitivity**), and the **Laplace mechanism** adds noise with scale 1/ε. The parameter **ε** (epsilon) is the **privacy budget**: smaller means more noise and more privacy. Budgets add up: each release spends some, so a dataset can only answer a limited number of questions.

`snippets/dp_demo.py` adds Laplace noise to November's MCV1 counts at two budgets. Each child is in one district, so a noisy count for every district costs ε in total; numerator and denominator are two releases, so 2ε for the table:

```text
$ python3 snippets/dp_demo.py
epsilon = 1.0 per count (noise scale 1), table total 2
  district                  true     noisy  true %  noisy %
  Barnstable County        23/28     22/27    82.1     81.5
  ...
  Hampden County           37/46     38/40    80.4     95.0
  Middlesex County       101/129   101/130    78.3     77.7
  ...

epsilon = 0.1 per count (noise scale 10), table total 0.2
  district                  true     noisy  true %  noisy %
  ...
  Middlesex County       101/129    82/125    78.3     65.6
  Suffolk County           56/60     28/76    93.3     36.8
  ...
```

Three lessons sit in that output. Noise of a few units barely moves a large district, but swamps a small one: differential privacy, like every other technique here, struggles with small numbers. Noisy counts can be inconsistent (a numerator larger than its denominator), so real systems post-process them, which needs care. And at a strong budget the percentages are useless at district level.

The US Census Bureau used differential privacy for the 2020 census, replacing the record swapping it had used since 1990: one of the largest uses so far, and the debate that followed about accuracy for small areas shows the trade-off at scale. For health data it is used mostly for published statistics and query systems, rarely for record-level extracts.

The demo is for understanding only: its noise comes from Python's `random` module, and textbook floating-point implementations of the Laplace mechanism are known to leak (Mironov, 2012). For real releases use a vetted library such as OpenDP (MIT licence, Rust with Python and R bindings), and get help choosing ε.

One point matters for any series of releases: each release spends privacy budget. The capstone publishes the same district indicator every month, and the same child is in twelve consecutive months, so a monthly differentially private series spends ε twelve times for that child, and the total, not the monthly ε, is the protection. Mechanisms with a second parameter, (ε, δ)-differential privacy, allow a small probability δ of a larger leak in exchange for less noise; the libraries support both.

## Tools for real releases

The capstone builds everything by hand, so you can see each step. For real releases, use tools that have been tested by others:

- **ARX** (open source, Apache 2.0) applies generalisation and suppression to reach k-anonymity, l-diversity and t-closeness, and measures re-identification risk under the prosecutor, journalist and marketer models.
- **sdcMicro** (an R package, GPL) does the same for statistical agencies' micro-data, with risk measures and perturbation methods; its companion **sdcTable** protects tables.
- **FHIR-native tools**, such as Microsoft's open-source *Tools for Health Data Anonymization* (MIT), apply a configured policy (remove, generalise, shift dates, keyed hashes) to FHIR resources directly, before they reach the analytics layer.

**Linking without sharing identifiers.** Keyed pseudonyms let one organisation link its own records. Linking two organisations' data without either seeing the other's identifiers needs more: a **trusted third party** who receives identifiers from both, links them, and returns only pseudonymous link keys; or **privacy-preserving record linkage**, in which each side encodes names and dates (for example as Bloom filters) and the encodings are compared instead of the identifiers. Both build on the matching methods of the [HIE guide's record linkage parts](../../hie/record-linkage-by-hand/).

## What the capstone releases, and to whom

| Output | Rows | Contents | Fit for |
|---|---|---|---|
| `out/extract_pseudonymised.csv` | 570 | keyed pseudonym, sex, shifted birth and vaccination dates, district | a named researcher under an agreement, in a controlled setting |
| `out/publish/extract_generalised.csv` | 570 | sex and age at MCV1 in bands; smallest group 42 over all columns; two outcomes in each group | wider sharing, after review |
| `out/publish/release_*.csv` | 165 per indicator (154 district-months and 11 state totals) | counts by district and month, suppressed | publication ([Part 10](../releasing-aggregates/)) |

Only the files in `data/out/publish/` are meant to leave the controlled setting. Everything else in `data/out/` is for the pipeline and the people who run it.

Each is a different balance of detail and risk. None is safe in every context, and none should leave without the governance around it. A model trained on an extract is a release too: [Part 16](../machine-learning/#8-what-a-model-remembers) shows a model giving away who was in its training data.

## Things to try

1. Run the de-identification with a wider shift window: `python3 deidentify.py --demo-key --shift-days 180`. Compare the "singled out" lines with the default run. Run `python3 deidentify.py --demo-key` again afterwards, so the outputs match `expected/` again.

   <details><summary>What you should see</summary>

   Knowing a child's true sex, birth date and district now singles out 3 rows (1%) instead of 74 (13%), with a median of 19 candidate rows instead of 3; knowing the vaccination date too singles out 18 (3%) instead of 90 (16%). A wider window hides more, and costs more: every date is now up to six months wrong, which is too much for a child's age in months. The 89% unique on true values does not change, because it describes the people, not the release.

   </details>

2. Run `python3 snippets/hash_attack.py`. How long did it take to reverse the plain hash?

   <details><summary>What you should see</summary>

   Under a second, after 938,228 guesses, on a single core (the time varies by machine). The keyed hash cannot be reversed this way without the key. That is the whole case for HMAC over a plain hash of an identifier.

   </details>

## Sources

- Krawczyk H, Bellare M, Canetti R. *HMAC: Keyed-Hashing for Message Authentication*. RFC 2104, 1997 ([rfc-editor.org](https://www.rfc-editor.org/rfc/rfc2104)).
- Sweeney L. k-anonymity: a model for protecting privacy. *International Journal of Uncertainty, Fuzziness and Knowledge-Based Systems* 2002;10(5):557–570. doi:10.1142/S0218488502001648.
- Machanavajjhala A, Kifer D, Gehrke J, Venkitasubramaniam M. l-diversity: privacy beyond k-anonymity. *ACM Transactions on Knowledge Discovery from Data* 2007;1(1):3. doi:10.1145/1217299.1217302.
- Garfinkel S, Guttman B, Near J, Dajani AN, Singer P. *De-Identifying Government Datasets: Techniques and Governance*. NIST SP 800-188, September 2023 ([doi.org](https://doi.org/10.6028/NIST.SP.800-188)).
- US Department of Health and Human Services. *Guidance Regarding Methods for De-identification of Protected Health Information in Accordance with the HIPAA Privacy Rule* ([hhs.gov](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)).
- Dwork C, McSherry F, Nissim K, Smith A. Calibrating noise to sensitivity in private data analysis. *Theory of Cryptography Conference* 2006, LNCS 3876:265–284. doi:10.1007/11681878_14.
- Mironov I. On significance of the least significant bits for differential privacy. *ACM CCS* 2012:650–661. doi:10.1145/2382196.2382264.
- OpenDP Library ([docs.opendp.org](https://docs.opendp.org); [github.com/opendp/opendp](https://github.com/opendp/opendp)).
- US Census Bureau. *Disclosure Avoidance and the 2020 Census: How the TopDown Algorithm Works*. C2020BR-04, 2023 ([census.gov](https://www.census.gov/library/publications/2023/decennial/c2020br-04.html)); Abowd JM, et al. The 2020 Census Disclosure Avoidance System TopDown Algorithm. *Harvard Data Science Review* 2022, special issue 2. doi:10.1162/99608f92.529e3cb9.
- Synthea, `geography` and patient modules, v4.0.0 ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)).

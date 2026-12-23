---
title: "Patient identity"
description: "Why knowing who a patient is is the hardest job in an exchange: no shared identifier, names written many ways, wrong birth dates. The two kinds of mistake, the district's synthetic records, and how to measure a match."
sidebar:
  order: 6
  label: "6. Patient identity"
---

Everything an exchange does depends on one question: which records belong to the same person? If the answer is wrong, a shared record shows one patient's allergies on another's chart, or shows half of a patient's history and none of the rest. This part sets out why the question is hard, and the data the next three parts answer it on.

## Why there is no simple answer

The obvious fix is one identifier for everyone. Many countries have a national ID, and the Northbrook records carry one when the patient gave it. But:

- **Not everyone has one.** Children rarely do. Adults may never have registered, or lost the card.
- **Not every facility records it.** A clinic in a hurry takes a name and a phone number. In the Northbrook data, the hospital records the national ID for most patients who have one; Riverside Clinic, for half.
- **It is typed by hand.** A digit wrong, and the ID points at someone else, or at no one.
- **Its use may be restricted.** Some countries limit using the national ID in health records, or forbid it.

So an exchange matches people on what their records say about them, and records say it badly. In the Northbrook district, as in much of South Asia:

- **Names are romanised from another script.** নাসরিন is Nasrin, Nasreen or Nasrin; আক্তার is Akter, Akhter, Aktar or Akhtar. Each clerk writes what they hear.
- **Honorifics sit in the name.** "Md." (Mohammad) comes before many men's names, and is written Md., Mohd., Mohammad, Mohammed or Muhammad, or left out.
- **There may be no family name.** Many people have a personal name and no surname in the European sense. Women's second names, such as Akter, Begum and Khatun, are not family names and may change. Some systems have one box for the whole name.
- **Birth dates are often estimates.** Only the year is known, so the clerk writes 1 January. An age is guessed and turned into a year. Day and month are swapped.
- **Phones are shared and change.** A family has one phone; numbers change when people switch providers.

None of this is unusual. Every country has its own version: hyphenated surnames, names that change on marriage, transliteration from Arabic or Cyrillic, people with no recorded birth date.

## Two kinds of mistake

Matching can go wrong in two directions:

| Mistake | What it means | What it causes |
|---|---|---|
| **False match** | two different people's records joined | one person's results on another's chart; a privacy breach; a treatment decision based on someone else |
| **Missed match** | one person's records left apart | a fragmented record: the hospital does not see the clinic's medicines; tests repeated |

Both are harmful, but a false match is usually worse: wrong information is more dangerous than missing information, and much harder to undo once other records have been attached to the merged person. So identity systems usually join records automatically only when they are very sure, and send the doubtful cases to a person.

## Two ways to match

**Deterministic matching** uses rules: "the same national ID", or "the same name, birth date and sex". Rules are easy to explain, and they miss everything that is written differently: Nasrin and Nasreen.

**Probabilistic matching** weighs the evidence. Agreement on a rare name is strong evidence; agreement on "female" is weak. A birth date one day out counts for less than an exact one, but not nothing. Each pair of records gets a score, and a threshold turns scores into decisions. [Part 7](../record-linkage-by-hand/) builds this from first principles.

Most real client registries combine both: rules for the clear cases, scores for the rest, and a person for whatever is left.

## The Northbrook registrations

`data/generate.py` made the district's 2,000 imaginary people and every registration the three facilities hold. Each registration was "typed" with the mistakes above, at realistic rates. The registrations are in `data/out/records.csv`:

| record_id | facility | local_id | given | family | sex | birth_date | phone | national_id | village |
|---|---|---|---|---|---|---|---|---|---|
| R00111 | RIVERSIDE | CN-000512 | Nasrin | Akter | F | 1994-03-12 | 01712345678 | | Kalibari |
| R03001 | NORTHBROOK-DH | DH-80431 | Nasreen | Akhter | F | 1994-03-12 | 01712345678 | 9301457726 | Kalibari |

Those two are Nasrin. Have a first look at the rest:

```bash
python3 data/explore.py
```

```text
3177 registrations
with a national ID    1152
with a phone number   2855
no family name         318  (the whole name in one box)
born on 1 January      283
spellings of Akter   {'Akter': 108, 'Akhter': 14, 'Aktar': 12, 'Akhtar': 9}

from truth.csv: 2000 people; registrations per person {1: 1056, 2: 719, 3: 217, 4: 8}
people registered twice at the same facility: 82
pairs of registrations that are the same person: 1418 (out of 5,045,076 pairs)
```

Only about a third of the registrations carry a national ID. About one in ten has the whole name in the given-name field. Most people are registered once, but 944 people have two or more registrations, at different facilities or, for 82 of them, at the same one after losing a card.

## Hard cases, on purpose

The generator also plants pairs of **different** people who look alike, because these are what make matching dangerous:

| Hard case | How many pairs | What looks the same | What differs |
|---|---|---|---|
| **Twins** | 15 | family name, birth date, village, phone | given name, sometimes sex |
| **Fathers and sons** | 10 | full name (sons named after their fathers), village, phone | birth year, 22 to 32 years apart |
| **Namesakes** | 20 | full name, birth year | birth day, village |

And Nasrin has a namesake of her own: another Nasrin Akter, two years younger, from Shibpur. A rule that matches on name alone joins them.

Here is one father and son. Both are Selim Haque of Boro Bazar (some clerks wrote Hoque, and one wrote the village Bara Bazar), and they share a phone:

| local_id | given | family | birth_date | phone | national_id | village |
|---|---|---|---|---|---|---|
| CN-594361 | Selim | Haque | 2002-07-27 | …61249 | 9915678705 | Boro Bazar |
| DH-56813 | Selim | Hoque | 2004-07-27 | …44843 | | Boro Bazar |
| SG-96281 | Muhammad Selim | Haque | 2004-07-27 | …44843 | | Bara Bazar |
| CN-317907 | Selim | Haque | 1980-01-25 | …44843 | | Boro Bazar |

The first three are the son (two clerks got his birth year wrong); the last is the father. Everything agrees except the birth year. Keep these two in mind: they come back in Parts [7](../record-linkage-by-hand/) and [9](../the-client-registry/).

## Measuring a match

Because the people are synthetic, `data/out/truth.csv` says which person each registration belongs to. No real project has such a file; it exists here so that every method in the next parts can be measured. The matching code never reads it.

Matching is measured on **pairs** of registrations:

- **Precision**: of the pairs a method joined, how many are really the same person? Low precision means false matches.
- **Recall**: of the pairs that are really the same person, how many did the method join? Low recall means missed matches.

Of the 5,045,076 possible pairs of registrations, 1,418 are the same person. A method that joins nothing has perfect precision and zero recall; one that joins everything has perfect recall and almost zero precision. Every real method trades one against the other, and the threshold is where you choose.

Without a truth file, projects measure the same things by **clerical review**: people look at a random sample of joined pairs (to estimate precision) and a sample of near misses (to estimate what was missed), and record their decisions. Those reviewed pairs are also the best data for tuning the method. [Part 9](../the-client-registry/) shows where that review happens in a running registry.

[Part 7](../record-linkage-by-hand/) starts matching.

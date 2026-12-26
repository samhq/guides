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
- **Not every facility records it.** A clinic in a hurry takes a name and a phone number. In the Northbrook data, the hospital records the national ID for almost everyone who has one; Riverside Clinic, for about two in three.
- **It is typed by hand.** A digit wrong, and the ID points at someone else, or at no one.
- **Its use may be restricted.** Some countries limit using the national ID in health records, or forbid it.

So an exchange matches people on what their records say about them, and records say it badly. In the Northbrook district, as in much of South Asia:

- **Names are romanised from another script.** নাসরিন is Nasrin, Nasreen or Nasrine; আক্তার is Akter, Akhter, Aktar or Akhtar. Each clerk writes what they hear.
- **Name prefixes sit in the name.** "Md." (Mohammad) comes before many men's names, and is written Md., Mohd., Mohammad, Mohammed or Muhammad, or left out. It is part of the legal name, often on the identity card, but it tells you little about which man this is.
- **There may be no family name.** Many people have a personal name and no surname in the European sense. Women's second names, such as Akter, Begum and Khatun, are not family names and may change. Some systems have one box for the whole name.
- **Birth dates are often estimates.** Only the year is known, so the clerk writes 1 January. An age is guessed and turned into a year. Day and month are swapped.
- **Phones are shared and change.** A family has one phone; numbers change when people switch providers.

None of this is unusual. Every country has its own version: hyphenated surnames, names that change on marriage, transliteration from Arabic or Cyrillic, people with no recorded birth date. The analytics guide meets the same problem from the other side, when it joins records for analysis ([why health data is hard](../../analytics/why-health-data-is-hard/)).

## Other ways to know who someone is

Matching on names and dates is what most exchanges do, but it is not the only way, and each alternative fails in its own way:

- **A health ID card**, with a number and often a QR code or barcode, issued at first registration and shown at every visit. It removes most typing, until the card is lost, left at home, or shared within a family; the clerk then registers the patient again under a new number, and matching is needed after all.
- **Biometrics**: fingerprints, iris or face. They need no card, but they need devices at every desk, and they fail people: worn fingerprints among manual workers and older people, injuries, poor lighting and cameras. A leaked fingerprint cannot be changed like a number, so biometric templates need stronger protection than anything else in the registry, and in many countries specific legal grounds and consent. They are best used as one more field to match on, not as the only key.
- **Newborns** have no name for days or weeks. They are usually registered under the mother ("Baby of Nasrin Akter", with her identifiers as a link), and the record is updated, or a new one linked, when the child is named. A registry that matches on names alone splits most children's first months from the rest of their lives.
- **Unidentified patients**, brought in unconscious, get a temporary identity ("Unknown male, about 40") so that care and results can be recorded at once. When the person is identified, that record has to be linked to their real one, by a person, not automatically: a temporary record matches nobody well.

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

The first three are the son (one clerk got his birth year wrong: he was born in 2004); the last is the father. Everything agrees except the birth year. Keep these two in mind: they come back in Parts [7](../record-linkage-by-hand/) and [9](../the-client-registry/).

## Measuring a match

Because the people are synthetic, `data/out/truth.csv` says which person each registration belongs to. No real project has such a file; it exists here so that every method in the next parts can be measured. The matching code never reads it.

Matching is measured on **pairs** of registrations:

- **Precision**: of the pairs a method joined, how many are really the same person? Low precision means false matches.
- **Recall**: of the pairs that are really the same person, how many did the method join? Low recall means missed matches.

Of the 5,045,076 possible pairs of registrations, 1,418 are the same person. A method that joins nothing has perfect precision and zero recall; one that joins everything has perfect recall and almost zero precision. Every real method trades one against the other, and the threshold is where you choose.

Without a truth file, projects measure the same things by **clerical review**: people look at a random sample of joined pairs (to estimate precision) and a sample of near misses (to estimate what was missed), and record their decisions. Those reviewed pairs are also the best data for tuning the method. [Part 9](../the-client-registry/) shows where that review happens in a running registry.

[Part 7](../record-linkage-by-hand/) starts matching.

## Things to try

1. Write a few lines of Python that read `data/out/records.csv` and print, for each facility, how many of its registrations carry a national ID, and what share that is.

   <details><summary>What you should see</summary>

   ```text
   RIVERSIDE       357 of 1264  28%
   NORTHBROOK-DH   508 of 1087  47%
   SOUTHFIELD-GH   287 of  826  35%
   ```

   Lower than "almost everyone" and "two in three" above, because those figures count only the people who have a national ID at all. Many people in the district have none, so a share of all registrations mixes "not recorded" with "does not exist". To get the figures in the text, keep only registrations of people who have a national ID on any of their records (use `truth.csv` to find a registration's person).

   </details>

2. Find every registration of a Nasrin or Nasreen Akter or Akhter in `records.csv`. Which ones are Nasrin, and what tells her namesake apart?

   <details><summary>What you should see</summary>

   Seven rows, but a search on the given and family name columns finds six: DH-31488 has the whole name, "Nasrin Akter", in the given-name box and nothing in the family-name box, as clerks sometimes type it. Nasrin is CN-000512 and DH-80431 (born 1994-03-12, Kalibari, phone 01712345678). Her namesake is CN-764355 and SG-59396: Nasrin Akter and Nasreen Akter, born 1996-07-02, from Shibpur, with another phone. Name alone joins all four; birth date, village and phone separate them. The other three rows are two more women. CN-712692 is Nasrin Akhter, born 1969-04-15. CN-891851 (Nasreen Akter, born 1975-01-01) and DH-31488 (born 1975-04-10) are one woman, P00586 in `truth.csv`: the same phone, from Dighirpar, with an estimated birth date (1 January) at Riverside.

   </details>

3. A clinic suggests matching on phone number alone: "same phone, same person". Count the pairs of registrations that share a phone number, and how many of them are different people.

   <details><summary>What you should see</summary>

   758 pairs share a phone number, and 23 of them are two different people: twins, fathers and sons, families sharing a phone. A precision of about 0.97 sounds good, but those 23 false matches would put one person's results on another's chart, and the rule misses everyone who changed number or gave none (322 registrations have no phone). Phone is strong evidence, not proof, which is how [Part 7](../record-linkage-by-hand/) uses it.

   </details>

4. Look for birth dates that cannot be right: after 1 December 2026, the day the generator treats as today.

   <details><summary>What you should see</summary>

   Three: DH-75523 (2027-06-15), CN-140632 (2027-12-01) and CN-635808 (2027-08-28), all young children whose birth year a clerk typed one or two years too late. Matching treats them like any other wrong year. A registration desk, or the mediator, should refuse a birth date in the future outright: the cheapest data-quality rule there is.

   </details>

## Sources

- The district's synthetic data: `examples/hie/data/generate.py` (seed fixed), run 25 December 2026.
- Fellegi, I. P. and Sunter, A. B., "A Theory for Record Linkage", *Journal of the American Statistical Association* 64 (1969), 1183–1210, for the two kinds of mistake and probabilistic matching.

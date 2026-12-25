---
title: "Releasing aggregates"
description: "Publishing indicator tables without exposing patients: small-cell suppression on both the count and its complement, consistent suppression across periods, secondary suppression when totals let hidden cells be worked out, why rounding next to exact percentages fails, differencing across filters, periods, geographies and extracts, and dashboard pitfalls."
sidebar:
  order: 10
  label: "10. Releasing aggregates"
---

Aggregates feel safe: no names, no rows, just counts. But a count of 1 is a person, and a percentage of 100 is a statement about every person in a group. If a district has three children aged 12 to 23 months and the table says 0% are vaccinated, everyone in that village who knows the three families knows their vaccination status.

**Statistical disclosure control** is the set of rules that stop published tables revealing individuals. This part builds the capstone's `release.py`, which turns the indicator tables built in [Part 4](../modelling/#indicators-counts-by-place-and-period) into tables meant for publication, and shows the ways such tables still leak, including three leaks that earlier versions of the capstone itself had.

```bash
python3 release.py
```

```text
mcv1: 8 of 14 districts hidden all year (Barnstable, Berkshire, Dukes, Franklin, Hampden, Hampshire, Nantucket, Suffolk)
  88 of 154 district-months hidden: 56 failed the threshold, 32 hidden for consistency -> data/out/publish/release_mcv1.csv
hypertension: 5 of 14 districts hidden all year (Berkshire, Dukes, Franklin, Hampden, Nantucket)
  55 of 154 district-months hidden: 48 failed the threshold, 7 hidden for consistency -> data/out/publish/release_hypertension.csv
naive rounded table, a bad example for Part 10 (not for publication) -> data/out/bad_example_rounded_mcv1.csv
```

The files meant to leave the controlled setting go to `data/out/publish/`, and nothing else does. The deliberately bad example stays outside it, under a name nobody will mistake for a release.

## What a small number reveals

A table of counts can disclose in three ways:

- **Identity**: a count of 1 or 2 points to individuals, especially combined with what people know locally.
- **Attributes**: if all, or none, of a group have a characteristic, everyone known to be in the group has, or lacks, it. That needs no small count: 60 of 60 vaccinated reveals all 60.
- **By derivation**: a hidden number can often be worked out from the numbers that are shown, in the same table, in last month's table, or in another release.

The first two are handled by **primary suppression**; the third needs everything else in this part.

## Primary suppression

`release.py` fails a district-month if fewer than five people are in the numerator **or** fewer than five are not. The second half catches the attribute disclosure above: 56 of 60 children vaccinated means 4 were not, and in a small community those 4 may be known.

```python
THRESHOLD = 5

def fails(numerator, denominator):
    """True if a count, or what it leaves out, is too small to publish."""
    return numerator < THRESHOLD or denominator - numerator < THRESHOLD
```

A hidden cell shows nothing at all, not even the percentage, because the percentage and the denominator together give the numerator back.

There is no universal threshold. Five is common in public health reporting; the US Centers for Medicare & Medicaid Services (CMS) requires researchers using its data to show no cell from 1 to 10, while allowing 0, and forbids any cell from which a value of 1 to 10 could be derived. Other organisations use 3, 10 or 20, sometimes higher for sensitive conditions such as HIV or mental health. Take the threshold from your data sharing agreement or your organisation's disclosure policy, write it down, and apply it everywhere.

Over the year, 56 of 154 MCV1 district-months fail. Dukes, Franklin and Nantucket fail every month because they are small (one, six and one children in November); Berkshire fails in 10 months and Hampshire in 9, because so few children there are unvaccinated; Barnstable fails twice, Hampden and Suffolk once each. Suffolk, in November, has 60 children, but 56 are vaccinated: the 4 who are not trigger the complement rule.

## Consistent suppression: the same districts every month

An earlier version of `release.py` hid each district only in the months it needed hiding. Its hypertension table showed Hampshire with 12 of 20 adults controlled in August, then hid Hampshire, as a secondary cell protecting smaller districts, in September, October and November (and in May). A reader can do this:

```text
November, hidden districts together (state total minus visible districts):   25 / 37
Hampshire in August (published), assumed unchanged:                        - 12 / 20
The other hidden districts in November:                                       13 / 17
```

That is “4 adults not controlled, across four small districts”: the exact true value, and a group below the threshold. The same trick recovered 4 of the 6 cells that version hid this way exactly, and the other 2 to within one. Counts like these change little from month to month, so a cell hidden in one month and shown in the next is barely hidden at all. Hiding only in some months also tells the reader something by itself: a district that disappears has just failed the threshold, or is protecting one that has.

The fix is **consistent suppression**: a district that fails in any month is hidden in every month.

```python
primary = {key for key, (n, d) in cells.items() if fails(n, d)}
hidden = {district for _, district in primary}
```

Consistent suppression still reveals something: a large district hidden all year, such as Suffolk, must have failed in at least one month, though not which month or by how much. The price is visible in the output: for MCV1, 32 district-months that pass the threshold are hidden anyway, and 8 of 14 districts are hidden all year. November now reads:

```text
release_mcv1.csv, November 2026:
  Barnstable County         suppressed  suppressed  suppressed
  Berkshire County          suppressed  suppressed  suppressed
  Bristol County                    33          42        78.6
  Dukes County              suppressed  suppressed  suppressed
  Essex County                      54          65        83.1
  Franklin County           suppressed  suppressed  suppressed
  Hampden County            suppressed  suppressed  suppressed
  Hampshire County          suppressed  suppressed  suppressed
  Middlesex County                 101         129        78.3
  Nantucket County          suppressed  suppressed  suppressed
  Norfolk County                    46          51        90.2
  Plymouth County                   41          48        85.4
  Suffolk County            suppressed  suppressed  suppressed
  Worcester County                  51          58        87.9
  Massachusetts (total)            476         570        83.5
```

Suppression costs information, and the cost falls on the smallest places, which are often the ones most in need of attention. A column of “suppressed” serves them badly. Coarser groupings usually serve them better: pool the small districts into a published “other districts” row, or report them by quarter instead of by month, so their numbers pass the threshold and can be shown. [Part 11](../capstone/#things-to-try) suggests trying both.

## Secondary suppression

The table also publishes a state total. That is useful, and it is a problem: total minus visible districts gives the hidden districts' sum. When only one district is hidden, its numbers come straight back. `snippets/suppression_demo.py` shows it on a small made-up table:

```text
$ python3 snippets/suppression_demo.py
1. A total row and one hidden cell

Primary suppression only:
  North         38/45
  South         51/60
  East     suppressed
  West          29/35
  Total       121/144
  -> East = total - the rest = 3/4: suppression undone

With secondary suppression (also hiding West):
  North         38/45
  South         51/60
  East     suppressed
  West     suppressed
  Total       121/144
  -> East + West = 32/39 together; neither can be told apart
```

(Only their sum is known, which must pass the threshold itself; and anyone who knows the rule knows West was the smallest visible district.)

Hiding a second cell, the **complementary** or **secondary** suppression, protects the first. But it is not enough to make sure two cells are hidden: the *sum* of the hidden cells is published in effect, so it must pass the same test as a single cell. `release.py` checks the hidden group in every month, and if it fails, hides the smallest visible district too, in every month, and checks again:

```python
while changed:
    changed = False
    for period in periods:
        month = {d: v for (p, d), v in cells.items() if p == period}
        num = sum(month[d][0] for d in hidden)
        den = sum(month[d][1] for d in hidden)
        visible = sorted((v[1], d) for d, v in month.items() if d not in hidden)
        if hidden and visible and fails(num, den):
            extra = visible[0][1]          # the smallest visible district this month
            hidden.add(extra)
            secondary.append(extra)
            changed = True
            break                          # start again: the new district is hidden every month
```

In this data, consistent suppression already hides enough: in every month, the hidden MCV1 districts together hold at least 26 unvaccinated children and the hidden hypertension districts at least 7 uncontrolled adults, so no secondary cell is needed. The check still runs, because next month's data may differ.

This is the simple case: one dimension (districts) with one total. Real tables have several dimensions with margins on each (district by sex, with totals for each district, each sex and overall), and choosing the fewest cells to hide so that no hidden cell can be narrowed down, from any combination of rows and columns, is a hard optimisation problem. National statistical offices use dedicated software for it, such as τ-ARGUS (from Statistics Netherlands) or the R package sdcTable (0.34.0). If your tables are more complex than one dimension, use such a tool, or simplify the tables until you do not need one.

## Small counts in other columns

The hypertension indicator should be read with the number of adults with hypertension but no reading in the past year ([Part 6](../indicators/#the-definition)). Per district these are a handful of people (never more than 3 in a district-month here), and even the state total is below 5 in seven of the eleven months. An earlier version of `release.py` published the state total in the months it reached 5 and hid it in the others. A reviewer then estimated the hidden months from the shown ones: adults with a reading plus adults without is the cohort size, which barely changes from month to month, so the published `with_reading` gave each hidden month to within one in six cases out of seven. And hiding only values from 1 to 4 tells the reader the value is between 1 and 4.

So the published table leaves the column out, and the count stays in the internal indicator table, where the programme can use it. A real release could report it for a whole year, when it is large enough to show. Every count in a release needs the same tests as the headline one, consistency included.

## How sure is a percentage?

Suppression protects people. A second question is whether a published percentage means anything. Berkshire's 75.0% in November is 12 children out of 16: had two more of them been vaccinated, it would be 87.5%. A small denominator makes a percentage jumpy, and readers compare districts as if every figure were equally solid.

A **confidence interval** puts a number on that. For a proportion, the **Wilson score interval** is the usual choice for small counts: unlike the simple "plus or minus 1.96 standard errors", it never goes below 0% or above 100%, and it still behaves when the count is 0 or equals the denominator. `snippets/intervals.py` computes it for November, from the internal table:

```bash
python3 snippets/intervals.py
```

```text
district               children  coverage   95% interval
Nantucket County         1 of 1     100.0%    20.7 to 100.0  (width 79 points)
Dukes County             1 of 1     100.0%    20.7 to 100.0  (width 79 points)
Franklin County          4 of 6      66.7%    30.0 to  90.3  (width 60 points)
Berkshire County        12 of 16     75.0%    50.5 to  89.8  (width 39 points)
Hampshire County        16 of 19     84.2%    62.4 to  94.5  (width 32 points)
Barnstable County       23 of 28     82.1%    64.4 to  92.1  (width 28 points)
Bristol County          33 of 42     78.6%    64.1 to  88.3  (width 24 points)
Hampden County          37 of 46     80.4%    66.8 to  89.3  (width 23 points)
Plymouth County         41 of 48     85.4%    72.8 to  92.8  (width 20 points)
Essex County            54 of 65     83.1%    72.2 to  90.3  (width 18 points)
Worcester County        51 of 58     87.9%    77.1 to  94.0  (width 17 points)
Norfolk County          46 of 51     90.2%    79.0 to  95.7  (width 17 points)
Middlesex County       101 of 129    78.3%    70.4 to  84.5  (width 14 points)
Suffolk County          56 of 60     93.3%    84.1 to  97.4  (width 13 points)
Massachusetts          476 of 570    83.5%    80.2 to  86.3  (width 6 points)
```

The state figure is known to within about 3 points either way. Berkshire's could be anywhere from about 50% to 90%, and Nantucket's 100% (one child) is compatible with almost anything. Even Suffolk (93.3%) and Middlesex (78.3%), 15 points apart, have intervals that just touch; Barnstable's and Berkshire's, 7 points apart, overlap almost entirely. Overlapping intervals do not prove two districts are the same, but they are a warning against ranking them.

Three ways to use this:

- **Publish the interval** beside the percentage, or at least the denominator, so readers can judge for themselves.
- **Flag unreliable estimates.** Many statistical agencies mark an estimate as unreliable, or do not publish it, when its interval is too wide or its denominator too small; write your rule down with the threshold rule above.
- **Pool** small districts into regions, or months into quarters, when the question allows. Pooling helps both problems at once: it protects people and steadies the number.

The interval measures chance variation only. It says nothing about the bias that comes from who is missing from the records ([Part 6](../indicators/#two-kinds-of-denominator)): a register that misses unregistered children has a narrow interval around the wrong number.

## Rounding, and how it fails

**Rounding** every count to a base (the nearest 5, say) is an alternative to hiding: everything is shown, but nothing exactly. `release.py` writes a deliberately naive version, `bad_example_rounded_mcv1.csv`, with counts rounded to 5 and the percentage computed from the true counts. November:

```text
period,district,vaccinated_rounded,children_rounded,percent
2026-11,Dukes County,0,0,100.0
2026-11,Franklin County,5,5,66.7
2026-11,Suffolk County,55,60,93.3
...
```

Each line gives the truth away:

- **Dukes**: 0 children, rounded, so one or two; and 100%: every one of them is vaccinated.
- **Franklin**: about 5 of about 5, but 66.7% is two-thirds. The only counts that round to 5 and give 66.7% are 4 of 6. The demo works it through:

  ```text
  3. Rounded counts with an exact percentage

    published: 5 vaccinated of 5 children (rounded to 5), 66.7%
    -> counts consistent with both: 4/6
  ```

- **Suffolk**: about 60 children and 93.3%. Only 56 of 60 gives 93.3% near 60, so 4 unvaccinated children, exactly what primary suppression hides in the other table.

Rounding protects only if **everything** derived from a count is derived from the rounded count, or is itself rounded or banded. And plain rounding of a table with totals still leaks: if the total is rounded separately, the difference between the rounded total and the sum of rounded cells narrows the true values. Methods that handle this include **random rounding** (each count rounded up or down at random, to base 3, say), **controlled rounding** (rounded cells that still add up to rounded totals), and **cell-key perturbation**, which adds small, consistent noise to each count. These need care to implement; national statistical offices publish their methods and some publish their software.

Simpler alternatives, often good enough for indicator reporting: publish percentages in bands (“80–89%”) for small denominators, or round percentages to whole numbers and hide them below a denominator threshold.

## Differencing

**Differencing** means subtracting two published figures that each look safe. It is the most common way “safe” releases leak, because each table is checked on its own.

**Across filters.** A table for all children and the same table for girls give the table for boys by subtraction:

```text
2. Two tables that differ by a filter

  North, all children: 38/45   (safe: 38 and 7 are both >= 5)
  North, girls:        35/40   (safe: 35 and 5 are both >= 5)
  -> North, boys = 3/5: 3 of 5 boys vaccinated, 2 not
```

Any pair of overlapping subgroups does this: an age band of 12 to 23 months and one of 12 to 17, a district and the same district without one facility.

**Across periods.** As above, a cell hidden in one month can be estimated from the months around it, which is why the capstone hides the same districts all year. Rolling cohorts add a subtler leak: the MCV1 cohort is mostly the same children from one month to the next, so a change of one in the denominator and none in the numerator says something about the one child who joined or left. Cumulative counts (“so far this year”) published monthly are worse: each month's difference is that month's events exactly.

**Across geographies.** If a region's total and the totals of all but one of its districts are published, the missing district follows. Boundaries that do not nest (health areas against administrative districts) create slivers that can be small.

**Across releases of different kinds.** A record-level extract is a table too: count its rows by any column and you have aggregates. An earlier version of the capstone released a generalised extract with region, and region totals minus the visible districts gave back Suffolk's hidden 56 of 60 exactly ([Part 9](../de-identification/#why-the-released-extract-has-no-place)). Each release had passed its own checks.

The defence is to check **all** the outputs you publish together, tables and extracts alike, not each alone: list every published figure, look for pairs and sets that subtract to a small group, and design releases (fixed groupings, fixed filters, the same suppressed districts in every period) so that such pairs do not arise.

## Absent rows and zeros

A table that leaves out empty categories reveals them. If the indicator query only returns district-months that have children, the district missing from a month's table had none, which is itself a count. That is why the indicator tables in [Part 4](../modelling/#indicators-counts-by-place-and-period) are built from every district crossed with every month: 154 rows, whatever the data holds.

Zero is a disclosure decision of its own. Under the CMS rule a zero may be shown, because it is not one of the counts from 1 to 10 that the rule protects. But a zero numerator with a non-zero denominator is an attribute disclosure (nobody in this group was vaccinated), which is why the capstone's complement rule treats it like any other small number. Decide how your policy treats zeros, and write it down.

## Dashboards

Interactive dashboards make every pitfall above easier to fall into, because users choose the cuts:

- **Filters multiply tables.** A dashboard with district, month, sex and age filters publishes every combination. Suppression must run on whatever the user selects, at query time, and differencing between selections is hard to stop. Limit filters to combinations you have checked.
- **The data behind the chart travels.** Many tools send the full, unsuppressed query result to the browser and hide cells only in the display. Anyone who opens the browser's developer tools, hovers for a tooltip or clicks “download data” sees the true numbers. Suppress in the data pipeline, before the dashboard sees the data, never in its display layer.
- **Totals computed in the browser** from visible cells disagree with the true total, which tells the user how much is hidden; totals computed from all cells give the hidden sum back. Publish totals from the pipeline, with the hidden cells' sum checked as above.
- **Maps** colour suppressed areas too. A “no data” colour is fine; a colour scale that places the suppressed area in a band is not.
- **Rates with known populations.** A rate per 100,000 for a district whose population is published elsewhere gives the count back. Apply the same suppression to rates as to counts.
- **Exact percentages** next to anything rounded, as above.

## A release checklist

Before an aggregate table leaves the pipeline:

1. **Threshold**: written down, from your policy or agreement, applied to the count and to its complement, in every count column, including the ones shown alongside the headline.
2. **Primary suppression**: hides the count, the denominator and the percentage.
3. **Consistency**: a place hidden in any period is hidden in every period of the series, or pooled into a published group.
4. **Secondary suppression**: every derivable sum of hidden cells (via each total) passes the threshold.
5. **Rounding or bands**, if used: applied to everything derived from a count, including percentages and totals.
6. **Completeness of rows**: every category present, so absence reveals nothing.
7. **The whole release**: all tables and extracts published together, checked for differencing across filters, periods, geographies and kinds of output.
8. **Where it is applied**: in the pipeline, before any dashboard or file, with only the release folder leaving the controlled setting.
9. **A second pair of eyes**: someone other than the author tries to recover a hidden value, as trusted research environments check every output that leaves ([Part 8](../privacy-principles/#the-five-safes)). The capstone's own reviews found the three leaks described in this part that way, over two rounds; a third round might find more.

## Things to try

1. Run `python3 snippets/intervals.py`. Which districts have a 95% interval wider than 30 percentage points in November?

   <details><summary>What you should see</summary>

   Five: Nantucket and Dukes (79 points each, one child each), Franklin (60), Berkshire (39) and Hampshire (32). They are also among the districts that the release hides for small cells: the districts too small to protect are also the ones whose percentages mean least.

   </details>

2. In `release.py`, change `THRESHOLD = 5` to `THRESHOLD = 11`, as the CMS rule would require, and run `python3 release.py`. Undo the change with `git checkout release.py`, and run it again, afterwards.

   <details><summary>What you should see</summary>

   It prints `mcv1: 13 of 14 districts hidden all year` and `hypertension: 12 of 14 districts hidden all year`; 143 of the 154 MCV1 district-months are hidden (110 fail the threshold, 33 more for consistency). Almost nothing below the state total survives a threshold of 11 on populations this small. Pool districts, or report by quarter, before raising a threshold this far.

   </details>

## Sources

- Centers for Medicare & Medicaid Services. *CMS Cell Size Suppression Policy*, via ResDAC, version of 26 January 2024 ([resdac.org](https://resdac.org/node/1506)); HHS guidance document ([hhs.gov](https://www.hhs.gov/guidance/document/cms-cell-suppression-policy)).
- Hundepool A, Domingo-Ferrer J, Franconi L, Giessing S, Nordholt ES, Spicer K, de Wolf PP. *Statistical Disclosure Control*. Wiley, 2012. doi:10.1002/9781118348239.
- Garfinkel S, Guttman B, Near J, Dajani AN, Singer P. *De-Identifying Government Datasets: Techniques and Governance*. NIST SP 800-188, September 2023 ([doi.org](https://doi.org/10.6028/NIST.SP.800-188)).
- τ-ARGUS, Statistics Netherlands, EUPL-1.2 ([github.com/sdcTools/tauargus](https://github.com/sdcTools/tauargus)); Meindl B. sdcTable: Methods for Statistical Disclosure Control in Tabular Data, R package 0.34.0, May 2026 ([cran.r-project.org](https://cran.r-project.org/web/packages/sdcTable/refman/sdcTable.html)).
- Wilson EB. Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association* 1927;22(158):209–212. doi:10.1080/01621459.1927.10502953. Brown LD, Cai TT, DasGupta A. Interval estimation for a binomial proportion. *Statistical Science* 2001;16(2):101–133. doi:10.1214/ss/1009213286.
- Chronic Conditions Data Warehouse. *Output review: dos and don'ts* ([ccwdata.org](https://www2.ccwdata.org/documents/10280/19002246/ccw-output-review-dos-donts.pdf)).

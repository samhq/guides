---
title: "The category model: worked examples and failure modes"
description: "Real examples from the DHIS2 demo of how category mappings go wrong, what DHIS2 2.43 catches and what it silently accepts, and a mapping table that prevents the mistakes."
sidebar:
  order: 6
  label: "6. The category model in practice"
---

[Part 5](../category-model/) built the category model on paper. This part is about what happens when an integration meets it in a real instance. Everything here comes from the public demo running DHIS2 2.43.3, so you can reproduce each example. Each one is a mistake that real integrations make.

Every payload below is a file in `examples/dhis2/dryruns/`, and every request is a dry run ([Part 2](../talking-to-dhis2/#trying-a-write-without-storing-it)), so nothing is stored, even on the public demo. Send one by hand, for example:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" -X POST \
  "$DHIS2/api/dataValueSets?dryRun=true" --data @examples/dhis2/dryruns/ex4-default-coc.json
```

or all of them, each checked against the error code this page shows: `python3 examples/dhis2/dryruns/run.py`.

The good news first: DHIS2 2.43 catches more of these mistakes than older versions did. The bad news: the most damaging mistake of all, putting a number in the **wrong but valid** cell, can never be caught by DHIS2. Only your mapping and your tests can prevent it.

## Step one: list what the data set really accepts

Before you can map anything, you need the exact list of COCs a data element accepts **in the data set you report for**. That “in the data set” is not a detail, as the second example shows. The guide's example code includes a small script, [`cocmap.py`](https://github.com/samhq/guides/blob/main/examples/dhis2/cocmap.py), that asks the data set first and prints each COC with the options it stands for:

```bash
python3 examples/dhis2/cocmap.py BfMAe6Itzgt YtbsuPPo010
```

```
Measles doses given in Child Health: combo 'Location and age group' (from data element)
  Prlt0C1RF0s  code='COC_292'     Fixed [qkPbeWaFsnU, code 'FIXED'], <1y [btOyqprQ9e8, code '<1y']
  psbwp3CQEhs  code='COC_291'     Fixed [qkPbeWaFsnU, code 'FIXED'], >1y [GEqzEKCHoGA, code '>1y']
  V6L425pT3A0  code='COC_290'     Outreach [wbrDrL2aYEc, code 'OUTREACH\nOUTREACH'], <1y [btOyqprQ9e8, code '<1y']
  hEFKSsPV5et  code='COC_289'     Outreach [wbrDrL2aYEc, code 'OUTREACH\nOUTREACH'], >1y [GEqzEKCHoGA, code '>1y']
```

Look closely at the Outreach option's code. That is the first example.

## Example 1: a typo in a code

The Outreach category option's code is not `OUTREACH`. It is `OUTREACH`, a line break, and `OUTREACH` again: somebody pasted it twice. In the data entry app nobody notices, because codes are never shown there. In an integration that maps by code, it is fatal.

ADX, the standard aggregate format you will meet in [Part 8](../aggregate-data-exchange/#other-formats-csv-and-adx), identifies disaggregations by category and option **codes**. Here is an ADX message with one fixed and one outreach value (`ex1-code-typo.adx.xml`), sent as a dry run with `idScheme=CODE`. ADX is XML, so the header changes:

```bash
curl -s -u $AUTH -H "Content-Type: application/adx+xml" -X POST \
  "$DHIS2/api/dataValueSets?dryRun=true&idScheme=CODE" --data @examples/dhis2/dryruns/ex1-code-typo.adx.xml
```

```xml
<adx xmlns="urn:ihe:qrph:adx:2015" exported="2026-12-19T09:00:00Z">
  <group orgUnit="OU_559" period="2026-11-01/P1M" dataSet="DS_359711">
    <dataValue dataElement="DE_34" LOC_FIX_OUTREACH="FIXED" EPI_NUTR_AGE="&lt;1y" value="9"/>
    <dataValue dataElement="DE_34" LOC_FIX_OUTREACH="OUTREACH" EPI_NUTR_AGE="&lt;1y" value="3"/>
  </group>
</adx>
```

```
409  conflict E8108: Value #1 category option combo not found:
     `{EPI_NUTR_AGE=<1y, LOC_FIX_OUTREACH=OUTREACH}`
```

The fixed value is fine; the outreach value cannot be matched. (In this case DHIS2 refused the whole message. The message is at least loud.)

Notice something else in the `cocmap.py` output above: the age options have codes `<1y` and `>1y`. Codes with `<` and `>` must be escaped in XML (`&lt;1y`) and are awkward in URLs. Codes are supposed to be plain identifiers; these are really names.

The demo's mortality data has a third problem: its Morbidity Age COCs have **no codes at all**.

**What to do.** Map by UID when codes are unreliable, or ask the HMIS team to fix the codes (they will thank you). Never assume a code is clean: print it with its invisible characters shown, as the script does with `!r`. If you must use names for one category, DHIS2 lets you mix schemes. For ADX, `categoryOptionIdScheme=NAME` together with `idScheme=CODE` matched “Fixed” and “Outreach” by name and accepted both values (`ex1b-options-by-name.adx.xml`).

## Example 2: one data element, three different splits

The demo has a data element *Measles (Deaths < 5 yrs)* (`f7n9E0hX8qk`). Its own combo is “default”. But it appears in three data sets, and two of them **override** the combo:

```bash
python3 examples/dhis2/cocmap.py pBOMPrpg1QX f7n9E0hX8qk
python3 examples/dhis2/cocmap.py ce7DSxx5H2I f7n9E0hX8qk
python3 examples/dhis2/cocmap.py YFTk3VdO9av f7n9E0hX8qk
```

```
Measles (Deaths < 5 yrs) in Mortality < 5 years: combo 'default' (from data element)
  HllvX50cXC0  code='default'     default [xYerKDKCefk, code 'default']
Measles (Deaths < 5 yrs) in Mortality < 5 years by age group: combo 'Morbidity Age' (from data set override)
  sqGRzCziswD  code=None          0-11m [FbLZS3ueWbQ, code '0_11_M']
  LEDQQXEpWUl  code=None          12-59m [rEq3Hkd3XXH, code '12_59_M']
  tMwM3ZBd7BN  code=None          15y+ [ZZxYuoTCcDd, code '15_PLUSY']
  b7fjZVL3q9b  code=None          5-14y [dUm5jaCTPBb, code '5_14Y']
Measles (Deaths < 5 yrs) in Mortality < 5 years by gender: combo 'Gender' (from data set override)
  qk6n4eMAdtK  code=None          Female [apsOixVZlf1, code 'FMLE']
  KQ50BVoUrd6  code=None          Male [jRbMi0aBjYn, code 'MLE']
```

Same data element, three different sets of valid cells, depending on the data set. If you read the combo from the data element alone (`/api/dataElements/f7n9E0hX8qk`), you see “default” and would send undisaggregated values to a form that expects them by age.

(While you are here: an under-five deaths data element offering a “15y+” age band shows that combos get reused where they do not quite fit. Ask before you put anything in a cell that makes no sense.)

How does 2.43 react? These are dry runs of one value for November 2026:

| What was sent | File | Result |
|---|---|---|
| data set *by age group* + COC 0-11m | `ex2a-by-age-0-11m.json` | accepted |
| data set *by age group* + no COC (so: default) | `ex2b-by-age-no-coc.json` | `409 E8024` data set + data element not usable with COC `HllvX50cXC0` |
| data set *Mortality < 5 years* + COC 0-11m | `ex2c-plain-set-0-11m.json` | `409 E8024` not usable with COC `sqGRzCziswD` |
| no data set + COC 0-11m | `ex2d-no-data-set.json` | `409 E8002` data set detection failed, found multiple sets |

So 2.43 checks the COC against the data set, and if you leave the data set out while the data element is in more than one, it refuses to guess. Older versions were more forgiving, which meant values could be stored under a combo the form did not use, where they quietly disappeared from reports. **Always send `dataSet`.**

## Example 3: matching COCs by name

It is tempting to build COC lookups from names: find the COC called “Fixed, <1y”. Three reasons not to:

1. **Names depend on category order.** The name joins option names in the order of the categories in the combo. Swap the categories and the same cell is called “<1y, Fixed”.
2. **Names change.** Someone corrects a spelling, or translates the option, and your lookup breaks, or worse, matches a different cell.
3. **Names are not unique.** Two combos can both have a COC called “Female”.

Identify a COC by **the set of options it combines**, which is what it means. In code, that is a lookup keyed on a frozen set of option UIDs:

```python
# Built once from the cocmap output (or the same API call), then used for every value.
COC_BY_OPTIONS = {
    frozenset({"qkPbeWaFsnU", "btOyqprQ9e8"}): "Prlt0C1RF0s",  # Fixed, <1y
    frozenset({"wbrDrL2aYEc", "btOyqprQ9e8"}): "V6L425pT3A0",  # Outreach, <1y
    frozenset({"qkPbeWaFsnU", "GEqzEKCHoGA"}): "psbwp3CQEhs",  # Fixed, >1y
    frozenset({"wbrDrL2aYEc", "GEqzEKCHoGA"}): "hEFKSsPV5et",  # Outreach, >1y
}
FIXED, OUTREACH = "qkPbeWaFsnU", "wbrDrL2aYEc"
UNDER_1, OVER_1 = "btOyqprQ9e8", "GEqzEKCHoGA"

coc = COC_BY_OPTIONS[frozenset({OUTREACH, UNDER_1})]   # "V6L425pT3A0"
```

A set has no order, so category order no longer matters, and a missing combination raises an error instead of silently picking something.

## Example 4: forgetting the default COC

Sending a value without `categoryOptionCombo` means “default”. For Measles doses given (`ex4-default-coc.json`), 2.43.3 answers:

```
409  E8024  Data set BfMAe6Itzgt + data element YtbsuPPo010 not usable with
            category option combo(s): `[HllvX50cXC0]`
```

That is good: the mistake is loud. Notice two details. The error names the default COC, not “missing”, so recognise `HllvX50cXC0` when you see it. Leaving out `dataSet` does not change the answer here: Measles doses given is in only one data set, so DHIS2 detects Child Health by itself and still returns `E8024`. The detection error `E8002` from Example 2 appears only when the data element is in several data sets.

## Example 5: one bad value rejects the whole report

In 2.43.3, a COC that the data set does not allow rejects **every value in the data value set**, not just the bad one. This report (`ex5-one-bad-coc.json`) has one good value and one with the default COC:

```json
{
  "dataSet": "BfMAe6Itzgt", "period": "202612", "orgUnit": "DiszpKrYNg8",
  "dataValues": [
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "7" },
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "HllvX50cXC0", "value": "8" }
  ]
}
```

```
409  importCount: imported 0, updated 0, ignored 0, deleted 0
     conflict E8024 ... indexes [0, 1]
     rejectedIndexes: [0, 1]
```

Neither value was stored. By contrast, a value-level problem, such as `"x"` in a number field, rejects only that value, and the rest is saved with status `WARNING`. [Part 8](../aggregate-data-exchange/) covers the difference and the `atomic` option. For mapping, the lesson is: a mapping error is not one lost number, it can be a whole lost report.

## Example 6: forgetting the attribute option combo

EPI Stock has the Project attribute combo ([Part 5](../category-model/#layer-5-attribute-categories-and-attribute-option-combos)). Leave out the AOC (`ex6a-no-aoc.json`):

```
409  E8023  Data set TuL8IOPzpHh not usable with attribute option combo(s): `[HllvX50cXC0]`
```

Supply an AOC whose option has expired, “Provide access to primary health care” (`BqblOcSwGey`, ended 1 October 2016; `ex6b-expired-aoc.json`):

```
409  E8032  Untimely data entry for attribute option combo BqblOcSwGey and period(s): `[202611]`
```

Attribute options can also be restricted to particular org units. Your mapping must know, for each report, which AOC applies, and check that it is valid for that period and place.

## Example 7: the wrong cell that DHIS2 accepts

Now the one DHIS2 cannot catch. Suppose your code mixes up the age groups and sends a dose for a ten-month-old to `psbwp3CQEhs` (Fixed, >1y) instead of `Prlt0C1RF0s` (Fixed, <1y). Both are valid cells for Measles doses given. DHIS2 accepts it with status `OK`. Nothing in the import summary hints at a problem.

The result: Measles Coverage <1y, which counts only the <1y cells ([Part 7](../indicators/)), is too low. The district sees a coverage drop that never happened. Months later someone may notice in a data-quality review, or no one does.

Mistakes of this kind come from **meaning**, not syntax:

- **Boundaries.** Is “<1y” under 12 months at the date of the dose, or under one year at the end of the month? A child vaccinated the day before their first birthday is <1y by the first rule. Write the rule down and test the edge.
- **Unknowns.** A record with no age, or no fixed/outreach flag, has no valid cell. Do not dump it into one: count it separately, report it to the programme, and agree what to do.
- **Overlap.** If your source can record a dose as both outreach and fixed, or counts the same dose twice, the parts no longer add up to the total.
- **Definitions.** “Doses given” is not “children vaccinated”. A child who gets two measles doses is two doses. Check that your source concept is exactly the DHIS2 data element's concept, using the data element's description and asking the programme.

DHIS2's own **validation rules** ([Part 7](../indicators/#validation-rules) and [Part 11](../data-quality/#validation-rules-in-action)) can catch some of these afterwards, for example “<1y doses this month must not exceed the under-one population”. Your own tests catch them before.

## Example 8: metadata that changes underneath you

Category combos are not frozen. When the HMIS team adds an option to a category (say, a third location “Mobile team”), DHIS2 generates new COCs, and a mapping built last year is incomplete. Renaming does not change UIDs, but restructuring a combo can create new ones.

So an integration should **check its mapping against live metadata every time it runs**, before sending anything: every UID it plans to use still exists, still belongs to the expected combo, and still means the expected options. The `cocmap.py` call above is cheap. Run it (or its equivalent) at start-up and stop if anything differs from your mapping table.

## The mapping table

All of this comes together in a **mapping table**: one row for every cell your integration fills, agreed with the HMIS team and kept with your code. For Measles doses given:

“Measles doses given” has no description on the demo, so the first question for the HMIS team is what it counts. Here we assume **first doses only**, which matches the coverage indicator built on it (Measles Coverage <1y) and WHO's definition of MCV1 coverage ([Part 12](../dhis2-and-fhir/)). If the answer is “all measles doses”, the source concept changes and so does the denominator's meaning.

| Source concept | Data set | Data element | Category options | COC UID | COC code | Rule |
|---|---|---|---|---|---|---|
| First measles dose (MCV1), facility session, age < 12 months at dose | `BfMAe6Itzgt` Child Health | `YtbsuPPo010` Measles doses given | Fixed `qkPbeWaFsnU`, <1y `btOyqprQ9e8` | `Prlt0C1RF0s` | COC_292 | age in whole months at dose date < 12 |
| MCV1, outreach session, age < 12 months | `BfMAe6Itzgt` | `YtbsuPPo010` | Outreach `wbrDrL2aYEc`, <1y `btOyqprQ9e8` | `V6L425pT3A0` | COC_290 | outreach session in the source record |
| MCV1, facility session, age ≥ 12 months | `BfMAe6Itzgt` | `YtbsuPPo010` | Fixed `qkPbeWaFsnU`, >1y `GEqzEKCHoGA` | `psbwp3CQEhs` | COC_291 | |
| MCV1, outreach session, age ≥ 12 months | `BfMAe6Itzgt` | `YtbsuPPo010` | Outreach `wbrDrL2aYEc`, >1y `GEqzEKCHoGA` | `hEFKSsPV5et` | COC_289 | |
| Later measles doses (MCV2 and up) | none | none | none | none | none | not this data element; do not send |
| MCV1 with unknown age or session type | none | none | none | none | none | do not send; report count to EPI |

The columns that matter:

- **Source concept** in plain words, precise enough to test.
- **Data set, data element and options by UID**, with the COC derived from the options.
- **The rule** that puts a source record in this row, including boundaries.
- **A row for what you will not send**, so unknowns are a decision, not an accident.

Add the date the row was checked against live metadata, and who on the HMIS side agreed it. [Part 13](../designing-an-integration/) puts this table inside a full integration design, and [Part 14](../capstone/) uses exactly this table.

## Things to try

1. Find the data element for Penta 1 doses (the first dose of the pentavalent vaccine) in Child Health, and list the option combos it accepts there.

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/dataElements?filter=name:ilike:penta1&fields=id,name&paging=false"
   python3 examples/dhis2/cocmap.py BfMAe6Itzgt fClA2Erf6IO
   ```

   *Penta1 doses given* is `fClA2Erf6IO`. `cocmap.py` prints the same four combos as for measles, `Prlt0C1RF0s`, `psbwp3CQEhs`, `V6L425pT3A0` and `hEFKSsPV5et`, because it uses the same combo.

   </details>

2. Write a data value set with one outreach dose for a child over one, at Ngelehun CHC in November 2026, and dry-run it on the demo.

   <details><summary>What you should see</summary>

   ```json
   { "dataSet": "BfMAe6Itzgt", "period": "202611", "orgUnit": "DiszpKrYNg8",
     "dataValues": [{ "dataElement": "YtbsuPPo010", "categoryOptionCombo": "hEFKSsPV5et", "value": "1" }] }
   ```

   With `?dryRun=true`: HTTP 200, status `SUCCESS`, `updated 1`, no conflicts. `hEFKSsPV5et` is the combo of *Outreach* and *>1y*, found by its options, not by its name.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Data* (data value sets, ADX import, identifier schemes) ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data.html)).
- DHIS2 2.43 user documentation, *Configure metadata* (category combinations and data set element overrides) ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html)).
- All conflicts and error codes (`E8002`, `E8023`, `E8024`, `E8032`, `E8108`) recorded on the public demo, DHIS2 2.43.3, December 2026.

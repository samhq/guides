---
title: "Indicators, program indicators and validation rules"
description: "DHIS2 stores counts and calculates everything else. This part shows how indicators, program indicators and validation rules are defined, how DHIS2 computes them, and why integrations should send inputs, not results."
sidebar:
  order: 7
  label: "7. Indicators and validation rules"
---

Data elements hold counts. The figures people actually discuss (coverage, rates, ratios) are **indicators**, calculated from those counts whenever someone asks. This part shows how DHIS2 defines them, how it computes them, and the one rule that follows for integrations: **send the inputs, not the results**.

## An indicator, taken apart

Here is the demo's measles coverage indicator:

```bash
curl -sg -u $AUTH "$DHIS2/api/indicators/FbKK4ofIv5R?fields=id,code,name,numerator,numeratorDescription,denominator,denominatorDescription,annualized,indicatorType[name,factor]" | python3 -m json.tool
```

```json
{
    "code": "IN_52494",
    "name": "Measles Coverage <1y",
    "numerator": "#{YtbsuPPo010.Prlt0C1RF0s}+#{YtbsuPPo010.V6L425pT3A0}",
    "numeratorDescription": "SUM (Measles vaccinations among children 0 to 11 months)",
    "denominator": "#{DTVRnCGamkV}",
    "denominatorDescription": "Estimated number of infants <1y",
    "annualized": true,
    "indicatorType": { "name": "Per cent", "factor": 100 },
    "id": "FbKK4ofIv5R"
}
```

Read it piece by piece:

- **Numerator**: `#{YtbsuPPo010.Prlt0C1RF0s}+#{YtbsuPPo010.V6L425pT3A0}` is Measles doses given, cell “Fixed, <1y”, plus cell “Outreach, <1y”. Only the under-one cells. The >1y cells are ignored.
- **Denominator**: `#{DTVRnCGamkV}` is *Total population < 1 year*, a yearly data element with no category combo, so no COC is given.
- **Indicator type**: “Per cent”, factor 100. The result is multiplied by 100.
- **annualized: true**. The population is yearly but doses are counted per month, so a monthly value is scaled up to a yearly rate. More on that below.

You can ask DHIS2 to check an indicator expression and describe it in words. It is a good way to test one you are writing. Send the expression as plain text:

```bash
curl -s -u $AUTH -H "Content-Type: text/plain" \
  -d '#{YtbsuPPo010.Prlt0C1RF0s}+#{YtbsuPPo010.V6L425pT3A0}' \
  "$DHIS2/api/indicators/expression/description"
```

```json
{"httpStatus":"OK","httpStatusCode":200,"status":"OK","message":"Valid",
 "description":"Measles doses given Fixed, <1y+Measles doses given Outreach, <1y"}
```

There is also a general `GET /api/expressions/description?expression=…`, but in our tests on 2.43.3 it rejected some indicator syntax (the `co:` form below) that the indicator endpoint accepts. Use the indicator endpoint for indicator expressions.

This is where the warning in [Part 6](../category-model-in-practice/#example-7-the-wrong-cell-that-dhis2-accepts) about the wrong cell bites. The indicator reads exactly two cells. Put a dose in any other cell and coverage does not see it.

## The expression language

Indicator expressions are ordinary arithmetic over **variables**. The ones you will meet most:

| Variable | Refers to | Example |
|---|---|---|
| `#{de}` | total of a data element, all COCs | `#{YtbsuPPo010}` |
| `#{de.coc}` | one cell | `#{YtbsuPPo010.Prlt0C1RF0s}` |
| `#{de.coc.aoc}` | one cell for one attribute option combo | `#{de.coc.aoc}` |
| `#{de.*.aoc}` | all cells for one AOC (`*` is a wildcard) | |
| `#{de.co:option}` | all cells that include a category option | `#{YtbsuPPo010.co:btOyqprQ9e8}` (all <1y) |
| `C{constant}` | a named constant | |
| `OUG{group}` | number of org units in a group | `OUG{CXw2yu5fodb}` (CHCs) |
| `R{dataSet.metric}` | reporting rate, e.g. `REPORTING_RATE`, `ACTUAL_REPORTS` | `R{BfMAe6Itzgt.REPORTING_RATE}` |
| `I{programIndicator}` | a program indicator (tracker, below) | |
| `N{indicator}` | another indicator | |

Notice `#{de.co:option}`: “every cell that includes this option”. The indicator endpoint describes `#{YtbsuPPo010.co:btOyqprQ9e8}` as `(Measles doses given Fixed, <1y+Measles doses given Outreach, <1y)`, exactly the coverage numerator. It would have been a more robust way to write it, because it keeps working if a third location option is added later.

## Indicator types and annualisation

The **indicator type** is just a factor: 1 for a plain number, 100 for per cent, 1,000 or 100,000 for rates per thousand or per hundred thousand. DHIS2 computes `numerator ÷ denominator × factor`.

**Annualisation** needs a closer look, because the arithmetic is not quite what you would guess. Here is Bo district for September 2026, from the analytics API ([Part 10](../analytics/)):

| Item | Value |
|---|---|
| Measles doses given, Fixed, <1y | 762 |
| Measles doses given, Outreach, <1y | 86 |
| Total population < 1 year (2026) | 21,344 |
| Measles Coverage <1y | **48.34** |

The plain proportion is 848 ÷ 21,344 × 100 = 3.97%. That is one month's doses against a whole year's children. Multiplying by 12 months gives 47.68, close but not 48.34. DHIS2 annualises by **days**: the year has 365 days and September has 30, so the factor is 365 ÷ 30 = 12.17, and 3.97 × 12.17 = 48.34. A quarter is scaled by 365 ÷ the days in that quarter (92 for July to September), a year not at all.

So a monthly coverage of 48% means “at this month's pace, 48% of infants would be vaccinated in a year”. It is a rate, not a share of children already covered. People misread this often, so it is worth knowing when you explain numbers to others.

## Send inputs, not results

Here is the most important design rule in this part. Suppose your source system can calculate measles coverage itself. Should it send the percentage to DHIS2?

No. Send the **counts**, the four cells of Measles doses given, and let DHIS2 compute coverage. Reasons:

- **Indicators aggregate correctly only from counts.** Bo's coverage is not the average of its facilities' coverages; it is Bo's doses over Bo's population. DHIS2 can add up counts across places and periods. It cannot add up percentages.
- **The denominator belongs to the ministry.** Population estimates are maintained centrally and revised. If you bake a denominator into a percentage, every revision makes your numbers wrong.
- **One definition.** If the programme changes the indicator definition, DHIS2 recalculates everything. Your pre-computed values would not change.
- **Other indicators use the same counts.** The demo's *Dropout rate Penta 1 – Measles* (`d9thHOJMROr`) uses the same two measles cells. A **dropout rate** measures how many children who started the vaccination schedule did not come back for a later vaccine: here, children under one who had their first dose of the pentavalent vaccine (Penta 1) against those who had a measles dose, computed as (Penta 1 − measles) ÷ Penta 1 × 100 from the <1y cells of both. Send counts once and every indicator built on them works.

There is a FHIR side to this, which [Part 12](../dhis2-and-fhir/) returns to. A WHO indicator defined as a FHIR `Measure` has a numerator and a denominator. When you report into DHIS2, the numerator becomes data values, and the denominator usually comes from DHIS2's own population data, not from your system.

## Program indicators

Indicators work on aggregate data. **Program indicators** do the same job for tracker and event data ([Part 9](../tracker-basics/)): they count or sum values recorded in individual events, producing aggregate numbers for analytics. The demo's Child Programme has one for measles:

```bash
curl -sg -u $AUTH "$DHIS2/api/programIndicators/XfYhemMQWiI?fields=name,analyticsType,expression,filter,aggregationType" | python3 -m json.tool
```

```json
{
    "name": "Measles doses",
    "analyticsType": "EVENT",
    "expression": "#{ZzYYXq4fJie.FqlgKAG8HOu}",
    "aggregationType": "SUM"
}
```

`#{ZzYYXq4fJie.FqlgKAG8HOu}` means “the value of data element *MCH Measles dose* (`FqlgKAG8HOu`) in program stage *Baby Postnatal* (`ZzYYXq4fJie`)”. In a program indicator, `#{…}` means *stage.dataElement*, not *dataElement.coc*: same symbols, different meaning. Other building blocks:

- `A{attribute}` for a tracked entity attribute, such as sex or date of birth.
- `V{…}` variables: `V{event_count}`, `V{enrollment_count}`, `V{enrollment_date}` and so on.
- `d2:` functions: `d2:yearsBetween(…)`, `d2:condition(…)`, `d2:count(…)`.
- A **filter** that decides which events count. The demo's *Measles + Yellow fever doses female* uses `A{cejWyOfXge6} == 'Female'`.

`analyticsType` is `EVENT` (count across events) or `ENROLLMENT` (one value per enrolled person). Program indicators can be used directly in analytics, or turned into aggregate data values inside DHIS2 by the **aggregate data exchange** service ([Part 8](../aggregate-data-exchange/)), which is how many countries feed tracker data into their HMIS.

## Validation rules

A **validation rule** compares two expressions and flags data that breaks the comparison. They are the first line of DHIS2's data-quality checks, and they use the same expression language as indicators. The request below returns five rules with “measles” in their names: four compare measles doses with bed nets, and the fifth is the “Measles outbreak with 50 % or higher increase above average” rule. Here is one of the four:

| | |
|---|---|
| Name | Measles, Slept under LLITN last night, <1 year Fixed |
| Left side | `#{GCGfEY82Wz6.Prlt0C1RF0s}` (children vaccinated who slept under a bed net, Fixed, <1y) |
| Operator | less than or equal to |
| Right side | `#{YtbsuPPo010.Prlt0C1RF0s}` (measles doses, Fixed, <1y) |
| Importance | MEDIUM |
| Period type | Monthly |

LLITN stands for a long-lasting insecticide-treated net, a bed net that protects against malaria; WHO calls them LLINs, and recommends handing them out at immunization contacts such as the measles dose. In words: of the children vaccinated at the facility under one, the number who slept under a bed net cannot exceed the number vaccinated. A facility that reports 12 bed-net children but 9 doses has a data error somewhere.

You can list the rules that touch a data element:

```bash
curl -sg -u $AUTH "$DHIS2/api/validationRules?filter=displayName:ilike:measles&fields=id,name,operator,importance,periodType,leftSide[expression],rightSide[expression]&paging=false"
```

Validation rules run when a user clicks “Run validation” in data entry, on a schedule, or on request through the API. **They do not stop an import.** DHIS2 stores data that breaks a rule and reports the violation separately. So an integration should run the relevant rules after sending, or at least make sure someone does. [Part 11](../data-quality/) shows how to run them through the API.

Validation rules are also a good place to catch the “valid but wrong cell” mistakes from [Part 6](../category-model-in-practice/#example-7-the-wrong-cell-that-dhis2-accepts). A rule such as “measles doses <1y in a month must not exceed twice the monthly share of the under-one population” would flag a facility whose numbers suddenly double because >1y doses landed in the <1y cell. Suggest such rules to the HMIS team when you design an integration.

## Things to try

1. Ngelehun CHC reported 4 measles doses Fixed <1y and 12 Outreach <1y in September 2026, and its under-one population is 143. What does *Measles Coverage <1y* show for that month? Check the raw values first.

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/dataValueSets?dataSet=BfMAe6Itzgt&period=202609&orgUnit=DiszpKrYNg8" \
     | python3 -c "import json,sys; [print(v['categoryOptionCombo'], v['value']) for v in json.load(sys.stdin)['dataValues'] if v['dataElement'] == 'YtbsuPPo010']"
   ```

   The request returns the whole Child Health report, about a hundred values; the filter keeps Measles doses given. Its four cells hold 4 (`Prlt0C1RF0s`), 12 (`V6L425pT3A0`), 2 and 23. Only the two <1y cells count: (4 + 12) / 143 × 365 / 30 × 100 = 136.13 %. Over 100 %: a small facility's population estimate is easily too low, and an outreach team may vaccinate children from elsewhere. This is the kind of number the checks in [Part 11](../data-quality/) exist for.

   </details>

2. Check that an expression you write is valid before you put it in an indicator: describe `#{YtbsuPPo010.Prlt0C1RF0s}+#{YtbsuPPo010.V6L425pT3A0}`.

   <details><summary>What you should see</summary>

   ```bash
   curl -s -u $AUTH -H "Content-Type: text/plain" -X POST "$DHIS2/api/indicators/expression/description" \
     -d '#{YtbsuPPo010.Prlt0C1RF0s}+#{YtbsuPPo010.V6L425pT3A0}'
   ```

   `"message": "Valid"` and the description `Measles doses given Fixed, <1y+Measles doses given Outreach, <1y`. A UID typo does not say what it could not find. With `YtbsuPPo01X` in place of the first `YtbsuPPo010`, 2.43.3 answered:

   ```json
   {"httpStatus":"OK","httpStatusCode":200,"status":"ERROR","message":"Expression is not well-formed"}
   ```

   The HTTP status is 200 even so, and nothing names the bad UID. A script that checks expressions must read `status`, not the HTTP status, and you find the typo by comparing each UID with the metadata.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Metadata*: aggregate indicators (expression variables), program indicators, indicator types, `/api/expressions/description` ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html)).
- DHIS2 2.43 user documentation, *Configure metadata*: indicators, annualisation and validation rules ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html)).
- Indicator, program indicator, validation rule definitions and analytics values recorded on the public demo, DHIS2 2.43.3, December 2026; the expression with a UID typo on 26 December 2026.
- WHO, *Long-lasting insecticidal nets (LLINs)*, on handing out nets at immunization contacts ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/essential-programme-on-immunization/integration/linking-with-other-health-interventions/long-lasting-insecticidal-nets-(llins))).

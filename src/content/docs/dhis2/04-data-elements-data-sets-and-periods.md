---
title: "Data elements, data sets and periods"
description: "A data value answers three questions: what was counted, where, and when. This chapter covers the “what” (data elements), the forms that group them (data sets) and the “when” (periods and their codes)."
sidebar:
  order: 4
  label: "4. Data elements, data sets and periods"
---

Every aggregate data value in DHIS2 answers a handful of questions:

- **What** was counted? A **data element**, such as *Measles doses given*.
- **How** is it split? A **category option combo**, such as *Fixed, <1y*. That is the subject of Parts [5](../05-category-model/) and [6](../06-category-model-in-practice/).
- **Where**? An **org unit**, such as Ngelehun CHC ([Part 3](../03-org-units/)).
- **When**? A **period**, such as November 2026.
- **For which reporting stream?** An **attribute option combo**, usually “default” (also Part 5).

This chapter covers the “what” and the “when”, plus the **data set**, the form that ties data elements to org units and a reporting frequency.

## Data elements

A data element is the definition of one thing that gets counted or recorded. Here is ours:

```bash
curl -sg -u $AUTH "$DHIS2/api/dataElements/YtbsuPPo010?fields=id,code,name,shortName,domainType,valueType,aggregationType,zeroIsSignificant,categoryCombo[name]" | python3 -m json.tool
```

```json
{
    "code": "DE_34",
    "name": "Measles doses given",
    "shortName": "Measles doses given",
    "domainType": "AGGREGATE",
    "valueType": "NUMBER",
    "aggregationType": "SUM",
    "zeroIsSignificant": false,
    "categoryCombo": { "name": "Location and age group" },
    "id": "YtbsuPPo010"
}
```

The properties that matter for an integration:

**domainType** is `AGGREGATE` or `TRACKER`. Aggregate data elements hold counts for a place and period. Tracker data elements hold values recorded in a tracker event, about one person, such as *MCH Measles dose* (a yes/no checkbox in the Child Programme). The two are separate objects even when they describe the same thing, and you cannot send aggregate data to a tracker data element. [Part 9](../09-tracker-basics/) shows how tracker values are counted into aggregate numbers.

**valueType** says what a valid value looks like. The common types for aggregate data are:

| Value type | Accepts |
|---|---|
| `NUMBER` | any number, including decimals and negatives |
| `INTEGER` | whole numbers, positive or negative |
| `INTEGER_POSITIVE` | 1, 2, 3, … |
| `INTEGER_ZERO_OR_POSITIVE` | 0, 1, 2, … |
| `PERCENTAGE` | 0 to 100 |
| `BOOLEAN`, `TRUE_ONLY` | yes/no, or a tick |
| `TEXT`, `LONG_TEXT` | free text |

DHIS2 checks values against the type. In our tests on 2.43.3, `"abc"` for a `NUMBER` was rejected (conflict `E8122`), but `-3` was accepted, because a negative number is still a number. Measles doses given would be better typed as `INTEGER_ZERO_OR_POSITIVE`. You cannot change that, but your integration can refuse to send nonsense in the first place.

**aggregationType** says how values combine when DHIS2 adds up across places and periods. `SUM` is by far the most common: three months of doses add up to a quarter's doses. Population figures use `AVERAGE_SUM_ORG_UNIT`, summed across places but averaged across time, because you do not add the population of January to the population of February. The demo's *Total population < 1 year* (`DTVRnCGamkV`) uses exactly that.

**zeroIsSignificant** is about zeros. The documentation says that, by default, DHIS2 does not store zeros entered in the data entry module, unless the data element is set to store them. Zeros matter for integrations because “0 doses” and “no report” are different facts. In our test on 2.43.3, the API **did** store a `0` for Measles doses given even though `zeroIsSignificant` is false. Whether zeros then appear in analytics depends on a system setting. Agree with the HMIS team whether you should send zeros at all; many countries prefer to.

One more change in 2.43 worth knowing: sending an **empty** value is now an error (`E8120`, “value is required”). Older integrations sometimes sent an empty value to clear a cell; in 2.43 you delete with `importStrategy=DELETE` instead ([Part 8](../08-aggregate-data-exchange/)).

**categoryCombo** says how the data element is split, for example by location and age. It is the bridge to the category model, so hold that thought.

## Data sets

A data set is a reporting form: a list of data elements that are reported together, by a set of org units, at a fixed frequency. Measles doses given belongs to *Child Health*:

```bash
curl -sg -u $AUTH "$DHIS2/api/dataSets/BfMAe6Itzgt?fields=id,code,name,periodType,openFuturePeriods,expiryDays,timelyDays,categoryCombo[name],dataSetElements~size,organisationUnits~size" | python3 -m json.tool
```

```json
{
    "code": "DS_359711",
    "name": "Child Health",
    "periodType": "Monthly",
    "openFuturePeriods": 10,
    "expiryDays": 0.0,
    "timelyDays": 0.0,
    "categoryCombo": { "name": "default" },
    "dataSetElements": 31,
    "organisationUnits": 1161,
    "id": "BfMAe6Itzgt"
}
```

So Child Health has 31 data elements, is reported **monthly** by 1,161 org units, and has the default attribute combo (more on that in Part 5). The other properties control *when* data may be entered:

- **openFuturePeriods**: how many future periods are open. The current period counts as one of them: with 10, on 19 December 2026, a dry run accepted `202709` (nine months ahead) and refused `202710` with conflict `E8030`, “Untimely data entry for data set”. The user documentation describes the setting as if the current period did not count, so test the boundary on your instance rather than trusting the number.
- **expiryDays**: how many days after a period ends it stays open. `0` means never close. A country that closes monthly reports ten days after month end would set 10. Late data then needs special permission.
- **dataInputPeriods**: optional explicit windows when particular periods may be entered.
- **timelyDays**: how many days after the period a report still counts as **on time**, for timeliness statistics.

A data element can be in several data sets. That sounds harmless, but it has a sharp edge. As [Part 6](../06-category-model-in-practice/) shows, the same data element can be split differently in different data sets. That is why you should always say which data set you are reporting for.

### Completing a data set

When a facility finishes its monthly report, it marks the data set **complete**. Completeness drives the reporting-rate statistics that managers watch closely (“what share of facilities reported this month?”). An integration that sends a full report can mark it complete in the same request by adding `completeDate` to the data value set, as shown in Part 8. Ask the HMIS team whether they want your integration to do that. If the integration covers only some of a form's data elements, the answer is usually no.

## Periods

A period is a span of time with a fixed type. Each data set has one **period type**, and every value you send must use a period of that type: monthly data for Child Health, weekly for disease surveillance, yearly for population. 2.43.3 lists 24 period types (`GET /api/periodTypes`). These are the ones you will meet most:

| Period type | Format | Example | Means |
|---|---|---|---|
| Daily | `yyyyMMdd` | `20261103` | 3 November 2026 |
| Weekly | `yyyyWn` | `2026W45` | ISO week 45 of 2026 |
| WeeklyWednesday, …Thursday, …Friday, …Saturday, …Sunday | `yyyyWedWn` etc. | `2026WedW45` | week 45, starting on that day |
| Monthly | `yyyyMM` | `202611` | November 2026 |
| BiMonthly | `yyyyMMB` | `202606B` | November–December 2026 (`MM` is the bi-month, 01 to 06, not the month) |
| Quarterly | `yyyyQn` | `2026Q4` | October–December 2026 |
| SixMonthly | `yyyySn` | `2026S2` | July–December 2026 |
| SixMonthlyApril | `yyyyAprilSn` | `2026AprilS1` | April–September 2026 |
| Yearly | `yyyy` | `2026` | 2026 |
| FinancialApril, …July, …Oct, and others | `yyyyApril` etc. | `2026July` | July 2026–June 2027 |

These codes are often called ISO period codes, because they are based on ISO 8601 dates and weeks. A few things trip people up:

- **Monthly is `yyyyMM`, with no dash.** `202611`, not `2026-11`. In our tests 2.43.3 also accepted `2026-11`, but the documented format is `202611`; use that.
- **Weeks are ISO weeks.** An ISO week starts on Monday, and week 1 is the week that contains the year's first Thursday. So 1 January can belong to week 52 or 53 of the previous year, and 31 December to week 1 of the next. Do not compute weeks by dividing the day of the year by seven; use a library that implements ISO weeks (in Python, `date.isocalendar()`).
- **The period type must match the data set.** Sending `2026W45` to monthly Child Health gave conflict `E8021`, “Data set not usable with period(s)”.
- **Time zones.** A dose given at 23:30 on 31 October in Freetown is an October dose. Convert timestamps to the country's local date *before* you assign a period, especially if your source stores times in UTC.

Turning a date into a period is something your integration does for every record. Here it is in Python for the two most common types:

```python
from datetime import date

def monthly(d: date) -> str:
    return f"{d.year}{d.month:02d}"          # 2026-11-03 -> "202611"

def weekly(d: date) -> str:
    iso_year, iso_week, _ = d.isocalendar()  # ISO year can differ from d.year
    return f"{iso_year}W{iso_week}"           # 2026-11-03 -> "2026W45"

assert monthly(date(2026, 11, 3)) == "202611"
assert weekly(date(2026, 11, 3)) == "2026W45"
assert weekly(date(2027, 1, 1)) == "2026W53"  # 1 Jan 2027 is in the last ISO week of 2026
```

### Relative periods

When you *read* data, you can also use **relative periods** such as `LAST_12_MONTHS`, `THIS_YEAR` or `LAST_4_QUARTERS`. They are resolved on the server, relative to today. They are for analytics and dashboards ([Part 10](../10-analytics/)). You never send data to a relative period.

## Putting it together

You now know four of the five coordinates of a data value. For one value of Measles doses given at Ngelehun CHC in November 2026, they are:

| Coordinate | Value | Meaning |
|---|---|---|
| data set | `BfMAe6Itzgt` | Child Health (monthly) |
| data element | `YtbsuPPo010` | Measles doses given |
| org unit | `DiszpKrYNg8` | Ngelehun CHC |
| period | `202611` | November 2026 |
| category option combo | ? | which split: fixed or outreach, under or over one year |

That question mark is the category model. It is the next two chapters, and it is where most integrations go wrong.

## Sources

- DHIS2 2.43 Web API documentation, *Overview*, “Date and period format” and “Period types” ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html)).
- DHIS2 2.43 user documentation, *Configure metadata*: data elements (aggregation types, storing zero values) and data sets ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html)).
- ISO 8601 week dates, as implemented by Python's `date.isocalendar()` ([docs.python.org](https://docs.python.org/3/library/datetime.html#datetime.date.isocalendar)).
- Metadata, period types and import results recorded on the public demo, DHIS2 2.43.3, December 2026.

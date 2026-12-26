---
title: "Data elements, data sets and periods"
description: "A data value answers five questions: what was counted, how it is split, where, when, and for which reporting stream. This part covers the “what” (data elements), the forms that group them (data sets) and the “when” (periods and their codes)."
sidebar:
  order: 4
  label: "4. Data elements, data sets and periods"
---

Every aggregate data value in DHIS2 answers a handful of questions:

- **What** was counted? A **data element**, such as *Measles doses given*.
- **How** is it split? A **category option combo**, such as *Fixed, <1y*. That is the subject of Parts [5](../category-model/) and [6](../category-model-in-practice/).
- **Where**? An **org unit**, such as Ngelehun CHC ([Part 3](../org-units/)).
- **When**? A **period**, such as November 2026.
- **For which reporting stream?** An **attribute option combo**, usually “default” (also [Part 5](../category-model/#layer-5-attribute-categories-and-attribute-option-combos)).

This part covers the “what” and the “when”, plus the **data set**, the form that ties data elements to org units and a reporting frequency.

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

**domainType** is `AGGREGATE` or `TRACKER`. Aggregate data elements hold counts for a place and period. Tracker data elements hold values recorded in a tracker event, about one person, such as *MCH Measles dose* (a yes/no checkbox in the Child Programme). The two are separate objects even when they describe the same thing, and you cannot send aggregate data to a tracker data element. [Part 9](../tracker-basics/) shows how tracker values are counted into aggregate numbers.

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

DHIS2 checks values against the type. In dry runs on 2.43.3, `"abc"` for a `NUMBER` was rejected (conflict `E8122`), but `-3` was accepted (`p4-not-a-number.json` and `p4-negative.json` in `examples/dhis2/dryruns/`; [Part 2](../talking-to-dhis2/#trying-a-write-without-storing-it) shows how to send them), because a negative number is still a number. Measles doses given would be better typed as `INTEGER_ZERO_OR_POSITIVE`. You cannot change that, but your integration can refuse to send nonsense in the first place.

**aggregationType** says how values combine when DHIS2 adds up across places and periods. `SUM` is by far the most common: three months of doses add up to a quarter's doses. Population figures use `AVERAGE_SUM_ORG_UNIT`, summed across places but averaged across time, because you do not add the population of January to the population of February. The demo's *Total population < 1 year* (`DTVRnCGamkV`) uses exactly that.

**zeroIsSignificant** is about zeros. The documentation says that, by default, DHIS2 does not store zeros entered in the data entry module, unless the data element is set to store them. Zeros matter for integrations because “0 doses” and “no report” are different facts. In our test on 2.43.3, the API **did** store a `0` for Measles doses given even though `zeroIsSignificant` is false. That disagrees with the setting, so do not rely on it: another version, or a later 2.43 patch, may skip such zeros on import, as the data entry app does. An integration should read `zeroIsSignificant` and expect a zero it sent to a non-significant data element to come back as nothing ([Part 13](../designing-an-integration/#zeros-and-deletions)). Whether zeros then appear in analytics depends on a system setting. Agree with the HMIS team whether you should send zeros at all; many countries prefer to.

One more change in 2.43 worth knowing: sending an **empty** value is now an error (`E8120`, “value is required”; `p4-empty-value.json`). Older integrations sometimes sent an empty value to clear a cell; in 2.43 you delete with `importStrategy=DELETE` instead ([Part 8](../aggregate-data-exchange/)).

**optionSet**, when set, limits the data element to a fixed list of coded answers. The demo's facility assessment scores equipment from 1 to 5: *Glucometer is present* (`y3S3a9e4ugi`) uses the option set *Score 1 to 5* (`SokRAajDrRz`), whose options have the codes `1` to `5`. You send the option's **code**. The data element belongs to the yearly data set *Facility Assessment* (`V8MHeZHIrcP`), so a value needs a yearly period, such as `2025`. A dry run for Ngelehun CHC in 2025 with `4` succeeds (`p4-option-valid.json`); with `7` it fails with `E8123`, “value `7` is no valid option for data element `y3S3a9e4ugi`” (`p4-option-invalid.json`). Option sets are used far more in tracker programmes than in aggregate forms, and they are what DHIS2 maps to FHIR ValueSets ([Part 12](../dhis2-and-fhir/)).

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

So Child Health has 31 data elements, is reported **monthly** by 1,161 org units, and has the default attribute combo (more on that in [Part 5](../category-model/#layer-5-attribute-categories-and-attribute-option-combos)). The other properties control *when* data may be entered:

- **openFuturePeriods**: how many future periods are open. The current period counts as one of them: with 10, on 19 December 2026, a dry run accepted `202709` (nine months ahead) and refused `202710` with conflict `E8030`, “Untimely data entry for data set”. The user documentation describes the setting as if the current period did not count, so test the boundary on your instance rather than trusting the number.
- **expiryDays**: how many days after a period ends it stays open. `0` means never close. A country that closes monthly reports ten days after month end would set 10. Late data then needs special permission.
- **dataInputPeriods**: optional explicit windows when particular periods may be entered.
- **timelyDays**: how many days after the period a report still counts as **on time**, for timeliness statistics.

A data element can be in several data sets. That sounds harmless, but it has a sharp edge. As [Part 6](../category-model-in-practice/) shows, the same data element can be split differently in different data sets. That is why you should always say which data set you are reporting for.

### Approval locks a month

Many national instances **approve** data: a district officer reviews a month's reports and approves them, then the region, then the ministry. Approval is set up as a **data approval workflow**, with one or more **approval levels** (each tied to an org unit level), and the workflow is assigned to the data set. Once a month is approved for an org unit, its data is locked: further imports for those cells are refused, in 2.43.3 with conflict `E8033`, “Untimely data entry (already approved)”, until someone with the authority unapproves it.

For an integration this matters in two ways. A design that resends the last three months on every run ([Part 13](../designing-an-integration/#periods-and-late-data)) will hit approved months, and with `atomic=true` the whole send is refused. And you will be offered `force=true`, which the 2.43 documentation describes as a superuser-only override of approval, input periods and expiry; an integration should never use it, because it overrides decisions people made on purpose. Ask the HMIS team whether the data set has a workflow (`GET /api/dataSets/{id}?fields=workflow[name,dataApprovalLevels[name,orgUnitLevel]]`) and how long after month end approval usually happens. This guide describes approval from the documentation and the 2.43.3 source; it does not demonstrate it.

### Completing a data set

When a facility finishes its monthly report, it marks the data set **complete**. Completeness drives the reporting-rate statistics that managers watch closely (“what share of facilities reported this month?”). An integration that sends a full report can mark it complete in the same request by adding `completeDate` to the data value set, as shown in [Part 8](../aggregate-data-exchange/#a-data-value-set). Ask the HMIS team whether they want your integration to do that. If the integration covers only some of a form's data elements, the answer is usually no.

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

These codes are often called ISO period codes, because they are based on ISO 8601 dates and weeks. They, and the period code below, assume the instance uses the ISO 8601 calendar, as the demo does. DHIS2 has a system-wide calendar setting with other choices, such as Ethiopian and Nepali, and `GET /api/system/info?fields=calendar` tells you which one an instance uses: the demo answers `{"calendar":"iso8601"}`. If an instance answers anything else, ask its HMIS team how its periods are written before you compute any.

A few things trip people up:

- **Monthly is `yyyyMM`, with no dash.** `202611`, not `2026-11`. In our tests 2.43.3 also accepted `2026-11`, but the documented format is `202611`; use that.
- **Weeks are ISO weeks.** An ISO week starts on Monday, and week 1 is the week that contains the year's first Thursday. So 1 January can belong to week 52 or 53 of the previous year, and 31 December to week 1 of the next. Do not compute weeks by dividing the day of the year by seven; use a library that implements ISO weeks (in Python, `date.isocalendar()`).
- **The period type must match the data set.** Sending `2026W45` to monthly Child Health gave conflict `E8021`, “Data set not usable with period(s)” (`p4-weekly-period.json`).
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

When you *read* data, you can also use **relative periods** such as `LAST_12_MONTHS`, `THIS_YEAR` or `LAST_4_QUARTERS`. They are resolved on the server, relative to today. They are for analytics and dashboards ([Part 10](../analytics/)). You never send data to a relative period.

## Putting it together

You now know four of the five coordinates of a data value. For one value of Measles doses given at Ngelehun CHC in November 2026, they are:

| Coordinate | Value | Meaning |
|---|---|---|
| data set | `BfMAe6Itzgt` | Child Health (monthly) |
| data element | `YtbsuPPo010` | Measles doses given |
| org unit | `DiszpKrYNg8` | Ngelehun CHC |
| period | `202611` | November 2026 |
| category option combo | ? | which split: fixed or outreach, under or over one year |

That question mark is the category model. It is the next two parts, and it is where most integrations go wrong.

## Things to try

1. What are the period type, open future periods and expiry days of the data set *EPI Stock* (`TuL8IOPzpHh`)? Can you send data for the current month? To find out, dry-run one value for the current month. EPI Stock reports also need an attribute option combo, which [Part 5](../category-model/#layer-5-attribute-categories-and-attribute-option-combos) explains; use `sSeEjeQ0Rgt`, as in `examples/dhis2/dryruns/p4-current-month.json` (change its `period` to the current month). The data element is *Stock PHU dispensed BCG* (`p1MDHOT6ENy`), which is not split, so its option combo is the default one, `HllvX50cXC0` ([Part 5](../category-model/#the-default-combo)):

   ```json
   { "dataSet": "TuL8IOPzpHh", "period": "202612", "orgUnit": "DiszpKrYNg8", "attributeOptionCombo": "sSeEjeQ0Rgt",
     "dataValues": [{ "dataElement": "p1MDHOT6ENy", "categoryOptionCombo": "HllvX50cXC0", "value": "1" }] }
   ```

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/dataSets/TuL8IOPzpHh?fields=name,periodType,openFuturePeriods,expiryDays"
   ```

   ```json
   {"name":"EPI Stock","periodType":"Monthly","expiryDays":0.0,"openFuturePeriods":0}
   ```

   Monthly, no future periods, never closes. The current month counts as a future period, so with `openFuturePeriods` 0 it is refused until the month is over: in December 2026 the dry run for `202612` gave `E8030`, “Untimely data entry for data set TuL8IOPzpHh and period(s): `[202612]`”, and the same value for `202611` was accepted. `examples/dhis2/dryruns/run.py` sends this payload for whatever month it is run in and expects `E8030`.

   </details>

2. Write the period strings for: ISO week 2 of 2027; April to June 2026; March and April 2026 as a bi-month.

   <details><summary>What you should see</summary>

   `2027W2`, `2026Q2` and `202602B`: in the bi-month format the two digits are the bi-month's number (March–April is the second), not a month.

   </details>

3. Write two more functions in the style of `monthly()` above: `quarterly(d)`, which gives `2026Q4` for any day from October to December 2026, and `financial_july(d)`, which gives the financial year that starts in July, such as `2026July` for July 2026 to June 2027. Then make these three asserts pass:

   ```python
   assert quarterly(date(2026, 11, 3)) == "2026Q4"
   assert financial_july(date(2026, 7, 1)) == "2026July"
   assert financial_july(date(2027, 6, 30)) == "2026July"
   ```

   <details><summary>What you should see</summary>

   One answer is `examples/dhis2/periods.py`, with all four functions and their asserts. From the root of the guides repository, `python3 examples/dhis2/periods.py` prints:

   <!-- check-output dir=examples/dhis2 run="python3 periods.py" -->
   ```text
   all period checks pass
   ```

   The quarter is `(month - 1) // 3 + 1`. A financial year is named after the year it starts in, so a day in January to June belongs to the one that started the year before. The last assert catches the easiest mistake, using the date's own year: 30 June 2027 is still in `2026July`.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Overview*, “Date and period format” and “Period types” ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html)).
- DHIS2 2.43 user documentation, *Configure metadata*: data elements (aggregation types, storing zero values) and data sets ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html)).
- DHIS2 2.43 user documentation, *System settings*, “Calendar” ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/system-settings.html)).
- ISO 8601 week dates, as implemented by Python's `date.isocalendar()` ([docs.python.org](https://docs.python.org/3/library/datetime.html#datetime.date.isocalendar)).
- Metadata, period types, the system calendar and dry-run results recorded on the public demo, DHIS2 2.43.3, December 2026; the option set and current-month dry runs on 26 December 2026. The stored zero is checked in CI on the copy of the demo, by `examples/dhis2/demo/part8_on_copy.py`.

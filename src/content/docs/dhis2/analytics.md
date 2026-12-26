---
title: "Analytics"
description: "How DHIS2 turns stored data into totals, indicators, pivot tables and dashboards: the analytics tables, the analytics API with its dx, pe and ou dimensions, and why data you send today may not show up until tomorrow."
sidebar:
  order: 10
  label: "10. Analytics"
---

Data goes into DHIS2 through the data value APIs. It comes out, as totals, indicators, charts and dashboards, through **analytics**. An integration developer needs analytics for two reasons: to check that data arrived and produces the expected indicator, and to explain to the people who use the numbers what your integration changes.

## Analytics tables

DHIS2 does not compute a dashboard by adding up raw data values on every request. That would be far too slow for a country with a thousand facilities and years of history. Instead, a background job copies the raw data into **analytics tables**, pre-joined with the org unit hierarchy, the periods and the categories, so that “Bo district, third quarter, under-one cells” is a fast lookup.

The consequence: **analytics shows the data as it was when the tables were last built.** Data you send now is in the database at once, and visible through `GET /api/dataValueSets`, but it appears in analytics, indicators and dashboards only after the next run. On the demo the tables are rebuilt overnight:

```bash
curl -s -u $AUTH "$DHIS2/api/system/info?fields=lastAnalyticsTableSuccess,intervalSinceLastAnalyticsTableSuccess,lastAnalyticsTableRuntime"
```

```json
{
  "lastAnalyticsTableSuccess": "2026-12-19T01:13:40.043",
  "intervalSinceLastAnalyticsTableSuccess": "9 h, 38 m, 4 s",
  "lastAnalyticsTableRuntime": "00:03:15.912"
}
```

National instances usually run analytics nightly too, because a full run can take hours. Some also run **continuous analytics**, which refreshes the latest data every few minutes. Ask the HMIS team which they use, so you can tell users when your data will appear.

:::caution[Empty rows on the public demo]
If every analytics request in this part answers with `"rows": []`, or with error `E7154`, "Analytics tables may be outdated", the public demo's analytics tables are not ready, even if `/api/system/info` reports a recent `lastAnalyticsTableSuccess`. That happened in December 2026. The raw data is still there (the `dataValueSets` requests in [Part 8](../aggregate-data-exchange/) still work). Use the workbench's copy of the demo, [set up on the guide's first page](../#a-copy-of-the-demo-on-your-computer), where you build the tables yourself.
:::

One more layer can hide new numbers: many instances **cache** analytics answers, for minutes or hours, as a system setting. A value can then stay stale even after the tables are rebuilt. If an analytics answer does not change when you expect it to, ask the HMIS team about the cache before you suspect your data.

Users with the right authority can start a run with `POST /api/resourceTables/analytics`. Parameters such as `lastYears=1`, `skipEvents=true` and `skipEnrollment=true` limit it to recent aggregate data. On a production server, leave this to the administrators: an unexpected run can slow the whole system.

## The analytics API

`GET /api/analytics` answers questions shaped as **dimensions**. Three core dimensions describe almost every question:

| Dimension | Short name | Holds | Example |
|---|---|---|---|
| data | `dx` | data elements, indicators, program indicators, reporting rates | `dx:FbKK4ofIv5R` (Measles Coverage <1y) |
| period | `pe` | ISO periods or relative periods | `pe:202609`, `pe:LAST_12_MONTHS` |
| org unit | `ou` | org units, levels, groups | `ou:O6uvpzGd5pu` (Bo), `ou:LEVEL-2` |

Each can be a **dimension** (it becomes a column in the result) or a **filter** (it narrows the result but does not appear in it). Bo district, three months, coverage and doses:

```bash
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:FbKK4ofIv5R;YtbsuPPo010&dimension=pe:202607;202608;202609&filter=ou:O6uvpzGd5pu"
```

```json
{
  "headers": [ { "name": "dx" }, { "name": "pe" }, { "name": "value" } ],
  "rows": [
    [ "FbKK4ofIv5R", "202607", "20.02" ],
    [ "FbKK4ofIv5R", "202608", "49.15" ],
    [ "FbKK4ofIv5R", "202609", "48.34" ],
    [ "YtbsuPPo010", "202607", "384" ],
    [ "YtbsuPPo010", "202609", "910" ],
    [ "YtbsuPPo010", "202608", "925" ]
  ],
  "metaData": { "items": { "FbKK4ofIv5R": { "name": "Measles Coverage <1y" }, "...": "..." } }
}
```

The response is a table: `headers` name the columns, `rows` hold the values (all as strings), and `metaData.items` translates the UIDs into names. Note that `YtbsuPPo010` here is the **total** of all four cells (910 in September), while the coverage indicator uses only the two <1y cells (848). Rows come back in no guaranteed order.

### Splitting by category

Add the special dimension `co` to split a data element into its category option combos:

```bash
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:YtbsuPPo010&dimension=co&dimension=pe:202609&filter=ou:DiszpKrYNg8"
```

```json
{ "rows": [
  [ "YtbsuPPo010", "Prlt0C1RF0s", "202609", "4" ],
  [ "YtbsuPPo010", "V6L425pT3A0", "202609", "12" ],
  [ "YtbsuPPo010", "psbwp3CQEhs", "202609", "2" ],
  [ "YtbsuPPo010", "hEFKSsPV5et", "202609", "23" ]
] }
```

That is the four cells for Ngelehun CHC in September 2026: Fixed <1y 4, Outreach <1y 12, Fixed >1y 2, Outreach >1y 23. You can also address one cell directly as `dx:YtbsuPPo010.Prlt0C1RF0s`, or use a category itself as a dimension by its UID: `dimension=YNZyaJHiHYq` splits by the age category, and for Bo in September gives 848 for <1y and 62 for >1y.

### Levels, groups and relative periods

Org unit dimensions can be expanded on the server:

- `ou:ImspTQPwCqd;LEVEL-2` means “every district under Sierra Leone”. The org unit you name sets the boundary; it is not itself in the result.
- `ou:O6uvpzGd5pu;LEVEL-4` means “every facility in Bo” (22 had measles data in September 2026).
- `ou:OU_GROUP-CXw2yu5fodb` means “every CHC”.

Measles coverage by district for the third quarter of 2026:

```bash
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:FbKK4ofIv5R&dimension=ou:ImspTQPwCqd;LEVEL-2&filter=pe:2026Q3"
```

It returns the 13 districts, from Western Area at 60.38 and Bo at 39.07 down to Kono at 8.96. Periods can be **relative**: `pe:LAST_12_MONTHS`, `pe:THIS_YEAR`, `pe:LAST_4_QUARTERS`. They are resolved against today's date, which makes them perfect for dashboards and dangerous for reproducible tests. Use fixed periods when you check your integration.

### Getting data values out of analytics

Two variants are useful for integrations:

- `GET /api/analytics/dataValueSet.json?...` returns the analytics result in data value set format, ready to import into another DHIS2. Values are marked with the comment `[aggregated]`.
- `GET /api/analytics/rawData.json?...` returns the underlying values without totals, for when you want to process them yourself.

This part covers aggregate analytics only. Tracker and event data has its own analytics endpoints, such as `GET /api/analytics/events/query/{program}` for a list of events and `/api/analytics/events/aggregate/{program}` for counts, with program stages and data elements as dimensions. The [2.43 analytics documentation](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/analytics.html) describes them; [Part 9](../tracker-basics/#from-tracker-to-aggregate) shows how program indicators turn tracker data into aggregate numbers.

## Pivot tables, charts and dashboards

The **Data Visualizer** app builds pivot tables and charts by choosing dimensions with a mouse. Saved visualisations are metadata objects, so you can find them through the API:

```bash
curl -sg -u $AUTH "$DHIS2/api/visualizations?filter=name:ilike:measles&fields=id,name,type&paging=false"
```

The demo has fifteen, from a pivot table of *Measles + Yellow fever doses by Gender* to a scatter plot of *Dropout rate v Coverage <1y per district*. A **dashboard** is a page of visualisations, maps and text. The demo's *Immunization* dashboard (`TAMlzYkstb7`) has 17 items.

Open them in the browser (log in at `$DHIS2` and choose *Dashboard*) and you will see the numbers your integration feeds. That is worth doing before you design a mapping: the dashboard shows which cells the programme actually looks at.

## Checking that your data arrived

After an integration sends data, check in two steps:

1. **Immediately, read the raw values back** with `GET /api/dataValueSets` ([Part 8](../aggregate-data-exchange/#reading-data-back)). This proves DHIS2 stored exactly what you sent, in the cells you intended.
2. **After the next analytics run, query the indicator** with `GET /api/analytics` for the same org unit and period, and compare it with the value you expect. This proves the data flows through to what people see.

Step 2 catches mistakes that step 1 cannot. If a value sits in a cell the indicator does not read ([Part 6, Example 7](../category-model-in-practice/#example-7-the-wrong-cell-that-dhis2-accepts)), step 1 looks perfect and step 2 shows the indicator unchanged. [Part 14](../capstone/) does both.

## Things to try

1. On 24 December 2026, which months does `pe:LAST_3_MONTHS` cover?

   <details><summary>What you should see</summary>

   September, October and November 2026. Relative periods count back from the last complete period; the current month is not included.

   </details>

2. Ask analytics for the four *Measles doses given* cells at Ngelehun CHC in September 2026, split by option combo. How do you know the answer is right?

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:YtbsuPPo010&dimension=co&dimension=pe:202609&filter=ou:DiszpKrYNg8"
   ```

   Four rows, one per combo, with 4, 12, 2 and 23: the same as the raw values from `dataValueSets` ([Part 7's exercise](../indicators/#things-to-try)). Analytics should agree with the raw data for a single facility and month; if it returns no rows, the demo's tables are not ready ([above](#analytics-tables)) and your copy of the demo is the place to try.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Analytics*: dimensions, `co`, org unit levels and groups, relative periods, `dataValueSet` and `rawData` formats ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/analytics.html)).
- DHIS2 2.43 Web API documentation, *Maintenance*: generating analytics tables, `lastYears` and continuous analytics ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/maintenance.html)).
- Analytics responses, visualisations, dashboards and analytics timing recorded on the public demo, DHIS2 2.43.3, December 2026.

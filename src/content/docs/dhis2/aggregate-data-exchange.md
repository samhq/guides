---
title: "Aggregate data exchange"
description: "How to send aggregate data into DHIS2 with the dataValueSets API, read the import summary, use dry runs, id schemes and import strategies, and when to use ADX. With the behaviour changes in DHIS2 2.43."
sidebar:
  order: 8
  label: "8. Aggregate data exchange"
---

This part is about the moment of truth: sending numbers into DHIS2. The main tool is one endpoint, `POST /api/dataValueSets`. You will learn its format, how to read what it answers, how to test without writing (dry runs), and what changed in DHIS2 2.43, which matters if you have read older tutorials.

:::caution[Write to your own copy, not the public demo]
The public demo is shared by everyone. Run the examples in this part that store data against the workbench's copy of the demo ([set up on the guide's first page](../#a-copy-of-the-demo-on-your-computer)), with `DHIS2=http://localhost:8080`. The copy needs Docker on your own computer; the guide's codespace has only the empty DHIS2 of [Part 15](../setting-up-from-scratch/), so there you can follow the dry runs but not the writes. On the public demo, add `dryRun=true` to every request that writes: DHIS2 then checks everything and stores nothing, as [below](#dry-runs).
:::

Everything here was run on DHIS2 2.43.3, on a copy of the demo. The examples write to **December 2026 at Ngelehun CHC**, a month the demo has no data for, and delete their values at the end. They read and write payload files such as `dvs.json`; keep them in a scratch folder of their own, outside the repository, and run the commands there:

```bash
mkdir -p /tmp/dhis2-part8 && cd /tmp/dhis2-part8
```

## A data value set

A **data value set** is a batch of data values. The usual shape is one report: one data set, one period, one org unit, many values.

```json
{
  "dataSet": "BfMAe6Itzgt",
  "period": "202612",
  "orgUnit": "DiszpKrYNg8",
  "dataValues": [
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "9" },
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "3" }
  ]
}
```

That is “Ngelehun CHC, Child Health, December 2026: 9 measles doses Fixed <1y and 3 Outreach <1y”. Values are strings in JSON, even numbers. Other fields you can add at the top level:

- `attributeOptionCombo`: needed when the data set has an attribute combo ([Part 5](../category-model/)). Leave it out for default.
- `completeDate`: marks the report complete, as in `"completeDate": "2026-12-19"`. DHIS2 then creates a completeness registration, the record behind reporting-rate statistics.

Each value can also carry a `comment` and a `followup` flag. And you can move `period` and `orgUnit` into each value instead of the top, to send values for many places and periods in one batch. Keep `dataSet` at the top either way; [Part 6](../category-model-in-practice/) showed why.

Save the JSON above as `dvs.json` in that folder. Check it first with a dry run, which stores nothing and is safe anywhere ([Dry runs](#dry-runs) explains it):

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs.json "$DHIS2/api/dataValueSets?dryRun=true" | python3 -m json.tool
```

Then, on your own copy, send it for real:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs.json "$DHIS2/api/dataValueSets" | python3 -m json.tool
```

## Reading the import summary

The response is a web message wrapping an **import summary**. Trimmed:

```json
{
  "httpStatus": "OK",
  "httpStatusCode": 200,
  "status": "OK",
  "message": "Import was successful.",
  "response": {
    "responseType": "ImportSummary",
    "status": "SUCCESS",
    "importOptions": { "dryRun": false, "importStrategy": "CREATE_AND_UPDATE", "atomic": false, "...": "..." },
    "importCount": { "imported": 0, "updated": 2, "ignored": 0, "deleted": 0 },
    "conflicts": [],
    "rejectedIndexes": [],
    "dataSetComplete": "false"
  }
}
```

The parts to check, in order:

1. **HTTP status and `status`.** `200`/`OK` means everything was stored. `200`/`WARNING` means some values were stored and some were not. `409`/`ERROR` means nothing was stored.
2. **`conflicts`.** Each conflict has an `errorCode`, a human `value` and the `indexes` of the data values it concerns (positions in your `dataValues` array, from 0). An index of `-1` means the problem is not tied to one value, such as an unknown data set.
3. **`rejectedIndexes`.** Every value that was not stored, when the status is not `ERROR`. If you sent 20 values and this lists 3, the other 17 were stored. When the whole set is refused (status `ERROR`, HTTP 409), nothing is stored and `rejectedIndexes` can be empty; conflicts about the set as a whole, and some about unknown identifiers, carry the index `-1`.
4. **`importCount`.** How many values were imported, updated, ignored and deleted. See the next section before you rely on it.

### What changed in 2.43: counts

The 2.43 release notes say the data import was fundamentally rewritten to improve performance: instead of handling values one by one, DHIS2 now sends bulk SQL operations to the database. The task log of an import shows what that means: “Upserting group ds=BfMAe6Itzgt (2 values)”. An *upsert* inserts or updates in one step, so DHIS2 no longer distinguishes new values from changed ones.

On 2.43.3 we observed the counts below. `examples/dhis2/demo/part8_on_copy.py` sends each of these payloads, and those of the strategies below, on your copy and checks every result; read it for the exact requests, or run it from `examples/dhis2` with `python3 demo/part8_on_copy.py`:

| What was sent | `importCount` |
|---|---|
| two values for a month with no data | `imported 0, updated 2` |
| the same two values again, unchanged | `imported 0, updated 2` |
| one of them changed | `imported 0, updated 2` |
| the same two as a dry run | `imported 0, updated 2` |
| the two with `importStrategy=DELETE` | `deleted 2` |

So in 2.43, **`updated` means “stored”**. It does not tell you whether a value was new, changed or identical. Older documentation (and the 2.43 documentation, which has not caught up) describes unchanged values as “ignored” and new values as “imported”. Do not build logic on those counts. To know what DHIS2 holds, read it back (below).

### Import strategies

The `importStrategy` parameter is documented as `CREATE_AND_UPDATE` (the default), `CREATE`, `UPDATE` or `DELETE`. On 2.43.3:

- `CREATE_AND_UPDATE` stores everything. This is what you want almost always.
- `DELETE` deletes the listed values (the `value` you send is ignored).
- `CREATE` **overwrote an existing value** in our test (we sent 99 for a cell holding 4; it became 99), and `UPDATE` created a value that did not exist.

So in 2.43.3 `CREATE` and `UPDATE` behave like `CREATE_AND_UPDATE`. If your design depends on “create only, never overwrite”, check it on the exact version you deploy against, and prefer to read first and decide in your own code.

## Dry runs

Add `dryRun=true` and DHIS2 validates everything (references, combos, periods, value types, locks) without storing anything:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs.json "$DHIS2/api/dataValueSets?dryRun=true"
```

The response looks exactly like a real import, including the counts. A dry run is the single most useful habit in integration work. Use it:

- every time you change your mapping,
- as the first step of every scheduled run, before the real send,
- when a new DHIS2 version is installed.

A dry run cannot tell you whether a number is *right*, only whether DHIS2 *would accept it*. [Part 6](../category-model-in-practice/), Example 7, showed what that difference can cost.

## When something goes wrong

### Two kinds of conflict

In 2.43.3, conflicts come in two kinds with different consequences:

- **Set-level problems** reject the **whole data value set**. A COC the data set does not allow, an AOC that does not fit, a period of the wrong type, a period that is closed: all values are rejected, even the valid ones. Example 5 in [Part 6](../category-model-in-practice/#example-5-one-bad-value-rejects-the-whole-report) showed one bad COC taking a good value down with it.
- **Value-level problems** reject **only that value**. A non-number in a number field, say. The rest is stored, and the response says `WARNING`.

To see one, write the same report with `x` as its second value, as `dvs-x.json`, and send it to your copy:

```bash
cat > dvs-x.json <<'EOF'
{ "dataSet": "BfMAe6Itzgt", "period": "202612", "orgUnit": "DiszpKrYNg8",
  "dataValues": [
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "9" },
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "x" } ] }
EOF
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs-x.json "$DHIS2/api/dataValueSets" | python3 -m json.tool
```

Trimmed:

```json
{
  "httpStatusCode": 200,
  "status": "WARNING",
  "response": {
    "importCount": { "imported": 0, "updated": 1, "ignored": 1, "deleted": 0 },
    "conflicts": [ { "errorCode": "E8122", "value": "Value #1 value `x` is no valid NUMBER: value_not_numeric", "indexes": [1] } ],
    "rejectedIndexes": [1],
    "...": "..."
  },
  "...": "..."
}
```

The first value, 9, was stored; the cell that got `x` keeps the value it had.

### All or nothing: atomic

Partial imports are dangerous for reports: half a form looks like a real, low number. 2.43.3 has an `atomic` import option (it appears in `importOptions`, though the 2.43 data API documentation does not describe it). With `atomic=true`, any invalid value rejects everything. Send `dvs-x.json` again, atomically:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs-x.json "$DHIS2/api/dataValueSets?atomic=true"
```

The answer, in short:

```
409  E8000  Atomic mode requires all values to be valid but only 1/2 were.
            First issue: Value #1 value `x` is no valid NUMBER: value_not_numeric
```

For an integration that sends whole reports, all-or-nothing is usually what you want. Because the option is undocumented in 2.43, check it on your target version, and keep your own check of `rejectedIndexes` either way.

### Error codes you will meet

These are the conflicts we triggered on 2.43.3 while writing this guide. The `E8xxx` codes are new in 2.43; see the box below for older versions.

| Code | Meaning | Typical cause |
|---|---|---|
| `E8002` | data set detection failed, found multiple sets | no `dataSet` given and the data element is in several |
| `E8004` | data set UID not valid | a code sent where a UID was expected (set `idScheme`) |
| `E8010` | current user cannot enter data for data set | no data write sharing on the data set for this user ([Part 15](../setting-up-from-scratch/#an-integration-user-not-a-superuser)) |
| `E8011` | current user cannot enter data for org unit | org unit outside the user's data capture scope |
| `E8012` | current user cannot enter data for category option | no data write sharing on a category option |
| `E8020` | data set not usable with data element | the data element is not in that data set |
| `E8021` | data set not usable with period | wrong period type (weekly into a monthly set) |
| `E8022` | data set not usable with org unit | data set not assigned to that org unit (a superuser is stopped too) |
| `E8023` | data set not usable with attribute option combo | missing or wrong AOC |
| `E8024` | data set + data element not usable with COC | missing COC (default) or a COC from another combo |
| `E8030` | untimely data entry for data set | period beyond `openFuturePeriods`, or expired |
| `E8031` | untimely data entry for org unit | org unit closed for that period |
| `E8032` | untimely data entry for attribute option combo | attribute option outside its start/end dates |
| `E8033` | untimely data entry (already approved) | the month is approved and locked ([Part 4](../data-elements-data-sets-and-periods/#approval-locks-a-month)); from the 2.43.3 source, not triggered here |
| `E8104` | data element UID not valid | a code sent without `dataElementIdScheme=CODE` |
| `E8108` | category option combo not found | a category or option code that does not match, in ADX |
| `E8120` | value is required | empty value (use `DELETE` to remove values in 2.43) |
| `E8122` | not a valid value for the value type | `"abc"` in a NUMBER field |
| `E8123` | not a valid option | a value that is not a code in the data element's option set |

Treat any conflict as a stop signal for that report: log it with the payload, fix the cause, and resend. Never “retry until it works”.

:::note[If your instance is 2.40 to 2.42]
Many national instances run a version or two behind. On those versions:

- **The error codes are different.** 2.42 has none of the `E8xxx` codes; its data value errors are `E7600` to `E7645`, with other wording and grouping, for example `E7613`, “Category option combo not found or not accessible for writing data”. Match on the meaning, and log the full message, not only the code.
- **The counts mean what the documentation says**: `imported` for new values, `updated` for changed ones, `ignored` for unchanged or refused ones. The 2.43 behaviour above does not apply.
- **`atomic` may not exist.** It is undocumented even in 2.43; test it on your version, and check `rejectedIndexes` yourself either way.
- **Zeros** for a data element with `zeroIsSignificant=false` may be skipped on import ([Part 4](../data-elements-data-sets-and-periods/#data-elements)).

Ask the HMIS team which version they run (`GET /api/system/info`, field `version`), and test against that version, not the demo's.
:::

## Id schemes: sending codes instead of UIDs

By default every identifier in a data value set is a UID. If your mapping uses **codes** ([Part 2](../talking-to-dhis2/)), say so with id scheme parameters:

```bash
cat > dvs-codes.json <<'EOF'
{
  "dataSet": "DS_359711",
  "period": "202612",
  "orgUnit": "OU_559",
  "dataValues": [
    { "dataElement": "DE_34", "categoryOptionCombo": "COC_292", "value": "9" }
  ]
}
EOF
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs-codes.json "$DHIS2/api/dataValueSets?idScheme=CODE&dryRun=true"
```

`idScheme` sets the scheme for everything. More specific parameters override it: `dataSetIdScheme`, `dataElementIdScheme`, `orgUnitIdScheme`, `categoryOptionComboIdScheme`, `attributeOptionComboIdScheme`. So `idScheme=CODE&orgUnitIdScheme=UID` means “codes everywhere except org units”. The same parameters can go inside the JSON payload, where they take precedence over the URL.

Forget the scheme and you get `E8004` or `E8104`: DHIS2 read your codes as UIDs.

## Reading data back

To check what DHIS2 holds, use the same resource with `GET`:

```bash
curl -s -u $AUTH "$DHIS2/api/dataValueSets?dataSet=BfMAe6Itzgt&period=202612&orgUnit=DiszpKrYNg8" | python3 -m json.tool
```

```json
{
  "dataSet": "BfMAe6Itzgt",
  "period": "202612",
  "orgUnit": "DiszpKrYNg8",
  "attributeOptionCombo": "HllvX50cXC0",
  "dataValues": [
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "3", "storedBy": "admin", "lastUpdated": "...", "...": "..." },
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "9", "storedBy": "admin", "lastUpdated": "...", "...": "..." }
  ]
}
```

Notice that `period`, `orgUnit` and `attributeOptionCombo` sit at the top, not in each value. That follows the request, not the values. `period` moves to the top when the request names exactly one period; with `startDate` and `endDate` each value carries its own `period`, even for a single month. `orgUnit` moves to the top when the request names exactly one org unit; ask for two and each value carries its own `orgUnit` again, even when every value comes from one of them. (`attributeOptionCombo` was at the top in every read we made.) Code that compares a read-back with what it sent must handle both shapes.

Useful parameters:

- `startDate` and `endDate` instead of `period`, for a date range.
- `children=true` to include the org units below the one you name.
- `lastUpdated=2026-12-01` to get only values changed since a date. This is how one DHIS2 synchronises with another.
- `idScheme=CODE` to get codes back instead of UIDs.
- `includeDeleted=true` to see deleted values. Deletion is a soft delete: the value stays in the database with `"deleted": true` and disappears from normal reads.

Reading back after sending is the only reliable way to confirm a write in 2.43, given the counts above. A good integration reads back what it sent and compares.

## Deleting and correcting

**Correcting** is just sending again. The five-part key ([Part 5](../category-model/)) decides which value is replaced. Re-sending the same report is safe, so an integration can be **idempotent**: if a run fails halfway, run it again.

**Deleting** needs `importStrategy=DELETE`:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs.json "$DHIS2/api/dataValueSets?importStrategy=DELETE"
```

```json
{ "status": "OK", "response": { "importCount": { "imported": 0, "updated": 0, "ignored": 0, "deleted": 2 } } }
```

Think about deletion when you design an integration. Suppose last month your system counted 3 outreach doses and sent them, then a record was corrected and the count is now 0. If you simply stop sending that cell, DHIS2 still holds 3. Your integration must either send the 0 explicitly or delete the value, and the HMIS team should decide which.

Deleting values does **not** undo a completeness registration made with `completeDate`. Remove that separately with `DELETE /api/completeDataSetRegistrations?ds=…&pe=…&ou=…`.

## Large imports: async

For big batches, add `async=true`. DHIS2 answers at once with a job, and you poll for the result:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs.json "$DHIS2/api/dataValueSets?async=true"
```

```json
{
  "status": "OK",
  "message": "Initiated DATAVALUE_IMPORT (1797678644850)",
  "response": {
    "id": "uatcIXjMPvi",
    "jobType": "DATAVALUE_IMPORT",
    "jobStatus": "NOT_STARTED",
    "relativeNotifierEndpoint": "/api/system/tasks/DATAVALUE_IMPORT/uatcIXjMPvi"
  }
}
```

`GET /api/system/tasks/DATAVALUE_IMPORT/{id}` returns progress messages (“Import complete with status SUCCESS, 0 created, 2 updated, 0 deleted, 0 ignored”), and `GET /api/system/taskSummaries/DATAVALUE_IMPORT/{id}` returns the full import summary when the job is done. For a monthly report from a few hundred facilities, synchronous imports are fine. In our runs the job took 10 to 20 seconds to appear in the task list, so a client that polls at once and finds nothing should wait and ask again, not conclude that the job failed.

This example stored the two values of `dvs.json` again. Delete them, so that your copy is back where this part started:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @dvs.json "$DHIS2/api/dataValueSets?importStrategy=DELETE"
```

Some practice for large or frequent imports, from experience rather than the documentation: send one report (one data set, period and org unit) per data value set rather than one huge batch, so a conflict stops one report, not all of them; keep batches to some thousands of values; and schedule imports away from the nightly analytics run, which competes for the same database. Ask the HMIS team when that run happens.

## Other formats: CSV and ADX

The same endpoint accepts **CSV** (`Content-Type: application/csv`; send the file with `--data-binary` so line breaks survive) and XML. CSV is handy for one-off loads from spreadsheets.

**ADX** (Aggregate Data Exchange) is a standard for aggregate data from IHE (Integrating the Healthcare Enterprise, an organisation that writes profiles of how to use standards such as FHIR for particular jobs), designed with DHIS2 in mind. Its main difference from DHIS2's own format: disaggregations are written as **one attribute per category**, using category and option codes, instead of a COC identifier:

```xml
<adx xmlns="urn:ihe:qrph:adx:2015" exported="2026-12-19T09:00:00Z">
  <group orgUnit="OU_559" period="2026-12-01/P1M" dataSet="DS_359711">
    <dataValue dataElement="DE_34" LOC_FIX_OUTREACH="Fixed" EPI_NUTR_AGE="&lt;1y" value="9"/>
    <dataValue dataElement="DE_34" LOC_FIX_OUTREACH="Outreach" EPI_NUTR_AGE="&lt;1y" value="3"/>
  </group>
</adx>
```

Periods are written as a start date and an ISO 8601 duration: `2026-12-01/P1M` is December 2026, `2026-01-01/P1Y` the year. Send it with `Content-Type: application/adx+xml`.

ADX's appeal is that the sender never needs DHIS2's COC UIDs, only the categories and options, which are easier to agree on between systems. Its weakness is that it depends entirely on clean codes. On 2.43.3 we found:

- The 2.43 documentation says ADX defaults to code ids. In our tests it did not: without `idScheme=CODE` we got `E8004`/`E8104` errors, as if codes were UIDs. Set `idScheme=CODE` explicitly.
- Because the demo's Outreach code contains a line break ([Part 6](../category-model-in-practice/), Example 1), the message above only worked with `categoryOptionIdScheme=NAME`, matching options by name. That is why it says `Fixed` and `Outreach`.
- Exporting ADX with `Accept: application/adx+xml`, as the documentation describes, returned JSON in our tests.

ADX also has a FHIR-based sibling, **mADX**, which represents the same reports as FHIR `Measure` and `MeasureReport` resources. [Part 12](../dhis2-and-fhir/) covers it.

## DHIS2 to DHIS2: the aggregate data exchange service

One more tool, because you will hear about it: DHIS2 has a built-in **aggregate data exchange** service (`/api/aggregateDataExchanges`). It runs analytics queries in one instance (or for program indicators in the same instance) and imports the results as data values, internally or into another DHIS2. It is how many countries turn tracker data into aggregate HMIS numbers, and how regional instances collect data from national ones. The 2.43 release notes add that an exchange now deletes the full scope of possible values before importing, so stale values from earlier runs cannot linger.

If your source is itself DHIS2, use this service instead of writing your own integration.

## Things to try

1. Write a data value set with the two <1y measles cells for Ngelehun CHC in November 2026, values 5 and 2, and send it as a dry run to the public demo. What do the counts say?

   <details><summary>What you should see</summary>

   ```json
   { "dataSet": "BfMAe6Itzgt", "period": "202611", "orgUnit": "DiszpKrYNg8", "dataValues": [
     { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "5" },
     { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "2" } ] }
   ```

   HTTP 200, status `SUCCESS`, `imported 0, updated 2`: in 2.43 every value that would be stored counts as updated, new or not.

   </details>

2. An import answers HTTP 200, status `WARNING`, `updated 19`, `rejectedIndexes: [4]`. What was stored, and what should the integration do?

   <details><summary>What you should see</summary>

   Nineteen values were stored; the fifth value in `dataValues` (index 4) was not. Read its conflict, fix the cause, and resend the report: with replacement sends ([Part 13](../designing-an-integration/#make-every-send-a-replacement)) resending all twenty is safe. With `atomic=true` the same report would have been refused whole, which is usually better for a report that only makes sense complete.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Data*: data value sets, import parameters, identifier schemes, async import, ADX ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data.html)).
- DHIS2 2.43 Web API documentation, *Data exchange* ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-exchange.html)) and *Data validation* (complete data set registrations) ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-validation.html)).
- DHIS2 2.43 release notes, “Platform API performance improvements” and aggregate data exchange changes: [ReleaseNote-2.43.md](https://github.com/dhis2/dhis2-releases/blob/master/releases/2.43/ReleaseNote-2.43.md).
- IHE QRPH Aggregate Data Exchange (ADX) profile, and its FHIR sibling mADX ([profiles.ihe.net/QRPH/mADX](https://profiles.ihe.net/QRPH/mADX/)).
- Import summaries, counts, conflicts and the async job of real writes recorded on the copy of the demo, DHIS2 2.43.3, December 2026, and checked there in CI by `examples/dhis2/demo/part8_on_copy.py`. The dry runs, the ADX import errors, the ADX export and the two shapes of the read-back rechecked on the public demo on 26 December 2026.

---
title: "Cheat sheet"
description: "Cheat sheet for the DHIS2 guide: the API calls, parameters, identifiers and checks an integration uses most."
sidebar:
  order: 21
  label: "Cheat sheet"
---

Checked against DHIS2 2.43.3. `$DHIS2` is the base URL and `$AUTH` is `user:password`; with a token, use `-H "Authorization: ApiToken d2p_…"` instead of `-u $AUTH`. Always use `curl -g` when a URL contains `[` or `]`.

The public demo is for reading and dry runs only: there, use reads, `dryRun=true` and `importMode=VALIDATE`. Everything else below that writes (a metadata `COMMIT`, a send without `dryRun=true`, `DELETE`, assigning a user, an analytics rebuild) is for a DHIS2 of your own, such as the workbench's copy of the demo at `http://localhost:8080` ([set up on the guide's first page](../#a-copy-of-the-demo-on-your-computer)).

## Setup and system

```bash
curl -sI https://play.dhis2.org/demo/ | grep -i '^location'      # where the demo lives now
curl -s -u $AUTH "$DHIS2/api/system/info?fields=version,revision"  # version
curl -s -u $AUTH "$DHIS2/api/me?fields=username,organisationUnits[id,name]"
```

## Metadata

```bash
# Any object by UID, with chosen fields (nested fields in brackets)
curl -sg -u $AUTH "$DHIS2/api/dataElements/YtbsuPPo010?fields=id,code,name,valueType,aggregationType,categoryCombo[id,name]"

# Filter a list
curl -sg -u $AUTH "$DHIS2/api/dataElements?filter=name:ilike:measles&fields=id,code,name&paging=false"

# Org unit: code, path, level, closed date, data sets
curl -sg -u $AUTH "$DHIS2/api/organisationUnits/DiszpKrYNg8?fields=id,code,name,path,level,closedDate,dataSets[id,name]"

# What a data set accepts: elements, combo overrides, period type, open periods
curl -sg -u $AUTH "$DHIS2/api/dataSets/BfMAe6Itzgt?fields=periodType,openFuturePeriods,expiryDays,categoryCombo[id],dataSetElements[dataElement[id,name,categoryCombo[id]],categoryCombo[id]]"

# A combo's COCs and what each means
curl -sg -u $AUTH "$DHIS2/api/categoryCombos/dzjKKQq0cSO?fields=categoryOptionCombos[id,code,name,categoryOptions[id,code]]"

# Read an indicator expression in words
curl -s -u $AUTH -H "Content-Type: text/plain" -d '#{YtbsuPPo010.Prlt0C1RF0s}' "$DHIS2/api/indicators/expression/description"
```

## Configuring an instance

```bash
# Check, then import, a metadata file (all or nothing)
curl -s -u $AUTH -H "Content-Type: application/json" --data @metadata.json \
  "$DHIS2/api/metadata?importMode=VALIDATE&importStrategy=CREATE_AND_UPDATE&atomicMode=ALL"
curl -s -u $AUTH -H "Content-Type: application/json" --data @metadata.json \
  "$DHIS2/api/metadata?importMode=COMMIT&importStrategy=CREATE_AND_UPDATE&atomicMode=ALL"

curl -s -u $AUTH "$DHIS2/api/system/id?limit=10"                                   # new UIDs
curl -s -u $AUTH -X POST "$DHIS2/api/maintenance/categoryOptionComboUpdate"        # generate missing COCs
curl -s -u $AUTH -X POST "$DHIS2/api/users/$USER_ID/organisationUnits/$OU"         # assign a user to an org unit
curl -s -u $AUTH -X POST "$DHIS2/api/resourceTables/analytics?skipEvents=true&lastYears=1"  # rebuild analytics now
```

## Sending aggregate data

```bash
curl -s -u $AUTH -H "Content-Type: application/json" -d @dvs.json \
  "$DHIS2/api/dataValueSets?dryRun=true&atomic=true"        # check first
curl -s -u $AUTH -H "Content-Type: application/json" -d @dvs.json \
  "$DHIS2/api/dataValueSets?atomic=true"                    # then send
curl -s -u $AUTH -H "Content-Type: application/json" -d @dvs.json \
  "$DHIS2/api/dataValueSets?importStrategy=DELETE"          # remove (soft delete)
curl -s -u $AUTH -H "Content-Type: application/adx+xml" -d @report.adx.xml \
  "$DHIS2/api/dataValueSets?idScheme=CODE"                  # ADX: say idScheme=CODE
```

```json
{
  "dataSet": "BfMAe6Itzgt",
  "period": "202611",
  "orgUnit": "DiszpKrYNg8",
  "attributeOptionCombo": "HllvX50cXC0",
  "dataValues": [
    { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "3" }
  ]
}
```

| Parameter | Use |
|---|---|
| `dryRun=true` | Validate without storing |
| `atomic=true` | Reject the whole set if any value fails (undocumented, works in 2.43) |
| `importStrategy=DELETE` | Delete the listed values; CREATE and UPDATE are not honoured in 2.43 |
| `idScheme=CODE` | Codes instead of UIDs (also `dataElementIdScheme`, `orgUnitIdScheme`, `categoryOptionComboIdScheme`) |
| `async=true` | Return a job; poll `/api/system/tasks/DATAVALUE_IMPORT/{id}` |

## Reading data back

```bash
curl -s -u $AUTH "$DHIS2/api/dataValueSets?dataSet=BfMAe6Itzgt&period=202611&orgUnit=DiszpKrYNg8"
curl -s -u $AUTH "$DHIS2/api/dataValueSets?dataSet=BfMAe6Itzgt&startDate=2026-01-01&endDate=2026-12-31&orgUnit=O6uvpzGd5pu&children=true"
curl -s -u $AUTH "$DHIS2/api/audits/dataValue?de=YtbsuPPo010&ou=DiszpKrYNg8&pe=202611"
```

## Analytics

```bash
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:FbKK4ofIv5R&dimension=ou:ImspTQPwCqd;LEVEL-2&filter=pe:2026Q3"
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:YtbsuPPo010&dimension=co&dimension=pe:LAST_12_MONTHS&filter=ou:DiszpKrYNg8"
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:BfMAe6Itzgt.REPORTING_RATE&dimension=pe:202609&filter=ou:O6uvpzGd5pu"
curl -s -u $AUTH "$DHIS2/api/system/info?fields=lastAnalyticsTableSuccess,lastAnalyticsTableRuntime"
```

## Data quality

```bash
curl -s -u $AUTH "$DHIS2/api/validation/dataSet/BfMAe6Itzgt.json?pe=202609&ou=DiszpKrYNg8"
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d '{"ou":"DiszpKrYNg8","startDate":"2026-09-01","endDate":"2026-09-30"}' "$DHIS2/api/dataAnalysis/validationRules"
curl -sg -u $AUTH "$DHIS2/api/analytics/outlierDetection?dx=YtbsuPPo010&ou=O6uvpzGd5pu&startDate=2026-01-01&endDate=2026-09-30&algorithm=MODIFIED_Z_SCORE&threshold=3.5"
```

## Tracker

```bash
curl -s -u $AUTH -H "Content-Type: application/json" -d @payload.json \
  "$DHIS2/api/tracker?importMode=VALIDATE&async=false"
curl -sg -u $AUTH "$DHIS2/api/tracker/trackedEntities?program=IpHINAT79UW&orgUnits=DiszpKrYNg8&fields=trackedEntity,attributes[attribute,value]&pageSize=5"
```

## Period formats

| Type | Example | Meaning |
|---|---|---|
| Daily | `20261115` | 15 November 2026 |
| Weekly | `2026W46` | ISO week 46 |
| Monthly | `202611` | November 2026 |
| Quarterly | `2026Q4` | October–December 2026 |
| Six-monthly | `2026S2` | July–December 2026 |
| Yearly | `2026` | 2026 |
| Financial (July) | `2026July` | July 2026 – June 2027 |

## Identifiers in the running example

| What | UID | Code |
|---|---|---|
| Ngelehun CHC | `DiszpKrYNg8` | OU_559 |
| Bo district | `O6uvpzGd5pu` | OU_264 |
| Sierra Leone | `ImspTQPwCqd` | |
| Child Health data set | `BfMAe6Itzgt` | DS_359711 |
| Measles doses given | `YtbsuPPo010` | DE_34 |
| Location and age group combo | `dzjKKQq0cSO` | |
| Fixed, <1y / Outreach, <1y | `Prlt0C1RF0s` / `V6L425pT3A0` | COC_292 / COC_290 |
| Fixed, >1y / Outreach, >1y | `psbwp3CQEhs` / `hEFKSsPV5et` | COC_291 / COC_289 |
| default COC and AOC | `HllvX50cXC0` | |
| Measles Coverage <1y | `FbKK4ofIv5R` | |
| Total population < 1 year | `DTVRnCGamkV` | |

## Error codes you will meet

These are DHIS2 2.43's codes. 2.42 and earlier use `E7600` to `E7645` for data values, with other wording ([Part 8](../aggregate-data-exchange/#error-codes-you-will-meet)).

| Code | Meaning | Usual cause |
|---|---|---|
| E8000 | Atomic mode: not all values valid | one bad value with `atomic=true` |
| E8002 | Data set detection failed | no `dataSet`, and the data element is in several |
| E8004 | Data set UID not valid | a code sent where a UID was expected |
| E8010 | User cannot enter data for data set | no data write sharing on the data set |
| E8011 | User cannot enter data for org unit | outside the user's capture org units |
| E8012 | User cannot enter data for category option | no data write sharing on an option |
| E8020 | Data set not usable with data element | data element not in that data set |
| E8021 | Data set not usable with period | wrong period type |
| E8022 | Data set not usable with org unit | data set not assigned there |
| E8023 | Data set not usable with attribute option combo | missing or wrong AOC |
| E8024 | Data set + data element not usable with COC | default COC sent, or a COC from another combo |
| E8030 | Untimely data entry for data set | period too far in the future, or expired |
| E8031 | Untimely data entry for org unit | org unit closed |
| E8032 | Untimely data entry for attribute option combo | attribute option outside its dates |
| E8033 | Untimely data entry (already approved) | month approved and locked |
| E8104 | Data element UID not valid | a code sent without `dataElementIdScheme=CODE` |
| E8108 | Category option combo not found | a category or option code that does not match, in ADX |
| E8120 | Value is required | empty value |
| E8122 | Not a valid value for the value type | text in a NUMBER field |
| E8123 | Not a valid option | value not a code in the option set |
| E3000 | Not allowed to create objects of type … | metadata import without the authority |

## Before every send

1. Preflight: data set, combo, COC options, org unit code, open, assigned.
2. Dry run with `atomic=true`; any conflict stops the run.
3. Send with `atomic=true`.
4. Read back and compare every value; the 2.43 counts say “updated” whatever happened.
5. Run validation rules and outlier detection on what you sent.

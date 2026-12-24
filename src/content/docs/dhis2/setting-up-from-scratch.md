---
title: "Setting up DHIS2 from scratch"
description: "Configure a reporting programme on an empty DHIS2 from one metadata file: org units, a category model with fixed option combo UIDs, data elements, a data set, an indicator and a validation rule, imported through the API, then data entered, checked and analysed."
sidebar:
  order: 15
  label: "15. Setting up from scratch"
---

Every part so far has worked with metadata someone else configured: the demo's data elements, its data sets, its category combos. An implementer's work usually starts earlier. A programme asks for a monthly report, and someone must create the data elements, the disaggregations, the form, the indicators and the checks before the first value is entered.

This part does that, on an **empty** DHIS2 running on your computer, for a small programme: monthly hypertension reports from two clinics. Everything is created from one file, `metadata.json`, imported through the API, and then tested by entering a month of data, running the validation rule and reading the indicator from analytics.

The code is in `examples/dhis2/setup/`: the metadata file, `docker-compose.yml` for the empty instance, and `setup.py`, which runs every step below with a check. Every push runs it against a fresh DHIS2 2.43.3.

## Why a file, not the Maintenance app

The Maintenance app is the usual way to configure DHIS2 by hand, and the right way to explore. For anything that must be repeated, a metadata file is better:

- **The same everywhere.** Most programmes have a development, a test and a production instance. Importing one file into each gives identical objects, with identical UIDs, so data, forms and integrations move between them without mapping.
- **Reviewed and versioned.** The file lives in version control. A change to an indicator formula is a line in a diff that a colleague can review, not a click nobody saw.
- **Testable.** The file can be imported into an empty instance and checked automatically, as here.

DHIS2 itself distributes configuration this way: the metadata packages that WHO and the University of Oslo publish, for immunization, TB, HIV and other programmes, are metadata files that countries import into their own instances ([Part 12](../dhis2-and-fhir/#who-metadata-packages)).

## Start an empty DHIS2

```bash
cd examples/dhis2/setup
docker compose up -d
```

:::note[In the workbench]
The `dhis2` profile already runs DHIS2 and its database at `localhost:8080`; skip this command. See [running the examples](../../run-the-examples/).
:::

`docker-compose.yml` starts DHIS2 2.43.3 and the PostgreSQL database (with PostGIS) it needs:

```yaml
services:
  db:
    image: ghcr.io/samhq/guides-postgis:16-3
    environment:
      POSTGRES_USER: dhis
      POSTGRES_PASSWORD: dhis
      POSTGRES_DB: dhis
  dhis2:
    image: dhis2/core:2.43.3
    ports:
      - "127.0.0.1:8080:8080"
    environment:
      CATALINA_OPTS: "-Dcontext.path='' -Ddhis2.home=/opt/dhis2"
    volumes:
      - ./dhis.conf:/opt/dhis2/dhis.conf:ro
      - dhis2-home:/opt/dhis2
```

The database image is PostgreSQL 16 with PostGIS, built by this site for both Intel and ARM computers from the official `postgres` image; the usual `postgis/postgis` image is published for Intel only, and runs slowly under emulation on Apple Silicon. `dhis.conf` tells DHIS2 how to reach its database; `dhis2.home` tells it where `dhis.conf` is. (Setting only a `DHIS2_HOME` environment variable did not work with this image when we tried it; the `dhis2.home` option does.) After about a minute, DHIS2 answers at `http://localhost:8080`, with the user `admin` and the password `district`. On any instance others can reach, change that password first.

An empty DHIS2 really is empty: one user, no org units, no data elements, and a single category combo, `default` (UID `bjDvmb4bfuf`, the same in every instance). Everything else comes from the file.

## The design

The programme wants, from each clinic, each month: how many hypertension patients were seen, and how many of them had their blood pressure controlled, each split into new and returning patients. From that, a control rate. And a check that the second number never exceeds the first.

| DHIS2 object | Here | Part |
|---|---|---|
| Org unit levels and org units | Example Country › North District › Riverside Clinic, Hilltop Clinic | [3](../org-units/) |
| Category option, category, category combo | *New patient*, *Returning patient* › *Hypertension patient type* | [5](../category-model/), [6](../category-model-in-practice/) |
| Category option combos | one per option, with fixed UIDs | [6](../category-model-in-practice/) |
| Data elements | *Hypertension patients seen*, *Hypertension patients with BP controlled* | [4](../data-elements-data-sets-and-periods/) |
| Data set | *Hypertension monthly report*, monthly, assigned to both clinics | [4](../data-elements-data-sets-and-periods/) |
| Indicator type and indicator | *Percent*; *Hypertension control rate* = controlled ÷ seen × 100 | [7](../indicators/) |
| Validation rule | controlled ≤ seen | [7](../indicators/) |

Write this table before the file. It is the part a programme manager can review.

## The metadata file

`metadata.json` has one list per object type. DHIS2 imports them in dependency order, whatever order they appear in. Objects refer to each other by UID.

### UIDs

Every object gets a fixed UID, written in the file. They are readable here (`HdgDeSeen01`, `HdgDsHtnMon`) so you can follow the references; DHIS2 only requires 11 characters, letters and digits, starting with a letter. For real configuration, ask DHIS2 for random ones, `GET /api/system/id?limit=20`, and give every object a `code` as well: codes are the stable names integrations use ([Part 8](../aggregate-data-exchange/)).

### Org units

```json
"organisationUnitLevels": [
  { "id": "HdgOulCntry", "name": "Country", "level": 1 },
  { "id": "HdgOulDistr", "name": "District", "level": 2 },
  { "id": "HdgOulFacil", "name": "Facility", "level": 3 }
],
"organisationUnits": [
  { "id": "HdgCountry1", "name": "Example Country", "shortName": "Example Country", "code": "HDG_EX", "openingDate": "2020-01-01" },
  { "id": "HdgNorthDst", "name": "North District", "shortName": "North District", "code": "HDG_EX_N", "openingDate": "2020-01-01", "parent": { "id": "HdgCountry1" } },
  { "id": "HdgRiverCl1", "name": "Riverside Clinic", "shortName": "Riverside Clinic", "code": "HDG_EX_N_RIV", "openingDate": "2020-01-01", "parent": { "id": "HdgNorthDst" } },
  ...
]
```

A national instance would import its master facility list instead, often from a registry ([Part 3](../org-units/)).

### The category model

```json
"categoryOptions": [
  { "id": "HdgCoNew001", "name": "New patient", "shortName": "New patient", "code": "HDG_NEW" },
  { "id": "HdgCoRet001", "name": "Returning patient", "shortName": "Returning patient", "code": "HDG_RET" }
],
"categories": [
  { "id": "HdgCatPType", "name": "Hypertension patient type", "shortName": "HTN patient type", "code": "HDG_PTYPE",
    "dataDimensionType": "DISAGGREGATION", "dataDimension": true,
    "categoryOptions": [{ "id": "HdgCoNew001" }, { "id": "HdgCoRet001" }] }
],
"categoryCombos": [
  { "id": "HdgCcPType1", "name": "Hypertension patient type", "code": "HDG_PTYPE",
    "dataDimensionType": "DISAGGREGATION", "categories": [{ "id": "HdgCatPType" }] }
],
"categoryOptionCombos": [
  { "id": "HdgCocNew01", "name": "New patient", "code": "HDG_NEW",
    "categoryCombo": { "id": "HdgCcPType1" }, "categoryOptions": [{ "id": "HdgCoNew001" }] },
  { "id": "HdgCocRet01", "name": "Returning patient", "code": "HDG_RET",
    "categoryCombo": { "id": "HdgCcPType1" }, "categoryOptions": [{ "id": "HdgCoRet001" }] }
]
```

The **category option combos** are the part people miss. Every data value is stored against one ([Part 6](../category-model-in-practice/)), and the first version of this file did not list them. The import succeeded, but created none: the category combo existed, with no option combos to store values against. DHIS2 generates the missing ones when its maintenance task runs:

```bash
curl -s -u admin:district -X POST "http://localhost:8080/api/maintenance/categoryOptionComboUpdate"
```

and saving a category combo through its own endpoint, `POST /api/categoryCombos`, as the Maintenance app does, generates them straight away. But generated option combos get random UIDs, different in every instance, and every integration that sends data by UID would need mapping per instance. Listing them in the file, with fixed UIDs, avoids that. `setup.py` still runs the maintenance task after the import, and checks that it found nothing to add.

### Data elements and the data set

```json
"dataElements": [
  { "id": "HdgDeSeen01", "name": "Hypertension patients seen", "shortName": "HTN patients seen", "code": "HDG_HTN_SEEN",
    "description": "Adults with hypertension seen at the facility in the month, counted once each.",
    "domainType": "AGGREGATE", "valueType": "INTEGER_ZERO_OR_POSITIVE", "aggregationType": "SUM",
    "zeroIsSignificant": true, "categoryCombo": { "id": "HdgCcPType1" } },
  ...
],
"dataSets": [
  { "id": "HdgDsHtnMon", "name": "Hypertension monthly report", "shortName": "HTN monthly", "code": "HDG_HTN_MONTHLY",
    "periodType": "Monthly", "timelyDays": 15, "categoryCombo": { "id": "bjDvmb4bfuf" },
    "dataSetElements": [
      { "dataElement": { "id": "HdgDeSeen01" }, "dataSet": { "id": "HdgDsHtnMon" } },
      { "dataElement": { "id": "HdgDeCtrl01" }, "dataSet": { "id": "HdgDsHtnMon" } }
    ],
    "organisationUnits": [{ "id": "HdgRiverCl1" }, { "id": "HdgHillCl01" }] }
]
```

Three choices worth a sentence each:

- **`valueType`.** Counts of people cannot be negative, so `INTEGER_ZERO_OR_POSITIVE`, which DHIS2 enforces at entry. The first draft said `ZERO_OR_POSITIVE_INTEGER`; the import refused the whole file and listed the valid names. Check names against that list, not memory.
- **`zeroIsSignificant: true`.** By default DHIS2 does not store zeros for aggregate data elements. For a count where "none" is a real answer (no patients controlled this month), store it, or a clinic that reported zero looks like one that did not report.
- **The data set's own `categoryCombo`** is the *attribute* combo: `default` here, meaning no attribute such as a funding partner ([Part 6](../category-model-in-practice/)).

### The indicator and the validation rule

```json
"indicatorTypes": [ { "id": "HdgItPct001", "name": "Percent (HDG)", "factor": 100, "number": false } ],
"indicators": [
  { "id": "HdgInCtrl01", "name": "Hypertension control rate", "shortName": "HTN control rate", "code": "HDG_HTN_CONTROL",
    "indicatorType": { "id": "HdgItPct001" },
    "numerator": "#{HdgDeCtrl01}", "numeratorDescription": "Hypertension patients with BP controlled",
    "denominator": "#{HdgDeSeen01}", "denominatorDescription": "Hypertension patients seen",
    "annualized": false, "decimals": 1 }
],
"validationRules": [
  { "id": "HdgVrCtrl01", "name": "BP controlled not more than patients seen", "code": "HDG_VR_CTRL",
    "importance": "HIGH", "periodType": "Monthly", "operator": "less_than_or_equal_to",
    "leftSide": { "expression": "#{HdgDeCtrl01}", "missingValueStrategy": "SKIP_IF_ALL_VALUES_MISSING" },
    "rightSide": { "expression": "#{HdgDeSeen01}", "missingValueStrategy": "SKIP_IF_ALL_VALUES_MISSING" } }
]
```

`#{HdgDeCtrl01}` is the data element total, summed over both patient types; `#{HdgDeCtrl01.HdgCocNew01}` would be new patients only ([Part 7](../indicators/)). An empty instance has no indicator types, so the file brings one.

## Import it

Check first, with `importMode=VALIDATE`, which runs every check and stores nothing:

```bash
curl -s -u admin:district -H "Content-Type: application/json" -X POST \
  "http://localhost:8080/api/metadata?importMode=VALIDATE&importStrategy=CREATE_AND_UPDATE&atomicMode=ALL" \
  --data @metadata.json
```

then the same with `importMode=COMMIT`. `atomicMode=ALL` means all or nothing: one invalid object and nothing is stored. `setup.py` does both, and imports a second time:

```text
== Check the metadata (importMode=VALIDATE)
ok   the metadata is valid: {"created": 19, "updated": 0, "deleted": 0, "ignored": 0, "total": 19}

== Import the metadata
ok   imported: {"created": 19, "updated": 0, "deleted": 0, "ignored": 0, "total": 19}
ok   importing again changes nothing new: {"created": 0, "updated": 19, "deleted": 0, "ignored": 0, "total": 19}
ok   two category option combos, with the UIDs from metadata.json: ['HdgCocNew01', 'HdgCocRet01']
```

The second import creates nothing: with fixed UIDs and `CREATE_AND_UPDATE`, importing the file is safe to repeat, which is what makes it usable as the source of truth for every instance.

### The same file on the demo

Run the check against the public demo, which changes nothing there:

```bash
python3 setup.py https://play.im.dhis2.org/stable-2-43-3 --validate-only
```

```text
FAIL the metadata is valid: OrganisationUnitLevel: Property `level` with value `1` on object Country [HdgOulCntry]
(OrganisationUnitLevel) already exists on object H1KlN4QIauv; ...
```

The demo already has levels 1 to 3, with its own names and UIDs. A file written for an empty instance is not automatically portable. Those metadata packages are written for existing instances: they bring the programme but not the facilities, an installer assigns the data sets to the instance's own org units, and where a favourite needs the root org unit the file holds a placeholder such as `<OU_ROOT_UID>` to replace before import. DHIS2 even has a [hypertension registry package](https://docs.dhis2.org/en/implement/health/non-communicable-diseases/hypertension-control/installation.html). To share this programme, you would split the file in two: the org units, for the empty instance only, and the rest, for anyone.

## Use it

### Give the user access

New org units belong to no user. The admin user is a superuser, with the authority `ALL`, and that skips the org unit checks in the API: tested on this instance before the step below, it could already send, read back, validate and analyse data for the new clinics. Everyone else is limited to the org units they are assigned to ([Part 2](../talking-to-dhis2/#who-am-i)), and the web apps start their org unit trees from the user's own assignments, so even the admin will not find the new clinics in Data Entry until it is assigned. Assign it to the new country, for data capture and for viewing:

```bash
ME=$(curl -s -u admin:district "http://localhost:8080/api/me?fields=id" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
curl -s -u admin:district -X POST "http://localhost:8080/api/users/$ME/organisationUnits/HdgCountry1"
curl -s -u admin:district -X POST "http://localhost:8080/api/users/$ME/dataViewOrganisationUnits/HdgCountry1"
```

### Enter a month

November 2026, for both clinics, by UID ([Part 8](../aggregate-data-exchange/)). Hilltop Clinic's numbers contain a mistake on purpose: 26 patients controlled out of 25 seen.

```json
{ "dataSet": "HdgDsHtnMon", "period": "202611", "dataValues": [
  { "orgUnit": "HdgRiverCl1", "dataElement": "HdgDeSeen01", "categoryOptionCombo": "HdgCocNew01", "value": "12" },
  { "orgUnit": "HdgRiverCl1", "dataElement": "HdgDeSeen01", "categoryOptionCombo": "HdgCocRet01", "value": "48" },
  { "orgUnit": "HdgRiverCl1", "dataElement": "HdgDeCtrl01", "categoryOptionCombo": "HdgCocNew01", "value": "4" },
  { "orgUnit": "HdgRiverCl1", "dataElement": "HdgDeCtrl01", "categoryOptionCombo": "HdgCocRet01", "value": "31" },
  { "orgUnit": "HdgHillCl01", "dataElement": "HdgDeSeen01", "categoryOptionCombo": "HdgCocNew01", "value": "5" },
  { "orgUnit": "HdgHillCl01", "dataElement": "HdgDeSeen01", "categoryOptionCombo": "HdgCocRet01", "value": "20" },
  { "orgUnit": "HdgHillCl01", "dataElement": "HdgDeCtrl01", "categoryOptionCombo": "HdgCocNew01", "value": "2" },
  { "orgUnit": "HdgHillCl01", "dataElement": "HdgDeCtrl01", "categoryOptionCombo": "HdgCocRet01", "value": "24" } ] }
```

```text
ok   eight values stored: {"imported": 0, "updated": 8, "ignored": 0, "deleted": 0}
```

Eight new values, reported as `updated`: on an empty instance too, 2.43 counts every stored value as `updated` ([Part 8](../aggregate-data-exchange/#what-changed-in-243-counts)).

### Run the validation rule

```bash
curl -s -u admin:district -H "Content-Type: application/json" -X POST \
  "http://localhost:8080/api/dataAnalysis/validationRules" \
  -d '{"ou": "HdgCountry1", "startDate": "2026-11-01", "endDate": "2026-11-30", "persist": false, "notification": false}'
```

```json
[ { "validationRuleId": "HdgVrCtrl01", "organisationUnitDisplayName": "Hilltop Clinic", "periodId": "202611",
    "importance": "HIGH", "leftSideValue": 26.0, "operator": "<=", "rightSideValue": 25.0 } ]
```

One violation, where we put it. Riverside Clinic's numbers pass. The rule did not stop the values being stored: validation rules report, they do not block entry ([Part 11](../data-quality/)).

### Read the indicator

Analytics reads from tables that a background job builds ([Part 10](../analytics/)). Start it, wait for it, then ask:

```bash
curl -s -u admin:district -X POST "http://localhost:8080/api/resourceTables/analytics?skipEvents=true&skipEnrollment=true&skipTrackedEntities=true&lastYears=1"
# ...poll /api/system/tasks/ANALYTICS_TABLE/{job id} until a message says completed, then:
curl -s -u admin:district "http://localhost:8080/api/analytics?dimension=dx:HdgInCtrl01;HdgDeSeen01;HdgDeCtrl01&dimension=ou:HdgRiverCl1;HdgHillCl01;HdgNorthDst&dimension=pe:202611"
```

On a database this small the tables take a few seconds. The result:

```text
     Hypertension control rate                  Hilltop Clinic     104
     Hypertension control rate                  North District     71.8
     Hypertension control rate                  Riverside Clinic   58.3
     Hypertension patients seen                 Hilltop Clinic     25
     Hypertension patients seen                 North District     85
     Hypertension patients seen                 Riverside Clinic   60
     Hypertension patients with BP controlled   Hilltop Clinic     26
     Hypertension patients with BP controlled   North District     61
     Hypertension patients with BP controlled   Riverside Clinic   35
```

A control rate of 104%: analytics computes whatever was stored. The district figure, 61 ÷ 85 = 71.8%, is computed from the summed counts, not by averaging the clinics' rates, and includes Hilltop's impossible numbers. This is why the validation rule exists, and why someone must act on its report before figures go out ([Part 11](../data-quality/)).

## What a real configuration adds

- **Users and roles.** An integration user with only the authorities it needs, and data entry users assigned to their own facilities, not a superuser ([Part 2](../talking-to-dhis2/#who-am-i)). Users carry passwords, so they are usually created separately from the shared metadata file.
- **Sharing.** Who can see and edit each object, and who can capture data for the data set.
- **Forms.** A section form or custom form for the data set, so data entry looks like the paper register.
- **Presentation.** Translations, legend sets for the control rate, and dashboards.
- **Promotion between instances.** Import into development, test with real users, then import the same file into test and production. DHIS2's metadata versioning and synchronisation features can automate the last step.

## Things to try

1. Correct Hilltop Clinic's data (24 returning patients controlled becomes 19), send it again, and run the validation rule: no violations. Rebuild analytics and read the new rate.
2. Add the demo's idea of sex disaggregation: a second category, *Sex*, in the category combo. Count the option combos you now need, and add them with fixed UIDs.
3. Delete the instance and start again, `docker compose down -v && docker compose up -d`, then `python3 setup.py`. The same UIDs come back, every time.

## Sources

- DHIS2 documentation, 2.43: metadata import (`importMode`, `importStrategy`, `atomicMode`), system identifiers (`/api/system/id`), maintenance (`/api/maintenance/categoryOptionComboUpdate`), data analysis (`/api/dataAnalysis/validationRules`), analytics tables and the analytics API ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html)).
- DHIS2 documentation: [the `dhis.conf` reference](https://docs.dhis2.org/en/manage/reference/dhisconf.html) and [DHIS2 in Docker](https://developers.dhis2.org/docs/tutorials/dhis2-docker); the image `dhis2/core:2.43.3` on Docker Hub, and the official `postgres:16` image, with PostGIS added, for the database.
- DHIS2 metadata package installation guides, for example the [hypertension registry](https://docs.dhis2.org/en/implement/health/non-communicable-diseases/hypertension-control/installation.html) and [TB HMIS](https://docs.dhis2.org/en/implement/health/tuberculosis/tb-hmis/installation.html) packages, for org unit placeholders and assignment.
- The set-up in `examples/dhis2/setup/`, run against an empty DHIS2 2.43.3 and, with `--validate-only`, against the public demo, 22 December 2026.

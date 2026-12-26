---
title: "Setting up DHIS2 from scratch"
description: "Configure a reporting programme on an empty DHIS2 from one metadata file: org units, a category model with fixed option combo UIDs, data elements, a data set, an indicator and a validation rule, imported through the API, then data entered, checked and analysed."
sidebar:
  order: 15
  label: "15. Setting up from scratch"
---

Every part so far has worked with metadata someone else configured: the demo's data elements, its data sets, its category combos. An implementer's work usually starts earlier. A programme asks for a monthly report, and someone must create the data elements, the disaggregations, the form, the indicators and the checks before the first value is entered.

This part does that, on an **empty** DHIS2 running on your computer, for a small programme: monthly hypertension reports from two clinics. Everything is created from one file, `metadata.json`, imported through the API, and then tested by entering a month of data, running the validation rule and reading the indicator from analytics.

The code is in `examples/dhis2/setup/`: the metadata file, `docker-compose.yml` for the empty instance, `setup.py`, which runs every step below with a check, and `integration_user.py`, which sets up a least-privilege integration user. Every push runs both against a fresh DHIS2 2.43.3.

You can let the scripts do everything, or follow the steps by hand with `curl`; both end in the same state. The scripts, in the workbench's tools container:

```bash
cd examples/dhis2/setup
python3 setup.py               # imports, enters a month, validates and analyses, with a check at each step
python3 integration_user.py    # the integration user, at the end of this part
```

## Why a file, not the Metadata Management app

The Metadata Management app (the Maintenance app before 2.43) is the usual way to configure DHIS2 by hand, and the right way to explore. For anything that must be repeated, a metadata file is better:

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

The database image is PostgreSQL 16 with PostGIS, built by this site for both Intel and ARM computers from the official `postgres` image; the usual `postgis/postgis` image is published for Intel only, and runs slowly under emulation on Apple Silicon. `dhis.conf` tells DHIS2 how to reach its database; `dhis2.home` tells it where `dhis.conf` is. (Setting only a `DHIS2_HOME` environment variable did not work with this image when we tried it; the `dhis2.home` option does.) The first start on an empty database runs every schema migration and takes a few minutes (about 80 seconds in the workbench in December 2026; `setup.py` waits up to 7.5 minutes for it). Then DHIS2 answers at `http://localhost:8080`, with the user `admin` and the password `district`. On any instance others can reach, change that password first.

An empty DHIS2 really is empty: one user, no org units, no data elements, and a single category combo, `default` (UID `bjDvmb4bfuf` in every new instance; very old databases can have other default UIDs, so read them rather than assume them on someone else's server). Everything else comes from the file.

## The design

The programme wants, from each clinic, each month: how many hypertension patients were seen, and how many of them had their blood pressure controlled, each split into new and returning patients. From that, a control rate. And a check that the second number never exceeds the first.

| DHIS2 object | Here | Part |
|---|---|---|
| Org unit levels and org units | Example Country › Northbrook District › Riverside Clinic, Hilltop Clinic | [3](../org-units/) |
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
  { "id": "HdgNorthDst", "name": "Northbrook District", "shortName": "Northbrook District", "code": "HDG_EX_N", "openingDate": "2020-01-01", "parent": { "id": "HdgCountry1" } },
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

and saving a category combo through its own endpoint, `POST /api/categoryCombos`, generates them straight away. But generated option combos get random UIDs, different in every instance, and every integration that sends data by UID would need mapping per instance. Listing them in the file, with fixed UIDs, avoids that. `setup.py` still runs the maintenance task after the import, and checks that it found nothing to add.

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

then the same with `importMode=COMMIT`:

```bash
curl -s -u admin:district -H "Content-Type: application/json" -X POST \
  "http://localhost:8080/api/metadata?importMode=COMMIT&importStrategy=CREATE_AND_UPDATE&atomicMode=ALL" \
  --data @metadata.json
```

`atomicMode=ALL` means all or nothing: one invalid object and nothing is stored. `setup.py` does both, and imports a second time:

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

The demo already has levels 1 to 3, with its own names and UIDs. A file written for an empty instance is not automatically portable. Those metadata packages are written for existing instances: they bring the programme but not the facilities, an installer assigns the data sets to the instance's own org units, and where a favourite (a saved chart, table or map) needs the root org unit the file holds a placeholder such as `<OU_ROOT_UID>` to replace before import. DHIS2 even has a [hypertension registry package](https://docs.dhis2.org/en/implement/health/non-communicable-diseases/hypertension-control/installation.html). To share this programme, you would split the file in two: the org units, for the empty instance only, and the rest, for anyone.

## Use it

### Give the user access

New org units belong to no user. The admin user is a superuser, with the authority `ALL`, and that skips the org unit checks in the API: tested on this instance before the step below, it could already send, read back, validate and analyse data for the new clinics. Everyone else is limited to the org units they are assigned to ([Part 2](../talking-to-dhis2/#who-am-i)), and the web apps start their org unit trees from the user's own assignments, so even the admin will not find the new clinics in Data Entry until it is assigned. Assign it to the new country, for data capture and for viewing:

```bash
ME=$(curl -s -u admin:district "http://localhost:8080/api/me?fields=id" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
curl -s -u admin:district -X POST "http://localhost:8080/api/users/$ME/organisationUnits/HdgCountry1"
curl -s -u admin:district -X POST "http://localhost:8080/api/users/$ME/dataViewOrganisationUnits/HdgCountry1"
```

### Enter a month

November 2026, for both clinics, by UID ([Part 8](../aggregate-data-exchange/)). Hilltop Clinic's numbers contain a mistake on purpose: 26 patients controlled out of 25 seen. The values are in `values-202611.json`:

```bash
curl -s -u admin:district -H "Content-Type: application/json" -X POST \
  "http://localhost:8080/api/dataValueSets" --data @values-202611.json
```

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

Why November and not this month? The data set allows no future periods (`openFuturePeriods` is 0), and DHIS2 counts the current, unfinished month as future. Sending December 2026 in December gives `E8030 Untimely data entry for data set HdgDsHtnMon and period(s): [202612]` ([Part 4](../data-elements-data-sets-and-periods/#data-sets)).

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
# the answer's response.id is the job id; ask until a message has "completed": true
curl -s -u admin:district "http://localhost:8080/api/system/tasks/ANALYTICS_TABLE/<job id>"
curl -s -u admin:district "http://localhost:8080/api/analytics?dimension=dx:HdgInCtrl01;HdgDeSeen01;HdgDeCtrl01&dimension=ou:HdgRiverCl1;HdgHillCl01;HdgNorthDst&dimension=pe:202611"
```

On a database this small the tables take a few seconds. The answer's `rows` hold UIDs, such as `["HdgInCtrl01", "HdgHillCl01", "202611", "104.0"]`, with their names in `metaData.items`. `setup.py` prints them with names:

<!-- check-output dir=examples/dhis2/setup run="python3 setup.py" exit=any -->
```text
...
     Hypertension control rate                  Hilltop Clinic       104
     Hypertension control rate                  Northbrook District  71.8
     Hypertension control rate                  Riverside Clinic     58.3
     Hypertension patients seen                 Hilltop Clinic       25
     Hypertension patients seen                 Northbrook District  85
     Hypertension patients seen                 Riverside Clinic     60
     Hypertension patients with BP controlled   Hilltop Clinic       26
     Hypertension patients with BP controlled   Northbrook District  61
     Hypertension patients with BP controlled   Riverside Clinic     35
...
```

A control rate of 104%: analytics computes whatever was stored. The district figure, 61 ÷ 85 = 71.8%, is computed from the summed counts, not by averaging the clinics' rates, and includes Hilltop's impossible numbers. This is why the validation rule exists, and why someone must act on its report before figures go out ([Part 11](../data-quality/)).

## An integration user, not a superuser

Everything above ran as `admin`, a superuser, which skips most access checks. An integration should run as a user that can do its one job and nothing else ([Part 13](../designing-an-integration/#accounts-and-tokens)). On a real instance the HMIS team sets this up; here you can watch each piece matter. `integration_user.py` does it step by step, and refuses to run against a shared server:

1. **A user role** with only two authorities, `F_DATAVALUE_ADD` and `F_DATAVALUE_DELETE`. Tested with a role that had none, the same import was refused with HTTP 403.
2. **A user group**, *Hypertension integrators*, which sharing will name.
3. **A user**, `hdg-integration`, in that role and group, with Northbrook District as its data capture org unit (where it may write) and data view org unit (where it may read). Its password is generated on each run and never printed.
4. **A personal access token**, created by logging in as that user. From here on, every call uses only `Authorization: ApiToken d2p_...`, as an integration would ([Part 2](../talking-to-dhis2/#logging-in)).

Before that, as admin, it gives a second group, *Hypertension data entry*, data write access to the data set, as a real instance's data entry clerks would have, so that step 2 can check that sharing the data set with the integration leaves that group's access alone. Then it sends one value with the token, changing one thing at a time. The output, trimmed to the steps and DHIS2's answers:

<!-- check-output dir=examples/dhis2/setup run="python3 integration_user.py" -->
```text
...
== 1. Send before any sharing
...
     E8010: Current user cannot enter data for data set: `HdgDsHtnMon`
...
== 2. Share the data set: metadata read, data read and write
ok   data set shared with the group (r-rw----)
ok   the clerks' group keeps its access, and public access is unchanged
...
     E8012: Current user cannot enter data for category option(s): `[HdgCoNew001]`
...
== 3. Share the category options too
...
     HTTP 200, status SUCCESS, counts {'imported': 0, 'updated': 1, 'ignored': 0, 'deleted': 0}
...
== 4. Send for Example Country, above the user's capture scope
...
     E8011: Current user cannot enter data for org unit(s): `[HdgCountry1]`
...
== 5. Send for Northbrook District, inside the scope but not assigned to the data set
...
     E8022: Data set HdgDsHtnMon not usable with org unit(s): `[HdgNorthDst]`
...
ok   the admin, a superuser, is refused there too (E8022): ['E8022']
...
== 6. Try to import metadata with the token
     E3000: User `Hypertension Integration [HdgUserInt1] (User)` is not allowed to create objects of type Integration test element [HdgDeTry001] (DataElement)
...
```

Steps 1, 2, 4 and 6 are checks the admin, a superuser, never met above; step 5 applies to a superuser too:

- **Sharing on the data set** (step 1). Data write access is set per object, here `r-rw----` for the group: metadata read, data read and write ([Part 2, what a user can do](../talking-to-dhis2/#what-a-user-can-do)).
- **Sharing on every category option** (step 2). Each option carries its own data sharing, so an integration can be allowed some disaggregations and not others. This is the step most often missed on real instances.
- **Capture scope** (step 4). The user may write for its capture org units and everything below them, not above.
- **Data set assignment** (step 5). Even inside the scope, a data set accepts values only for the org units it is assigned to; Northbrook District itself reports nothing. This one is not a superuser's privilege: the script also sends the same value as admin, as a dry run, and gets the same `E8022`. The admin never met it above only because `setup.py` sends values for the two clinics.
- **Authorities** (step 6). The role can send data, not change metadata.

Sharing is set with the sharing API, one object at a time. A `POST /api/sharing` **replaces all the sharing on the object**: every user group and user left out of the request loses its access, and public access becomes whatever the request says. On a national instance, a request that names only the integration's group would lock every data entry clerk out of the form. So read the current sharing first and send all of it back, with one group added and public access as it was, for example with a few lines of Python:

```bash
curl -s -u admin:district "http://localhost:8080/api/sharing?type=dataSet&id=HdgDsHtnMon" \
  | python3 -c '
import json, sys
obj = json.load(sys.stdin)["object"]
groups = [g for g in obj["userGroupAccesses"] if g["id"] != "HdgGrpInt01"]
print(json.dumps({"object": {"publicAccess": obj["publicAccess"],
                             "userGroupAccesses": groups + [{"id": "HdgGrpInt01", "access": "r-rw----"}],
                             "userAccesses": obj["userAccesses"]}}))' \
  | curl -s -u admin:district -H "Content-Type: application/json" -X POST \
      "http://localhost:8080/api/sharing?type=dataSet&id=HdgDsHtnMon" --data @-
```

`integration_user.py` does the same in its `share()` function. At the end it deletes the token, and checks that it no longer logs in (401). It removes the user, groups and role, and its groups' sharing, at the start of every run, so running it twice gives the same result.

## What a real configuration adds

- **Users and roles for people.** Data entry users assigned to their own facilities, and analysts with data view access to their districts. Users carry passwords, so they are usually created separately from the shared metadata file.
- **Approval.** If the programme approves data, a data approval workflow with its levels, assigned to the data set ([Part 4](../data-elements-data-sets-and-periods/#approval-locks-a-month)).
- **Forms.** A section form or custom form for the data set, so data entry looks like the paper register.
- **Presentation.** Translations, legend sets (colour bands, such as red below 50% control) for the control rate, and dashboards.
- **Promotion between instances.** Import into development, test with real users, then import the same file into test and production. DHIS2's metadata versioning and synchronisation features can automate the last step.

## Things to try

These change the instance. To start again from nothing at any point, run these from a terminal on your computer, in the repository's `workbench` folder, not inside the tools container: `down -v` stops the tools container too, and with it your shell there.

```bash
docker compose --profile dhis2 down -v
docker compose --profile dhis2 up -d
docker compose exec tools bash
```

Then, in the tools container, `cd examples/dhis2/setup` and run `python3 setup.py`. (Outside the workbench, `docker compose down -v` and `docker compose up -d` in `examples/dhis2/setup` do the same.)

1. Correct Hilltop Clinic's data (24 returning patients controlled becomes 19), send it again, and run the validation rule. Rebuild analytics and read the new rates.

   <details><summary>What you should see</summary>

   Send `{"dataSet": "HdgDsHtnMon", "period": "202611", "orgUnit": "HdgHillCl01", "dataValues": [{"dataElement": "HdgDeCtrl01", "categoryOptionCombo": "HdgCocRet01", "value": "19"}]}`: one value `updated`. The validation rule returns `[]`, no violations: 2 + 19 = 21 controlled out of 25 seen. After the analytics rebuild, the control rate is 84.0 for Hilltop Clinic (21 / 25), 58.3 for Riverside Clinic, unchanged, and 65.9 for Northbrook District (56 / 85).

   </details>

2. Add sex disaggregation: a second category, *Sex*, in the hypertension category combo. How many option combos do you now need? Write them into a copy of `metadata.json` with fixed UIDs, and import it into the instance that already holds November's data.

   <details><summary>What you should see</summary>

   Four: New and Returning, each with Female and Male. `metadata-with-sex.json` in `examples/dhis2/setup` is one answer: two new category options, the *Sex* category, the combo with both categories, and four option combos in place of the two. Imported where data exists, DHIS2 refuses the whole file:

   ```text
   CategoryOptionCombo E1130 Importing 4 CategoryOptionCombos does not match the expected amount of 2 for CategoryCombo HdgCcPType1
   CategoryCombo E1120 Update cannot be applied as it would make existing data values inaccessible
   ```

   The eight stored values point to the two old option combos, which the change would remove (`E1120`). Even without data, an import cannot reshape a combo that already exists (`E1130`: DHIS2 checks the new option combos against the combo it has). Changing the disaggregation of a data element that holds data means a new data element or a data migration, a decision for the HMIS team, which is why [Part 13](../designing-an-integration/#questions-for-the-hmis-team) asks about disaggregations before anything is sent. On a new, empty instance the same file imports cleanly, `created 24`, and the combo has your four UIDs:

   ```bash
   curl -s -u admin:district -H "Content-Type: application/json" -X POST \
     "http://localhost:8080/api/metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL" --data @metadata-with-sex.json
   ```

   </details>

3. Delete the instance and start again, then run `python3 setup.py` and `python3 integration_user.py`. What changes?

   <details><summary>What you should see</summary>

   Nothing: every check passes again, with the same UIDs, because they come from the file and the scripts, not from the server. Only the integration user's password and token are new, as they should be.

   </details>

## Sources

- DHIS2 documentation, 2.43: metadata import (`importMode`, `importStrategy`, `atomicMode`), system identifiers (`/api/system/id`), maintenance (`/api/maintenance/categoryOptionComboUpdate`), data analysis (`/api/dataAnalysis/validationRules`), analytics tables and the analytics API ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html)).
- DHIS2 documentation: [the `dhis.conf` reference](https://docs.dhis2.org/en/manage/reference/dhisconf.html) and [DHIS2 in Docker](https://developers.dhis2.org/docs/tutorials/dhis2-docker); the image `dhis2/core:2.43.3` on Docker Hub, and the official `postgres:16` image, with PostGIS added, for the database.
- DHIS2 metadata package installation guides, for example the [hypertension registry](https://docs.dhis2.org/en/implement/health/non-communicable-diseases/hypertension-control/installation.html) and [TB HMIS](https://docs.dhis2.org/en/implement/health/tuberculosis/tb-hmis/installation.html) packages, for org unit placeholders and assignment.
- DHIS2 documentation, 2.43: users, user roles, sharing and personal access tokens ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html)); the `ErrorCode` list in the 2.43.3 source for `E8010`, `E8011`, `E8012` and `E8022`.
- The set-up in `examples/dhis2/setup/`, run against an empty DHIS2 2.43.3 and, with `--validate-only`, against the public demo, 22 December 2026; `integration_user.py` and the answers to "Things to try", 24 December 2026; `setup.py`, `integration_user.py` and the sharing command rerun after the changes, 26 December 2026.
- DHIS2 source, `SharingController.java` at tag `2.43.3`: a sharing `POST` clears the object's user groups and users before it adds those in the request ([github.com/dhis2/dhis2-core](https://github.com/dhis2/dhis2-core/blob/2.43.3/dhis-2/dhis-web-api/src/main/java/org/hisp/dhis/webapi/controller/SharingController.java)).

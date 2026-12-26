---
title: "Org units"
description: "Organisation units are the places in DHIS2: the country, its districts and its facilities. This part covers the hierarchy, levels, groups and group sets, and how an integration finds the right facility."
sidebar:
  order: 3
  label: "3. Org units"
---

Every number in DHIS2 belongs to a place. DHIS2 calls places **organisation units**, usually shortened to **org units**. A country is an org unit. So is each district, each smaller administrative area, and each health facility. Getting the org unit right is the first half of getting a data value right.

## The hierarchy

Org units form a tree. Each has one parent (except the root) and any number of children. In the demo the tree has four levels:

```bash
curl -s -u $AUTH "$DHIS2/api/organisationUnitLevels?fields=level,name&order=level:asc"
```

```json
{"organisationUnitLevels":[
  {"level":1,"name":"National"},
  {"level":2,"name":"District"},
  {"level":3,"name":"Chiefdom"},
  {"level":4,"name":"Facility"}
], "...": "..."}
```

Here is the branch that leads to our running example:

```mermaid
flowchart TB
  SL["Sierra Leone<br/><small>level 1 · ImspTQPwCqd</small>"]
  BO["Bo<br/><small>level 2 · O6uvpzGd5pu</small>"]
  BOM["Bombali<br/><small>level 2</small>"]
  MORE["… 11 more districts"]
  BA["Badjia<br/><small>level 3 · YuQRtpLP10I</small>"]
  NG["Ngelehun CHC<br/><small>level 4 · DiszpKrYNg8 · OU_559</small>"]
  NJ["Njandama MCHP<br/><small>level 4 · OU_167609</small>"]
  SL --> BO & BOM & MORE
  BO --> BA
  BA --> NG & NJ
```

Level names and depth differ between countries. Some have five or six levels (province, district, sub-district, ward, facility). Always read the levels from the instance; never assume.

Look up a single org unit with the fields that describe its place in the tree:

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits/DiszpKrYNg8?fields=id,code,name,level,path,parent[name],ancestors[name],openingDate,closedDate,geometry" | python3 -m json.tool
```

```json
{
    "code": "OU_559",
    "name": "Ngelehun CHC",
    "level": 4,
    "path": "/ImspTQPwCqd/O6uvpzGd5pu/YuQRtpLP10I/DiszpKrYNg8",
    "parent": { "name": "Badjia" },
    "ancestors": [ { "name": "Sierra Leone" }, { "name": "Bo" }, { "name": "Badjia" } ],
    "openingDate": "1970-01-01T00:00:00.000",
    "geometry": { "type": "Point", "coordinates": [ -11.4197, 8.1039 ] },
    "id": "DiszpKrYNg8"
}
```

The **path** is the chain of UIDs from the root down to this org unit. It makes tree queries easy. Everything below Bo has `O6uvpzGd5pu` in its path, so this finds every facility in Bo district:

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits?filter=path:like:O6uvpzGd5pu&filter=level:eq:4&fields=id,code,name&pageSize=5"
```

The pager reports 125 facilities. For one org unit and everything beneath it, there is also a shortcut: `GET /api/organisationUnits/YuQRtpLP10I?includeDescendants=true` returns Badjia, Ngelehun CHC and Njandama MCHP.

**Geometry** is a GeoJSON point for facilities and usually a polygon for areas. It is what the Maps app draws.

**Opening and closed dates** matter more than they look. Facilities open, close and merge. The demo has five closed facilities:

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits?filter=closedDate:!null&fields=name,closedDate&pageSize=2"
```

```json
{"pager":{"total":5,...},"organisationUnits":[
  {"name":"Mayombo MCHP","closedDate":"2008-12-01T00:00:00.000"},
  {"name":"Rofutha MCHP","closedDate":"2008-12-01T00:00:00.000"}
]}
```

If your source system still has records for a closed facility, DHIS2 will refuse the data: a dry run of one value for Mayombo MCHP in November 2026 (`examples/dhis2/dryruns/p3-closed-facility.json`; how to send it is in [Part 2](../talking-to-dhis2/#trying-a-write-without-storing-it)) came back with conflict `E8031`, “Untimely data entry for org unit”. The ministry may want such records attributed to another facility instead. Decide this with the HMIS team; do not let the import errors decide it for you.

## Where data lives: entry level and aggregation

Data values are normally stored at the **lowest level**, the facility. DHIS2 never stores a district total; it **aggregates** facility values on the fly (or, for speed, in its analytics tables). Ask for “Measles doses given in Bo in September” and DHIS2 adds up the 125 facilities below Bo.

This has a consequence integrations must respect: **send data to the level where it is collected**, normally the facility. If you send a district total to the district org unit while facilities also report, analytics will add your district value *and* the facility values together, and the district total doubles.

DHIS2 will not always stop you. Each data set is **assigned** to the org units that report on it, and DHIS2 refuses a value for an org unit the data set is not assigned to, with conflict `E8022`, “Data set not usable with org unit(s)”, even for the demo's superuser: a dry run of one Child Health value for Bombali district was refused that way (`examples/dhis2/dryruns/p3-unassigned-district.json`). But assignments are not always only facilities. Child Health is assigned to 1,161 org units: 1,158 facilities, and also the chiefdom Badjia, Bo district and Sierra Leone itself ([Part 11](../data-quality/#completeness-and-timeliness) shows what that does to reporting rates). So the same value for Bo district is accepted (`p3-assigned-district.json`), and a district total sent there while Bo's facilities also report would double. Check what you send against the assignments and the level you agreed with the HMIS team ([Part 13](../designing-an-integration/#the-run-sequence) shows how), and treat “DHIS2 accepted it” as a minimum, not as proof that the data is right.

To see which data sets an org unit reports on:

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits/DiszpKrYNg8?fields=dataSets[id,name]" | python3 -m json.tool
```

Ngelehun CHC is assigned about 26 data sets (the demo changes now and then; 27 in a later check), including Child Health (`BfMAe6Itzgt`), the one that holds Measles doses given.

## Groups and group sets

Levels describe *where* an org unit sits. **Groups** describe *what kind* of org unit it is. On the copy of the demo, Ngelehun CHC belongs to two groups (the public demo changes now and then and may show more):

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits/DiszpKrYNg8?fields=organisationUnitGroups[id,name,groupSets[name]]" | python3 -m json.tool
```

```json
{
    "organisationUnitGroups": [
        { "name": "Public facilities", "id": "oRVt7g429ZO", "groupSets": [ { "name": "Facility Ownership" } ] },
        { "name": "CHC", "id": "CXw2yu5fodb", "groupSets": [ { "name": "Facility Type" } ] }
    ]
}
```

A **group set** collects related groups into one dimension. The copy of the demo has four (again, the public demo may show more):

| Group set | Groups |
|---|---|
| Facility Type | Hospital, Clinic, CHP (community health post), CHC (community health centre), MCHP (maternal and child health post) |
| Facility Ownership | Public facilities, Mission, NGO, Private Clinic |
| Location Rural/Urban | Rural, Urban |
| Area | Northern, Southern, Eastern and Western Area |

Group sets marked as **data dimensions** can be used in analysis: “measles doses by facility type” works because Facility Type is a group set. A **compulsory** group set means every org unit should belong to exactly one of its groups, which keeps such breakdowns complete. Groups can also be counted in indicators, for example “number of facilities in the CHC group”, which you will see in [Part 7](../indicators/).

Integrations rarely write groups, but they read them: to pick the facilities an integration covers, or to check that a facility is the kind of place a data set expects.

## Finding the right org unit

The hardest org unit problem in an integration is not technical. Your source system has its own list of facilities, with its own names and identifiers, and you must match each one to exactly one DHIS2 org unit. Options, from best to worst:

1. **A shared identifier.** Many countries keep a master facility list or facility registry, and put its facility identifier in the DHIS2 org unit `code` (or in a custom attribute). If your source system stores the same identifier, matching is exact. Look up by code:

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/organisationUnits?filter=code:eq:OU_559&fields=id,name,level,path"
   ```

2. **A maintained mapping table.** If there is no shared identifier, build a table from source facility ID to DHIS2 UID, have the HMIS team confirm it, and store it with your integration.
3. **Matching by name.** Tempting, and wrong. Names are spelled differently, abbreviated and duplicated (“Ngelehun CHC” and “Ngelehun MCHP” could both exist). Use names only to *suggest* matches for a person to confirm.

Whichever you use, check each matched org unit is a facility (the right level), is open for the period you are reporting, and is assigned to the data set you report on.

DHIS2 often *is* the country's master facility list. In that case other systems should take their facility list from DHIS2. FHIR has a standard way to publish such a list, the mCSD profile, which maps org units to FHIR `Location` and `Organization` resources. [Part 12](../dhis2-and-fhir/) covers it, and the HIE guide builds a whole facility registry that way ([HIE Part 10](../../hie/the-facility-registry/)).

## Things to try

1. List the org units directly below the chiefdom Badjia (`YuQRtpLP10I`), with their levels.

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/organisationUnits/YuQRtpLP10I?fields=name,children[id,name,level]"
   ```

   ```json
   {"name":"Badjia","children":[{"name":"Njandama MCHP","id":"g8upMTyEZGZ","level":4},{"name":"Ngelehun CHC","id":"DiszpKrYNg8","level":4}]}
   ```

   Two facilities, both at level 4.

   </details>

2. A source system still sends records for Mayombo MCHP. Can its November 2026 data go into DHIS2, and what would you do?

   <details><summary>What you should see</summary>

   No: it closed on 1 December 2008 (`closedDate`), and a dry run is refused with `E8031` (`examples/dhis2/dryruns/p3-closed-facility.json`). Do not drop the records silently: report them, and ask the HMIS team whether they belong to another, open facility.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Metadata* (organisation units, levels and groups) ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html)).
- Responses and dry runs recorded on the public demo, DHIS2 2.43.3, December 2026 (the assignment counts and the two district dry runs on 26 December 2026); the group and group set counts are from the copy of the demo.

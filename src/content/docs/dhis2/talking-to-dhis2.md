---
title: "Talking to DHIS2"
description: "Every app, script and integration talks to DHIS2 through one Web API. This part covers authentication, reading metadata with fields and filters, and the identifiers you will use everywhere."
sidebar:
  order: 2
  label: "2. Talking to DHIS2"
---

Every DHIS2 app, from the web data entry screens to the Android app, talks to the server through one **Web API**. Your integration uses the same API. This part gives you the handful of skills every later part relies on: logging in, reading metadata, shaping responses, and understanding DHIS2's identifiers.

If you have not set up `$DHIS2` and `$AUTH` yet, do that first. The steps are in [How to use this guide](../#setting-up).

## The base of every request

All API resources live under `/api`:

```bash
curl -s -u $AUTH "$DHIS2/api/organisationUnits/DiszpKrYNg8?fields=id,code,name,level"
```

```json
{"code":"OU_559","name":"Ngelehun CHC","level":4,"id":"DiszpKrYNg8"}
```

Responses are JSON by default. Add `| python3 -m json.tool` to pretty-print them. You can also put a version number in the path, such as `/api/43/organisationUnits`. The 2.43 documentation lists API versions 28 to 43 as supported and says the version in the path does not change behaviour, so this guide leaves it out.

:::tip[Use curl -g]
DHIS2 uses square brackets in `fields` (you will see why below). Plain `curl` treats brackets as a pattern and may refuse the URL or mangle it. Add `-g` (“globoff”) whenever a URL contains `[` or `]`. The examples in this guide do.
:::

## Logging in

DHIS2 supports three ways to authenticate an API request.

**Basic authentication** sends a username and password with every request. It is what `curl -u admin:district` does, and it is the quickest way to explore. The documentation warns that it sends credentials in clear text, and that it may become opt-in in a future version.

**Personal access tokens (PATs)** are the documented recommendation for scripts and integrations. A user creates a token in their profile, or with `POST /api/apiToken`, and restricts it: an expiry date (30 days unless you choose another), allowed IP addresses, allowed HTTP methods, allowed referrers. The token is sent in a header:

```
Authorization: ApiToken d2p_...
```

Two of those restrictions are weaker than they look, and the documentation says so: the IP allowlist trusts the `X-Forwarded-For` header, which a client can set, and the referrer restriction is not a security feature at all. Expiry and the token's user are what protect you. A token acts with the permissions of the user who created it, so create it for a dedicated integration user with only the rights it needs, never for a superuser. [Part 15](../setting-up-from-scratch/#an-integration-user-not-a-superuser) does exactly that on a DHIS2 of your own.

**OAuth2** is also supported, for apps that act on behalf of a logged-in user.

For a production integration, ask the HMIS team for a dedicated user with a PAT. On the demo, basic authentication with the published demo login is fine. The demo is public and reset regularly, so treat anything you send there as visible to everyone, and never send real data.

### Two surprises

Try a request without credentials:

```bash
curl -s -o /dev/null -w "%{http_code}\n" "$DHIS2/api/me"
```

```
302
```

DHIS2 does not answer `401 Unauthorized`. It answers with a **redirect to the login page**. A careless client follows the redirect, receives an HTML login page with status 200, and tries to parse it as data. Always check that the response really is JSON, and treat a redirect from an API call as “not logged in”.

One header changes this. With `X-Requested-With: XMLHttpRequest`, the header browsers' scripts send, DHIS2 answers like an API:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Requested-With: XMLHttpRequest" "$DHIS2/api/me"
```

```
401
```

The guide's scripts send it on every request.

A wrong password, on the other hand, does give a `401`:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -u admin:wrong "$DHIS2/api/me"
```

```
401
```

### Who am I?

`/api/me` returns the current user. It is the best first call for any integration, because it proves the credentials work and shows what the user can reach:

```bash
curl -sg -u $AUTH "$DHIS2/api/me?fields=username,organisationUnits[name],userRoles[name]" | python3 -m json.tool
```

```json
{
    "username": "admin",
    "organisationUnits": [ { "name": "Sierra Leone" } ],
    "userRoles": [
        { "name": "Superuser" },
        { "name": "Data entry clerk" },
        { "name": "M and E Officer" }
    ]
}
```

(The real list of roles is longer.) The next section explains what roles and org units decide.

## What a user can do

Three things decide what a user, or a token, may do. A superuser such as the demo's `admin` skips most of the checks, so an integration that works as `admin` can still fail as its real user.

**Authorities**, granted through **user roles**, say *what kind* of action is allowed: `F_DATAVALUE_ADD` to send data values, `F_DATAELEMENT_PUBLIC_ADD` to create data elements, `ALL` for a superuser. An integration that only sends aggregate data needs `F_DATAVALUE_ADD`, and `F_DATAVALUE_DELETE` if it deletes.

**Org unit scopes** say *where*. Each user has three lists, and each covers the org units listed and everything below them:

- **data capture** (`organisationUnits`): where the user may enter or send data;
- **data view** (`dataViewOrganisationUnits`): whose data the user may read in analytics;
- **search** (`teiSearchOrganisationUnits`): where the user may look up tracked people ([Part 9](../tracker-basics/)).

A user assigned to Sierra Leone can reach every facility below it. An integration user for one district should be assigned only to that district.

**Sharing** says *which objects*. Every shareable object, from a data set to a category option, has an access string for the public and for named users and user groups. The first two characters are metadata access (`rw` read and write, `r-` read only); the next two are data access (`rw` may enter data, `r-` may read data); the rest are unused. Read an object's sharing with `fields=sharing`:

```bash
curl -sg -u $AUTH "$DHIS2/api/dataSets/BfMAe6Itzgt?fields=name,sharing"
```

```json
{
  "name": "Child Health",
  "sharing": {
    "owner": "GOLswS44mh8",
    "public": "rwr-----",
    "userGroups": {
      "tH0GcNZZ1vW": { "displayName": "_DATASET_Data entry clerk", "access": "r-rw----", "id": "tH0GcNZZ1vW" },
      "...": "..."
    },
    "...": "..."
  }
}
```

Everyone may read and edit the data set's metadata and read its data (`rwr-----`), but only members of groups such as *Data entry clerk* may enter data for it (`r-rw----`). Data sharing is checked on the data set **and on every category option** of the values you send: the Child Health form's *Fixed* option is `rwrw----` for the public, but on another instance it may not be. When a first import fails with “Current user cannot enter data for…”, the question for the HMIS team is: which user group has data write access on the data set and on its category options? [Part 15](../setting-up-from-scratch/#an-integration-user-not-a-superuser) shows each of these refusals on a DHIS2 of your own.

## Reading metadata

**Metadata** is DHIS2's word for configuration: org units, data elements, data sets, categories, indicators and so on. Integrations mostly *read* metadata, to find the identifiers they must send. Every type has a collection endpoint (`/api/dataElements`, `/api/organisationUnits`, …) and an endpoint for a single object (`/api/dataElements/{id}`).

Three query parameters do most of the work: `fields`, `filter` and paging.

### fields: choose what comes back

Without `fields`, you get a short default. With it, you choose exactly the properties you want, and you can reach into linked objects with square brackets:

```bash
curl -sg -u $AUTH "$DHIS2/api/dataElements/YtbsuPPo010?fields=id,name,code,valueType,categoryCombo[id,name]" | python3 -m json.tool
```

```json
{
    "code": "DE_34",
    "name": "Measles doses given",
    "valueType": "NUMBER",
    "id": "YtbsuPPo010",
    "categoryCombo": {
        "name": "Location and age group",
        "id": "dzjKKQq0cSO"
    }
}
```

Brackets nest as deep as you need: `categoryCombo[name,categories[name,categoryOptions[name,code]]]`. Some handy extras:

- `fields=*` returns every property. Useful for exploring, too heavy for production.
- `fields=dataSetElements~size` returns the number of items in a collection instead of the items.
- `fields=:owner` returns only the properties the object itself owns.

Ask for the fields you need and nothing more. It keeps responses small and makes your code's assumptions explicit.

### filter: choose which objects

A filter has the form `property:operator:value`:

```bash
curl -sg -u $AUTH "$DHIS2/api/dataElements?filter=name:ilike:measles&fields=id,name&paging=false"
```

```json
{"dataElements":[
  {"name":"IDSR Measles","id":"YazgqXbizv1"},
  {"name":"MCH Measles dose","id":"FqlgKAG8HOu"},
  {"name":"Measles (Deaths < 5 yrs)","id":"f7n9E0hX8qk"},
  {"name":"Measles doses given","id":"YtbsuPPo010"},
  ...
]}
```

(IDSR is Integrated Disease Surveillance and Response, the strategy for disease surveillance that WHO's Regional Office for Africa adopted in 1998; the demo's IDSR data elements hold its weekly reports.)

The operators you will use most:

| Operator | Meaning | Example |
|---|---|---|
| `eq` | equals | `filter=code:eq:OU_559` |
| `ilike` | contains, ignoring case | `filter=name:ilike:measles` |
| `in` | one of a list | `filter=id:in:[DiszpKrYNg8,YuQRtpLP10I]` |
| `like` | contains, case sensitive | `filter=path:like:O6uvpzGd5pu` |
| `null`, `!null` | has no value / has a value | `filter=code:!null` |
| `gt`, `lt`, `ge`, `le` | comparisons | `filter=level:le:2` |

Several filters are combined with AND. Filters can follow links too: `filter=dataSetElements.dataSet.id:eq:BfMAe6Itzgt` finds the data elements in a data set.

### Paging

Collections are paged, 50 items at a time by default. The response tells you where you are:

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits?filter=level:eq:2&fields=id,code,name&order=name:asc&pageSize=3"
```

```json
{
  "pager": {
    "page": 1, "total": 13, "pageSize": 3, "pageCount": 5,
    "nextPage": "https://play.im.dhis2.org/stable-2-43-3/api/organisationUnits?page=2&pageSize=3&..."
  },
  "organisationUnits": [
    { "code": "OU_264", "name": "Bo", "id": "O6uvpzGd5pu" },
    { "code": "OU_193190", "name": "Bombali", "id": "fdc6uOvgoji" },
    { "code": "OU_197385", "name": "Bonthe", "id": "lc3eMKXaEfw" }
  ]
}
```

Follow `nextPage` until it disappears, or add `paging=false` to get everything at once. `paging=false` is convenient for small collections such as categories, but do not use it on large ones (every facility in a country, say) without a narrow filter.

### The gist API

For quick lookups there is a lighter variant, the **gist API**: add `/gist` to a collection path. It is faster on large collections and can return a plain list:

```bash
curl -sg -u $AUTH "$DHIS2/api/organisationUnits/gist?filter=level:eq:2&fields=id,code,name&pageSize=2&headless=true"
```

```json
[
  { "id": "O6uvpzGd5pu", "code": "OU_264", "name": "Bo" },
  { "id": "fdc6uOvgoji", "code": "OU_193190", "name": "Bombali" }
]
```

## Identifiers: UID, code and name

Every metadata object has up to three ways to be identified, and choosing between them is one of the first design decisions in an integration.

**UID.** Every object has a UID: exactly 11 letters and digits, starting with a letter. `DiszpKrYNg8` is Ngelehun CHC. `YtbsuPPo010` is Measles doses given. DHIS2 generates UIDs, and you can ask for fresh ones with `GET /api/system/id?limit=3`. A UID never changes for the life of the object. It is also the default identifier in almost every API.

**Code.** Objects can also have a **code**, set by the people who configure DHIS2: `OU_559` for Ngelehun CHC, `DE_34` for Measles doses given. A code is optional, but when it is set it must be unique for that type of object. Codes are meant for exactly our situation: matching DHIS2 objects with identifiers in other systems.

**Name.** Names are for people. They can be translated, renamed and duplicated. Never use them as identifiers in an integration.

Which should you use? A good rule:

- **Map by code** when the HMIS team maintains codes, especially codes that come from an external master list such as a national facility registry. Codes survive when metadata is copied between instances (test and production, for example) even if UIDs differ.
- **Map by UID** when codes are missing or unreliable. UIDs are always present and never change, but they are specific to one instance unless metadata was copied with them.
- **Whatever you choose, verify it.** Codes are typed by people, and people make mistakes. You will meet a real example in [Part 6](../category-model-in-practice/): in the demo, the code of the “Outreach” category option contains a hidden line break, and that one typo breaks code-based imports.

If you have a UID and do not know what type of object it belongs to, ask:

```bash
curl -s -u $AUTH "$DHIS2/api/identifiableObjects/Prlt0C1RF0s" | python3 -m json.tool
```

```json
{
    "code": "COC_292",
    "name": "Fixed, <1y",
    "categoryCombo": { "id": "dzjKKQq0cSO" },
    "href": "https://play.im.dhis2.org/stable-2-43-3/api/categoryOptionCombos/Prlt0C1RF0s",
    "...": "..."
}
```

The answer has no type field. Read the type from `href`: this is a category option combo, “Fixed, <1y”, which [Part 5](../category-model/) explains.

## Errors and messages

When something goes wrong, DHIS2 usually answers with a **web message**, a small JSON envelope:

```json
{
  "httpStatus": "Conflict",
  "httpStatusCode": 409,
  "status": "ERROR",
  "message": "An error occurred, please check import summary.",
  "response": { "...": "details, such as an import summary" }
}
```

`status` is `OK`, `WARNING` (partly successful) or `ERROR`. The useful detail is usually inside `response`. [Part 8](../aggregate-data-exchange/) shows how to read it for data imports.

## Trying a write without storing it

Parts [3](../org-units/) to [6](../category-model-in-practice/) show what DHIS2 says when you send a value it does not accept. You can reproduce every one of those answers on the public demo without changing anything: add `dryRun=true`, and DHIS2 runs every check and stores nothing.

```bash
curl -s -u $AUTH -H "Content-Type: application/json" -X POST "$DHIS2/api/dataValueSets?dryRun=true" \
  -d '{"dataSet": "BfMAe6Itzgt", "period": "202611", "orgUnit": "DiszpKrYNg8",
       "dataValues": [{"dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "5"}]}'
```

The answer is an import summary: `"status": "SUCCESS"`, with counts as if the value had been stored (`"updated": 1`). Change the value to `five` and the status is `ERROR`, with the conflict `E8122`, “value `five` is no valid NUMBER”. Use `dryRun=true` for every write on the public demo; [Part 8](../aggregate-data-exchange/) explains the summary in full and does real writes on your own copy.

The later parts give each refused payload as a file in `examples/dhis2/dryruns/`. To send a file instead of a payload written into the command, give its path after `--data @`. From the root of the guides repository:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" -X POST "$DHIS2/api/dataValueSets?dryRun=true" \
  --data @examples/dhis2/dryruns/p3-closed-facility.json
```

This one is refused, with HTTP 409 and the conflict `E8031`, “Untimely data entry for org unit gfk1TNPI4wN and period(s): `[202611]`”; [Part 3](../org-units/#the-hierarchy) explains why.

## Things to try

1. Find the UID, code and level of the district called Bo.

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/organisationUnits?filter=name:eq:Bo&fields=id,code,name,level"
   ```

   ```json
   {"pager":{"page":1,"total":1,"pageSize":50,"pageCount":1},"organisationUnits":[{"code":"OU_264","name":"Bo","id":"O6uvpzGd5pu","level":2}]}
   ```

   `filter=name:eq:Bo` matches the whole name; `ilike:bo` would also find Bombali, Bonthe and many facilities.

   </details>

2. How many data elements have “measles” in their name? Get the number without downloading them all.

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/dataElements?filter=name:ilike:measles&fields=id&pageSize=1"
   ```

   The pager's `total` is the answer: 13 in December 2026. `pageSize=1` keeps the response small while the pager still counts everything.

   </details>

3. Who may enter data for the category option *Outreach* (`wbrDrL2aYEc`)?

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/categoryOptions/wbrDrL2aYEc?fields=name,sharing[public]"
   ```

   ```json
   {"name":"Outreach","sharing":{"public":"rwrw----"}}
   ```

   Everyone: the public access string gives metadata read and write (`rw`) and data read and write (`rw`). On a national instance, expect data write to be limited to user groups.

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Overview*: authentication, personal access tokens, error messages ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html)).
- DHIS2 2.43 Web API documentation, *Metadata*: identifier schemes, field and object filters, gist API ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html)).
- WHO Regional Office for Africa, *Integrated Disease Surveillance and Response technical guidelines*, on IDSR and its adoption in 1998 ([afro.who.int](https://www.afro.who.int/publications/integrated-disease-surveillance-and-response-technical-guidelines-booklet-one)), checked 26 December 2026.
- Responses recorded from the public demo, DHIS2 2.43.3, December 2026.

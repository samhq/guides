---
title: "Search"
description: "Search is how you get data out of a FHIR server, and it is the part of the API you will use most."
sidebar:
  order: 8
  label: "8. Search"
---

Search is how you get data *out* of a FHIR server, and it is the part of the API you will use most. You send named **search parameters** in the URL, and the server returns a Bundle of matching resources, a page at a time.

## The basics

```
GET [base]/Patient?family=Rahman&birthdate=1988-04-12
```

The response is a **Bundle** of type `searchset`:

```json
{
  "resourceType": "Bundle",
  "type": "searchset",
  "total": 1,
  "link": [
    { "relation": "self", "url": "[base]/Patient?family=Rahman&birthdate=1988-04-12" }
  ],
  "entry": [{
    "fullUrl": "[base]/Patient/1234",
    "resource": { "resourceType": "Patient", "id": "1234", "...": "..." },
    "search": { "mode": "match" }
  }]
}
```

No matches is still a success: 200 OK with an empty Bundle.

Search parameters are **not** the same as element names. Each resource defines its own parameters in the spec, on the resource page’s “Search Parameters” table. For example, `Patient.birthDate` is searched with `birthdate`, and `Observation.subject` with `subject` or `patient`. Always look them up.

## Parameter types

Every search parameter has a **type**, and the type decides how matching works.

| Type | Example | How it matches |
| --- | --- | --- |
| string | `Patient?name=ami` | Starts with, ignoring case and accents. Matches “Amina”. |
| token | `Observation?code=http://loinc.org\|4548-4` | Exact match on a code or identifier, with optional system |
| reference | `Observation?subject=Patient/1234` | Points to a given resource |
| date | `Observation?date=ge2026-01-01` | Compares dates and periods, with prefixes |
| number | `RiskAssessment?probability=gt0.8` | Compares numbers, with prefixes |
| quantity | `Observation?value-quantity=gt7\|http://unitsofmeasure.org\|%` | Compares a value and its unit |
| uri | `ValueSet?url=http://example.org/fhir/ValueSet/hba1c-tests` | Exact URI match |
| composite | `Observation?code-value-quantity=http://loinc.org\|4548-4$gt7` | Two values that must match together, joined by `$` |
| special | `Location?near=23.81\|90.41\|10\|km` | Custom logic, such as geographic distance |

## Token search in detail

Tokens are the most common type, because codes and identifiers are tokens.

| Form | Matches |
| --- | --- |
| `code=4548-4` | That code in any system |
| `code=http://loinc.org\|4548-4` | That code in LOINC only. **Prefer this form.** |
| `code=\|4548-4` | That code with no system |
| `code=http://loinc.org\|` | Any LOINC code |
| `identifier=http://example.org/national-id\|1988123456789` | A patient with that national ID |

Token modifiers:

- `:not`: does not have this code, for example `gender:not=male`.
- `:text`: matches the text or display, for example `code:text=hemoglobin`.
- `:in` / `:not-in`: code is (not) in a value set, for example `code:in=http://example.org/fhir/ValueSet/hba1c-tests`.
- `:above` / `:below`: hierarchy search in code systems that support it, such as SNOMED CT.
- `:of-type`: matches identifiers by type, for example a medical record number.

## String search in detail

Plain string search is generous: “starts with, case-insensitive, accent-insensitive.” Two modifiers tighten or loosen it:

- `name:exact=Amina` matches exactly, including case.
- `name:contains=min` matches anywhere in the string.

## Dates and prefixes

Dates, numbers and quantities accept a **prefix** on the value:

| Prefix | Meaning |
| --- | --- |
| `eq` | Equal (the default) |
| `ne` | Not equal |
| `gt` / `lt` | Greater / less than |
| `ge` / `le` | Greater or equal / less or equal |
| `sa` / `eb` | Starts after / ends before |
| `ap` | Approximately (the server decides how close) |

Date matching respects precision. `date=2026-11` means “any time in November 2026.” A date range is two parameters:

```
GET [base]/Observation?date=ge2026-01-01&date=lt2027-01-01
```

If the stored value is a Period, the server compares the ranges. Search results for date ranges can surprise people at first, so test your exact case.

## Reference search

```
GET [base]/Observation?subject=Patient/1234
GET [base]/Observation?patient=1234
GET [base]/Observation?subject:Patient=1234
```

The `patient` parameter is a shortcut that only matches Patient targets. The `:Patient` modifier does the same for a generic reference parameter.

## Combining parameters: AND and OR

- **Different parameters are combined with AND.** `Patient?family=Rahman&gender=female`
- **The same parameter repeated is also AND.** `Observation?date=ge2026-01-01&date=lt2027-01-01`
- **Commas inside one value mean OR.** `Observation?code=http://loinc.org|4548-4,http://loinc.org|17856-6`

If a value contains a literal comma, `$` or `|`, escape it with a backslash.

## Missing values

`:missing` finds resources with or without an element:

```
GET [base]/Patient?birthdate:missing=true
```

## Chaining: searching through references

A **chained** parameter searches on a property of the referenced resource:

```
GET [base]/Observation?subject:Patient.identifier=http://example.org/national-id|1988123456789
```

This reads “Observations whose subject is a Patient with this identifier.” One request instead of two.

```mermaid
flowchart LR
  subgraph chain["Chaining: filter Observations by their Patient"]
    direction LR
    O1[Observation] -- subject --> P1["Patient<br/>identifier = 1988123456789"]
  end
  subgraph rev["Reverse chaining (_has): filter Patients by their Observations"]
    direction LR
    O2["Observation<br/>code = 4548-4"] -- patient --> P2[Patient]
  end
  style chain fill:transparent,stroke:#8b8b9a,stroke-dasharray:4 4
  style rev fill:transparent,stroke:#8b8b9a,stroke-dasharray:4 4
```

*Both follow the same reference. Chaining returns the resource at the start of the arrow; `_has` returns the resource at the end.*

**Reverse chaining** with `_has` goes the other way: find resources that are *referenced by* matching resources.

```
GET [base]/Patient?_has:Observation:patient:code=http://loinc.org|4548-4
```

This reads “Patients who have an Observation, linked through its `patient` parameter, with code 4548-4.” That is, patients who have had an HbA1c test.

## Parameters that work on every resource

| Parameter | Use |
| --- | --- |
| `_id` | Match by logical id: `Patient?_id=1234,5678` |
| `_lastUpdated` | Changed since a time: `_lastUpdated=gt2026-11-01` |
| `_tag`, `_profile`, `_security` | Match meta labels and claimed profiles |
| `_text`, `_content` | Full-text search on the narrative or whole resource, where supported |
| `_has` | Reverse chaining (above) |
| `_list` | Resources in a given List |

## Controlling the results

| Parameter | Effect |
| --- | --- |
| `_count=50` | Page size. The server may cap it. |
| `_sort=-date` | Sort order. `-` means descending. Several keys: `_sort=family,given`. |
| `_include=Observation:subject` | Also return the Patients referenced by the matched Observations |
| `_revinclude=Provenance:target` | Also return Provenance resources that point *at* the matches |
| `_include:iterate=...` | Follow includes recursively, one more hop each time |
| `_summary=true` | Return only summary elements (those marked Σ). `_summary=count` returns only the total. |
| `_elements=id,name,birthDate` | Return only the listed elements |
| `_total=accurate` | Ask for an exact total. Counting can be slow on big servers, so totals are often estimates or absent by default. |

Included resources appear in the same Bundle with `"search": {"mode": "include"}`. Use `_include` and `_revinclude` to fetch related data in one round trip instead of many.

## Paging

Large results come back in pages. The Bundle’s `link` array has `next`, and sometimes `previous`, `first` and `last`:

```json
"link": [
  { "relation": "self", "url": "..." },
  { "relation": "next", "url": "[base]?_getpages=7f3a...&_getpagesoffset=50&_count=50" }
]
```

The golden rule: **follow the `next` URL exactly as given.** Do not build page URLs yourself. Servers use opaque cursors, and their format differs from server to server. Keep fetching until there is no `next` link.

## Searching with POST

Long queries, or queries containing sensitive data you do not want in server logs, can use POST:

```
POST [base]/Patient/_search
Content-Type: application/x-www-form-urlencoded

identifier=http://example.org/national-id|1988123456789
```

The body uses form encoding, not JSON. The result is the same Bundle as a GET search.

## Unknown parameters

By default, many servers **silently ignore** parameters they do not support. A misspelled parameter then returns *everything*, which can be dangerous. Ask for strict handling to get an error instead:

```
Prefer: handling=strict
```

Also check `self` in the response: it shows the parameters the server actually used.

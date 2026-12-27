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
| number | `RiskAssessment?probability=gt80` | Compares numbers, with prefixes (a RiskAssessment probability is a percentage, 0 to 100) |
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
- `:of-type`: matches identifiers by type, for example a medical record number: `identifier:of-type=http://terminology.hl7.org/CodeSystem/v2-0203|MR|12345`.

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

A search returns what matches, whatever its status. A result marked `entered-in-error` was a mistake and must be treated as if it never existed ([Part 3](../anatomy-of-a-resource/#modifier-elements-the-ones-you-must-not-ignore)), yet `Observation?subject=...&code=...` still finds it. A search whose results someone will read or act on says which statuses it keeps, with an OR list: `Observation?subject=Patient/1234&code=http://loinc.org|4548-4&status=final,amended,corrected`. The labs from [Part 16](../labs-curl/) on do this; the short examples on this page leave it out to keep each idea alone.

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

A related modifier, `:identifier`, searches a reference by the identifier written *inside* the reference, not by the target's own identifier: `Observation?subject:identifier=http://example.org/national-id|1988123456789` finds Observations whose `subject` is written as `{"identifier": {...}}`. Few servers support it, and most references hold a `reference`, so the chained form above is the one to use.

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

HAPI FHIR, which the labs use, is strict by default: it refuses an unknown parameter with `400` and `HAPI-0524: Unknown search parameter`, even if you ask for `handling=lenient`. So you will not see the danger on the lab server; you will on others.

## Run it

Start the local server first ([running the examples](../../run-the-examples/): the workbench's `fhir` profile, or the `docker run` line in [Part 19](../your-own-server/)). Then, in a terminal (in the workbench, `docker compose exec tools bash`), from `examples/fhir`:

```bash
B=http://localhost:8080/fhir
H='Content-Type: application/fhir+json'
```

`try/rest.sh` holds every command in the "Run it" sections of [Part 7](../the-rest-api/), this part and [Part 9](../bundles-and-transactions/), and CI runs it; the output below is what it prints for these two commands.

Search by identifier, counting only, with the identifier `$N` from [Part 7](../the-rest-api/#run-it); then misspell a parameter:

```bash
curl -s "$B/Patient?identifier=http://example.org/national-id|$N&_summary=count"
curl -s "$B/Patient?familly=Rahman"
```

<!-- check-output dir=examples/fhir run="sh try/rest.sh" mask="Patient/\d+" -->
```text
...
patients with that identifier: 1
a misspelled parameter (familly): 400
HAPI-0524: Unknown search parameter "familly" for resource type "Patient". Valid
...
```

## Things to try

1. Run the first step of [Part 7](../the-rest-api/#run-it)'s "Run it" (the create) twice more. Then search for patients named Rahman born on 12 April 1988:

   ```bash
   curl -s -H 'Cache-Control: no-cache' "$B/Patient?family=Rahman&birthdate=1988-04-12&_summary=count"
   ```

   Why is there more than one? (`Cache-Control: no-cache` asks for fresh results: HAPI answers a search it has seen in the last minute from a copy, so without it you may get the count from your previous try. [Part 19](../your-own-server/#the-search-cache) shows the cache.)

   <details><summary>What you should see</summary>

   A count of two or more. The create step makes a new Amina each time, with no identifier, so the server has no way to know she is the same person. Name and birth date do not identify anyone. This is why the guide gives patients identifiers and creates them conditionally, and why [Part 28](../hl7-v2/) matches on an identifier.

   </details>

2. Ask for a patient's Observations and the patient in one request: `Observation?subject:Patient.identifier=http://example.org/national-id|1988123456789&_include=Observation:subject` (run [Part 9](../bundles-and-transactions/#run-it)'s "Run it" steps first).

   <details><summary>What you should see</summary>

   The Bundle holds Observations with `"search": {"mode": "match"}` and one Patient with `"mode": "include"`. Included resources are not results: they are there so you need no second request. Counts (`total`) count only the matches.

   </details>

## Sources

- HL7 FHIR R4, *Search*: parameter types, modifiers (including `:of-type` and `:identifier`), chaining, `_include`, `_summary` and handling of unknown parameters ([hl7.org/fhir/R4/search.html](https://hl7.org/fhir/R4/search.html)).
- Behaviour of HAPI FHIR 9.0.0, run with `try/rest.sh` and `try/exercises.sh`, December 2026.

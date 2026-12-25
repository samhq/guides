---
title: "Why health data is hard to analyse"
description: "Health records are nested, coded, full of time, incomplete, duplicated and spread across systems. Each problem shown on real synthetic records, with what a pipeline has to do about it."
sidebar:
  order: 1
  label: "1. Why health data is hard"
---

A district health officer asks a simple question: what share of children aged 12 to 23 months have had their first measles vaccine? The records to answer it exist. Every dose was written down somewhere. Yet getting a number you can trust takes more work than the question suggests, because health records were made for caring for one person at a time, not for counting.

This part goes through the six things that make health data hard to analyse, each shown on the synthetic records from [Setting up](../#setting-up). Every later part deals with one or more of them.

## Records are nested

A row in a spreadsheet holds one value per column. A health record holds lists inside lists. One synthetic child's `Patient` resource has three identifiers, a list of names (each with a list of given names), a list of telephone numbers, and a list of addresses, each with its own extension for latitude and longitude:

```json
"identifier": [
  { "system": "https://github.com/synthetichealth/synthea", "value": "d965c8bb-…" },
  { "type": { "coding": [{ "code": "MR", "display": "Medical Record Number" }] },
    "system": "http://hospital.smarthealthit.org", "value": "d965c8bb-…" },
  { "type": { "coding": [{ "code": "SS", "display": "Social Security Number" }] },
    "system": "http://hl7.org/fhir/sid/us-ssn", "value": "999-93-8227" }
],
"name": [{ "use": "official", "family": "Beier427", "given": ["Wilford267"] }],
"address": [{ "line": ["847 Quitzon Trail"], "city": "East Longmeadow", "state": "MA",
              "postalCode": "00000", "country": "US", "extension": [ … ] }]
```

(Synthea adds digits to names and uses social security numbers starting with 999, which are never issued, so nobody can mistake them for real people.)

Nesting causes the most common error in health analytics: counting the wrong thing. Unnest the identifiers to look at them, and every patient becomes three rows:

```sql
SELECT count(*) AS patients,
       (SELECT count(*) FROM read_json('data/synthea/children/fhir/Patient.ndjson') AS p,
                             unnest(p.identifier)) AS rows_after_unnest
FROM read_json('data/synthea/children/fhir/Patient.ndjson');
```

```text
┌──────────┬───────────────────┐
│ patients │ rows_after_unnest │
├──────────┼───────────────────┤
│     3010 │              9030 │
└──────────┴───────────────────┘
```

Count children after that unnest and you have three times too many. Join two lists, such as identifiers and addresses, and you multiply again.

Nesting also hides order. A blood pressure reading is one `Observation` with two **components**, systolic and diastolic. In Synthea's records the diastolic comes first:

```text
parts:  ["Diastolic Blood Pressure", "Systolic Blood Pressure"]
values: [71, 121]
```

Code that takes “the first component” as the systolic pressure reads 71 instead of 121. The safe way is to find each component by its code, never by its position.

What a pipeline must do: flatten each kind of record into a table with one row per thing you will count, choosing deliberately what a row is. [Part 3](../sql-on-fhir/) does this with SQL-on-FHIR views.

## Meaning is in codes

A record does not say “MMR vaccine” in a way a computer can rely on. It says CVX code `03`. A diagnosis of high blood pressure is SNOMED CT `59621000`, and a blood pressure reading is LOINC `85354-9`. The text next to a code is for people; the code is what you count.

Codes bring three problems:

- **The same thing has several codes.** A measles-containing vaccine can be MMR (`03`), measles-rubella (`04`), measles alone (`05`) or MMRV (`94`) in CVX alone, and other code systems have their own codes for each. Counting “MMR” misses the rest.
- **Different systems use different code systems.** One clinic records vaccines in CVX, another in SNOMED CT, a third in its own local list.
- **Codes change.** New codes are added and old ones retired, so a list made last year can miss this year's records.

What a pipeline must do: define each concept it counts as a **value set**, a list of all the codes that mean it, kept and versioned like code. The [clinical terminologies guide](../../terminology/value-set-design/) covers this in depth; [Part 4](../modelling/#staging-one-clean-row-per-thing) shows the measles value set as a small reference table.

## Everything happens in time

Almost every health question has time in it: doses given *before* the second birthday, the *most recent* blood pressure reading *in the last 12 months*, people alive *at the end of the month*. Time brings its own traps.

**Event time and record time differ.** A dose given on 3 March may be entered on 20 April. An indicator for March calculated on 1 April misses it. The record of a reading may be corrected weeks later. FHIR keeps several times for this reason: `Immunization.occurrence` is when the dose was given, and `Immunization.recorded` is when it was first written down.

**Time zones move events between days and months.** Synthea writes times in UTC. Here are the doses given in the last six hours of November, grouped by month, with DuckDB set first to UTC and then to the time zone of Dhaka, six hours ahead:

```sql
SET TimeZone = 'UTC';         -- then: SET TimeZone = 'Asia/Dhaka';
SELECT strftime(occurred_at, '%Y-%m') AS month, count(*) AS doses
FROM 'data/views/immunization.parquet'
WHERE occurred_at >= TIMESTAMPTZ '2026-11-30 18:00:00+00'
GROUP BY month;
```

```text
UTC:         2026-11   11 doses
Asia/Dhaka:  2026-12   11 doses
```

The same eleven doses move from November to December. Decide which time zone defines a reporting day, write it down, and set it explicitly in every query and every engine. The capstone sets UTC everywhere.

**Dates can be partial.** FHIR allows a birth date of `2024` or `2024-05` when the full date is unknown. Age calculations need a rule for those.

**Answers depend on when you ask.** Coverage “as at the end of November” is a snapshot. Run it again in January, after late records arrive, and November's value changes. Indicators need a stated reference date, and pipelines need to decide whether past results are frozen or recalculated.

What a pipeline must do: make every time window explicit, in one place, and test the edges. [Part 4](../modelling/#time-windows-and-periods) builds the windows; [Part 7](../data-quality/#timeliness) measures how late records arrive.

## Data is missing, and the absence means different things

Across the synthetic children and adults, 1,236 of 4,771 patients (26%) have the postal code `00000` (`SELECT count(*) FILTER (WHERE postal_code = '00000'), count(*) FROM 'data/views/patient.parquet'`). That is not a postcode: it is how Synthea marks a missing one. Real systems do the same with `9999`, `N/A`, `unknown` or a default value in a form, and none of these look missing to a `WHERE postal_code IS NULL`.

The harder problem is the missing record. A child with no measles dose in the data might:

- not have been vaccinated;
- have been vaccinated at another clinic, whose records you do not have;
- have been vaccinated, with the record still waiting to be entered.

The data cannot tell these apart. An indicator that counts “children with a dose” treats all three as unvaccinated. That may be the right definition, but say so. The same goes for adults with hypertension who have no blood pressure reading in the past year: the capstone counts them separately, as “no reading”, rather than silently dropping them or counting them as uncontrolled.

What a pipeline must do: find disguised missing values, decide what an absent record means for each indicator, and report the size of the gap. [Part 7](../data-quality/#completeness) measures completeness.

## The same person appears more than once

No country has one identifier that every health record carries reliably. A child registered at birth in a hospital, vaccinated at a clinic and seen later at another hospital may have three records with three identifiers and slightly different spellings. Count records and you count the child three times.

Duplicates also come from the plumbing: a batch of records sent twice, a message retried after a timeout, a correction stored as a new record instead of replacing the old one. Synthea's data has none of these. The capstone adds them on purpose, to show the checks that catch them ([Part 7](../data-quality/#consistency)).

What a pipeline must do: know which identifier it trusts for each source, link records that belong to one person (often with a master patient index, a service that matches records across systems; the [HIE guide](../../hie/record-linkage-by-hand/) builds the matching from first principles), and check for duplicates on every load.

## Records are spread across systems

The immunization register, the laboratory system, the hospital record and the HMIS (health management information system) each hold part of the picture. Links between them are often weak. Every synthetic immunization points to the place it was given like this:

```json
"location": {
  "reference": "Location?identifier=https://github.com/synthetichealth/synthea|d1856ad0-…",
  "display": "CARING HEALTH CENTER, INC"
}
```

That is a **conditional reference**: a search to run on a server, not the id of a record you hold. In an export without the locations, it leads nowhere. All 66,462 synthetic immunizations reference their location this way, so the capstone attributes each child to a district by the child's home address instead, and says so.

Systems also disagree. A clinic's list of children differs from the census estimate of children in the district; the clinic's count of doses differs from the register's. These differences are worth measuring rather than hiding ([Part 7](../data-quality/#what-quality-means)).

What a pipeline must do: document where each table comes from, which joins it trusts, and which attribution rules (by residence, by place of service) each indicator uses.

## What this means for the rest of the guide

Put together, a trustworthy pipeline has a recognisable shape:

```mermaid
flowchart LR
  S["Source systems<br/>(FHIR, CSV, databases)"] --> R["Raw records<br/>kept as received"]
  R --> V["Flat views<br/>one row per thing"]
  V --> Q{"Quality<br/>checks"}
  Q -->|pass| M["Models<br/>cohorts and indicators"]
  Q -->|fail| X["Stop and fix"]
  M --> P["Privacy controls<br/>pseudonyms, suppression"]
  P --> O["Released outputs<br/>tables, extracts"]
```

Keep the raw records as they arrived, so you can always rebuild. Flatten them into views that are easy to query. Check the data's quality before building anything on it. Build models in layers, with every rule written down once. Apply privacy controls to everything that leaves. The next ten parts take these steps one at a time.

## Things to try

1. How many immunization records does the capstone hold, and how many different vaccines (CVX codes) do they use? After `run.py`, from `examples/analytics`:

   ```python
   import duckdb
   print(duckdb.sql("""SELECT count(*) AS immunizations, count(DISTINCT cvx_code) AS vaccines
                       FROM read_parquet('data/views/immunization.parquet')"""))
   ```

   <details><summary>What you should see</summary>

   66,462 records and 13 vaccines. Only four CVX codes mean measles-containing vaccine, so the indicator depends on picking those four out of thirteen: the meaning is in the codes, not in the record's type.

   </details>

2. How many of the 4,771 people have died? Use the same file pattern on `data/views/patient.parquet` and count the rows where `deceased_at` is not null.

   <details><summary>What you should see</summary>

   271. Synthea keeps the dead in its output, so a denominator such as "children alive on the last day of the month" has to test for death explicitly: counting every `Patient` would overstate it.

   </details>

3. How many children aged 12 to 23 months on 30 November 2026 have no immunization record at all?

   <details><summary>What you should see</summary>

   None, on this data: Synthea gives every child the vaccines of the US schedule as they come due, so every child in the age group has some record. In a real register this number is never zero, and it is the hard one to read: a child with no record may be unvaccinated, vaccinated elsewhere, or vaccinated and never entered. This part's section on [missing data](#data-is-missing-and-the-absence-means-different-things) is about exactly that.

   </details>

## Sources

- Synthea, *Records* (formats and identifiers) on the Synthea wiki ([github.com](https://github.com/synthetichealth/synthea/wiki/Records)).
- HL7 FHIR R4: `Patient`, `Immunization` (`occurrence[x]` and `recorded`), `Observation` components, references including conditional references ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/references.html)), and partial dates in the `date` type ([hl7.org/fhir/R4/datatypes.html](https://hl7.org/fhir/R4/datatypes.html#date)).
- DuckDB, time zone setting and `strftime` on `TIMESTAMPTZ` values ([duckdb.org/docs](https://duckdb.org/docs/stable/sql/data_types/timestamp)).
- Results from the synthetic data generated by the capstone (Synthea v4.0.0, seeds 2026 and 1800, end date 1 December 2026), queried with DuckDB 2.0.1, December 2026.

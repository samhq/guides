---
title: "Modelling"
description: "From flat views to staging tables, patient-level cohorts and aggregate indicators: the layers, time windows and reporting periods, where people are counted, and how to test analytical models on small hand-made data."
sidebar:
  order: 4
  label: "4. Modelling"
---

The views from [Part 3](../sql-on-fhir/) are flat, but they are not yet answers. Between a table of immunizations and “83.5% of children aged 12 to 23 months had MCV1 in November” sit many decisions: which vaccines count, which statuses, which children, which dates, which district. **Modelling** is writing those decisions down as SQL, in an order that makes each one visible and testable.

The capstone's models are five SQL files in `examples/analytics/models/`, run in order by `build.py`. This part walks through them.

## Three layers

```mermaid
flowchart LR
  V["Views<br/>patient, immunization,<br/>condition, blood_pressure"] --> S["Staging<br/>one clean row per thing"]
  S --> C["Cohorts<br/>one row per person per period"]
  C --> I["Indicators<br/>counts by district and month"]
```

- **Staging** tables clean the views: one row per real thing, with the rules about which records count applied once.
- **Cohort** tables are patient-level: one row per person per reporting period, with flags for each part of an indicator's definition.
- **Indicator** tables aggregate the cohorts into counts, by place and period. No identifiers leave this layer.

Each layer reads only from the one before. When a number looks wrong, you can walk back one layer at a time and see where it changed.

## Staging: one clean row per thing

The staging file, `01_staging.sql`, does the unglamorous work. It attaches each patient to a district, through a lookup table from city to county:

```sql
CREATE OR REPLACE TABLE stg_patient AS
SELECT p.patient_id, p.gender, p.birth_date,
       CAST(p.deceased_at AS DATE) AS deceased_on,
       p.city, coalesce(g.county, 'Unknown') AS district
FROM read_parquet('data/views/patient.parquet') AS p
LEFT JOIN geography AS g USING (city);
```

A patient whose city is not in the lookup gets the district `Unknown` rather than none, so they are still counted: in the indicators, `Unknown` becomes a row of its own whenever such patients exist, and the state total stays equal to the sum of the districts ([Part 6](../indicators/#aggregating-by-place-and-period)). The quality check in [Part 7](../data-quality/#completeness) says how many there are.

It defines the measles **value set** as a small reference table, so the list of codes lives in one place:

```sql
CREATE OR REPLACE TABLE ref_measles_vaccine AS
SELECT * FROM (VALUES ('03', 'MMR'), ('04', 'M/R'), ('05', 'measles'), ('94', 'MMRV'))
    AS t(cvx_code, name);

CREATE OR REPLACE TABLE stg_measles_dose AS
SELECT i.immunization_id, i.patient_id, CAST(i.occurred_at AS DATE) AS given_on, i.cvx_code
FROM read_parquet('data/views/immunization.parquet') AS i
JOIN ref_measles_vaccine USING (cvx_code)
WHERE i.status = 'completed';
```

Only `completed` doses count. A FHIR `Immunization` can also be `entered-in-error` (it never happened) or `not-done` (it was planned and not given), and both must be left out. That one `WHERE` is easy to forget in an ad hoc query, which is why it lives in staging, once.

Hypertension becomes one row per person, with the earliest onset and, if every record of it has ended, the latest end:

```sql
CREATE OR REPLACE TABLE stg_hypertension AS
SELECT patient_id,
       min(CAST(onset_at AS DATE)) AS onset_on,
       CASE WHEN bool_or(abated_at IS NULL) THEN NULL ELSE max(CAST(abated_at AS DATE)) END AS abated_on
FROM read_parquet('data/views/condition.parquet')
WHERE snomed_code = '59621000'
GROUP BY patient_id;
```

And blood pressure readings keep only final, amended or corrected readings with plausible numbers. The 11 implausible readings in the synthetic data (yes, Synthea makes some: diastolic at or above systolic, or systolic below 50) are reported by the quality checks in [Part 7](../data-quality/), and kept out of the indicator here:

```sql
WHERE status IN ('final', 'amended', 'corrected')
  AND systolic_mmhg BETWEEN 50 AND 300
  AND diastolic_mmhg BETWEEN 20 AND 200
  AND diastolic_mmhg < systolic_mmhg
```

## Time windows and periods

Every indicator in the capstone is measured **as at the last day of each month**, January to November 2026. A small table holds the periods, so no query computes month ends on its own:

```sql
CREATE OR REPLACE TABLE period AS
SELECT strftime(month_start, '%Y-%m') AS period, month_start,
       CAST(month_start + INTERVAL 1 MONTH - INTERVAL 1 DAY AS DATE) AS month_end
FROM (SELECT CAST(range AS DATE) AS month_start
      FROM range(DATE '2026-01-01', DATE '2026-12-01', INTERVAL 1 MONTH));
```

Health indicators use a few kinds of window. Name which one each indicator uses:

| Window | Meaning | Example |
|---|---|---|
| **Point in time** | Status on one day | Children aged 12 to 23 months on 30 November |
| **Event in period** | Something that happened during the period | Doses given in November |
| **Look-back** | Something in a window ending on the reference day | A blood pressure reading in the 12 months to 30 November |
| **Cumulative** | Ever, up to the reference day | Ever had MCV1, by 30 November |

MCV1 coverage combines a point-in-time denominator with a cumulative numerator. Hypertension control combines a point-in-time denominator, a look-back window, and “most recent” within it.

The edges are where mistakes live. “Aged 12 to 23 months on 30 November” means the first birthday is on or before 30 November and the second birthday is after it. A look-back of 12 months to 30 November starts on 1 December of the year before, not on 30 November. Write the edges once, in the cohort SQL, and test them ([below](#testing-the-models)).

## Cohorts: one row per person per period

The MCV1 cohort, `03_mcv1.sql`, joins every period to every child of the right age who was alive on the last day:

```sql
CREATE OR REPLACE TABLE cohort_mcv1 AS
SELECT
    pe.period, p.patient_id, p.district, p.gender,
    EXISTS (
        SELECT 1 FROM stg_measles_dose AS d
        WHERE d.patient_id = p.patient_id
          AND d.given_on >= p.birth_date + INTERVAL 9 MONTH   -- a valid dose, not too early
          AND d.given_on <= pe.month_end                      -- given by the reference day
    ) AS has_mcv1
FROM period AS pe
JOIN stg_patient AS p
  ON p.birth_date + INTERVAL 12 MONTH <= pe.month_end        -- first birthday on or before it
 AND p.birth_date + INTERVAL 24 MONTH >  pe.month_end        -- second birthday after it
 AND (p.deceased_on IS NULL OR p.deceased_on > pe.month_end);
```

A dose given before 9 months of age does not count as MCV1: WHO's guidance treats such a dose as an extra one, outside the routine schedule. That rule is in the definition, so it is in the SQL.

The hypertension cohort, `04_hypertension.sql`, finds the eligible adults for each month, their readings in the 12-month window, and the most recent one, with `row_number()`:

```sql
latest AS (
    SELECT e.period, e.patient_id, b.systolic_mmhg, b.diastolic_mmhg,
           row_number() OVER (PARTITION BY e.period, e.patient_id
                              ORDER BY b.measured_at DESC, b.observation_id) AS rn
    FROM eligible AS e
    JOIN stg_blood_pressure AS b
      ON b.patient_id = e.patient_id
     AND b.measured_at >= e.month_start - INTERVAL 11 MONTH        -- 1 December of the year before
     AND b.measured_at <  e.month_end + INTERVAL 1 DAY
)
```

The window counts back 11 months from the first day of the month, rather than 12 months from the last day plus a day. Both give 1 December 2025 for November 2026, but the second goes wrong near leap years: for February 2025, 28 February 2025 minus 12 months plus a day is 29 February 2024, one day too early, where counting back from 1 February gives 1 March 2024. Date arithmetic on month ends is a classic edge.

The `observation_id` in the `ORDER BY` breaks ties when two readings have the same time, so the result never depends on the order the engine happens to read rows in. Without it, two runs on the same data can give different answers.

Each eligible adult gets two flags: `has_reading` (any reading in the window) and `controlled` (the latest reading below 140/90). People without a reading stay in the cohort, flagged, so the indicator can report them ([Part 1](../why-health-data-is-hard/#data-is-missing-and-the-absence-means-different-things)).

### Why keep a patient-level layer?

You could go from staging straight to counts. Keeping a patient-level layer costs a table and buys a lot:

- **Auditable.** For any count, you can list the people behind it, and check a few by hand against the source records.
- **Re-usable.** The same cohort answers “by district”, “by sex”, “by month”, without repeating the definition.
- **Testable.** Tests can check individual people, which is where edge cases are.

It is also the most sensitive table in the pipeline: one row per person, with their district and health status. Keep it inside the pipeline, with the access controls of [Part 8](../privacy-principles/#governance), and release only what the later layers produce.

## Indicators: counts by place and period

The last file, `05_indicators.sql`, aggregates. Every district appears in every month, with zeros where nobody qualified:

```sql
CREATE OR REPLACE TABLE indicator_mcv1 AS
SELECT pe.period, d.district,
       count(c.patient_id) FILTER (WHERE c.has_mcv1) AS numerator,
       count(c.patient_id) AS denominator,
       round(100.0 * count(c.patient_id) FILTER (WHERE c.has_mcv1)
             / nullif(count(c.patient_id), 0), 1) AS percent
FROM period AS pe
CROSS JOIN district AS d
LEFT JOIN cohort_mcv1 AS c ON c.period = pe.period AND c.district = d.district
GROUP BY ALL
ORDER BY pe.period, d.district;
```

The `CROSS JOIN` matters. Without it, a district with no eligible children that month has no row at all, which is easy to misread as missing data, and, in a published table, can itself reveal a zero ([Part 10](../releasing-aggregates/)).

Running `python3 build.py` builds everything:

```text
stg_patient                 4771 rows
stg_measles_dose            2370 rows
stg_hypertension             559 rows
stg_blood_pressure         10076 rows
cohort_mcv1                 6602 rows
cohort_hypertension         4823 rows
indicator_mcv1               154 rows
indicator_hypertension       154 rows
```

154 rows is 14 districts times 11 months. Across Massachusetts, MCV1 coverage runs from 80.4% to 83.5% month by month, and hypertension control from 70.6% to 72.5%.

### Read the result before trusting it

In November, 83.5% of the 570 children aged 12 to 23 months had MCV1. Split by age, the picture is very different:

```sql
SELECT CASE WHEN date_diff('month', p.birth_date, DATE '2026-11-30') < 15
            THEN '12-14 months' ELSE '15-23 months' END AS age,
       count(*) AS children,
       count(*) FILTER (WHERE c.has_mcv1) AS vaccinated,
       round(100.0 * count(*) FILTER (WHERE c.has_mcv1) / count(*), 1) AS percent
FROM cohort_mcv1 AS c JOIN stg_patient AS p USING (patient_id)
WHERE c.period = '2026-11'
GROUP BY age ORDER BY age;
```

```text
age            children  vaccinated  percent
12-14 months        132          38     28.8
15-23 months        438         438    100.0
```

Synthea gives MMR at a check-up at about 14 months, following the US schedule. So almost all the unvaccinated children are simply not yet due, and every child past 15 months is vaccinated. Real data never looks this perfect. Two lessons:

- **A definition interacts with the schedule.** Household coverage surveys measure MCV1 among children aged 12 to 23 months, a window that suits countries giving the first dose at 9 months. Where it is due at 12 to 15 months, the same window counts many children who are not yet due, and coverage looks low for a reason that has nothing to do with performance. The WHO and UNICEF estimates handle this by counting the first dose as each country's schedule recommends. Choose the window to match the schedule, and say which you chose.
- **Synthetic data teaches the method, not the epidemiology.** Do not draw conclusions about vaccination from it.

## Where people are counted

An indicator by district needs a rule for which district a person belongs to. Common choices:

- **By residence**: where the person lives. Matches population denominators from the census. The capstone uses this.
- **By place of service**: where the dose was given or the reading taken. Matches facility reports and an HMIS's organisation units.
- **By registration**: the facility a person is registered with.

They give different numbers when people cross district borders for care, which they do. Also note what the data supports: Synthea gives each patient one current address, so a child who moved in June is counted in their new district for every month, January included. Real address history, where it exists, lets you use the address that was current at each month end. Write the rule into the indicator's definition ([Part 6](../indicators/#the-definition)).

## Freeze or recalculate?

Records arrive late ([Part 7](../data-quality/#timeliness)). If you rebuild everything every night, March's coverage keeps changing in April and May as late doses arrive. Two policies:

- **Recalculate**: past periods change as data arrives. Always the best estimate; confusing for anyone comparing this week's report with last week's.
- **Freeze**: a period is calculated once, after a fixed delay (for example, 30 days after its end), and stored. Stable; misses data that arrives later.

Many programmes do both: a frozen official figure, and a recalculated one for internal monitoring, clearly labelled.

## Testing the models

Analytical SQL is code, and it fails in the same ways: an edge off by one day, a status not filtered, a join that drops people. The capstone tests its models on **small hand-made data**, where every answer is known in advance. `tests/test_models.py` writes a few rows as the view files, runs the real model SQL, and checks the cohort tables:

```python
def test_mcv1_age_window():
    con = run_models({"patient": [
        child("turns-1-on-last-day", "2025-11-30"),   # first birthday 30 Nov: in
        child("turns-1-next-month", "2025-12-01"),    # first birthday 1 Dec: not yet
        child("turns-2-on-last-day", "2024-11-30"),   # second birthday 30 Nov: out
        child("aged-23-months", "2024-12-01"),        # second birthday 1 Dec: still in
    ]})
    assert set(mcv1(con, "2026-11")) == {"turns-1-on-last-day", "aged-23-months"}
```

The other tests cover doses given too early, after the period, `not-done` and non-measles vaccines; children who died before or after the reference day; a reading of exactly 140 (which is not below 140); the most recent reading winning over an older one; and a reading one day outside the 12-month window:

```text
ok   test_hypertension_control
ok   test_mcv1_age_window
ok   test_mcv1_deaths
ok   test_mcv1_dose_rules

4 tests passed.
```

Test the edges of every window and every filter in the definition. When a bug turns up in real data, write the smallest test that reproduces it before fixing it.

Tools such as dbt and SQLMesh organise exactly this kind of work: SQL models run in dependency order, with tests and documentation. The capstone uses plain SQL files and a small Python script so that nothing hides how it works; the ideas carry over directly.

## Things to try

1. Compute November's MCV1 coverage by sex from the cohort table:

   ```python
   import duckdb
   con = duckdb.connect("data/analytics.duckdb", read_only=True)
   print(con.sql("""SELECT gender, count(*) FILTER (WHERE has_mcv1) AS vaccinated, count(*) AS children
                    FROM cohort_mcv1 WHERE period = '2026-11' GROUP BY gender ORDER BY gender"""))
   ```

   <details><summary>What you should see</summary>

   Girls 257 of 299 (86.0%), boys 219 of 271 (80.8%), adding up to the 476 of 570 the indicator reports. The cohort kept sex for exactly this: a new stratifier needs no change to the earlier layers.

   </details>

2. Add up the eleven monthly MCV1 denominators, then count the distinct children in `cohort_mcv1`.

   <details><summary>What you should see</summary>

   The monthly denominators add up to 6,602, but there are only 1,097 different children. Most children are in the age group for twelve months, so they appear in many monthly cohorts. A point-in-time cohort cannot be summed over months ([Part 6](../indicators/#aggregating-by-place-and-period)).

   </details>

3. Break the age window on purpose: in `models/03_mcv1.sql`, change `INTERVAL 24 MONTH > pe.month_end` to `>=`, and run `python3 tests/test_models.py`. Undo the change with `git checkout models/03_mcv1.sql` afterwards.

   <details><summary>What you should see</summary>

   `test_mcv1_age_window` fails with an `AssertionError`: a test child who turns two on the last day of November is now counted, and should not be, because on that day they are 24 months old. The run stops at that first failure, with a traceback: `test_hypertension_control`, which runs before it, prints `ok`, and the two tests after it do not run. This is why the tests use birthdays on the last day of a month.

   </details>

## Sources

- WHO, *Measles vaccines: WHO position paper*, April 2017, on the age for MCV1 and doses given before 9 months ([who.int](https://www.who.int/publications/i/item/who-wer9217)).
- WHO, *WHO/UNICEF estimates of national immunization coverage*, questions and answers, 7 July 2025 ([who.int](https://www.who.int/news-room/questions-and-answers/item/who-unicef-estimates-of-national-immunization-coverage)); WHO and UNICEF country estimate notes, 2025 revision, on MCV1 where the schedule recommends the first dose at 12 months or later ([data.unicef.org](https://data.unicef.org/wp-content/uploads/cp/immunisation/wuenic_chn.pdf)); WHO EMRO, indicator definition for MCV1 coverage, children aged 12 to 23 months in surveys ([rho.emro.who.int](https://rho.emro.who.int/node/127)).
- HL7 FHIR R4, `Immunization.status` value set: completed, entered-in-error, not-done ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/valueset-immunization-status.html)).
- DuckDB, window functions and `FILTER` clauses ([duckdb.org/docs](https://duckdb.org/docs/stable/sql/functions/window_functions)).
- Results from the capstone's models on the synthetic data, December 2026.

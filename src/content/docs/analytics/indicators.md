---
title: "Indicators"
description: "Defining an indicator precisely (numerator, denominator, exclusions, stratifiers, period, attribution), expressing it as a FHIR Measure and MeasureReport, aggregating by place and period without mistakes, and reporting it to an HMIS such as DHIS2."
sidebar:
  order: 6
  label: "6. Indicators"
---

An **indicator** is a number that summarises how something is going, defined so precisely that two teams with the same data get the same value. Most health indicators are proportions: of the people who should have received something, how many did. This part is about getting the definition right, then carrying the indicator to where it is used: as a FHIR `Measure`, as a table by district and month, and as a report to a health management information system (HMIS).

## The definition

A good indicator definition answers every question an analyst would otherwise have to guess. For the capstone's two indicators:

| Part | MCV1 coverage | Hypertension control |
|---|---|---|
| **Purpose** | Monitor routine measles vaccination | Monitor the management of high blood pressure |
| **Numerator** | Children in the denominator with at least one dose of measles-containing vaccine, given at or after 9 months of age and on or before the reference date | Adults in the denominator whose most recent reading in the window was below 140 systolic and below 90 diastolic |
| **Denominator** | Children alive on the reference date, aged 12 to 23 months on it | Adults alive on the reference date, aged 18 to 85, with essential hypertension active on that date and at least one reading in the 12 months to it |
| **Exclusions** | Doses that were not completed (`entered-in-error`, `not-done`) | Implausible readings; non-final readings |
| **Reported alongside** | (none) | Adults with hypertension but no reading in the window |
| **Reference date** | Last day of each calendar month | Last day of each calendar month |
| **Stratifiers** | District (the cohort also keeps sex, for stratifying later) | District (the cohort also keeps sex) |
| **Attribution** | District of current home address | District of current home address |
| **Value sets** | Measles-containing vaccines: CVX `03`, `04`, `05`, `94` | Essential hypertension: SNOMED CT `59621000`; blood pressure: LOINC `85354-9`, `8480-6`, `8462-4` |
| **Data source** | Immunization records | Conditions and blood pressure observations |
| **Interpretation** | The 12–23 month window includes children not yet due under a 12–15 month schedule ([Part 4](../modelling/#read-the-result-before-trusting-it)) | Excludes people never measured: read with the “no reading” count, or use the standard definition ([below](#how-standard-measures-treat-people-without-a-reading)) |

Every row of that table is a decision someone could make differently. Writing them down is what makes the number reproducible, and what lets someone else check it. WHO's Digital Adaptation Kits ([SMART Guidelines guide](../../smart/reading-a-dak-data-and-logic/)) and indicator metadata registries use similar fields.

Three kinds of number get called indicators, and they behave differently when you aggregate them:

- **Counts**: doses given, people tested. Add up across places and periods.
- **Proportions**: a numerator that is a subset of the denominator, such as coverage. Between 0 and 100%. Aggregate the numerator and denominator separately, never the percentages ([below](#aggregating-by-place-and-period)).
- **Rates and ratios**: a numerator that is not a subset of the denominator, such as cases per 1,000 population, or doses given divided by an estimated target population. Ratios can exceed 100%, which is a classic sign that the denominator came from somewhere else.

## Two kinds of denominator

**Patient-based** indicators, like the capstone's, count people in a register or records system: both numerator and denominator come from the same records. They can be stratified by anything the records hold, and cannot exceed 100%. Their weakness is the register itself: children never registered are in neither count, so coverage looks better than it is.

**Population-based** indicators divide counts from the health system by an estimate of the whole population, usually from census projections: doses of MCV1 given this year, divided by the estimated number of surviving infants. This is how much routine reporting through an HMIS works ([DHIS2 guide](../../dhis2/indicators/)). It includes people the health system never saw, but the estimate can be badly wrong for a small district, and coverage above 100% is common where people cross district borders for care or the census is old.

The population estimate has its own source. Between censuses, statistics offices project the population forward using births, deaths and migration, and the births and deaths come from **civil registration and vital statistics** (CRVS): the registers of births, deaths and causes of death, usually run by a ministry other than health. A denominator such as "surviving infants" is live births minus infant deaths. Where registration is incomplete (WHO estimates that about two-thirds of deaths worldwide are never registered), those counts are themselves estimates, and a denominator is only as good as the registration behind it. Mortality indicators lean on CRVS twice, for the deaths and for their causes; the terminologies guide explains how the [underlying cause of death](../../terminology/icd-10-and-icd-11/#causes-of-death) is coded, and why it differs from a diagnosis in a hospital record.

Neither is right in general. Choose by the question, state which you used, and where you can, compare the two: a large gap is itself a finding ([Part 7](../data-quality/#what-quality-means)).

### One vaccine, three definitions

The three guides on this site that measure measles vaccination each use a different definition. None is wrong; they answer different questions, and their numbers cannot be compared without saying which is which:

| | DHIS2 demo: *Measles Coverage <1y* | WHO SMART: IMMZ.IND.12 | This guide's capstone: MCV1 coverage |
|---|---|---|---|
| **Kind** | Population-based | Patient-based numerator; denominator left to the country | Patient-based (cohort) |
| **Numerator** | Measles doses given to children aged 0–11 months in the period (fixed and outreach), a count of doses | Patients with an immunisation recorded as dose number 1 of a measles and rubella-containing vaccine in the period | Children in the denominator with a measles-containing dose at or after 9 months of age, on or before the reference date |
| **Denominator** | Estimated number of infants under one (census projection), annualised | Everyone whose records were evaluated (`true`), so not the target population | Children alive on the reference date, aged 12–23 months on it |
| **Vaccines** | Whatever the facility recorded as measles | MR, MMR, MMRV (not measles-only) | MMR, M/R, measles-only, MMRV (CVX `03`, `04`, `05`, `94`) |
| **Can exceed 100%** | Yes | Meaningless as a proportion | No |
| **Where** | [DHIS2 guide](../../dhis2/indicators/) | [SMART Guidelines guide](../../smart/indicators/) | [The definition](#the-definition), above |

When someone reports "measles coverage", the first question is which of these they computed.

### How standard measures treat people without a reading

The capstone's hypertension denominator includes only adults with a reading in the past 12 months, and reports the others alongside. The two widely used standard definitions do it the other way round. The US **eCQM** (electronic clinical quality measure, a measure written to be computed from electronic health records) CMS165, *Controlling High Blood Pressure*, puts every eligible adult (18 to 85, with essential hypertension) in the denominator, and treats anyone with no reading in the measurement period as not controlled. WHO's HEARTS indicators, for facility registers, do the same: patients registered before the last three months are the denominator, and those with no visit in the last three months count as not controlled.

So the capstone's figure is never lower than the standard one: it answers "of the people measured, how many are controlled?", where the standard asks "of the people with hypertension, how many are known to be controlled?". The model computes both. `indicator_hypertension` has `eligible` and `percent_standard` beside `denominator` and `percent`. For the state in November, from `examples/analytics` after `run.py` ([How to use this guide](../#setting-up) shows how to query the database):

```python
import duckdb
con = duckdb.connect("data/analytics.duckdb", read_only=True)
print(con.sql("""
    SELECT sum(numerator) AS controlled, sum(denominator) AS with_reading,
           round(100.0 * sum(numerator) / sum(denominator), 1) AS percent,
           sum(eligible) AS eligible,
           round(100.0 * sum(numerator) / sum(eligible), 1) AS percent_standard
    FROM indicator_hypertension WHERE period = '2026-11'"""))
```

```text
┌────────────┬──────────────┬─────────┬──────────┬──────────────────┐
│ controlled │ with_reading │ percent │ eligible │ percent_standard │
│   int128   │    int128    │ double  │  int128  │      double      │
├────────────┼──────────────┼─────────┼──────────┼──────────────────┤
│        311 │          433 │    71.8 │      440 │             70.7 │
└────────────┴──────────────┴─────────┴──────────┴──────────────────┘
```

Synthea's adults with hypertension are measured often, so only 7 of 440 have no reading and the two figures are close. In real primary care data the gap can be large, because the people missing from the denominator are not a random sample of those with hypertension.

Report the standard figure when you compare with other programmes or with published results, and say which one you used.

## Indicators as FHIR Measures

FHIR has a resource for an indicator's definition: `Measure`. It names the populations (initial population, denominator, numerator, exclusions), the scoring (`proportion`, `ratio`, `continuous-variable` or `cohort`), the stratifiers, and the logic, usually as named expressions in a CQL library. The capstone's [`measures/mcv1.json`](https://github.com/samhq/guides/tree/main/examples/analytics/measures/mcv1.json), abbreviated:

```json
{
  "resourceType": "Measure",
  "url": "https://healthdataguides.com/analytics/Measure/mcv1-coverage",
  "version": "1.0.0",
  "name": "MCV1Coverage",
  "library": ["https://healthdataguides.com/analytics/Library/MCV1Coverage"],
  "scoring": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-scoring", "code": "proportion" }] },
  "improvementNotation": { "coding": [{ "code": "increase", "system": "…/measure-improvement-notation" }] },
  "group": [{
    "population": [
      { "code": { "coding": [{ "code": "initial-population" }] }, "criteria": { "language": "text/cql-identifier", "expression": "Initial Population" } },
      { "code": { "coding": [{ "code": "denominator" }] },        "criteria": { "language": "text/cql-identifier", "expression": "Denominator" } },
      { "code": { "coding": [{ "code": "numerator" }] },          "criteria": { "language": "text/cql-identifier", "expression": "Numerator" } }
    ],
    "stratifier": [{ "code": { "text": "district" }, "criteria": { "language": "text/cql-identifier", "expression": "District" } }]
  }]
}
```

Each `expression` names a definition in a CQL library, `MCV1Coverage`, written in **Clinical Quality Language**. The capstone computes the indicator in SQL; the library, in `examples/analytics/cql/MCV1Coverage.cql`, says the same thing in CQL, and the lab [below](#the-same-indicator-in-sql-and-in-cql) checks that the two agree. The [CQL guide](../../cql/cql-in-the-fhir-ecosystem/#measure-quality-measures) explains `Measure` and how an engine evaluates it, and its [worked example](../../cql/worked-example/) builds one from scratch. The [WHO SMART Guidelines guide](../../smart/indicators/) shows WHO's own indicators published this way.

Evaluating a `Measure` produces a `MeasureReport`. A **summary** report holds counts, not people. The capstone's `snippets/measure_report.py` writes November's result from the SQL tables as a `MeasureReport`, so it can be exchanged with any system that understands FHIR measures, and prints a summary of it. From `examples/analytics`, after `run.py`:

```bash
python3 snippets/measure_report.py
```

<!-- check-output dir=examples/analytics run="python3 snippets/measure_report.py" -->
```text
wrote data/out/measurereport_mcv1_2026-11.json: 14 strata
initial-population  571
denominator         570
numerator           476
measureScore        0.8351
stratum "Barnstable County": initial-population 28, denominator 28, numerator 23, measureScore 0.8214
```

The populations follow the CQL library below: the initial population is every child aged 12 to 23 months on 30 November, and the denominator leaves out the one who had died by then.

Why have two ways to compute the same indicator, SQL and CQL? They serve different settings. CQL runs against FHIR data patient by patient, and is how measures are shared and evaluated at the point of care or inside FHIR servers. SQL over flattened views is how a whole population is computed quickly, for reporting. Computing an indicator two independent ways and checking that they agree is the best way to trust either: the [DHIS2 guide's capstone](../../dhis2/capstone/) does it in Python and in CQL, and the lab below does it for this indicator in SQL and in CQL.

### The same indicator in SQL and in CQL

The library takes one reference date as a parameter and evaluates each child on their own records, where the SQL works on whole tables. The heart of it:

```cql
parameter "Reference Date" Date default @2026-11-30

context Patient

define "Birth Date":
  Patient.birthDate

define "Died On Or Before Reference Date":
  date from (Patient.deceased as FHIR.dateTime) <= "Reference Date"

define "Initial Population":
  "Birth Date" + 12 months <= "Reference Date"
    and "Birth Date" + 24 months > "Reference Date"

define "Denominator":
  "Initial Population"
    and not IsTrue("Died On Or Before Reference Date")

define "Measles Doses":
  [Immunization] I
    where I.status = 'completed'
      and (I.vaccineCode ~ "MMR" or I.vaccineCode ~ "M/R" or I.vaccineCode ~ "Measles" or I.vaccineCode ~ "MMRV")

define "Numerator":
  "Denominator"
    and exists ("Measles Doses" D
      where date from (D.occurrence as FHIR.dateTime) >= "Birth Date" + 9 months
        and date from (D.occurrence as FHIR.dateTime) <= "Reference Date")
```

The two languages meet the same decisions differently. SQL compares dates in one time zone set for the whole session (UTC in the capstone); CQL's `date from` takes the date in the time zone the record was written in. Both have three-valued logic, where a comparison with a missing value is neither true nor false: the SQL says `deceased_on IS NULL OR deceased_on > month_end` so that children with no death date stay in, and the CQL wraps its death test in `IsTrue` for the same reason. Each is a place where two "identical" definitions can drift.

`cql/compare.mjs` runs the library over the generated FHIR records, using the CQL engine from the [CQL guide](../../cql/#running-the-examples), and compares the result child by child with the SQL cohort table:

From `examples/analytics`, after `run.py`:

```bash
node cql/compare.mjs
```

```text
reference date 2026-11-30, 1217 children evaluated in CQL
CQL: 476 of 570 (83.5%)
SQL: 476 of 570 (83.5%)
every child agrees: same denominator, same numerator
```

It compares people, not just totals: two definitions can reach the same count with different children, one error hiding another. Give it another date, such as `node cql/compare.mjs 2026-06-30`, and it compares that month instead (490 of 605, 81.0%). CI runs it on every change, so a change to either definition that makes them disagree fails the build.

## Aggregating by place and period

Aggregation is where correct patient-level results become wrong totals.

**Add counts, then divide.** The state's coverage is the sum of the numerators over the sum of the denominators. For November, in `data/analytics.duckdb`:

```sql
SELECT round(avg(percent), 1) AS average_of_percentages,
       round(100.0 * sum(numerator) / sum(denominator), 1) AS pooled
FROM indicator_mcv1 WHERE period = '2026-11';
```

```text
average of the 14 district percentages   84.7%
total numerator / total denominator      83.5%
```

The average of percentages gives a district of 1 child the same weight as a district of 129. The two islands, with one child each, both at 100%, pull the average up. Store numerators and denominators; calculate percentages last, at whatever level you report.

**Watch the hierarchy.** If districts roll up into regions and regions into the country, every person must belong to exactly one district. People with no district (an address that did not match, [Part 7](../data-quality/#completeness)) must be counted somewhere visible, as “unknown”, or the national total will not equal the sum of the districts.

**Periods do not add the same way.** A count of doses given adds across months: January plus February is the doses of both months. A point-in-time measure such as “coverage on the last day of the month” does not: you cannot add or average twelve monthly values to get an annual one, because the same child is in many months. Report the value at the end of the year, or define an annual indicator separately.

**Small numbers are noisy.** Hampshire County's hypertension control was 60.0% in November, from 12 out of 20. One person more or less moves it by five percentage points. Show the denominator next to every percentage, and be wary of ranking districts by small-number percentages. [Part 10](../releasing-aggregates/) adds the privacy side of small numbers.

## Reporting to an HMIS

Many countries collect routine indicators in an HMIS, often DHIS2. The rule there is **send inputs, not results**: send counts, per organisation unit and period, and let the HMIS calculate the percentage at every level of its hierarchy ([DHIS2 guide](../../dhis2/indicators/#send-inputs-not-results)). Which counts depends on the kind of denominator ([Two kinds of denominator](#two-kinds-of-denominator)):

- **Population-based**, such as the DHIS2 and SMART Guidelines guides' measles coverage: send only the numerator, the doses given, per facility, in the data set the HMIS team names. The denominator is the ministry's population estimate, already in the HMIS, and it belongs to the ministry.
- **Register-based**, such as this guide's MCV1 coverage: the denominator is the children in your register, which the HMIS does not have. Send both counts, as two data elements of a data set agreed with the HMIS team, so that it can still add them up and calculate the percentage itself.

The capstone's `snippets/dhis2_payload.py` turns November's MCV1 counts into a DHIS2 **data value set** for the register-based case. From the `examples/analytics` folder, after the capstone has run:

```bash
python3 snippets/dhis2_payload.py
```

```text
wrote data/out/datavalueset_mcv1_2026-11.json: 28 data values
```

```json
{
  "dataSet": "MCV1_REGISTER_MONTHLY",
  "period": "202611",
  "dataValues": [
    { "dataElement": "MCV1_CHILDREN_12_23M",   "orgUnit": "BARNSTABLE", "value": "28" },
    { "dataElement": "MCV1_VACCINATED_12_23M", "orgUnit": "BARNSTABLE", "value": "23" },
    { "dataElement": "MCV1_CHILDREN_12_23M",   "orgUnit": "BERKSHIRE",  "value": "16" },
    { "dataElement": "MCV1_VACCINATED_12_23M", "orgUnit": "BERKSHIRE",  "value": "12" },
    …
  ]
}
```

Two simplifications: the synthetic data has districts and no facilities, so the values are per district, where a real HMIS usually stores them per facility; and the codes are examples, which the HMIS team would create. It uses codes rather than DHIS2's internal identifiers for the data set, data elements and organisation units, to be sent with `idScheme=CODE`. To mark the data set complete for the month as well, a payload also needs an organisation unit at the top level. The [DHIS2 guide](../../dhis2/aggregate-data-exchange/) covers sending it, reading the import summary, dry runs and corrections, and its capstone does the whole round trip against a public demo server.

Three things to agree with the HMIS team before the first report:

- **The organisation units.** Your districts must match the HMIS's, by code. Keep the mapping as a table, versioned.
- **The period rule.** Which month a value belongs to, and what happens to late data: does the pipeline resend corrected values for past months ([Part 4](../modelling/#freeze-or-recalculate))?
- **Small numbers.** An HMIS is usually inside the health system, with its own access controls, so it normally receives exact counts. Anything published from it, on a public dashboard or in a report, needs the protections of [Part 10](../releasing-aggregates/).

## Things to try

1. Compare the CQL and SQL definitions at the end of January instead: `node cql/compare.mjs 2026-01-31`.

   <details><summary>What you should see</summary>

   Both give 510 of 633 (80.6%), and every child agrees. The lab compares people, not just totals, so this checks 633 decisions, not one number.

   </details>

2. Break the CQL on purpose: in `cql/MCV1Coverage.cql`, delete `I.vaccineCode ~ "MMR" or ` from "Measles Doses", and run `node cql/compare.mjs`. Undo the change with `git checkout cql/MCV1Coverage.cql` afterwards.

   <details><summary>What you should see</summary>

   CQL now finds 0 of 570, SQL still 476 of 570; the script lists 476 children "in the SQL numerator only", says the two definitions disagree, and exits with status 1, so CI would fail. Synthea gives only MMR, so leaving that one code out of a value set empties the numerator. The same thing happens to WHO's IMMZ.IND.12 in a country that gives measles-only vaccine ([SMART Guidelines guide](../../smart/indicators/)).

   </details>

3. Compare the capstone's hypertension figure with the standard one for Worcester County in November, from `indicator_hypertension`.

   <details><summary>What you should see</summary>

   24 controlled of 41 with a reading (58.5%), against 24 of 43 eligible (55.8%) on the standard definition: two adults with hypertension and no reading count as not controlled there.

   </details>

## Sources

- HL7 FHIR R4, `Measure` and `MeasureReport` resources, measure scoring and population codes ([hl7.org/fhir/R4/measure.html](https://hl7.org/fhir/R4/measure.html), [measurereport.html](https://hl7.org/fhir/R4/measurereport.html)); HL7, *Quality Measure Implementation Guide* ([hl7.org/fhir/us/cqfmeasures](https://hl7.org/fhir/us/cqfmeasures/)).
- WHO, *Analysis and use of health facility data: guidance for immunization programme managers*, on coverage and denominators ([who.int](https://www.who.int/publications/m/item/analysis-and-use-of-health-facility-data-guidance-for-immunization-programme-managers)).
- WHO, *WHO/UNICEF estimates of national immunization coverage*, questions and answers ([who.int](https://www.who.int/news-room/questions-and-answers/item/who-unicef-estimates-of-national-immunization-coverage)).
- DHIS2, *Data value sets* API documentation ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-master/data.html)); the DHIS2 guide on this site, Parts 7, 8 and 14.
- CMS, eCQM CMS165, *Controlling High Blood Pressure*, specification and guidance on missing readings for the 2026 performance period, CMS165v14 ([ecqi.healthit.gov](https://ecqi.healthit.gov/ecqm/ec/2026/cms0165v14), read 26 December 2026; [qpp.cms.gov, Quality ID #236](https://qpp.cms.gov/docs/QPP_quality_measure_specifications/Claims-Registry-Measures/2025_Measure_236_MedicarePartBClaims.pdf)).
- Resolve to Save Lives, *Hypertension control indicators*, adapted from the WHO HEARTS-S module ([resolvetosavelives.org](https://resolvetosavelives.org/app/uploads/2023/05/rtsl_hypertensioncontrolindicators_v8.pdf)); WHO, *Hypertension indicators: improving quality and coverage of services* ([afro.who.int](https://www.afro.who.int/publications/hypertension-indicators-improving-quality-and-coverage-services)).
- WHO, *Civil registration and vital statistics (CRVS)*, on unregistered births and deaths and CRVS as the source of population statistics ([who.int](https://www.who.int/data/data-collection-tools/civil-registration-and-vital-statistics-%28crvs%29)), checked 25 December 2026.
- Results from the capstone's models and snippets on the synthetic data, December 2026.

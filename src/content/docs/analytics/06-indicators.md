---
title: "Indicators"
description: "Defining an indicator precisely (numerator, denominator, exclusions, stratifiers, period, attribution), expressing it as a FHIR Measure and MeasureReport, aggregating by place and period without mistakes, and reporting it to an HMIS such as DHIS2."
sidebar:
  order: 6
  label: "6. Indicators"
---

An **indicator** is a number that summarises how something is going, defined so precisely that two teams with the same data get the same value. Most health indicators are proportions: of the people who should have received something, how many did. This chapter is about getting the definition right, then carrying the indicator to where it is used: as a FHIR `Measure`, as a table by district and month, and as a report to a health management information system (HMIS).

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
| **Interpretation** | The 12–23 month window includes children not yet due under a 12–15 month schedule ([Part 4](../04-modelling/#read-the-result-before-trusting-it)) | Excludes people never measured: read with the “no reading” count |

Every row of that table is a decision someone could make differently. Writing them down is what makes the number reproducible, and what lets someone else check it. WHO's Digital Adaptation Kits ([SMART Guidelines guide](../../smart/05-reading-a-dak-data-and-logic/)) and indicator metadata registries use similar fields.

Three kinds of number get called indicators, and they behave differently when you aggregate them:

- **Counts**: doses given, people tested. Add up across places and periods.
- **Proportions**: a numerator that is a subset of the denominator, such as coverage. Between 0 and 100%. Aggregate the numerator and denominator separately, never the percentages ([below](#aggregating-by-place-and-period)).
- **Rates and ratios**: a numerator that is not a subset of the denominator, such as cases per 1,000 population, or doses given divided by an estimated target population. Ratios can exceed 100%, which is a classic sign that the denominator came from somewhere else.

## Two kinds of denominator

**Patient-based** indicators, like the capstone's, count people in a register or records system: both numerator and denominator come from the same records. They can be stratified by anything the records hold, and cannot exceed 100%. Their weakness is the register itself: children never registered are in neither count, so coverage looks better than it is.

**Population-based** indicators divide counts from the health system by an estimate of the whole population, usually from census projections: doses of MCV1 given this year, divided by the estimated number of surviving infants. This is how much routine reporting through an HMIS works ([DHIS2 guide](../../dhis2/07-indicators/)). It includes people the health system never saw, but the estimate can be badly wrong for a small district, and coverage above 100% is common where people cross district borders for care or the census is old.

Neither is right in general. Choose by the question, state which you used, and where you can, compare the two: a large gap is itself a finding ([Part 7](../07-data-quality/#what-quality-means)).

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

Each `expression` names a definition in a CQL library. The capstone does not include that library, `Library/MCV1Coverage`: it computes the indicator in SQL, and the `Measure` is there to show what a shareable definition looks like. The library would be written in **Clinical Quality Language**: “Denominator” would say, in CQL, “children aged 12 to 23 months at the end of the measurement period”. The [CQL guide](../../cql/14-cql-in-the-fhir-ecosystem/#measure-quality-measures) explains `Measure` and how an engine evaluates it, and its [worked example](../../cql/15-worked-example/) builds one from scratch. The [WHO SMART Guidelines guide](../../smart/08-indicators/) shows WHO's own indicators published this way.

Evaluating a `Measure` produces a `MeasureReport`. A **summary** report holds counts, not people. The capstone's `snippets/measure_report.py` writes November's result from the SQL cohort as a `MeasureReport`, so it can be exchanged with any system that understands FHIR measures. Summarised from the JSON it writes:

```text
initial-population  570
denominator         570
numerator           476
measureScore        0.8351
stratum "Barnstable County": denominator 28, numerator 23, measureScore 0.8214
```

Why have two ways to compute the same indicator, SQL and CQL? They serve different settings. CQL runs against FHIR data patient by patient, and is how measures are shared and evaluated at the point of care or inside FHIR servers. SQL over flattened views is how a whole population is computed quickly, for reporting. The [DHIS2 guide's capstone](../../dhis2/14-capstone/) computes one indicator both ways and checks that they agree, which is the best way to trust either.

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

**Watch the hierarchy.** If districts roll up into regions and regions into the country, every person must belong to exactly one district. People with no district (an address that did not match, [Part 7](../07-data-quality/#completeness)) must be counted somewhere visible, as “unknown”, or the national total will not equal the sum of the districts.

**Periods do not add the same way.** A count of doses given adds across months: January plus February is the doses of both months. A point-in-time measure such as “coverage on the last day of the month” does not: you cannot add or average twelve monthly values to get an annual one, because the same child is in many months. Report the value at the end of the year, or define an annual indicator separately.

**Small numbers are noisy.** Hampshire County's hypertension control was 60.0% in November, from 12 out of 20. One person more or less moves it by five percentage points. Show the denominator next to every percentage, and be wary of ranking districts by small-number percentages. [Part 10](../10-releasing-aggregates/) adds the privacy side of small numbers.

## Reporting to an HMIS

Many countries collect routine indicators in an HMIS, often DHIS2. The usual rule there is **send inputs, not results**: send the numerator and denominator as two data elements, per organisation unit and period, and let the HMIS calculate the percentage at every level of its hierarchy ([DHIS2 guide](../../dhis2/07-indicators/#send-inputs-not-results)).

The capstone's `snippets/dhis2_payload.py` turns November's MCV1 counts into a DHIS2 **data value set**:

```json
{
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

It uses codes rather than DHIS2's internal identifiers for data elements and organisation units, to be sent with `idScheme=CODE`. It sends values only: to mark the data set complete for the month as well, a payload also needs the data set's identifier and an organisation unit at the top level. The [DHIS2 guide](../../dhis2/08-aggregate-data-exchange/) covers sending it, reading the import summary, dry runs and corrections, and its capstone does the whole round trip against a public demo server.

Three things to agree with the HMIS team before the first report:

- **The organisation units.** Your districts must match the HMIS's, by code. Keep the mapping as a table, versioned.
- **The period rule.** Which month a value belongs to, and what happens to late data: does the pipeline resend corrected values for past months ([Part 4](../04-modelling/#freeze-or-recalculate))?
- **Small numbers.** An HMIS is usually inside the health system, with its own access controls, so it normally receives exact counts. Anything published from it, on a public dashboard or in a report, needs the protections of [Part 10](../10-releasing-aggregates/).

## Sources

- HL7 FHIR R4, `Measure` and `MeasureReport` resources, measure scoring and population codes ([hl7.org/fhir/R4/measure.html](https://hl7.org/fhir/R4/measure.html), [measurereport.html](https://hl7.org/fhir/R4/measurereport.html)); HL7, *Quality Measure Implementation Guide* ([hl7.org/fhir/us/cqfmeasures](https://hl7.org/fhir/us/cqfmeasures/)).
- WHO, *Analysis and use of health facility data: guidance for immunization programme managers*, on coverage and denominators ([who.int](https://www.who.int/publications/m/item/analysis-and-use-of-health-facility-data-guidance-for-immunization-programme-managers)).
- WHO, *WHO/UNICEF estimates of national immunization coverage*, questions and answers ([who.int](https://www.who.int/news-room/questions-and-answers/item/who-unicef-estimates-of-national-immunization-coverage)).
- DHIS2, *Data value sets* API documentation ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-master/data.html)); the DHIS2 guide on this site, Parts 7, 8 and 14.
- Results from the capstone's models and snippets on the synthetic data, December 2026.

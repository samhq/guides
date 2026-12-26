---
title: "Data quality in DHIS2"
description: "The checks DHIS2 offers for aggregate data: validation rules, outlier detection, min–max values, completeness and timeliness, and the WHO data-quality tools. And what an integration should run after it sends data."
sidebar:
  order: 11
  label: "11. Data quality"
---

A national HMIS is only as useful as its data is trusted. DHIS2 has a set of data-quality tools, and the health programmes use them every month. An integration is a new data source, so it will be judged by the same checks. This part shows what they are and how to run them yourself, before anyone else finds your mistakes.

The checks follow the dimensions in WHO's data-quality guidance:

- **Completeness and timeliness**: did every facility report, and on time?
- **Internal consistency**: do related numbers agree with each other (validation rules), and with the same facility's history (outliers)?
- **External consistency**: do the numbers agree with other sources, such as surveys and population estimates?

The [analytics guide's data quality part](../../analytics/data-quality/) applies the same dimensions to record-level data, before it is aggregated.

## Validation rules in action

[Part 7](../indicators/) showed how validation rules are defined. Here they are running. The quickest way to run them for one form is the data set validation endpoint, which is what the data entry app calls when someone clicks “Run validation”:

```bash
curl -s -u $AUTH "$DHIS2/api/validation/dataSet/BfMAe6Itzgt.json?pe=202609&ou=DiszpKrYNg8"
```

For Ngelehun CHC's September 2026 Child Health report there are two violations:

| Rule | Left side | Right side |
|---|---|---|
| PCV 3 <= PCV 2 | 114 | 70 |
| PCV 2 <= PCV 1 | 70 | 52 |

In words: the facility reports more third doses of pneumococcal vaccine than second doses, and more second than first. Children cannot get a third dose without a second, so some of these numbers are wrong. (Demo data is generated, so it is full of such problems; real data has fewer, but never none.)

For a wider sweep, across all rules, many org units and a date range, use the validation rule analysis:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d '{"ou":"DiszpKrYNg8","startDate":"2026-09-01","endDate":"2026-09-30"}' \
  "$DHIS2/api/dataAnalysis/validationRules"
```

It returned ten violations for Ngelehun CHC in September, including the two above and six outbreak rules (such as “Malaria outbreak with 50 % or more increase above average”). Add `"vrg": "<group uid>"` to run only one validation rule group, such as the rules for immunisation, and `"persist": true` to save the violations so that they show up for users. Scheduled validation does the same on a timer, and the scheduled monitoring task can notify users by message or email.

Remember that validation rules **do not block imports**. DHIS2 stores data that breaks a rule. Your integration should run the relevant rules after each send and report violations, or at least make sure the HMIS team's scheduled validation covers your data.

## Outliers

A value can obey every rule and still be absurd: a facility that normally gives 14 doses a month reports 466. **Outlier detection** compares each value with the history of the same data element, cell and org unit.

DHIS2 2.43 offers it in two places. The analytics version, whose results below come from the copy of the demo: it reads outlier data that the analytics run prepares, so the public demo may answer `E7180`, “The analytics outliers data does not exist”, when its last run skipped them:

```bash
curl -sg -u $AUTH "$DHIS2/api/analytics/outlierDetection?dx=YtbsuPPo010&ou=O6uvpzGd5pu&startDate=2026-01-01&endDate=2026-09-30&algorithm=MODIFIED_Z_SCORE&threshold=3.5&maxResults=3"
```

The top three outliers for Measles doses given in Bo district, January to September 2026, on the copy of the demo:

| Facility | Month | Cell | Value | Median | Modified z-score |
|---|---|---|---|---|---|
| Yemoh Town CHC | Sep 2026 | Fixed, <1y | 466 | 14 | 50.81 |
| Paramedical CHC | Aug 2026 | Fixed, <1y | 457 | 12.5 | 49.97 |
| Ngelehun CHC | May 2026 | Outreach, >1y | 34 | 4 | 20.24 |

The two CHCs in Kakua chiefdom each report about 30 times their normal monthly doses in one month. Whether that is a vaccination campaign or a typing error, a programme manager wants to know. Notice also how much those two values lift Bo's coverage figures in [Part 10](../analytics/).

The analytics endpoint offers two algorithms:

- **Z-score** (`Z_SCORE`): distance from the mean, in standard deviations. Simple, but one huge outlier inflates the mean and standard deviation and can hide itself.
- **Modified z-score** (`MODIFIED_Z_SCORE`): the same idea using the median and the median absolute deviation, which are not dragged around by the outliers you are looking for. A threshold of 3.5 is a common choice. The [analytics guide](../../analytics/data-quality/#outliers) shows how one bad month can widen the spread and hide a real outlier elsewhere.

The older `GET /api/outlierDetection` endpoint has both of those (it spells the second `MOD_Z_SCORE`) and two more:

- **Min–max** (`MIN_MAX`): values outside fixed boundaries set for each data element, cell and org unit. Boundaries can be entered by hand or generated from history. The demo has none for measles, so this found nothing there.
- **Invalid numeric** (`INVALID_NUMERIC`): values stored as text that cannot be read as numbers.

The analytics endpoint refuses both of these on 2.43.3 (`MIN_MAX` with error `E2211` on the copy of the demo). The older endpoint takes data sets with `ds`. Its documented `de` parameter for single data elements was not honoured on 2.43.3 (`E2200`, “At least one data element must be specified”), but `dx=YtbsuPPo010` worked and returned the same Yemoh Town and Paramedical outliers:

```bash
curl -s -u $AUTH "$DHIS2/api/outlierDetection?dx=YtbsuPPo010&ou=O6uvpzGd5pu&startDate=2026-01-01&endDate=2026-09-30&algorithm=MOD_Z_SCORE&threshold=3.5"
```

For an integration, outlier detection is a cheap safety net. Run it over the cells you send, for the latest period, and look at anything above the threshold before the programme does. A sudden jump right after your integration goes live is more likely your mapping than an epidemic.

## Completeness and timeliness

**Completeness** asks what share of the expected reports arrived. DHIS2 knows how many to expect: one per assigned org unit per period. Reports count as arrived when they are **marked complete** (the `completeDate` from [Part 8](../aggregate-data-exchange/)). **Timeliness** asks what share arrived within the data set's timely days.

Both are available as data in analytics, through the `R{}` reporting-rate items:

```bash
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:BfMAe6Itzgt.REPORTING_RATE;BfMAe6Itzgt.REPORTING_RATE_ON_TIME;BfMAe6Itzgt.ACTUAL_REPORTS;BfMAe6Itzgt.EXPECTED_REPORTS&dimension=pe:202609&filter=ou:O6uvpzGd5pu"
```

| Metric | Bo, Sep 2026 |
|---|---|
| ACTUAL_REPORTS | 108 |
| EXPECTED_REPORTS | 126 |
| REPORTING_RATE | 85.71 |
| REPORTING_RATE_ON_TIME | 85.71 |

Bo has 125 facilities ([Part 3](../org-units/)) but 126 expected reports. Expected reports count the org units the data set is assigned to, and an assignment need not be a facility. On the demo, Child Health is assigned to 124 of Bo's facilities, to one chiefdom and to Bo district itself: 126. Check the assignment list, not the hierarchy, when you work out what a reporting rate should be.

This is why the question “should my integration mark reports complete?” matters. If it sends data but never marks the report complete, the facility looks like it did not report, and its reporting rate drops. If it marks a report complete while sending only some of its data elements, the form looks finished when it is not. Settle this with the HMIS team, per data set.

There are finer measures too, such as the completeness of individual data elements and the share of facilities that report consistently month after month. They are usually configured as indicators and shown on data-quality dashboards.

## External consistency

Some checks compare DHIS2 with the outside world: does measles coverage from routine data agree with the last household survey? Does the under-one population (the coverage denominator) agree with census projections? Coverage above 100% is a classic sign that the denominator is too low or that children from outside the area are being vaccinated. These checks need human judgement and other data sources, and DHIS2 supports them mainly through dashboards and the WHO tools below.

## Predictors and min-max values

Two features generate numbers rather than check them, and you will meet both on national instances:

- **Predictors** compute a value from past data and store it as a data element, for example an outbreak threshold of “the mean plus two standard deviations of the same weeks in the last five years”. A validation rule can then compare this week's cases with the predicted threshold. Your integration's values feed predictors, so a wrong cell can raise a false alarm, or hide a real one.
- **Min-max values** are bounds per data element, org unit and option combo, generated from past data. Data entry apps warn when a value falls outside them; the outlier analysis above can use them too.

Both are configured by the HMIS team, and both depend on the history your integration writes.

## The WHO data-quality tools

WHO publishes a toolkit for routine health information data quality. Two parts of it run inside DHIS2:

- **The WHO Data Quality Tool**, an optional DHIS2 app installed from the App Hub, DHIS2's catalogue of apps. It produces an annual or monthly data-quality review: completeness and timeliness of core data sets, consistency over time, consistency between related indicators (for example Penta 1, the first dose of the pentavalent vaccine, against ANC 1, the first antenatal care visit: in most places the two should be close, since most babies whose mothers attended antenatal care are then vaccinated), and comparison with external data such as surveys. Its documentation includes a configuration guide and a guide to interpreting the results.
- **Data-quality dashboards**: standard dashboard packages, configured in each country, that show the same measures to district and facility staff every month, without a separate app.

DHIS2 itself also has a **Data Quality** app (on the demo, version 100.1.0) that runs validation rules, outlier detection and follow-up analysis through the same APIs used in this part. Values flagged for follow-up can be reviewed and corrected there.

## What an integration should run

Put together, a responsible integration does this after every send:

1. **Read back** the values it sent and compare ([Part 8](../aggregate-data-exchange/)).
2. **Run the validation rules** for the data set, org units and period it touched, and report any violations to the people who own the data.
3. **Run outlier detection** on the cells it filled for the latest period, and hold back or flag values far above the threshold.
4. **Check completeness** matches what was agreed: reports marked complete if, and only if, the integration is responsible for the whole form.

[Part 13](../designing-an-integration/) builds these into the design, and [Part 14](../capstone/) runs the first three.

## Things to try

1. Write the two sides of a validation rule for “measles doses given to children under one in a month must not exceed a twelfth of the under-one population”, and check that DHIS2 understands both.

   <details><summary>What you should see</summary>

   ```bash
   curl -s -u $AUTH -H "Content-Type: text/plain" -X POST "$DHIS2/api/validationRules/expression/description" \
     -d '#{YtbsuPPo010.Prlt0C1RF0s}+#{YtbsuPPo010.V6L425pT3A0}'
   curl -s -u $AUTH -H "Content-Type: text/plain" -X POST "$DHIS2/api/validationRules/expression/description" \
     -d '#{DTVRnCGamkV}/12'
   ```

   Both answer `"message": "Valid"`, described as `Measles doses given Fixed, <1y+Measles doses given Outreach, <1y` and `Total population < 1 year/12`, with the operator *less than or equal to*. Ngelehun's September (16 against 143 / 12 = 11.9) would break it.

   </details>

2. A facility's reporting rate for Child Health drops from 100 % to 0 % the month your integration goes live, although its numbers arrive. What is the likely cause?

   <details><summary>What you should see</summary>

   The integration sends the values but does not mark the report complete, and the facility has stopped completing the form by hand. Reporting rates count completeness registrations, not values. Agree with the HMIS team who marks reports complete ([Completeness and timeliness](#completeness-and-timeliness)).

   </details>

## Sources

- DHIS2 2.43 Web API documentation, *Data validation*: validation, validation rule analysis, outlier detection, complete data set registrations ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-validation.html)).
- DHIS2 implementation guide, *Data quality*: principles (based on the WHO data quality assurance guidelines) and assessing data quality ([docs.dhis2.org](https://docs.dhis2.org/en/implement/data-quality/principles.html)).
- WHO Data Quality Assurance toolkit and Toolkit for Routine Health Information Systems Data ([who.int](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa)).
- WHO Data Quality Tool documentation: installation, configuration, usage and interpretation ([docs.dhis2.org](https://docs.dhis2.org/en/use/optional-apps/who-data-quality-tool/usage-and-interpretation.html)).
- Validation results, the older outlier endpoint and reporting rates recorded on the public demo, DHIS2 2.43.3, December 2026 (the outbreak rule names read again there on 26 December 2026; the ten violations of the wider sweep on the copy of the demo); the analytics outlier results on the copy of the demo, which CI compares with this page.

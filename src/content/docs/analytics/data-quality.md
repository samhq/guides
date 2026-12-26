---
title: "Data quality"
description: "Checking the data behind an indicator: WHO's data quality dimensions (completeness, timeliness, internal and external consistency), outliers with the modified z-score, and building checks into a pipeline that stops on faults that matter. Run on clean synthetic data and on a copy with known faults."
sidebar:
  order: 7
  label: "7. Data quality"
---

An indicator is only as good as the records behind it. Duplicated doses inflate coverage; a district whose data never arrived drags it down; a typo in a blood pressure reading turns a controlled patient into an uncontrolled one. **Data quality checks** look for these problems systematically, every time the pipeline runs, before anyone sees a number.

This part builds the capstone's checks, `quality.py`, and runs them twice: on the clean synthetic data, and on a copy with known faults added on purpose.

## What quality means

There is no single measure of data quality. It means **fit for the purpose**: good enough for the decision the data informs. A district coverage figure used to plan an outreach campaign can live with a few late records; a patient list used to send reminders cannot live with duplicates.

Frameworks give you a vocabulary for the kinds of problem. Two are worth knowing:

- **WHO's Data Quality Review** (DQR), and its successor, the Data Quality Assurance toolkit, are written for routine health facility data. The desk review assesses completeness, internal consistency, external comparisons, and the external consistency of population data (the denominators). Timeliness sits with completeness. DHIS2's data quality tools follow the same approach ([DHIS2 guide](../../dhis2/data-quality/)).
- **The Kahn framework**, from research on electronic health records, sorts checks into **conformance** (does the data follow the expected formats and rules?), **completeness** (is it there?) and **plausibility** (is it believable?). OHDSI's Data Quality Dashboard uses it ([Part 5](../research-data-models/#the-ohdsi-tools)).

The capstone's checks borrow WHO's dimensions, because its indicators are routine programme indicators.

## The checks

`quality.py` runs nine checks on the views. Each counts what fails, compares the share with a threshold, and has an **action**: `stop` if the fault would make the indicators wrong, `warn` if it should be reported and handled (by the models, or by a person).

| Dimension | Check | Threshold | Action |
|---|---|---|---|
| Completeness | Patients with a birth date | 0.1% missing | warn |
| Completeness | Patients whose city maps to a district | 0.1% unmatched | warn |
| Completeness | District-months with immunizations received | none missing | stop |
| Timeliness | Immunizations recorded within 30 days | 5% late | warn |
| Consistency | Doses given before birth | none | stop |
| Consistency | Doses given after death | none | stop |
| Consistency | Duplicate doses (same child, vaccine and day) | none | stop |
| Consistency | Blood pressure readings out of range | none | warn |
| Outliers | District-months with an outlying number of immunizations | none | warn |

Each check is a small SQL query returning two numbers, failing and total:

```sql
-- doses given before birth
SELECT count(*) FILTER (WHERE CAST(i.occurred_at AS DATE) < p.birth_date), count(*)
FROM v_immunization AS i JOIN v_patient AS p USING (patient_id);

-- duplicate doses: the same child, vaccine and day more than once
SELECT coalesce(sum(n - 1), 0), (SELECT count(*) FROM v_immunization)
FROM (SELECT count(*) AS n FROM v_immunization
      GROUP BY patient_id, cvx_code, CAST(occurred_at AS DATE) HAVING count(*) > 1);
```

The duplicate check ignores the record id on purpose. A batch sent twice by another system arrives with new ids, so “same id twice” finds nothing; “same child, same vaccine, same day” finds them.

## Run on clean data

```bash
python3 quality.py
```

<!-- check-output dir=examples/analytics run="python3 quality.py" -->
```text
dimension     check                                                     failing      of      %  result
completeness  patients with a birth date                                      0    4771   0.00  ok
completeness  patients whose city maps to a district                          0    4771   0.00  ok
completeness  district-months with immunizations received                     0     121   0.00  ok
timeliness    immunizations recorded within 30 days                           0       0   0.00  n/a
consistency   doses given before birth                                        0   66462   0.00  ok
consistency   doses given after death                                         0   66462   0.00  ok
consistency   duplicate doses (same child, vaccine and day)                   0   66462   0.00  ok
consistency   blood pressure readings out of range                           11   10087   0.11  warn
outliers      district-months with an outlying number of immunizations        4     121   3.31  warn

0 stopping, 2 warnings, 6 ok, 1 with nothing to check.
```

Even clean synthetic data raises two warnings, and both are instructive:

- **11 implausible blood pressure readings.** Synthea's physiology simulation produced 7 readings with the diastolic pressure above the systolic, 2 with them equal, and 2 with a systolic pressure below 50 (45.5/45.1 and 48/47). Real systems produce worse. The models already keep implausible readings out of the indicator ([Part 4](../modelling/#staging-one-clean-row-per-thing)), which is why this is a warning, not a stop.
- **4 outlying district-months.** These are false alarms: ordinary month-to-month variation. `python3 quality.py --details` lists them after the table:

  <!-- check-output dir=examples/analytics run="python3 quality.py --details" -->
  ```text
  ...
  District-months flagged (no records, or modified z-score beyond 3.5):
    Berkshire County   2026-05    10 records (median 27), z = -3.8
    Bristol County     2026-09    65 records (median 103), z = -3.7
    Plymouth County    2026-02    69 records (median 117), z = -4.0
    Worcester County   2026-10   184 records (median 140), z = +4.2
  ```

  The next section explains why they are flagged, and why that is acceptable for a warning.

Timeliness shows 0 of 0 and `n/a`: Synthea does not record when a dose was entered, so there is nothing to measure. The check says so rather than reporting 100%, and the summary counts it apart, as a check with nothing to check.

## Run on data with known faults

`make_faulty.py` copies the data and adds faults, each a known number of times, with a fixed random seed:

- every immunization for **Essex County in March 2026 sent twice**, the copies with new ids (a batch re-sent);
- 15 patients without a birth date, and 20 with a misspelled city;
- 5 measles doses dated a year before the child was born;
- every immunization for **Worcester County in July 2026 removed** (a batch never sent);
- a `recorded` date on every immunization, about 1 in 10 of them 31 to 120 days late;
- 10 implausible blood pressure readings: 6 with an extra digit (128 typed as 1280), 4 with the numbers swapped.

```bash
python3 make_faulty.py
python3 load.py --source data/faulty --out data/views_faulty
python3 quality.py --views data/views_faulty --details
```

<!-- check-output dir=examples/analytics run="python3 quality.py --views data/views_faulty --details" exit=1 -->
```text
dimension     check                                                     failing      of      %  result
completeness  patients with a birth date                                     15    4771   0.31  warn
completeness  patients whose city maps to a district                         20    4771   0.42  warn
completeness  district-months with immunizations received                     1     121   0.83  STOP
timeliness    immunizations recorded within 30 days                        6579   66464   9.90  warn
consistency   doses given before birth                                        5   66464   0.01  STOP
consistency   doses given after death                                         0   66464   0.00  ok
consistency   duplicate doses (same child, vaccine and day)                 142   66464   0.21  STOP
consistency   blood pressure readings out of range                           21   10087   0.21  warn
outliers      district-months with an outlying number of immunizations        4     121   3.31  warn

3 stopping, 5 warnings, 1 ok.

District-months flagged (no records, or modified z-score beyond 3.5):
  Bristol County     2026-09    64 records (median 103), z = -3.8
  Essex County       2026-03   284 records (median 143), z = +7.3
  Plymouth County    2026-02    69 records (median 117), z = -4.0
  Worcester County   2026-07     0 records (median 138), z = -9.3
```

Every injected fault is caught. The script exits with status 1, so a pipeline stops before publishing. The sections below look at what each dimension found.

## Completeness

**Field completeness**: 15 patients without a birth date (0.31%) and 20 whose city does not match the district lookup (0.42%). Both are small, and both matter: a child without a birth date drops out of every age-based denominator without a sound, and a child without a district disappears from every district table. The threshold of 0.1% makes them visible as warnings. Real data also needs checks for disguised missing values, like the postal code `00000` in [Part 1](../why-health-data-is-hard/#data-is-missing-and-the-absence-means-different-things).

**Reporting completeness**: WHO's desk review measures the share of expected facility reports that arrived. With record-level data the equivalent is: for every district and month where records are expected, did any arrive? The check looks at the 11 districts with at least 100 patients (smaller ones have months without immunizations by chance) over 11 months: 121 district-months. Worcester County in July has none. That is a stop: an indicator calculated now would show Worcester's coverage falling for a reason that has nothing to do with vaccination.

## Timeliness

9.9% of immunizations were recorded more than 30 days after they were given, above the 5% threshold. Late records are normal; what matters is how late, and whether the reporting schedule allows for it. If most records arrive within 30 days, calculate each month's indicators at least 30 days after it ends, or label recent months as provisional ([Part 4](../modelling/#freeze-or-recalculate)). Track timeliness by source: one facility that always records weeks late explains a lot of strange trends.

## Consistency

**Impossible values**: five doses dated before the child's birth. Impossible facts mean a data entry or system error, and the indicator logic cannot be trusted to handle them correctly. Stop and fix at the source.

**Duplicates**: 142 duplicate doses, all from the Essex batch sent twice. Left in, they barely move MCV1 coverage (a child with two records of the same dose still counts once), but they would double Essex's count of doses given in March, the kind of figure an HMIS reports. Fix by deduplicating on the natural key (child, vaccine, day) in staging, or better, fix the interface that re-sent the batch. Duplicate *people* are harder: the same child registered twice, with two ids and slightly different details, splits their doses between two records, and one of them looks unvaccinated. No exact key finds them; it takes **record linkage**, which scores how alike two records are. The HIE guide builds it [by hand](../../hie/record-linkage-by-hand/) and [with Splink](../../hie/record-linkage-with-splink/).

**Plausibility**: 21 blood pressure readings out of range, the 11 Synthea made plus the 10 injected. The models exclude them. Whether that is enough depends on how many there are: a handful is noise, a sudden hundred from one clinic is a broken device or a form that changed.

WHO's desk review also checks consistency **between related indicators**: for example, the number of children receiving the first dose of DTP should be at least the number receiving the third, and a large drop between them is either a real problem or a data problem worth investigating. The same idea applies to any pair of numbers that should move together.

## Outliers

An **outlier** is a value far from the others, worth a look because it is often an error: a batch sent twice, a batch missing, a decimal point in the wrong place. The check looks at the number of immunization records received for each district and month, and compares each month with that district's other months.

The ordinary z-score, (value − mean) ÷ standard deviation, is distorted by the very outliers it looks for: one huge month raises the mean and the standard deviation, and hides itself. The **modified z-score** uses the median and the **median absolute deviation** (MAD: the median distance of the values from their median), which barely move when a few values are extreme:

```text
modified z = 0.6745 × (value − median) ÷ MAD
```

The factor 0.6745 makes it comparable with an ordinary z-score for normally distributed data. Iglewicz and Hoaglin, who proposed it, recommend treating a modified z-score beyond 3.5 as a potential outlier. DHIS2's outlier detection offers both methods, with a default threshold of 3.0.

The faults stand out clearly: Essex in March at +7.3 (284 records against a usual 143), Worcester in July at −9.3 (none against a usual 138). Bristol in September and Plymouth in February were flagged in the clean data too: ordinary variation in counts of about a hundred, slightly beyond 3.5.

Compare the list with the clean run, though: the count is 4 both times, but two flags have gone. Berkshire in May and Worcester in October are no longer flagged, although their own counts did not change. Worcester's missing July (a zero among its months) and the few records Berkshire lost to the misspelled city names widened those districts' spread, their MAD, and a wider spread makes the same month look ordinary. This is **masking**: one fault hides a different, real outlier. It is one more reason to fix stopping faults first and then run the checks again, rather than reading the warnings from a run that stopped. Any threshold trades missed problems against false alarms, which is why outliers are a `warn`: something for a person to look at, with the context to decide. Look at the size, not just the flag: a z of −9.3 and a z of −3.8 are not the same kind of event.

## External consistency

Some problems are invisible from inside one dataset. WHO's desk review compares with other sources:

- **External comparisons**: the same indicator from a different source, such as coverage from the immunization register against coverage from a household survey. Large, persistent differences mean one of them is wrong.
- **Consistency of population data**: the denominators. Children in the register against census projections of children in the district; the census projections for this year against last year's. A population-based indicator is only as good as its denominator ([Part 6](../indicators/#two-kinds-of-denominator)).

These checks usually need data from outside the pipeline, and a person to interpret them, so they run less often: monthly or yearly rather than on every load.

## Building checks into a pipeline

Some practices that make checks useful rather than ignored:

- **Run checks on every load, before the models.** In the capstone, `run.py` runs `quality.py` on the views right after loading them, and stops before any model runs if a stopping check fails.
- **Decide the action for each check in advance.** “Stop” is for faults that make outputs wrong; “warn” is for things a person should see. A pipeline that stops for every warning gets its checks switched off.
- **Set thresholds from experience.** Start strict, look at what fails, and adjust with a reason, written down.
- **Keep the results.** `quality.py` writes each run's results to a CSV file. Over months, the history shows whether quality is improving, and which source causes most failures.
- **Tell the people who can fix it.** A check that finds a facility's missing batch is useful only if the facility hears about it.
- **Tests and checks are different.** Tests ([Part 4](../modelling/#testing-the-models)) check that the code is right, on fixed data. Checks check that the data is right, with fixed code. You need both.
- **Record where each number came from.** **Lineage** links every output to the inputs and code that produced it: which extract, which version of the views and models, which run. When a check fails or a figure is questioned months later, lineage is how you find the cause. The capstone keeps it simply: the code is in git, each run writes its outputs to known files, and the quality results sit beside them. Larger pipelines record it as metadata, often in the OpenLineage format.

### Tools for checks

`quality.py` is about a hundred lines of SQL and Python, which is the right size for learning and for many real pipelines. When the checks grow into hundreds, a framework saves writing the same plumbing again:

| Tool | What it does | Licence |
|---|---|---|
| **dbt** tests | Checks written beside the SQL models (`not_null`, `unique`, relationships, custom SQL), run on every build | Apache 2.0 (dbt Core) |
| **Great Expectations** (GX Core) | A Python library of "expectations" about data, with reports of each run | Apache 2.0 |
| **Soda Core** | Checks in a YAML language, run against SQL databases | Elastic License 2.0 (source-available, not open source) |
| **OHDSI Data Quality Dashboard** | About 4,000 checks on an OMOP database (version 2.9.1), organised by the Kahn framework used in this part ([Part 15](../omop-cohorts/#checking-data-quality)) | Apache 2.0 |
| **DHIS2** data quality apps | Validation rules, outlier detection and the WHO data quality review metrics, on aggregate HMIS data ([DHIS2 guide](../../dhis2/indicators/#validation-rules)) | BSD 3-clause |
| **OpenLineage** | An open standard for recording lineage events from pipeline tools | Apache 2.0 |

Check a tool's licence before you build on it: licences of data tools have changed in recent years, and a tool that is free inside your organisation may not be free to embed in software you distribute.

### Checking the data against the source

Every check above compares the data with itself. None can tell whether a record that looks right describes what happened. For that, someone has to go back to the source. WHO's data quality toolkit calls this **data verification**: an assessor visits a sample of facilities, recounts selected indicators (doses given, say) from the registers, and divides the recount by what was reported. The result is the **verification factor**: below 1 means the facility over-reported, above 1 that it under-reported, and studies applying WHO's guidance treat a factor outside 0.90 to 1.10 as a problem to investigate.

The same idea applies to a records pipeline: draw a random sample of records from the analytical tables, and compare each with the source system's screen or the paper register. A pipeline can be perfectly consistent and still faithfully copy a source that is wrong.

## Things to try

1. Run `python3 quality.py --details` on the clean data. Which district-months are outliers?

   <details><summary>What you should see</summary>

   Four: Berkshire in May 2026 (10 records, median 27, z = −3.8), Bristol in September (65, median 103, z = −3.7), Plymouth in February (69, median 117, z = −4.0) and Worcester in October (184, median 140, z = +4.2). Synthea has no batches that go missing, so these are chance variation in synthetic data. A flag means "look", not "wrong": that is why the check only warns.

   </details>

2. The timeliness check says `n/a`, with 0 of 0. Find out why: count the children's immunizations that have a `recorded` element.

   <details><summary>What you should see</summary>

   None do: Synthea does not write `Immunization.recorded`, so the view's `recorded_at` column is always null and there is nothing to check. `quality.py` reports `n/a` rather than `ok`, because a check that saw no data has not passed. The faulty copy shows the check working: `make_faulty.py` adds entry dates, some of them late, and the check finds 6,579 of 66,464 (9.9%) recorded more than 30 days after the dose.

   </details>

3. Run `python3 quality.py --views data/views_faulty`. Which checks stop the pipeline, and which only warn?

   <details><summary>What you should see</summary>

   `3 stopping, 5 warnings, 1 ok`, and exit status 1. Three checks stop it: a district-month with no immunizations, 5 doses given before birth, and 142 duplicate doses (the Essex batch sent twice). Five warn, among them the 20 patients whose city maps to no district and the late entries. The [faulty-data section](#run-on-data-with-known-faults) explains each. This is the run that `run.py` expects to fail.

   </details>

## Sources

- WHO, *Data quality assurance: module 2: discrete desk review of data quality*, 30 January 2023 ([who.int](https://www.who.int/publications/i/item/9789240047389)); *Data quality review: a toolkit for facility data quality assessment*, Module 1: framework and metrics, 2020 update ([who.int](https://cdn.who.int/media/docs/default-source/data-quality-pages/2021_dqa_module-1-framework-and-metrics-19-04-21.pdf)); *Data Quality Assurance* toolkit page ([who.int](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa)).
- DHIS2, *Data quality* (outlier detection: z-score, modified z-score, thresholds) ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/collecting-data/data-quality.html)); outlier detection API, default threshold 3.0 ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-240/data-validation.html)); *Data Quality Principles* ([docs.dhis2.org](https://docs.dhis2.org/en/implement/data-quality/principles.html)).
- Iglewicz B, Hoaglin DC. *How to Detect and Handle Outliers*. ASQC Basic References in Quality Control, vol. 16, 1993; NIST/SEMATECH, *e-Handbook of Statistical Methods*, Detection of Outliers ([itl.nist.gov](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm)).
- WHO, *Data quality review: module 3: data verification and system assessment*, 2017, December 2020 update, CC BY-NC-SA 3.0 IGO ([iris.who.int](https://iris.who.int/handle/10665/259226); [who.int, Module 3](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa/module-3-data-verification-and-system-assessment)); on the verification factor and its 0.90–1.10 band in practice, Nshimyiryo A, et al., Health management information system (HMIS) data verification: a case study in four districts in Rwanda, *PLoS ONE* 2020;15(7):e0235823 ([pmc.ncbi.nlm.nih.gov/articles/PMC7367468](https://pmc.ncbi.nlm.nih.gov/articles/PMC7367468)).
- OHDSI, *DataQualityDashboard*, Apache 2.0, documentation for version 2.9.1: 24 check types, about 4,000 checks ([ohdsi.github.io](https://ohdsi.github.io/DataQualityDashboard/)), read 26 December 2026, and check type descriptions ([ohdsi.github.io](https://ohdsi.github.io/DataQualityDashboard/articles/CheckTypeDescriptions)); Great Expectations, GX Core, Apache 2.0 ([github.com/great-expectations/great_expectations](https://github.com/great-expectations/great_expectations)); Soda, *Soda Core license update: moving to Elastic License 2.0* ([soda.io](https://soda.io/blog/soda-core-license-update-moving-to-elastic-license)); OpenLineage, LF AI & Data project, Apache 2.0 ([openlineage.io](https://openlineage.io/docs/)); dbt Core, data tests ([docs.getdbt.com](https://docs.getdbt.com/docs/build/data-tests)).
- Kahn MG, et al. A harmonized data quality assessment terminology and framework for the secondary use of electronic health record data. *eGEMs* 2016;4(1):1244.
- Results from the capstone's `quality.py` on the clean and faulty synthetic data, December 2026.

---
title: "Indicators: from DAK table to FHIR Measure"
description: "How a DAK indicator becomes a FHIR Measure with CQL; initial population, denominator, numerator and stratifiers; what a MeasureReport is; and how indicator results reach an HMIS such as DHIS2."
sidebar:
  order: 8
  label: "8. Indicators"
---

Decision support helps one health worker with one patient. **Indicators** look the other way: they add up what happened across many patients, so programme managers can see coverage, gaps and trends. A DAK defines indicators in a table ([Part 5](../reading-a-dak-data-and-logic/#component-7-indicators-and-performance-metrics)); the L3 IG turns each computable one into a FHIR **Measure**. This part follows **IMMZ.IND.12**, coverage of the first dose of measles and rubella-containing vaccine, from table to Measure to report, and on to a national HMIS.

## The Measure resource

A `Measure` describes how to compute an indicator over a population. It does not compute anything itself; like a PlanDefinition, it points to a CQL library and names the expressions to use. The CQL guide explains [Measure in detail](../../cql/cql-in-the-fhir-ecosystem/#measure-quality-measures); here is what matters for SMART Guidelines.

The published `Measure-IMMZIND12.json`, trimmed:

```json
{
  "resourceType": "Measure",
  "id": "IMMZIND12",
  "url": "http://smart.who.int/immunizations/Measure/IMMZIND12",
  "meta": { "profile": ["http://hl7.org/fhir/us/cqfmeasures/StructureDefinition/proportion-measure-cqfm"] },
  "description": "IMMZ.IND.12 Immunization coverage for measles and rubella-containing vaccine, 1st dose",
  "library": ["http://smart.who.int/immunizations/Library/IMMZIND12Logic"],
  "scoring": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/measure-scoring", "code": "proportion" }] },
  "group": [{
    "extension": [{ "url": "http://hl7.org/fhir/us/cqfmeasures/StructureDefinition/cqfm-populationBasis", "valueCode": "boolean" }],
    "population": [
      { "id": "IMMZ.IND.12.IP", "code": { "coding": [{ "code": "initial-population" }] }, "criteria": { "language": "text/cql-identifier", "expression": "Initial Population" } },
      { "id": "IMMZ.IND.12.D",  "code": { "coding": [{ "code": "denominator" }] },        "criteria": { "language": "text/cql-identifier", "expression": "Denominator" } },
      { "id": "IMMZ.IND.12.N",  "code": { "coding": [{ "code": "numerator" }] },          "criteria": { "language": "text/cql-identifier", "expression": "Numerator" } }
    ],
    "stratifier": [
      { "id": "IMMZ.IND.12.S1", "code": { "coding": [{ "code": "DE32", "display": "By-Administrative Area" }] }, "criteria": { "language": "text/cql-identifier", "expression": "Stratification 1" } },
      { "id": "IMMZ.IND.12.S2", "code": { "coding": [{ "code": "DE31", "display": "By-Sex" }] },                 "criteria": { "language": "text/cql-identifier", "expression": "Stratification 2" } },
      { "id": "IMMZ.IND.12.S3", "code": { "coding": [{ "code": "DE33", "display": "By-Age group" }] },           "criteria": { "language": "text/cql-identifier", "expression": "Stratification 3" } },
      { "id": "IMMZ.IND.12.S4", "code": { "coding": [{ "code": "DE33", "display": "By-Age group" }] },           "criteria": { "language": "text/cql-identifier", "expression": "Stratification 4" } }
    ]
  }]
}
```

Reading it:

- **`scoring: proportion`**. The result is numerator ÷ denominator.
- **`populationBasis: boolean`**. Each population expression returns true or false **for each patient**, so the populations count **patients**. (The alternative is a resource basis, where an expression returns resources, such as immunizations, and those are counted.)
- **Populations.** The **initial population** is everyone considered; the **denominator** is the subset the proportion is over; the **numerator** is the subset that meets the criterion. Proportion measures can also have exclusions and exceptions; this one has none.
- **Stratifiers.** Each stratifier is an expression that returns a value per patient; the report gives the populations separately for each value. Their codes come from the IG's `IMMZ.I` code system, which mirrors the *Report generation* sheet of the data dictionary.
- **Profile.** `proportion-measure-cqfm` comes from the CQF Measures IG, a dependency of the immunizations IG that provides common measure profiles.

## The CQL behind it

`IMMZIND12Logic.cql` starts with a header comment that copies the DAK row (name, numerator and denominator definitions and computations, disaggregations, references), then:

```cql
parameter "Measurement Period" Interval<Date> default Interval[@2025-01-01, @2025-12-31]

context Patient

define "Initial Population":
  true

define "Denominator":
  true

define "Numerator":
  exists( Elements."Measles and Rubella Doses Administered to Patient During Measurement Period".getDose('1') )

define "Stratification 1":
  Elements."By Geographic Region Stratifier"
define "Stratification 2":
  Elements."By Administrative Gender Stratifier"
define "Stratification 3":
  Elements."Age Stratifier"
define "Stratification 4":
  Elements."Toddler By Age Stratifier"
```

Compare this with the DAK row, and three things stand out.

**The denominator is `true`.** The DAK defines the denominator as the number of people in the target group, with each Member State deciding how that group is defined: typically an estimate of children under one, from census projections. That number is not in anyone's health records, so the CQL cannot compute it. With `true`, the Measure's denominator is simply everyone whose records were evaluated, which is *not* the target population. The proportion in the resulting report is therefore not coverage. Only the **numerator** is meaningful; the denominator must come from elsewhere.

**The numerator counts patients, not doses.** The DAK computes the numerator as a count of immunization *events*. The Measure is patient-based: a patient is in the numerator if they have at least one qualifying first dose in the period. For first doses the two agree, unless a dose is recorded twice. It is a small difference, but a real one, and exactly the kind of interpretation traceability exists to expose.

**Age is measured at the end of the period.** The age stratifiers use `AgeInYearsAt(end of "Measurement Period")`. A child vaccinated at 9 months in May is counted in the *1–2 years* stratum if they have turned one by 31 December. National reporting forms often split by age *at the dose* instead. The [DHIS2 guide](../../dhis2/dhis2-and-fhir/#who-smart-guidelines-measures-and-dhis2-indicators) meets the same issue from the other side.

None of these is a mistake. They are the IG's choices, written down where you can see them. Your job when implementing is to notice them and decide whether they fit your reporting.

## Evaluating a Measure: the MeasureReport

A measure engine evaluates a Measure with the **`$evaluate-measure`** operation:

```http
GET [base]/Measure/IMMZIND12/$evaluate-measure?periodStart=2025-01-01&periodEnd=2025-12-31
```

The engine sets the `"Measurement Period"` parameter from the dates, evaluates the population and stratifier expressions for each patient, and returns a **MeasureReport**: the counts, overall and per stratum. A summary report for IMMZ.IND.12 looks like this, trimmed: the full report has four stratifiers, all three populations in every stratum, and code system URLs on every code:

```json
{
  "resourceType": "MeasureReport",
  "status": "complete",
  "type": "summary",
  "measure": "http://smart.who.int/immunizations/Measure/IMMZIND12",
  "period": { "start": "2025-01-01", "end": "2025-12-31" },
  "group": [{
    "population": [
      { "code": { "coding": [{ "code": "initial-population" }] }, "count": 7 },
      { "code": { "coding": [{ "code": "denominator" }] }, "count": 7 },
      { "code": { "coding": [{ "code": "numerator" }] }, "count": 3 }
    ],
    "measureScore": { "value": 0.4286 },
    "stratifier": [{
      "code": [{ "coding": [{ "code": "DE33", "display": "By-Age group" }] }],
      "stratum": [
        { "value": { "coding": [{ "code": "P0Y--P1Y" }] }, "population": [{ "code": { "coding": [{ "code": "numerator" }] }, "count": 0 }] },
        { "value": { "coding": [{ "code": "P1Y--P2Y" }] }, "population": [{ "code": { "coding": [{ "code": "numerator" }] }, "count": 3 }] }
      ]
    }]
  }]
}
```

These are real numbers: the seven measles test patients from the immunizations IG, evaluated for 2025 with the CQL engine used in [Part 13](../capstone/). Three had their first measles dose in 2025. All three were vaccinated before their first birthday, yet all three are in the *1–2 years* stratum, because they had turned one by the end of the year. And the “score” of 43% means nothing: it is 3 out of the 7 test patients, not out of the children who should have been vaccinated.

Not every engine gets this far. On a HAPI FHIR server (v9.0.0, December 2026), the same request returned the same three population counts, but each stratifier came back as a single empty stratum. Check stratified results before you send them anywhere. The [CQL guide](../../cql/worked-example/#known-limits-of-hapi-900) keeps the list of HAPI 9.0.0's known limits in one place.

Reports come in types: **individual** (one patient, useful for checking logic), **subject-list** (which patients were in which population) and **summary** (the counts, which is what reporting needs).

The IG's own executable measure test shows the same pattern. For IMMZ.IND.01 (BCG coverage), it expects an initial population and a denominator of 27, every patient loaded on the test server, and a numerator of 1.

## From MeasureReport to the HMIS

Most countries report indicators through a national **HMIS**, very often DHIS2. There, an indicator such as measles coverage is calculated from aggregate **data values** (counts by facility and month) divided by a population estimate stored in DHIS2. The route from a SMART Measure to that HMIS:

```mermaid
flowchart LR
  R["Individual records<br/>(FHIR)"] --> M["Measure + CQL<br/>$evaluate-measure"]
  M --> MR["MeasureReport<br/>numerator by stratum"]
  MR --> MAP["Mapping table<br/>stratum → category option combo<br/>facility → org unit"]
  MAP --> DV["DHIS2 data values<br/>(counts only)"]
  DV --> IND["DHIS2 indicator<br/>÷ population estimate"]
```

The points to get right:

- **Send only the numerator.** The denominator, the target population, already lives in the HMIS. Never send the MeasureReport's “score”.
- **Report per facility and per month.** Evaluate per facility (or stratify by facility) and per reporting period, to match the HMIS's data set.
- **Map strata explicitly.** Each HMIS cell is a combination of categories, such as *Fixed, <1y*. Map each stratum to a cell in a written mapping table, and check that the definitions (age at dose versus age at period end, place of service versus home address) match.
- **Consider mADX.** IHE's *Mobile Aggregate Data Exchange* profile (mADX) standardises MeasureReports for aggregate reporting, and is the FHIR sibling of the ADX format DHIS2 accepts.

The DHIS2 guide covers all of this in depth: [Part 12](../../dhis2/dhis2-and-fhir/) compares IMMZ.IND.12 with DHIS2's measles coverage indicator, and its [capstone](../../dhis2/capstone/) computes the numerator from FHIR records and posts it to a live DHIS2.

## Sources

- WHO Immunizations IG 1.0.0: `Measure-IMMZIND12`, *Indicators and Measures* page ([smart.who.int/immunizations](https://smart.who.int/immunizations/indicators-measures.html)).
- Immunizations IG source, tag `v1.0.0`: `input/cql/IMMZIND12Logic.cql`, `input/cql/IMMZIndicatorElements.cql`, `input/fsh/measures/IMMZIND12.fsh`, `input/testing/features/measure/IMMZIND01/IMMZIND01.feature`, and the DAK indicator table `input/L2/IMMZ DAK_indicators.xlsx` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input)).
- HL7 FHIR R4, `Measure`, `MeasureReport` and `$evaluate-measure` ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/measure.html)).
- HL7 CQF Measures IG, proportion measure profile and population basis ([hl7.org/fhir/us/cqfmeasures](https://hl7.org/fhir/us/cqfmeasures/)).
- IHE QRPH, *Mobile Aggregate Data Exchange (mADX)* ([profiles.ihe.net](https://profiles.ihe.net/QRPH/mADX)).
- MeasureReport figures computed by this guide from the IG's measles test bundles (`input/testing/features/plandefinition/IMMZMeasles/data/`), with the CQL engine described in Part 13.

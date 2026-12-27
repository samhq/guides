---
title: "DHIS2 and FHIR"
description: "Where DHIS2 meets FHIR: org units as mCSD locations, data sets as Questionnaires, aggregate data as MeasureReports (mADX) and ADX, and WHO SMART Guidelines measures next to DHIS2 indicators."
sidebar:
  order: 12
  label: "12. DHIS2 and FHIR"
---

Most integrations that feed DHIS2 start from clinical systems, and more and more of those speak **FHIR**. This part maps the territory between the two. You do not need deep FHIR knowledge to follow it; each FHIR idea is explained where it appears, with a link to the [FHIR guide](../../fhir/) for more. The site's [FHIR for the other guides](../../fhir-primer/) puts those ideas on one page.

The first fact to hold on to: **DHIS2 core has no FHIR API.** The 2.43 Web API documentation and release notes do not mention FHIR, and asking the demo for `/api/fhir/metadata` returns 404. Everything in this part happens in tools, adapters and agreements around DHIS2, not inside it. Your integration talks FHIR on one side and the DHIS2 Web API on the other.

## Two worlds, side by side

FHIR, in one paragraph: it is a standard for exchanging health data as **resources**, small JSON documents with a type (Patient, Immunization, Location, …), over a REST API. Resources point at each other with references, codes come from shared code systems, and **profiles** and **implementation guides** (IGs) narrow the base standard for a use case. The [FHIR guide's big picture](../../fhir/the-big-picture/) covers this properly.

The two systems answer different questions:

| | FHIR (as clinical systems use it) | DHIS2 aggregate |
|---|---|---|
| Unit of data | One event about one person: a dose, a visit, a result | One number for a place and a period |
| Who | Patient | Nobody; individuals are gone |
| Where | Location, Organization, referenced from the event | Org unit, part of the value's key |
| When | A timestamp on the event | A period such as `202611` |
| What | Codes (CVX, the US vaccine codes; SNOMED CT; ICD-11; local codes) | Data element plus category option combo |
| Definition of an indicator | Measure resource with CQL logic | Indicator expression over data element cells |

Everything below is about crossing those rows without losing meaning.

```mermaid
flowchart LR
  subgraph FHIR["Clinical side (FHIR)"]
    P[Patient] --- I[Immunization]
    I --- E[Encounter]
    I --- L[Location]
  end
  subgraph Calc["Your integration"]
    M["Measure logic<br/>(CQL or code)"]
    MAP["Mapping table<br/>(Part 6)"]
  end
  subgraph D["DHIS2"]
    DVS["dataValueSet<br/>data element + COC<br/>org unit + period"]
    IND[Indicator]
  end
  I --> M
  E --> M
  L --> M
  M --> MAP --> DVS --> IND
```

## Org units and mCSD locations

A FHIR **Location** is a physical place (a clinic, a ward, a village health post); an **Organization** is a body that does things (a ministry, a district health office). Both can sit in a hierarchy through `partOf`. The IHE profile **mCSD** (Mobile Care Services Discovery) uses them to describe facility registries: which facilities exist, where they are, and how they nest.

That is a near match for the DHIS2 org unit tree. A Ngelehun CHC org unit could be published as an mCSD facility Location like this:

```json
{
  "resourceType": "Location",
  "identifier": [
    { "system": "https://example.org/dhis2/orgunit-uid", "value": "DiszpKrYNg8" },
    { "system": "https://example.org/dhis2/orgunit-code", "value": "OU_559" }
  ],
  "status": "active",
  "name": "Ngelehun CHC",
  "type": [
    { "coding": [{ "system": "https://profiles.ihe.net/ITI/mCSD/CodeSystem/IHE.mCSD.Organization.Location.Types", "code": "facility" }] }
  ],
  "physicalType": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/location-physical-type", "code": "bu" }] },
  "partOf": { "display": "Badjia" }
}
```

The `type` coded `facility` from mCSD's own code system and a `physicalType` are what mCSD expects of a facility Location; a full mCSD facility also has an Organization that runs it, through `managingOrganization`. The HIE guide's [Part 10](../../hie/the-facility-registry/) builds a whole facility registry this way, with jurisdictions, services and health workers.

The DHIS2 team has built transformations that express org units as mCSD-compatible resources, and option sets as FHIR **ValueSets** (a ValueSet is a list of allowed codes; see the [terminology part](../../fhir/terminology/)). They are part of the DHIS2 Integration Toolkit, not of DHIS2 core.

What matters for an integration is the direction of trust. Often the health ministry runs a **facility registry**, and DHIS2 and the clinical systems both copy from it. Then:

- Find out which identifier the clinical side puts on its Location resources (a registry ID, the DHIS2 UID, the DHIS2 code, something else).
- Keep a lookup from that identifier to the DHIS2 org unit UID, and check it on every run ([Part 3](../org-units/) showed that closed facilities refuse data with `E8031`).
- Never match facilities by name. “Ngelehun CHC” and “Ngelehun Community Health Centre” are the same place to a person and different strings to code.

The capstone puts the DHIS2 code `OU_559` on its FHIR Location as an identifier, which is the simplest arrangement.

## Data sets and Questionnaires

A FHIR **Questionnaire** describes a form: a list of items, each with a type and possibly a list of allowed answers. A **QuestionnaireResponse** is one filled-in copy of it.

A DHIS2 data set is also a form. The natural mapping is:

| DHIS2 | FHIR Questionnaire |
|---|---|
| Data set | Questionnaire |
| Section | Item group |
| Data element plus COC (one cell) | One item, with its `linkId` naming the cell |
| Value type (NUMBER, BOOLEAN, …) | Item type (decimal, boolean, …) |
| One report (org unit, period) | One QuestionnaireResponse, with the org unit and period in its subject and extensions |

The DHIS2 FHIR page describes this data set to Questionnaire mapping as work in progress, and the community has experimented with it (for example HISP Zimbabwe, one of the regional HISP groups that support DHIS2 in their countries). It shines when the other side is a form tool that already speaks Questionnaire. For tracker programs the same pattern has been used in pilots: in the vaccine-safety work of PAHO (the Pan American Health Organization, WHO's regional office for the Americas), DHIS2 tracker data is mapped onto a profiled Questionnaire.

For the integration in this guide, a Questionnaire does not help much. Your source is clinical records, not forms, and you would still need the mapping table to turn answers into cells. Know the pattern exists; do not build around it unless the other side needs it.

## Aggregate data: MeasureReport, mADX and ADX

The FHIR resource for “a number computed over a population” is **MeasureReport**. It reports the result of a **Measure**, a resource that defines an indicator: its populations (initial population, denominator, numerator), how to split the result (**stratifiers**), and a link to the logic that computes it, usually written in **CQL**. The CQL guide explains [Measure and MeasureReport](../../cql/cql-in-the-fhir-ecosystem/#measure-quality-measures) and walks through [building and evaluating one](../../cql/worked-example/).

**IHE mADX** (Mobile Aggregate Data Exchange, version 3.0.0, published in 2025) profiles these two resources for routine public health reporting. It is the FHIR sibling of **ADX**, the XML format DHIS2 accepts ([Part 8](../aggregate-data-exchange/)):

| | ADX (XML) | mADX (FHIR) |
|---|---|---|
| Structure definition | Data structure definition, in the style of SDMX (a statistics exchange standard) | Measure profile, plus a terminology service |
| Report | `<adx>` with `<group>` per org unit and period | MeasureReport |
| Disaggregation | One attribute per category on `<dataValue>` (`LOC_FIX_OUTREACH="FIXED"`) | One `component` per category in `group.stratifier.stratum`, each a code and a value |
| The number | `value` on `<dataValue>` | `measureScore` on the group and on each stratum |
| Sending | HTTP POST to the receiver | FHIR update of the MeasureReport |
| DHIS2 accepts it directly | Yes, `/api/dataValueSets` with `Content-Type: application/adx+xml` | No; you transform it to a data value set |

Here is what the measles numbers for Ngelehun CHC look like as a MeasureReport in the mADX shape, with one stratum per DHIS2 cell. Each stratum carries one `component` per category, a code for the category and a code for the option, just as ADX carries one attribute per category. The code systems are this example's own; agreeing them is the whole job:

```json
{
  "resourceType": "MeasureReport",
  "status": "complete",
  "type": "summary",
  "measure": "https://example.org/Measure/measles-doses-given",
  "subject": { "identifier": { "system": "https://example.org/dhis2/orgunit-code", "value": "OU_559" } },
  "period": { "start": "2026-11-01", "end": "2026-11-30" },
  "group": [{
    "code": { "coding": [{ "system": "https://example.org/dhis2/dataelement-code", "code": "DE_34" }] },
    "measureScore": { "value": 7 },
    "stratifier": [{
      "code": [
        { "coding": [{ "system": "https://example.org/dhis2/category-code", "code": "LOC_FIX_OUTREACH" }] },
        { "coding": [{ "system": "https://example.org/dhis2/category-code", "code": "EPI_NUTR_AGE" }] }
      ],
      "stratum": [
        { "component": [
            { "code": { "coding": [{ "system": "https://example.org/dhis2/category-code", "code": "LOC_FIX_OUTREACH" }] },
              "value": { "coding": [{ "system": "https://example.org/dhis2/option-code", "code": "FIXED" }] } },
            { "code": { "coding": [{ "system": "https://example.org/dhis2/category-code", "code": "EPI_NUTR_AGE" }] },
              "value": { "coding": [{ "system": "https://example.org/dhis2/option-code", "code": "<1y" }] } } ],
          "measureScore": { "value": 3 } },
        { "component": [ "... LOC_FIX_OUTREACH = OUTREACH, EPI_NUTR_AGE = <1y ..." ], "measureScore": { "value": 2 } },
        { "component": [ "... LOC_FIX_OUTREACH = FIXED, EPI_NUTR_AGE = >1y ..." ],    "measureScore": { "value": 1 } },
        { "component": [ "... LOC_FIX_OUTREACH = OUTREACH, EPI_NUTR_AGE = >1y ..." ], "measureScore": { "value": 1 } }
      ]
    }]
  }]
}
```

The shape follows mADX: the number is the `measureScore`, and each disaggregation is a coded component, never a joined text such as “FIXED, <1y” (the same mistake as matching option combos by name, [Part 6, Example 3](../category-model-in-practice/#example-3-matching-cocs-by-name)). It is not a conformant mADX message on its own: mADX also expects a Measure that defines these stratifiers and code systems published through a terminology service, which a real project agrees with the ministry. Note that the demo's `OUTREACH` option code really holds a line break ([Part 6, Example 1](../category-model-in-practice/#example-1-a-typo-in-a-code)); a mapping by code would have to use the code as stored, or the HMIS team would fix it first.

Turning that into a DHIS2 data value set is a lookup per stratum: stratum to COC, measure group to data element, subject to org unit, period to the DHIS2 period string. That lookup is the [mapping table from Part 6](../category-model-in-practice/#the-mapping-table) again. MeasureReport is a good **interface** between a clinical analytics engine and your DHIS2 sender, especially if several programmes produce reports. It does not remove the mapping; it moves it.

## WHO SMART Guidelines measures and DHIS2 indicators

**WHO SMART Guidelines** publish WHO recommendations in machine-readable layers: narrative guidance, a **Digital Adaptation Kit** (DAK) that lists data elements, decision logic and indicators in spreadsheets, and FHIR IGs that turn those into profiles, CQL libraries and Measures. The CQL guide has a [short introduction](../../cql/cql-in-the-fhir-ecosystem/#who-smart-guidelines), and the [WHO SMART Guidelines guide](../../smart/) covers them in full.

The immunisation IG defines **IMMZ.IND.12**, “Immunization coverage for measles and rubella-containing vaccine, 1st dose”. The table below is checked against the published WHO Immunizations IG 1.0.0 ([smart.who.int/immunisations](https://smart.who.int/immunizations/Measure-IMMZIND12.html)), the version the [SMART Guidelines guide](../../smart/indicators/) uses; WHO's continuous build at build.fhir.org shows what is coming next. Put it next to the demo's indicator:

| | WHO IMMZ.IND.12 (FHIR Measure) | DHIS2 demo: Measles Coverage <1y |
|---|---|---|
| Scoring | Proportion | Indicator of type per cent (factor 100) |
| Numerator | Patients with at least one Immunization that is completed, not subpotent (a dose not marked as below the full strength or volume), with a code in the value set *Measles and rubella-containing vaccines* (MR, MMR and MMRV only, that is measles and rubella; measles, mumps and rubella; and those three with varicella: measles-only vaccine is not in it), `protocolApplied.doseNumber` equal to the **string** `'1'` (a dose number recorded as an integer, `doseNumberPositiveInt`, is not matched), given in the measurement period | `#{YtbsuPPo010.Prlt0C1RF0s} + #{YtbsuPPo010.V6L425pT3A0}`: the two <1y cells of Measles doses given |
| Denominator | “As defined by the Member States”; the CQL is just `true` | `#{DTVRnCGamkV}`: Total population < 1 year, an estimate stored in DHIS2 |
| Age | Stratifiers by age at the end of the measurement period, including “under 1 year” | Category option <1y, decided at data entry |
| Place | Stratifier by the patient's address (state) | Org unit of the reporting facility |
| Sex | Stratifier | Not split |

Four lessons hide in that table, plus a small one: the WHO measure counts **patients** with a qualifying first dose, while the DHIS2 data element counts **doses**. For first doses the two only differ when a record is duplicated, which is itself worth catching.

1. **Only the numerator crosses the border.** WHO leaves the denominator to the country, and in DHIS2 it is a population estimate already stored there. Your integration sends counts of doses. DHIS2 divides by its own population figure, and the result is annualised over the period. Do not send a coverage percentage; there is nowhere to put it, and it would bypass the national denominator.
2. **“First dose” must be decided.** IMMZ.IND.12 counts first doses only. The demo data element is called “Measles doses given” and has no description. The mapping in [Part 6](../category-model-in-practice/#the-mapping-table) assumes first doses; on a real project, the EPI team answers this in writing.
3. **Age is measured differently.** The WHO measure stratifies by age at the end of the reporting period; the DHIS2 form splits by the child's age when the dose was given (that is how a nurse ticks a tally sheet, the paper form on which each dose is marked with a stroke as it is given). For a child vaccinated at 11 months whose birthday falls before the month ends, the two disagree. Follow the DHIS2 definition, because that is what the numbers already in the system mean.
4. **Place is not the patient's address.** The WHO stratifier uses where the patient lives; DHIS2 records where the dose was given. Coverage above 100% at a busy facility that serves a neighbouring district is the visible symptom of that difference.

So you can **reuse** the WHO CQL for the parts that match (which immunizations count as a valid measles dose, through the vaccine value set and dose number), and you must **adapt** the parts that do not (age at dose, location of service, the split into fixed and outreach). Check the data types too: WHO's `getDose` function (in its `IMMZCommon` library) compares `protocolApplied.doseNumber` with the string `'1'`, so records that carry the dose number as an integer, as the capstone's test records do, would give a numerator of zero, with no error. The capstone adapts exactly these parts, and its own dose test accepts both forms of the dose number.

## WHO metadata packages

On the DHIS2 side, WHO and the University of Oslo publish **metadata packages**: ready-made data sets, data elements, category combos, indicators and dashboards that countries install and adapt. The **EPI aggregate package** defines a monthly Immunization data set with children's doses split into “<1” and “>=1” years, a separate data set for population targets, and coverage indicators built from them. Its design document says outright that the data set can be filled either by data entry or by aggregating individual-level electronic data, from DHIS2 tracker or another system, into its dimensions. That second route is the integration in this guide.

When a country has installed a package, your mapping is easier to write: the codes are documented, and the category model was designed with WHO indicators in mind. Still check the live instance. Countries adapt packages (add a category, rename options, keep an old data element), and the instance, not the package documentation, is what your values must fit.

## Tools you may meet

- **The DHIS2 Integration Toolkit**: open-source examples and reference implementations from the DHIS2 integration team, many built on Apache Camel (an open-source Java framework for moving and transforming messages between systems), including FHIR transformations for org units and option sets and an example of turning tracker data into QuestionnaireResponses.
- **Example FHIR IGs for DHIS2**: the DHIS2 team publishes demonstration IGs that describe DHIS2 resources as FHIR profiles. They are marked as under development and for demonstration only.
- **The older DHIS2 FHIR Adapter**: a separate project that mapped FHIR resources into tracker programs through configurable rules. You will find it in older projects and forum posts.

None of these is required. A small program that reads FHIR, applies a mapping table and calls `/api/dataValueSets` is a perfectly good integration, and it is what [Part 14](../capstone/) builds.

## Things to try

1. Write the data value set that the MeasureReport above becomes, using the mapping table from [Part 6](../category-model-in-practice/#the-mapping-table), and dry-run it.

   <details><summary>What you should see</summary>

   ```json
   { "dataSet": "BfMAe6Itzgt", "period": "202611", "orgUnit": "DiszpKrYNg8", "dataValues": [
     { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "3" },
     { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "2" },
     { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "psbwp3CQEhs", "value": "1" },
     { "dataElement": "YtbsuPPo010", "categoryOptionCombo": "hEFKSsPV5et", "value": "1" } ] }
   ```

   Subject `OU_559` becomes `DiszpKrYNg8`, the group's `DE_34` becomes `YtbsuPPo010`, each stratum's two components become one option combo, and the period becomes `202611`. The dry run answers `SUCCESS`, `updated 4`.

   </details>

2. Name two differences between WHO IMMZ.IND.12 and the demo's measles coverage that a CQL library reused from WHO would get wrong for DHIS2.

   <details><summary>What you should see</summary>

   Any two of: WHO measures age at the end of the period, DHIS2 at the dose; WHO places the patient by address, DHIS2 by the facility that gave the dose; WHO counts patients, DHIS2 counts doses; WHO has no fixed/outreach split; WHO matches only a dose number written as the string `'1'`, so records with an integer dose number count nothing. The capstone adapts exactly these.

   </details>

## Sources

- DHIS2 and FHIR overview, and the DHIS2 Integration Toolkit ([dhis2.org/integration/fhir](https://dhis2.org/integration/fhir/), [dhis2.org/integration](https://dhis2.org/integration/)).
- DHIS2 developer blog, *Standing up a FHIR gateway for DHIS2 from an IG* (2024) ([developers.dhis2.org](https://developers.dhis2.org/blog/2024/05/standing-up-a-fhir-gateway-for-dhis2-from-an-ig)).
- DHIS2 Example FHIR Implementation Guide (demonstration only) ([johanghole.github.io](https://johanghole.github.io/alldevs-demo-ig)).
- DHIS2 community forum, *FHIR support for aggregate data exchange?* ([community.dhis2.org](https://community.dhis2.org/t/fhir-support-for-aggregate-data-exchange/64241)).
- IHE QRPH, *Mobile Aggregate Data Exchange (mADX)*, version 3.0.0 ([profiles.ihe.net](https://profiles.ihe.net/QRPH/mADX)).
- WHO SMART Guidelines Immunizations IG 1.0.0, Measure IMMZ.IND.12 ([smart.who.int](https://smart.who.int/immunizations/Measure-IMMZIND12.html)) and its CQL (`IMMZIND12Logic`, `IMMZElements`, `IMMZIndicatorElements`), checked 24 December 2026; `IMMZCommon` (the `getDose` function), read from the Library resource on 26 December 2026. The CQL was read, not run.
- CDC, CVX vaccine codes, for the full names of MR, MMR and MMRV ([cdc.gov](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx)).
- DHIS2 documentation, *Expanded Programme on Immunization (EPI) aggregate: system design* ([docs.dhis2.org](https://docs.dhis2.org/en/implement/health/immunization/expanded-programme-on-immunization-epi-aggregate/design.html)).
- DHIS2 FHIR Adapter wiki ([github.com/dhis2/dhis2-fhir-adapter](https://github.com/dhis2/dhis2-fhir-adapter/wiki)).
- The absence of a FHIR endpoint was checked on the public demo, DHIS2 2.43.3, December 2026, and against the 2.43 Web API documentation source.

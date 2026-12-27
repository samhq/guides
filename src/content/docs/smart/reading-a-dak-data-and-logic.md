---
title: "Reading a DAK, part 2: data and logic"
description: "The DAK components you build from: data dictionary, decision tables, scheduling logic, indicators, requirements and test scenarios, followed through the immunisations DAK for measles."
sidebar:
  order: 5
  label: "5. Reading a DAK: data and logic"
---

[Part 4](../reading-a-dak-context/) set the scene. This part reads the components developers build from: the data dictionary, the decision-support and scheduling logic, the indicators, the requirements and the tests. We follow measles through each of them, so by the end you will have traced one recommendation through the whole DAK.

The examples use the spreadsheets in the immunizations IG repository at `v1.0.0`. The guide's repository has a small script, [`read_dak.py`](https://github.com/samhq/guides/tree/main/examples/smart/read_dak.py), that prints parts of them in a readable form. It runs inside the clone, because the spreadsheets' paths are relative to it. From the root of the guides repository:

```bash
cd smart-work/smart-immunizations            # the v1.0.0 clone from the guide's first page
python3 ../../examples/smart/read_dak.py dictionary "Date of birth"
```

Outside the workbench, install its one dependency first with `pip install openpyxl`. The commands below write `read_dak.py` for short; from this folder it is `../../examples/smart/read_dak.py`.

```text
IMMZ.C.DE.10  Date of birth  (IMMZ.C Client registration)
  Description and definition: Client's date of birth (DOB) if known; if unknown, use assigned DOB for administrative purposes
  Data type: Date
  Input option: Date
  Required: R
```

It also prints decision tables (`python3 read_dak.py table "<decision ID>"`), scheduling tables (`python3 read_dak.py schedule "<schedule ID>"`) and indicators (`python3 read_dak.py indicator IMMZ.IND.12`); all three appear below. The site's CI runs each of these commands on WHO's source.

## Component 5: The core data dictionary

The **core data dictionary** lists the minimum data a system must hold to run the workflows, the decision logic and the indicators. It is organised by business process: the immunisations dictionary has one sheet each for client registration (`IMMZ.C`, 17 data elements), administering vaccines (`IMMZ.D`, 194), report generation (`IMMZ.I`, 27) and a vaccine library (`IMMZ.Z`, 34): 272 in all.

Each row is one data element, and the columns are a compact specification:

| Column | What it tells you |
|---|---|
| Activity ID | The workflow step where the data is captured, such as `IMMZ.D1.Capture or update client history` |
| Data element ID, label, description | Identity and meaning |
| Multiple choice type | *Select one*, *Select all that apply*, or *Input option* for the rows that list a choice's answers |
| Data type | Boolean, String, Date, DateTime, ID, Quantity, Coding, Codes, and a few more |
| Calculation | How to compute it, if it is derived |
| Validation condition | Checks on entry, such as “Date ≤ current date” |
| Required | **R** required, **O** optional, **C** conditional (with the condition explained) |
| Linkages to decision-support tables | Which decision tables use it |
| Linkages to aggregate indicators | Which indicators use it |
| Code mappings | Equivalent codes in ICD-11, ICD-10, LOINC, ICHI (WHO's International Classification of Health Interventions), ICF (WHO's International Classification of Functioning, Disability and Health) and SNOMED CT, each with the relationship (*equivalent*, *source is narrower than target*, …) |

The data elements the measles logic needs:

| ID | Label | Type | Notes |
|---|---|---|---|
| `IMMZ.C.DE.10` | Date of birth | Date | Required. If unknown, an assigned date is used. LOINC 21112-8, SNOMED CT 184099003, both equivalent |
| `IMMZ.D.DE.19` | Vaccine type | Coding | From the `IMMZ.Z` vaccine library. Linked to every antigen's decision tables and to most indicators |
| `IMMZ.D.DE.20` | Date and time of vaccination | DateTime | Required |
| `IMMZ.D.DE.258` | Type of dose | Coding | Primary series, Dose 0, Supplementary dose, Booster dose |
| `IMMZ.D.DE.173` | Live vaccine | Boolean | An attribute of the vaccine, not something the health worker records |

Two lessons hide in that table. First, **Type of dose** is what separates MCV0 from MCV1: the decision table counts only doses in the primary series. Second, **Live vaccine** is a property of the product, so a system looks it up from the vaccine library rather than asking the user. Data dictionaries mix data the user enters, data the system derives, and reference data; reading the columns tells you which is which.

## Component 6a: Decision-support tables

The decision-support logic is a set of **decision tables**, one per decision. The format is an adaptation of **DMN** (Decision Model and Notation), an industry standard for decision tables. Each table has a header and a body.

The header:

- **Decision ID**: `IMMZ.D2.DT.Measles.Ongoing transmission`
- **Business rule**: determine if the client is due for a measles vaccination according to the national immunisation schedule
- **Trigger**: `IMMZ.D2 Determine required vaccination(s) if any`, the workflow step from Part 4

The body has these columns:

| Column | Meaning |
|---|---|
| Inputs | Conditions, each with a readable label and **pseudocode** in terms of data dictionary elements |
| Output | The result, also as a label and pseudocode, usually setting a data element |
| Guidance displayed to health worker | The message the system shows |
| Annotations | Notes and the recommendation text behind the row |
| Reference(s) | The source document |

Two rules tell you how to read the rows:

- Inputs **on the same row** are combined with **AND**.
- Separate **rows** are alternatives, read independently: if a row's inputs are all true, its output applies.

Here is the measles table for countries with ongoing transmission, condensed. The first three columns are inputs; `–` means the input does not matter for that row.

| MCV primary series doses given | Age | Live vaccine in last 4 weeks | Output |
|---|---|---|---|
| – | < 9 months | – | Not due for MCV1 |
| 0 | ≥ 9 months | no | **Due for MCV1** |
| 0 | ≥ 9 months | yes | Not due for MCV1 |
| 1 | < 15 months | – | Not due for MCV2 |
| 1 | ≥ 15 months | no | Due for MCV2 |
| 1 | ≥ 15 months | yes | Not due for MCV2 |
| 2 | – | – | Measles primary series complete |

*Condensed from WHO, Digital adaptation kit for immunizations, table IMMZ.D2.DT.Measles.Ongoing transmission (CC BY-NC-SA 3.0 IGO).*

The script prints the table straight from the spreadsheet, one line per row with cells cut short:

```bash
python3 read_dak.py table "IMMZ.D2.DT.Measles.Ongoing transmission"
```

```text
IMMZ.D2.DT.Measles.Ongoing transmission  (sheet Measles)
  Business rule | Determine if the client is due for a measles vaccination according to
  Trigger | IMMZ.D2 Determine required vaccination(s) if any
  …
  – | Client's age is less than 9 months Today's date − "Date of birth" < 9  | – | Client is not due for first dose …
  No measles primary series doses were administered Count of vaccines ad | Client's age is more than or equal to 9 months …
  Live vaccine was administered in the last 4 weeks Today's date − lates | Client is not due for MCV1 …
  …
```

Notice the third row starts with the live-vaccine input: its first two inputs are in merged cells shared with the row above.

The pseudocode behind the labels is precise. The input “No measles primary series doses were administered” is written as:

```text
Count of vaccines administered (where "Vaccine type" = "Measles-containing vaccines"
  and "Type of dose" = "Primary series") = 0
```

and “Live vaccine was administered in the last 4 weeks” as:

```text
Today's date − latest "Date and time of vaccination" (where "Live vaccine" = TRUE) < 4 weeks
```

Every quoted term is a data dictionary label. That is the DAK's discipline: logic is written only in terms of defined data, so it can be implemented exactly.

The output “Client is due for MCV1” is written as `"Immunization recommendation status" = "Due"`, another data element. The guidance column holds the message, which for the “due” row tells the health worker to vaccinate with MCV1, because no measles doses were given, the age is right and no live vaccine was given in the past four weeks, and to check for contraindications.

### Things to watch for in decision tables

- **Merged cells.** In the spreadsheet, a value that applies to several rows is entered once in a merged cell. A script that reads the sheet row by row sees blanks there, as the third row of the output above shows.
- **Rows are meant to be mutually exclusive, and to cover every case.** Check both with realistic cases. Even this small table has an overlap and a gap. An 8-month-old who already has one primary series dose matches the first row (age under 9 months, doses `–`) and the fourth (one dose, under 15 months). A child with three primary series doses recorded matches no row, because the last row says exactly two. Raise such cases with the authors, or record how your system decides them.
- **The L3 logic may decide by order.** The immunizations IG picks the guidance message with a CQL `case` that tests the rows from top to bottom ([Part 7](../decision-support/#the-cql-behind-the-conditions)), so for the overlapping 8-month-old, the first row's message wins. In the DAK, row order carries no meaning; in the CQL, it does.
- **Annotations carry the recommendation.** The annotation on the first row quotes the recommendation and the live-vaccine rule, which comes from WHO's general guidance on intervals between live vaccines. That is the traceability link back to L1.

The same workbook has **contraindication tables** for activity D5, such as `IMMZ.D5.DT.Measles contraindications`. Their outputs include “contraindicated” (for example during pregnancy or severe immunosuppression) and “clinical judgement required”, for cases the system should flag but not decide. Their first column is headed *Potential contraindications* rather than *Inputs*, one condition per row:

```bash
python3 read_dak.py table "IMMZ.D5.DT.Measles contraindications"
```

```text
IMMZ.D5.DT.Measles contraindications  (sheet Measles)
  Business rule | Check for contraindications before administering the vaccine(s) due
  Trigger | IMMZ.D5 Determine vaccine(s) to be administered based on contraindicat
  Potential contraindications | Output | Guidance displayed to health worker | Annotations | Reference(s)
  The client is pregnant "Potential contraindications" = "Currently preg | – | – | Measles vaccination contraindicated "Immunization recommendation statu | …
  The client has history of anaphylactic reactions "Potential contraindi | – | – | Measles vaccination could be contraindicated. Clinical judgement requi | …
  …
```

The capstone runs this table's L3 version after the D2 decision, with and without a recorded contraindication ([Part 13](../capstone/#step-10-beyond-one-table)).

## Component 6b: Scheduling logic

Decision tables answer “what is due today?”. **Scheduling logic** answers “when is each service due?”, so the system can show upcoming doses, send reminders and find defaulters. Each scheduling table sits next to its decision table, with an ID such as `IMMZ.D18.S.Measles.Ongoing transmission schedule` (activity D18, *Determine time for next visit*), and one row per service:

| Column | MCV1 | MCV2 |
|---|---|---|
| Trigger event | Child's birth | MCV1 was administered |
| Trigger date | Date of birth | Date of birth |
| Create condition | Due if at least 9 months of age | Due if at least 15 months of age |
| Due date | Date of birth + 9 months | Date of birth + 15 months |
| Overdue | To be determined by Member States | To be determined by Member States |
| Expiration | To be determined by Member States | To be determined by Member States |
| Completion | MCV1 was administered | MCV2 was administered; primary series complete |

*Condensed from WHO, Digital adaptation kit for immunizations, table IMMZ.D18.S.Measles.Ongoing transmission schedule (CC BY-NC-SA 3.0 IGO).*

In the spreadsheet the scheduling table shares rows with the decision table, to the right of it. The script prints it on its own:

```bash
python3 read_dak.py schedule "IMMZ.D18.S.Measles.Ongoing transmission schedule"
```

```text
IMMZ.D18.S.Measles.Ongoing transmission schedule  (sheet Measles)
  IMMZ.D Administer vaccine
  Service name | Service description | Trigger event | Trigger date | Create condition | Due date | Overdue | Expiration | Completion | Comments | Reference(s)
  …
  MCV dose 1 (MCV1) | Provision of MCV1 from the primary series | Child's birth | "Date of birth" | The client is due for MCV1 if the client is at least 9 month | "Date of birth" + 9 months | To be determined by Member States; however, there is no reco | …
  MCV2 | Provision of the MCV2 from the primary series | MCV1 was administered Count of vaccines administered (where  | "Date of birth" | The client is due for MCV2 if the client is at least 15 mont | "Date of birth" + 15 months | …
```

“To be determined by Member States” is common in the overdue and expiration columns: WHO recommends no cut-off, and children remain eligible, but countries usually set one for defaulter tracing. These cells are adaptation points, which Part 10 returns to.

## Component 7: Indicators and performance metrics

The indicator table defines what the programme counts, so that an HMIS can be filled automatically from individual records. The immunisations DAK defines 45 indicators. Each row has:

- an **ID** and **name**;
- a **definition**;
- a **numerator** and **denominator**, each with a description and a **computation** written in data dictionary terms;
- **disaggregations**, the ways the result is split (small groups need care before results are published: [analytics guide, Part 10](../../analytics/releasing-aggregates/));
- **references** and annotations.

IMMZ.IND.12, the one this guide and the DHIS2 guide use:

| Field | Value |
|---|---|
| Name | Immunization coverage for measles and rubella-containing vaccine, 1st dose |
| Definition | The percentage of the target population who received a first dose during the reporting period |
| Numerator | Number of first doses administered through routine services in the period |
| Numerator computation | COUNT of immunisation events where “Vaccine type” = measles and rubella-containing vaccines, for the first dose in the primary series, with “Date and time of vaccination” in the reporting period |
| Denominator | Number in the target group, as defined by the Member State |
| Disaggregations | Administrative area, sex, age in years, age group (depending on schedule) |
| References | WHO immunisation facility analysis guide; WHO handbook on immunisation data |

Notice that the numerator counts **events** (doses) and that the denominator is left to the country. Both matter later: [Part 8](../indicators/) shows how the L3 Measure handles them, and the [DHIS2 guide](../../dhis2/dhis2-and-fhir/) shows where the denominator comes from in a national HMIS.

## Component 8: Functional and non-functional requirements

**Functional requirements** say what the system must do, written as user stories: *as a* persona, *I want* a capability, *so that* an outcome. The immunisations requirements spreadsheet has about 140, each tied to a workflow activity. For activity D2:

| ID | As a… | I want… |
|---|---|---|
| IMMZ.FXNREQ.063 | Health worker | the system to display vaccines due according to the predefined vaccine protocol |
| IMMZ.FXNREQ.064 | Health worker | the system to determine vaccines due by considering the client's age, vaccine products and vaccines already given |
| IMMZ.FXNREQ.065 | Health worker | the system to ensure I have the most up-to-date vaccine protocols |

**Non-functional requirements** describe qualities of the system as a whole, grouped by category: performance, compatibility, usability, security and others. Examples include making efficient use of data communication time, working on lower-cost mobile devices, and using open standards for interoperability. There are about 117.

These lists are where a DAK is most directly useful in procurement: they are a ready-made, WHO-reviewed requirement set for a tender, to be trimmed and extended for the setting.

## Component 9: Test scenarios

SMART Base adds a ninth component, **test scenarios**: example cases with expected results. The immunisations repository writes them per decision table, one case per row. This is the case for the “due for MCV1” row, from `input/tests/plandefinition/IMMZD2DTMeaslesOngoingTransmissionLogic/IMMZD2DTMeaslesOngoingTransmissionLogic.yaml`, with the pseudocode comment lines removed:

```yaml
#No measles primary series doses were administered
#Client's age is more than or equal to 9 months
#No live vaccine was administered in the last 4 weeks
### Client is due for MCV1
### "Immunization recommendation status" = "Due"
id: Measles09.3
birth: -9m
patient:
  fhir:
    gender: female
```

The comments repeat the row's inputs and output from the DAK; the data describes a patient who satisfies them (born 9 months before the test date, no immunisations). Tooling turns each case into a FHIR test bundle. The case's name comes from the spreadsheet: WHO's script that builds the tests (`tools/node/processDAK.js` in the IG source) joins the antigen, the row of the decision-support workbook on which the table row sits, and the number of inputs in that row. `Measles09.3` is row 9 of the *Measles* sheet, with three inputs; the seven cases for this table are rows 8 to 14. The capstone in [Part 13](../capstone/) runs these exact cases.

## Tracing one recommendation through the DAK

Put together, the measles recommendation appears in every component:

| Component | Where measles appears |
|---|---|
| 1 Interventions and recommendations | Routine measles vaccination, from the position paper and summary tables |
| 2 Personas | The health worker who administers it |
| 4 Workflows | Process D, business rule task D2 (and D5, D18) |
| 5 Data dictionary | Date of birth, Vaccine type, Date and time of vaccination, Type of dose, Live vaccine |
| 6 Decision logic | `IMMZ.D2.DT.Measles.Ongoing transmission`, `IMMZ.D5.DT.Measles contraindications`, `IMMZ.D18.S.Measles.Ongoing transmission schedule` |
| 7 Indicators | IMMZ.IND.12 and related coverage and dropout indicators |
| 8 Requirements | IMMZ.FXNREQ.063 to 065 |
| 9 Tests | Measles08.1 to Measles14.1 |

That table is worth making for any recommendation you implement. It is your checklist for what software must handle, and the map you will use in the next part to find the matching L3 artifacts.

## Things to try

Run these in `smart-work/smart-immunizations`, as above, with `python3 ../../examples/smart/read_dak.py`.

1. Look up the data element *Type of dose* with the `dictionary` command. Which options does it allow, and which one does the measles decision table count?

   <details><summary>What you should see</summary>

   `IMMZ.D.DE.258  Type of dose`, a required Coding with the options *Primary series, Dose 0, Supplementary dose, Booster dose*. The measles table counts only *Primary series* doses, so a Dose 0 given before 9 months or a dose from a campaign does not move a child on to MCV2.

   </details>

2. Print the table for countries with low measles transmission, `IMMZ.D2.DT.Measles.Low transmission`. At what age is MCV1 due there?

   <details><summary>What you should see</summary>

   12 months: the first row says *Client's age is less than 12 months* and the second *more than or equal to 12 months*, where the ongoing-transmission table says 9. Countries pick one of the two tables ([Part 10](../country-adaptation/#why-adaptation-is-built-in)).

   </details>

3. Print indicator IMMZ.IND.13 with the `indicator` command. How does it differ from IMMZ.IND.12?

   <details><summary>What you should see</summary>

   It is the coverage for the **second** dose: the numerator counts doses of measles and rubella-containing vaccine given *for the 2nd dose in the primary series*. That is the only difference: the denominator is again *as defined by the Member States*, and the disaggregations are the same as IMMZ.IND.12's, down to *Age group (depending on schedule)*.

   </details>

## Sources

- WHO, *Digital adaptation kit for immunizations*, January 2025 ([who.int](https://www.who.int/publications/i/item/9789240099456)).
- DAK spreadsheets in the immunizations IG source, tag `v1.0.0`: `input/L2/IMMZ DAK_core data dictionary.xlsx`, `input/decision-logic/IMMZ DAK_decision-support logic.xlsx` (sheets *Decision table (READ ME)* and *Measles*), `input/L2/IMMZ DAK_indicators.xlsx` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input)).
- Functional and non-functional requirements spreadsheet in [smart-dak-immz](https://github.com/WorldHealthOrganization/smart-dak-immz) (`input/system-requirements/`).
- Test cases: `input/tests/plandefinition/IMMZD2DTMeaslesOngoingTransmissionLogic/` in the immunizations IG source, tag `v1.0.0`; how their names are built: `tools/node/processDAK.js` (line 1082), same source, read 26 December 2026.
- WHO's classification pages for ICHI ([who.int](https://www.who.int/standards/classifications/international-classification-of-health-interventions)) and ICF ([who.int](https://www.who.int/standards/classifications/international-classification-of-functioning-disability-and-health)).
- WHO Immunizations IG 1.0.0, *Decision-support Logic* and *Indicator and Performance Metrics* pages ([smart.who.int/immunisations](https://smart.who.int/immunizations/decision-logic.html)).
- SMART Base 1.0.0, DAK components ([smart.who.int/base](https://smart.who.int/base/)).
- OMG, Decision Model and Notation ([omg.org/dmn](https://www.omg.org/dmn/)).

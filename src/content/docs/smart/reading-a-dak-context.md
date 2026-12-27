---
title: "Reading a DAK, part 1: context"
description: "How a Digital Adaptation Kit is laid out, and its first four components (interventions, personas, user scenarios and workflows), read from WHO's DAK for immunisations."
sidebar:
  order: 4
  label: "4. Reading a DAK: context"
---

A **Digital Adaptation Kit** (DAK) describes what a digital system must do to follow a set of WHO recommendations, without saying how to build it. This part and the next read one from end to end: the **WHO Digital adaptation kit for immunizations**, published in January 2025. This part covers the components that set the scene: who the system is for and what work it supports. [Part 5](../reading-a-dak-data-and-logic/) covers the components you build from: data, logic, indicators and requirements.

## How a DAK is laid out

A DAK has two parts:

- **The document**, a WHO publication with one chapter per component. It explains scope, assumptions and context, and contains the personas, scenarios and workflow diagrams.
- **Web annexes**, spreadsheets for the content too large or too structured for a document: the data dictionary (Web Annex A for immunisations), the decision-support and scheduling logic, the indicators (Web Annex C) and the functional and non-functional requirements (Web Annex D).

The immunisations DAK covers content requirements for systems that health workers use at the point of service, in primary health care immunisation services. It is generic: it names no product and assumes no particular technology.

The spreadsheets are also in the L3 IG's source repository, which is the easiest way to get them:

```bash
cd smart-work/smart-immunizations     # from the root of the guides repository: the v1.0.0 clone
ls input/L2 input/decision-logic
```

```text
input/L2:
IMMZ DAK_core data dictionary.xlsx  IMMZ DAK_indicators.xlsx

input/decision-logic:
IMMZ DAK_decision-support logic.xlsx
```

The functional and non-functional requirements spreadsheet is in the separate DAK repository, [smart-dak-immz](https://github.com/WorldHealthOrganization/smart-dak-immz), under `input/system-requirements/`.

### Identifiers tie it together

Everything in a DAK has an identifier built from the same pattern, and learning it early pays off. For immunisations, the prefix is **IMMZ**:

| Identifier | Meaning |
|---|---|
| `IMMZ.D` | Business process D, *Administer vaccine* |
| `IMMZ.D2` | Activity 2 in process D, *Determine required vaccination(s)* |
| `IMMZ.D.DE19` | Data element 19 of process D, *Vaccine type* |
| `IMMZ.D2.DT.Measles.Ongoing transmission` | A decision table used in activity D2 |
| `IMMZ.D18.S.Measles.Ongoing transmission schedule` | A scheduling table used in activity D18 |
| `IMMZ.IND.12` | Indicator 12 |
| `IMMZ.FXNREQ.063` | Functional requirement 63 |

The spreadsheets write data element IDs with an extra dot (`IMMZ.D.DE.19`); the L3 IG turns them into codes such as `DE19` in the `IMMZ.D` code system. Either way, a decision table's name tells you exactly where in the workflow it runs. Hold on to that; it is how you navigate between components.

## Component 1: Health interventions and recommendations

The first component lists the **health interventions** the DAK covers and the **recommendations** behind them, with references to the WHO guidelines and guidance they come from. SMART Base models this component simply: each intervention has an identifier, a description and one or more references.

For immunisations, the recommendations come mainly from WHO's vaccine position papers and from **WHO recommendations for routine immunization – summary tables**, which condense the position papers into schedules. You will see the summary tables cited as the reference on almost every row of the decision-support logic.

When you read this component, look for:

- **Scope.** Which interventions are in, and which are explicitly out. The immunisations DAK covers routine immunisation at the point of service, not, for example, cold chain management (keeping vaccines at the right temperature from factory to clinic) in depth.
- **Sources.** Which documents, and which versions. When a source changes, everything built from it may need to change.
- **Conditional recommendations.** Many recommendations apply only in some settings, such as “countries with ongoing transmission”. Those conditions become country choices later.

## Component 2: Generic personas

A **persona** is a description of a type of user. A DAK's personas are **generic**: defined by competencies, not by job titles in a particular country, and linked to the International Standard Classification of Occupations (ISCO-08) so that countries can match them to their own workforce.

The immunisations DAK targets three personas:

| Persona | What they do | ISCO-08 |
|---|---|---|
| Health worker | Educates, administers vaccines, counsels, records vaccinations and stock, compiles and submits reports | 3221 Nursing associate professional |
| Community health worker | Health education, referral and follow-up, reminders, home visits, reporting births | 3253 Community health worker |
| EPI manager | Plans the Expanded Programme on Immunization (EPI), manages cold chain and logistics, monitors and supervises | 1342 Health service manager |

It also lists **related personas** who matter but are not the main users of the system: the caregiver, the client and the child (for this DAK, a client aged 15 or younger is considered a child), and two staff roles: the **system administrator** (ISCO 2522), also called EIR staff, who keeps the electronic immunization registry (EIR) running, and **clerical staff** (ISCO 3252, health information clerks), who register clients and keep records.

Personas matter for software because they decide **who sees what**. The “vaccines due” screen is for the health worker; the defaulter list (children who missed a dose they were due for) is for the community health worker; the coverage dashboard is for the EPI manager.

## Component 3: User scenarios

A **user scenario** is a short narrative of a persona using the system in a realistic situation. The DAK's scenarios are illustrative, not prescriptive. Their value is in what they reveal: the data that has to be recorded, the decisions that can be automated, and requirements such as offline use or reminders.

The scenarios themselves are in chapter 3 of the DAK document. To see how to read one, here is a scenario in the same spirit, written for this guide:

> A health worker at a rural clinic opens the registry for a 10-month-old girl brought in by her mother. The record shows birth doses and three doses of pentavalent vaccine (one injection against five diseases: diphtheria, tetanus, pertussis, hepatitis B and *Haemophilus influenzae* type b), all on time. The system lists measles–rubella as due. Before vaccinating, the health worker asks about allergies and recent illness; there are none. She gives the dose, records it, and the system tells her when the child should come back. The connection drops halfway through; the record syncs when the clinic is back online.

Read it as a requirements analyst would:

| In the scenario | It implies |
|---|---|
| “The record shows birth doses…” | Vaccination history must be recorded and retrievable: vaccine, date, dose number |
| “The system lists measles–rubella as due” | Decision support: the measles decision table runs on this child's data |
| “asks about allergies and recent illness” | A contraindication check, which is a separate decision table |
| “tells her when the child should come back” | Scheduling logic for the next due date |
| “The connection drops…” | A non-functional requirement: the system must work offline |

## Component 4: Business processes and workflows

A **business process** is a set of related activities that achieves one objective of the programme, such as registering a client or administering a vaccine. A **workflow** diagram shows the activities in order, who does them and where the decisions are. DAKs draw workflows in **BPMN** (Business Process Model and Notation), a standard notation, so analysts and developers read them the same way.

The immunisations DAK has nine processes:

| ID | Process | Main persona |
|---|---|---|
| IMMZ.A | Vaccination location registration | EIR staff |
| IMMZ.B | Plan service delivery | Health worker |
| IMMZ.C | Client registration | Client, health worker |
| IMMZ.D | Administer vaccine | Health worker |
| IMMZ.E | Client reminder | Health worker |
| IMMZ.F | Defaulter tracing | Health worker, community health worker |
| IMMZ.G | Resolve duplicate client records | Health worker, EIR staff |
| IMMZ.H | Resolve duplicate vaccination events | Health worker, EIR staff |
| IMMZ.I | Report generation | Health worker |

### Process D, *Administer vaccine*

Process D is where the measles logic runs. Its workflow has 21 numbered steps. The first part, simplified:

```mermaid
flowchart TD
  C["From C. Register client"] --> D1["D1 Capture or update<br/>client history"]
  D1 --> D2{{"D2 Determine required<br/>vaccination(s)"}}
  D2 --> D3{"D3 Does client require<br/>vaccine(s)?"}
  D3 -- yes --> D4["D4 Check<br/>contraindications"]
  D4 --> D5{{"D5 Determine vaccine(s) to be<br/>administered based on contraindications"}}
  D5 --> D6["D6 Check stock availability"]
  D6 --> D7["D7 Counsel client"]
  D7 --> D8{"D8 Are vaccine(s) able<br/>to be administered?"}
  D8 -- yes --> D11["D10 Prepare, D11 Administer,<br/>D12 Dispose of waste, D13 Update record"]
  D11 --> D18{{"D18 Determine time<br/>for next visit"}}
  D3 -- no --> D18
```

The hexagons are **business rule tasks**. (The hexagon is this page's drawing convention; in BPMN, and in WHO's own diagrams, a business rule task is a rounded rectangle with a small table symbol.) They are steps where the system applies logic rather than a person doing something. There are exactly three, and each has its own family of decision tables in the decision-support spreadsheet:

| Step | What happens | Tables |
|---|---|---|
| D2 | Which vaccines are due | `IMMZ.D2.DT.*`, one or more per antigen (the disease a vaccine protects against, such as measles), such as `IMMZ.D2.DT.Measles.Ongoing transmission` |
| D5 | Which of those are contraindicated | `IMMZ.D5.DT.*`, such as `IMMZ.D5.DT.Measles contraindications` |
| D18 | When the client should return | `IMMZ.D18.S.*`, the scheduling tables |

This is the most useful thing to take from the workflows: **the business rule tasks are the hooks where decision support plugs in**. In the L3 IG, each of those tables becomes a `PlanDefinition` (Part 7). The later steps of process D cover adverse events following immunisation, reporting them, and, where needed, issuing a verifiable digital vaccination certificate.

### Reading workflows well

- Follow the **gateways** (diamonds): every “yes/no” is a decision someone has to make, and often a data element someone has to record.
- Note the **swimlanes**: which persona performs each step.
- Look for **sub-processes** (activities with a plus sign): they are described in more detail elsewhere, sometimes in another DAK.
- Remember the DAK's own warning: workflows are generalised across settings and are simpler than real clinics. Adapt them; do not treat them as the only valid order.

## Things to try

1. The decision-support workbook has a sheet per antigen. From the root of the guides repository, list the sheets:

   ```bash
   cd smart-work/smart-immunizations
   python3 -c 'import openpyxl; print(openpyxl.load_workbook("input/decision-logic/IMMZ DAK_decision-support logic.xlsx", read_only=True).sheetnames)'
   ```

   How many sheets are there, and are they all antigens?

   <details><summary>What you should see</summary>

   29 sheets. Four are not antigens: `COVER`, `READ ME`, `Decision table (READ ME)` and `References`. Two of the rest are older copies kept beside the current ones, `Hepatitis B (old)` and `Cholera L2 Publication`. That leaves 23 antigens, from `BCG` to `Varicella`. Read the READ ME sheets before the tables: they explain the conventions the tables use.

   </details>

2. Open the IG's [personas page](https://smart.who.int/immunizations/personas.html) and find the table of related personas. The guide's persona section above gives ISCO codes for two of them, the system administrator and clerical staff, but not for the caregiver. Which ISCO code does WHO give the caregiver?

   <details><summary>What you should see</summary>

   None: the ISCO column says `N/A` for the caregiver, and for the client and the child too. Only the two staff roles have codes (2522 and 3252). WHO's page does not say why; the related personas are the ones the IG did not treat as central to its data and decision-support content. A country matching personas to its workforce has nothing to map for these three.

   </details>

## Sources

- WHO, *Digital adaptation kit for immunizations: operational requirements for implementing WHO recommendations in digital systems*, 27 January 2025, ISBN 9789240099456 ([who.int](https://www.who.int/publications/i/item/9789240099456)).
- WHO Immunizations IG 1.0.0: *Generic Personas*, *User Scenarios* and *Business Processes* pages ([smart.who.int/immunisations](https://smart.who.int/immunizations/personas.html)).
- SMART Base 1.0.0 logical models `HealthInterventions`, `GenericPersona` and `UserScenario` ([smart.who.int/base](https://smart.who.int/base/), source tag `v1.0.0`).
- Process D workflow, `input/business-processes/IMMZ.D.bpmn`, in the immunizations IG continuous build ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/main/input/business-processes)).
- DAK spreadsheets in the immunizations IG source, tag `v1.0.0` (`input/L2/`, `input/decision-logic/`), and the requirements spreadsheet in [smart-dak-immz](https://github.com/WorldHealthOrganization/smart-dak-immz).
- International Standard Classification of Occupations, ISCO-08 ([ilo.org](https://ilostat.ilo.org/methods/concepts-and-definitions/classification-occupation/)).

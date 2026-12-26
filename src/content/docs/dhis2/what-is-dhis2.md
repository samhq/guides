---
title: "What DHIS2 is"
description: "DHIS2 is the software many countries use to run their national health information system. This part explains what it does, who runs it, and how a country instance is organised."
sidebar:
  order: 1
  label: "1. What DHIS2 is"
---

DHIS2 is the software many countries use to run their national **health information system**. Every month, thousands of health facilities report how many children they vaccinated, how many malaria cases they treated and how many babies were born. DHIS2 collects those numbers, checks them, adds them up for every district and region, and turns them into the indicators and dashboards that ministries of health use to plan and to report.

It is free and open source, released under the BSD 3-clause licence. Development of the core software is led by the HISP Centre at the University of Oslo, working with a network of local **HISP** groups (Health Information Systems Programme) in Africa, Asia, the Middle East and the Americas.

## The problem DHIS2 solves

Picture a country before DHIS2. Each facility fills in paper forms: one for immunisation, one for antenatal care, one for malaria. Forms travel to the district office, where someone types them into a spreadsheet. District spreadsheets travel to the national office, where someone types them in again. Every programme (immunisation, HIV, malaria) runs its own forms and its own spreadsheet. Numbers arrive late, contain typing errors, and disagree with each other.

DHIS2 replaces that chain with one database. A facility, or the district on its behalf, enters the monthly report once. DHIS2 checks it against rules, stores it, and from then on every level sees the same number: the district sees the sum of its facilities, the region the sum of its districts, the nation the sum of everything. This routine, facility-based reporting is called **HMIS**, a Health Management Information System, and it is still the heart of most DHIS2 instances.

## Three kinds of data

DHIS2 handles three kinds of data. You will meet all three, but this guide concentrates on the first.

- **Aggregate data.** Counts and totals for a place and a period: “Ngelehun CHC gave 9 measles doses to children under one in November 2026.” No individuals, just numbers. Monthly HMIS reports are aggregate data. So are weekly disease surveillance reports, where facilities report suspected cases of measles, cholera and other notifiable diseases (diseases the law requires to be reported to the health authorities) every week.
- **Tracker data.** Records about individuals followed over time: a child enrolled in an immunisation programme, with an event for each vaccination visit. DHIS2 calls the individual a **tracked entity**. Tracker is covered in [Part 9](../tracker-basics/).
- **Event data.** Single, anonymous events that are not linked to a person over time, such as one malaria test result. Event programmes are a simpler cousin of tracker.

Tracker and event data can be turned into aggregate numbers inside DHIS2, so in the end almost everything flows into the same aggregate indicators.

## Who runs it

A national DHIS2 instance usually belongs to the **Ministry of Health**. Within the ministry, an **HMIS unit** (sometimes called the health information unit, or the M&E unit, for monitoring and evaluation) owns the instance. They decide which data is collected, maintain the configuration (DHIS2 calls it **metadata**) and train staff.

Around them sit several other groups:

- **Health programmes** such as immunisation (often called EPI, the Expanded Programme on Immunization), HIV or malaria. They own their data sets and indicators and are the main users of the dashboards.
- **Districts and facilities**, who enter the data and use it to manage services.
- **A HISP group** or another implementing partner, who often hosts the server, configures DHIS2 and supports the ministry.
- **WHO and other partners**, who publish standard indicator definitions and ready-made DHIS2 configurations (metadata packages) that countries adapt. You will meet these in [Part 12](../dhis2-and-fhir/).

For an integration, the HMIS unit is the team you work with. They decide whether your system may send data, which data elements it fills, and with what permissions. Nothing in this guide replaces that conversation, but it will let you have it in their language.

## How a country instance is organised

The diagram shows a typical setup. Data enters at the bottom and flows up the hierarchy. Analysis and dashboards sit on top.

```mermaid
flowchart TB
  subgraph sources["Where data comes from"]
    direction LR
    F["Facility staff<br/>(web or Android data entry)"]
    E["Other systems<br/>(EMRs, lab systems, registries)"]
  end
  subgraph dhis["National DHIS2 instance"]
    direction TB
    M["Metadata<br/>(org units, data elements,<br/>data sets, indicators)"]
    D["Data values<br/>(stored at facility level)"]
    A["Analytics tables<br/>(totals for every level and period,<br/>rebuilt regularly)"]
  end
  subgraph use["Who uses it"]
    direction LR
    U1["Districts and<br/>facilities"]
    U2["Health programmes<br/>and the ministry"]
    U3["Partners and<br/>global reporting"]
  end
  F --> D
  E -->|"API"| D
  M -.->|"defines"| D
  D --> A
  A --> U1 & U2 & U3
```

(EMRs are electronic medical record systems, the software clinics use to record care for each patient.)

A few things to notice, because each gets a part of its own later:

- **The org unit hierarchy** mirrors the country's health system: nation, then districts, then smaller areas, then facilities. Sierra Leone in the demo has four levels: National, District, Chiefdom and Facility. Data is normally entered at the lowest level, and DHIS2 adds it up the tree. See [Part 3](../org-units/).
- **Metadata is configured centrally.** Data elements, data sets, categories and indicators are defined once by the HMIS team and used everywhere. An integration does not create metadata. It looks it up and sends data that matches it. See Parts [4](../data-elements-data-sets-and-periods/) to [7](../indicators/).
- **Indicators are calculated, not stored.** DHIS2 stores raw counts. Percentages and rates are computed from those counts when someone asks for them. This matters for integrations: you send the inputs, and DHIS2 does the dividing. See [Part 7](../indicators/).
- **Analytics is a separate step.** DHIS2 copies raw data into analytics tables on a schedule, often nightly. Data you send now shows up in dashboards only after the next run. See [Part 10](../analytics/).
- **The API is the front door for other systems.** The web and Android apps use the same API that your integration will use. See [Part 2](../talking-to-dhis2/).

Many countries run more than one DHIS2 instance: an aggregate HMIS instance, a separate tracker instance for individual records, sometimes a data warehouse or a regional instance that collects data from several countries. Data moves between them through the same APIs this guide covers.

## The apps

You will hear people talk about DHIS2 **apps**. DHIS2 is a platform: the server holds the data and the API, and the screens people use are apps running on top. The ones you are most likely to hear about:

- **Data Entry** for aggregate forms, and **Capture** for tracker and event data. There is also an Android app for offline data collection.
- **Data Visualizer**, **Maps** and **Dashboard** for analysis.
- **Data Quality** and **Data Administration** for checks and maintenance.
- A **Metadata Management** app for configuration. In 2.43 it took over from the older Maintenance app that many tutorials still mention.
- **Import/Export** for moving data and metadata in files.

You can explore all of them on the demo by logging in at `$DHIS2` in a browser. This guide stays mostly in the API, but opening the matching app now and then is the fastest way to see what an API response means.

## Where your integration fits

The task this guide prepares you for looks like this. You have a source of health records, perhaps an electronic medical record system that speaks FHIR. The ministry wants an indicator in DHIS2, for example measles vaccination coverage for children under one. Your integration:

1. reads the records,
2. counts the right events for each facility and month, split the way DHIS2 expects,
3. translates facilities, data elements and splits into DHIS2's identifiers,
4. sends the counts to DHIS2 as **data values**,
5. checks what DHIS2 accepted.

Steps 2 and 3 are where integrations go wrong, and most of this guide is about getting them right. [Part 13](../designing-an-integration/) turns it into a checklist, and [Part 14](../capstone/) does it for real, against your own copy of the demo.

## Things to try

1. Sort these into aggregate data, tracker data and metadata: (a) “Ngelehun CHC gave 16 measles doses to children under one in September 2026”; (b) the record that Fatmata, born 3 March 2026, received her first measles dose on 2 December; (c) the definition of the data element *Measles doses given*.

   <details><summary>What you should see</summary>

   (a) Aggregate data: a count for a place and a period. (b) Tracker data: one person, one event. (c) Metadata: configuration that says what can be recorded. An integration that turns records like (b) into counts like (a) is exactly what this guide builds.

   </details>

2. Your integration needs a new data element that the national instance does not have. Who decides whether it is created, and why not just create it yourself?

   <details><summary>What you should see</summary>

   The HMIS unit of the ministry, which owns the instance. Every data element changes forms, indicators and the reports that districts read, and the same definition must hold in every facility; an integration user should not even have the authority to change metadata ([Part 15](../setting-up-from-scratch/#an-integration-user-not-a-superuser) shows the refusal).

   </details>

## Sources

- DHIS2 overview and licence: [dhis2.org/about](https://dhis2.org/about/) and the DHIS2 software page ([dhis2.org](https://dhis2.org/)).
- DHIS2 2.43 release notes, *Configure* section (Metadata Management app): [ReleaseNote-2.43.md](https://github.com/dhis2/dhis2-releases/blob/master/releases/2.43/ReleaseNote-2.43.md).
- Demo org unit levels, read from `GET /api/organisationUnitLevels` on DHIS2 2.43.3.

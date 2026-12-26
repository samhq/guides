---
title: "How to use this guide"
description: "This guide takes you from “I have never used DHIS2” to “I can design an integration that reports indicators into a national DHIS2 without getting the mapping wrong.”"
sidebar:
  order: 0
  label: "How to use this guide"
---

This guide takes you from “I have never used DHIS2” to “I can design an integration that reports indicators into a national DHIS2 without getting the mapping wrong.” It assumes you know a little programming and how a web API works. It assumes nothing about DHIS2, health information systems, FHIR or CQL.

By the end you will be able to:

- Explain what DHIS2 is, who runs it and how a country instance is organised.
- Find your way around the org unit hierarchy, data elements, data sets and periods.
- Read and build the **category model**: categories, category combos, category option combos and attribute option combos. This is the part integrations most often get wrong, so it gets two parts.
- Understand how indicators, program indicators and validation rules are defined and calculated.
- Send aggregate data with the `dataValueSets` API, read the import summary, and fix what it reports.
- Understand tracker data, analytics and DHIS2's data-quality tools well enough to work with the people who run them.
- Connect DHIS2 to FHIR: org units and FHIR `Location`, data sets and `Questionnaire`, aggregate data and `MeasureReport`, and WHO SMART Guidelines indicators.
- Design an integration, write its mapping specification, and run it end to end: compute a measles immunisation indicator from FHIR records and post it to a real DHIS2.
- Configure a reporting programme on an empty DHIS2 from one metadata file, then enter, check and analyse its first month of data.

## How the guide is organised

[Part 1](./what-is-dhis2/) explains what DHIS2 is and where it fits. [Part 2](./talking-to-dhis2/) sets you up with the API, which every later part uses. Parts [3](./org-units/) to [7](./indicators/) cover the **aggregate data model**: org units, data elements, data sets, periods, the category model and indicators. [Part 8](./aggregate-data-exchange/) is about sending data in. Parts [9](./tracker-basics/) to [11](./data-quality/) cover tracker, analytics and data quality. [Part 12](./dhis2-and-fhir/) connects DHIS2 to FHIR and WHO standards. [Part 13](./designing-an-integration/) turns everything into a design method, [Part 14](./capstone/) is the capstone project, and [Part 15](./setting-up-from-scratch/) configures DHIS2 itself, on an empty instance of your own.

If you only have an afternoon, read Parts [1](./what-is-dhis2/), [2](./talking-to-dhis2/), [5](./category-model/), [6](./category-model-in-practice/) and [8](./aggregate-data-exchange/), then do the capstone in [Part 14](./capstone/). [Part 8](./aggregate-data-exchange/) is where data value sets, dry runs and import summaries are explained, and the capstone uses all three.

## The running example

DHIS2 publishes a demo database based on Sierra Leone. This guide uses it throughout, so you can run every request yourself. The facility you will see most is **Ngelehun CHC**, a community health centre in Badjia chiefdom, Bo district. Our main data element is **Measles doses given**, and our main indicator is **Measles Coverage <1y**. By [Part 14](./capstone/) you will compute that indicator's input from FHIR records and send it to your own copy of the demo.

The demo is shared and public. Anyone with the demo login can change it, and it is reset from time to time, so the numbers you see may differ a little from the ones printed here. It is for reading and dry runs only: this guide never writes to it. Everything that stores data runs on your own copy of the demo ([below](#a-copy-of-the-demo-on-your-computer)).

## Setting up

:::tip[Nothing to install]
Every example in this guide runs in the [workbench](../run-the-examples/), which has all the tools already: on your computer with Docker, or in your browser with GitHub Codespaces. Parts [1](./what-is-dhis2/) to [14](./capstone/) read from the public demo, so the tools alone are enough: `docker compose up -d` in the repository's `workbench` folder. Add a DHIS2 of your own only when you need one, because each needs about 4 GB of memory or more: the copy of the demo below, for writing and for when the demo's analytics are down, or `docker compose --profile dhis2 up -d`, the empty DHIS2 for [Part 15](./setting-up-from-scratch/), at `localhost:8080`. Run only one of them at a time; both use port 8080. The copy of the demo needs Docker on your own computer: the guide's codespace starts only the empty DHIS2 of [Part 15](./setting-up-from-scratch/), so in Codespaces you can read and dry-run against the public demo but not do the writes in [Part 8](./aggregate-data-exchange/) and [Part 14](./capstone/).
:::

You need `curl`, and `python3` for pretty-printing JSON. Any recent version will do. The capstone in [Part 14](./capstone/) needs Python 3.11 or later, and Node.js 22 or later for its CQL version. [Part 15](./setting-up-from-scratch/) also needs Docker, to run an empty DHIS2 on your computer.

The demo's address changes when a new DHIS2 version comes out. The short address `https://play.dhis2.org/demo` always redirects to the current stable version, so start by asking where it points:

```bash
curl -sI https://play.dhis2.org/demo/ | grep -i '^location'
```

```
location: https://play.im.dhis2.org/stable-2-43-3/
```

Use that address, without the trailing slash, as your base URL. The demo login is published on its front page: user `admin`, password `district`.

```bash
export DHIS2=https://play.im.dhis2.org/stable-2-43-3
export AUTH=admin:district
curl -s -u $AUTH "$DHIS2/api/system/info?fields=version,revision,buildTime" | python3 -m json.tool
```

```json
{
    "version": "2.43.3",
    "revision": "541f865",
    "buildTime": "2026-12-04T21:39:36.000"
}
```

:::caution
Do not use the short `play.dhis2.org/demo` address in scripts that send data. It answers with a redirect, and when `curl -L` follows a redirect it turns a `POST` into a `GET`. Your data would silently go nowhere. Always resolve the real address first, as above.
:::

### A copy of the demo on your computer

The public demo is shared by everyone, rebuilt now and then, and its analytics are sometimes not ready: requests to `/api/analytics` come back with no rows. The workbench can run your own copy of the same Sierra Leone 2.43.3 database instead. Use it when the demo's analytics answer with nothing, when you are offline, or when you want to try something that writes data: the public demo is for reading and dry runs only, and this guide never writes to it.

It costs more than the demo: a download of about 86 MB, about 9 GB of disk once its analytics tables are built, and 6 to 8 GB of memory while it runs. In the `workbench` folder:

```bash
docker compose --profile dhis2-demo up -d
docker compose exec tools bash
python3 examples/dhis2/demo/prepare.py      # once: waits for DHIS2, then builds its analytics tables
export DHIS2=http://localhost:8080
export AUTH=admin:district
```

The first start downloads and restores the database, which takes a few minutes; `prepare.py` then builds the analytics tables, which can take 10 minutes or more on a small machine such as a laptop with two cores and 8 GB of memory (tested December 2026), and does nothing on later runs. DHIS2 answers before the tables are ready: metadata reads and dry runs already work, while analytics requests return no rows. So you can work through Parts [2](./talking-to-dhis2/) to [6](./category-model-in-practice/), which use no analytics, in a second terminal while `prepare.py` runs. Once it has finished, everything in Parts [2](./talking-to-dhis2/) to [14](./capstone/) works against `localhost:8080` and gives the answers the pages show. The `dhis2` profile (an empty DHIS2, for [Part 15](./setting-up-from-scratch/)) uses the same port, so run one or the other: `docker compose --profile dhis2-demo down` stops this one, and `down -v` also deletes its data. CI runs the guide's read requests against this copy on every change (`examples/dhis2/demo/check_pages.py`).

The `admin` account is a **superuser** on the demo. Real national instances never give integrations that much power, and some checks behave differently for superusers. The guide points this out where it matters.

## Conventions

- **Version.** Everything here was checked against **DHIS2 2.43.3** in December 2026, reads and dry runs on the public demo and writes on a copy of it, and against the 2.43 documentation. DHIS2 calls this release both “2.43” and “v43”. Where 2.43 behaves differently from the documentation, or from 2.41 and 2.42, the guide says so.
- **Examples.** Requests are `curl` commands against `$DHIS2`. Responses are real, trimmed to the parts that matter. The capstone adds Python and CQL.
- **Identifiers.** DHIS2 identifies everything with an 11-character **UID**, such as `DiszpKrYNg8` for Ngelehun CHC. You will learn to read them in [Part 2](./talking-to-dhis2/).
- **FHIR and CQL.** This guide explains the FHIR and CQL it uses, in place, and links to the [FHIR guide](../fhir/) and the [CQL guide](../cql/) for the full story. You do not need to read them first.
- **Sources.** Every page ends with the sources it relies on. The [sources page](./sources/) collects them all.

A word of encouragement: DHIS2 looks huge at first. It has hundreds of API endpoints and dozens of apps. An integration that reports aggregate data needs a small, well-understood core, and this guide focuses on that core. The core has one genuinely tricky idea, the category model, and you will have it mastered by [Part 6](./category-model-in-practice/).

## Where this guide fits

This guide is part of the “New to all of it”, “Public health programmes” and “Health information exchange” [learning paths](../#learning-paths) on the home page. In “New to all of it” it comes after the [DICOM guide](../dicom/) and before the [WHO SMART Guidelines guide](../smart/).

## Sources

- DHIS2 demo instances and login details: [play.dhis2.org](https://play.dhis2.org).
- DHIS2 2.43 Web API documentation, *Overview* and *Data*: [docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html).
- DHIS2 release notes for 2.43: [github.com/dhis2/dhis2-releases](https://github.com/dhis2/dhis2-releases/tree/master/releases/2.43).

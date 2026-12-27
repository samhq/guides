---
title: "Sources"
description: "The documentation, standards and live checks this guide was written and tested against, in December 2026."
sidebar:
  order: 23
  label: "Sources"
---

## Versions used

| Tool or standard | Version |
|---|---|
| DHIS2 | 2.43.3 (revision 541f865, built 4 December 2026): the public demo, the workbench's copy of the demo, and an empty instance (`dhis2/core:2.43.3`) |
| Database for local instances | PostgreSQL 16 with PostGIS 3, the site's own image `ghcr.io/samhq/guides-postgis:16-3` |
| WHO Immunizations IG | 1.0.0 |
| IHE mADX | 3.0.0 |
| FHIR | R4 (4.0.1) |

DHIS2 announces patches in a short form, such as “v43.1”, with Docker images tagged the same way (`dhis2/core:43.1`), while `/api/system/info` and the demo's address use the long form, `2.43.1`. They name the same release.

## Test runs

Every read request in Parts [2](../talking-to-dhis2/) to [13](../designing-an-integration/) was first run against the public demo between 17 and 19 December 2026, and is checked in CI on every change against a copy of the same database (`examples/dhis2/demo/check_pages.py`), with the dry runs in `examples/dhis2/dryruns/`. Writes ran only on DHIS2s of our own: the copy of the demo ([Part 8](../aggregate-data-exchange/)'s writes in `examples/dhis2/demo/part8_on_copy.py` and the capstone's in `capstone_on_copy.py`, both run in CI), and the empty instance of [Part 15](../setting-up-from-scratch/) (`setup.py` and `integration_user.py`, 22 and 24 December 2026, and rerun on 26 December 2026). The answers to every “Things to try” were checked on 24 December 2026, and the ones changed since on 26 December 2026.

## Sources

Checked in December 2026.

### DHIS2

- DHIS2 demo instances and login details: [play.dhis2.org](https://play.dhis2.org).
- Developer documentation for 2.43, “Using the API”: [introduction](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html), [metadata](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html), [data](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data.html), [data validation](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-validation.html), [data exchange](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-exchange.html), [tracker](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/tracker.html), [analytics](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/analytics.html), [maintenance](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/maintenance.html). The documentation source (the `dhis2/dhis2-docs` repository, 2.43 branch) was read alongside.
- User guide for 2.43, [configuring the system: metadata](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html).
- DHIS2 source, `ErrorCode.java` at tag `2.43.3` and on branch `2.42`, for the error codes and the version differences in [Part 8](../aggregate-data-exchange/#error-codes-you-will-meet).
- [DHIS2 2.43 release notes](https://github.com/dhis2/dhis2-releases/tree/master/releases/2.43), and the 2.42 notes for the removal of the old tracker endpoints.
- Implementation guides: [data quality principles](https://docs.dhis2.org/en/implement/data-quality/principles.html), [EPI aggregate system design](https://docs.dhis2.org/en/implement/health/immunization/expanded-programme-on-immunization-epi-aggregate/design.html).
- [WHO Data Quality Tool: usage and interpretation](https://docs.dhis2.org/en/use/optional-apps/who-data-quality-tool/usage-and-interpretation.html).
- [DHIS2 and FHIR](https://dhis2.org/integration/fhir/), [DHIS2 integration](https://dhis2.org/integration/), the [DHIS2 developer blog](https://developers.dhis2.org/blog/2024/05/standing-up-a-fhir-gateway-for-dhis2-from-an-ig), the [example FHIR IG](https://johanghole.github.io/alldevs-demo-ig) and the [DHIS2 FHIR Adapter wiki](https://github.com/dhis2/dhis2-fhir-adapter/wiki).
- [About DHIS2](https://dhis2.org/about/).
- Running DHIS2 ([Part 15](../setting-up-from-scratch/)): [the `dhis.conf` reference](https://docs.dhis2.org/en/manage/reference/dhisconf.html), [DHIS2 in Docker](https://developers.dhis2.org/docs/tutorials/dhis2-docker), the `dhis2/core` image on Docker Hub, and the official `postgres` image, from which the site builds its PostGIS image (the usual `postgis/postgis` image is published for Intel only).
- Metadata package installation guides, such as the [hypertension registry](https://docs.dhis2.org/en/implement/health/non-communicable-diseases/hypertension-control/installation.html) and [TB HMIS](https://docs.dhis2.org/en/implement/health/tuberculosis/tb-hmis/installation.html) packages.

### Standards and WHO

- [IHE QRPH Mobile Aggregate Data Exchange (mADX) 3.0.0](https://profiles.ihe.net/QRPH/mADX).
- [WHO SMART Guidelines Immunizations IG 1.0.0, Measure IMMZ.IND.12](https://smart.who.int/immunizations/Measure-IMMZIND12.html), with its CQL; the continuous build at build.fhir.org shows later changes.
- [WHO Data Quality Assurance toolkit](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa).
- [HL7 FHIR R4](https://hl7.org/fhir/R4/): Immunization, Encounter, Location, Measure, MeasureReport, Questionnaire.
- [CDC CVX vaccine codes](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx), and HL7 Terminology's [CVX metadata record](https://terminology.hl7.org/ECS_MR-CVX.html) on what CDC's status means.
- WHO Regional Office for Africa, [Integrated Disease Surveillance and Response technical guidelines](https://www.afro.who.int/publications/integrated-disease-surveillance-and-response-technical-guidelines-booklet-one), for IDSR ([Part 2](../talking-to-dhis2/) and the glossary).
- WHO, [Long-lasting insecticidal nets (LLINs)](https://www.who.int/teams/immunization-vaccines-and-biologicals/essential-programme-on-immunization/integration/linking-with-other-health-interventions/long-lasting-insecticidal-nets-(llins)), for LLITN ([Part 7](../indicators/) and the glossary).

### Code

- [examples/dhis2](https://github.com/samhq/guides/tree/main/examples/dhis2) in this site's repository: `cocmap.py`, `periods.py` (the answer to the writing exercise in [Part 4](../data-elements-data-sets-and-periods/#things-to-try)), the capstone, with offline tests that run in CI (`verify.py` and `test_send.py`), `dryruns/` and `demo/`, run in CI against a copy of the demo, and `setup/`, run in CI against an empty DHIS2 2.43.3.
- The CQL examples use the tooling listed in the [CQL guide's sources](../../cql/sources/).

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| DHIS2 software | 3-clause BSD licence | Free to install, use and modify |
| WHO and DHIS2 metadata packages | Copyright University of Oslo, under CC BY 4.0 | Reuse and adapt with attribution |
| DHIS2 play demo servers | Public, with a published login; reset regularly, according to the DHIS2 community; no licence stated for the demo database | For learning only. Anything you enter is visible to anyone; never enter real data or depend on it staying |
| Sierra Leone demo database file (`databases.dhis2.org`), restored by the workbench's copy of the demo | Published by DHIS2 as a demo database for the play servers; no licence stated | Demo data for learning and testing; it grants no licence, so do not build on it beyond that |
| `dhis2/core` container image (Docker Hub) | DHIS2 under the 3-clause BSD licence; the image also contains the server and libraries DHIS2 runs on, under their own licences | Free to run, including in CI |
| PostgreSQL with PostGIS (the site's image `ghcr.io/samhq/guides-postgis`, built from the official `postgres` image) | PostgreSQL under the PostgreSQL Licence, similar to BSD or MIT; PostGIS under the GNU GPL, version 2 or later | Free to run; if you distribute a changed PostGIS, the GPL's conditions apply |
| CQL reference tooling (cqframework): the translator `@cqframework/cql`, `cql-execution`, `cql-exec-fhir`, installed by `npm ci` for the capstone | Apache 2.0 | Use, modify and embed freely, keeping the licence and notices |
| IHE profiles, such as mADX | Copyright IHE International. IHE grants a royalty-free licence to reproduce and distribute its profiles; newer profiles published on GitHub are marked CC BY 4.0, while the mADX supplement carries only IHE's copyright notice | Copy and implement; ask IHE before adapting the text |
| WHO SMART Guidelines (DAKs and implementation guides) | The immunizations IG: WHO content under CC BY-NC-SA 3.0 IGO and repository software under 3-clause BSD. WHO's repositories are not consistent (SMART Base states CC BY 3.0 IGO; package metadata says CC0) | Non-commercial reuse and adaptation with attribution, under the same licence; commercial use needs WHO's permission. Check each repository's licence and, when in doubt, follow the stricter. See the [SMART Guidelines guide, Part 2](../../smart/the-five-layers/#licences) |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| Clinical Quality Language specification (HL7) | Copyright HL7, all rights reserved; use governed by HL7's intellectual property policy | Read and implement it; quote only short attributed passages, and do not republish parts without HL7's written permission |
| CVX (CDC) | Public domain | Free to use |

Where these terms come from:

- DHIS2, *About* ([dhis2.org](https://dhis2.org/about/)).
- DHIS2, *Metadata Package License* ([dhis2.org](https://dhis2.org/?p=6045)).
- DHIS2, *Demo* ([dhis2.org/demo](https://dhis2.org/demo/)); DHIS2 Community of Practice, on the nightly reset ([community.dhis2.org](https://community.dhis2.org/t/using-dhis2-demo-server/37006)).
- IHE General Introduction, *Copyright licenses* ([profiles.ihe.net](https://profiles.ihe.net/GeneralIntro/ch-9.html)); IHE, *IHE.github.io* README ([github.com/IHE](https://github.com/IHE/IHE.github.io)); IHE QRPH mADX supplement ([ihe.net](https://www.ihe.net/uploadedFiles/Documents/QRPH/IHE_QRPH_Suppl_mADX.pdf)).
- WHO immunizations IG repository, `LICENSE.md` ([github.com](https://github.com/WorldHealthOrganization/smart-immunizations)); WHO SMART Base repository, `LICENSE.md` ([github.com](https://github.com/WorldHealthOrganization/smart-base)).
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)).
- HL7, *Clinical Quality Language Specification*, licence page ([cql.hl7.org](https://cql.hl7.org/license.html)).
- NLM, *CVX source information*: restriction level 0, public domain ([nlm.nih.gov](https://www.nlm.nih.gov/research/umls/rxnorm/sourcereleasedocs/cvx.html)).
- DHIS2, *DHIS 2 Databases* ([databases.dhis2.org](https://databases.dhis2.org/)): demo database files for DHIS2's play servers, with no licence stated.
- PostgreSQL, *Licence* ([postgresql.org](https://www.postgresql.org/about/licence/)); PostGIS, `LICENSE.TXT` ([github.com/postgis](https://github.com/postgis/postgis/blob/master/LICENSE.TXT)).
- The `license` field of each package in `examples/cql/node_modules` after `npm ci` (`@cqframework/cql` 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0: Apache-2.0).

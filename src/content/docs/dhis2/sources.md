---
title: "Sources"
description: "The documentation, standards and live checks this guide was written and tested against, in December 2026."
sidebar:
  order: 23
  label: "Sources"
---

Checked in December 2026. Every API call and response in the guide was run against the public demo, **DHIS2 2.43.3** (revision 541f865, built 4 December 2026) at `play.im.dhis2.org/stable-2-43-3`, between 17 and 19 December 2026. Values written during testing were deleted afterwards.

## DHIS2

- Developer documentation for 2.43, “Using the API”: [introduction](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html), [metadata](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/metadata.html), [data](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data.html), [data validation](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-validation.html), [data exchange](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data-exchange.html), [tracker](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/tracker.html), [analytics](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/analytics.html), [maintenance](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/maintenance.html). The documentation source (the `dhis2/dhis2-docs` repository, 2.43 branch) was read alongside.
- User guide for 2.43, [configuring the system: metadata](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html).
- [DHIS2 2.43 release notes](https://github.com/dhis2/dhis2-releases/tree/master/releases/2.43), and the 2.42 notes for the removal of the old tracker endpoints.
- Implementation guides: [data quality principles](https://docs.dhis2.org/en/implement/data-quality/principles.html), [EPI aggregate system design](https://docs.dhis2.org/en/implement/health/immunization/expanded-programme-on-immunization-epi-aggregate/design.html).
- [WHO Data Quality Tool: usage and interpretation](https://docs.dhis2.org/en/use/optional-apps/who-data-quality-tool/usage-and-interpretation.html).
- [DHIS2 and FHIR](https://dhis2.org/integration/fhir/), [DHIS2 integration](https://dhis2.org/integration/), the [DHIS2 developer blog](https://developers.dhis2.org/blog/2024/05/standing-up-a-fhir-gateway-for-dhis2-from-an-ig), the [example FHIR IG](https://johanghole.github.io/alldevs-demo-ig) and the [DHIS2 FHIR Adapter wiki](https://github.com/dhis2/dhis2-fhir-adapter/wiki).
- [About DHIS2](https://dhis2.org/about/).

## Standards and WHO

- [IHE QRPH Mobile Aggregate Data Exchange (mADX) 3.0.0](https://profiles.ihe.net/QRPH/mADX).
- [WHO SMART Guidelines immunization IG, Measure IMMZ.IND.12](https://build.fhir.org/ig/WorldHealthOrganization/smart-immunizations/Measure-IMMZIND12.html), version 0.2.0 draft.
- [WHO Data Quality Assurance toolkit](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa).
- [HL7 FHIR R4](https://hl7.org/fhir/R4/): Immunization, Encounter, Location, Measure, MeasureReport, Questionnaire.
- [CDC CVX vaccine codes](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx).

## Code

- [examples/dhis2](https://github.com/samhq/guides/tree/main/examples/dhis2) in this site's repository: `cocmap.py` and the capstone, with an offline test that runs in CI.
- The CQL examples use the tooling listed in the [CQL guide's sources](../../cql/sources/).

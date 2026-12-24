---
title: "Where to learn more"
description: "Where to go after this guide: DHIS2 documentation, the Academy, the community, WHO resources and the standards behind Part 12."
sidebar:
  order: 22
  label: "Where to learn more"
---

- **DHIS2 documentation:** [docs.dhis2.org](https://docs.dhis2.org). The developer guide's “Using the API” section, for your version, is the reference for every call in this guide. The user guides explain what the apps do, and the implementation guides cover design, data quality and the WHO metadata packages.
- **Release notes and upgrade notes:** [github.com/dhis2/dhis2-releases](https://github.com/dhis2/dhis2-releases). Read them for every version between your test instance and production; API behaviour does change, as the 2.43 import counts show.
- **The demo databases:** [play.dhis2.org](https://play.dhis2.org) redirects to the current stable demo, and lists older versions too.
- **DHIS2 Academy:** free self-paced courses at [academy.dhis2.org](https://academy.dhis2.org). The Fundamentals series (Introduction to DHIS2, then aggregate data capture and validation, analysis and customisation) is the natural next step, and live Academies follow on from it.
- **Community of Practice:** [community.dhis2.org](https://community.dhis2.org), where the core team, HISP groups and implementers answer questions. Search before asking; most integration questions have been asked before.
- **Developer portal:** [developers.dhis2.org](https://developers.dhis2.org), with documentation for app developers and a blog that includes integration walk-throughs.
- **Integration and FHIR:** the DHIS2 [integration](https://dhis2.org/integration/) and [FHIR](https://dhis2.org/integration/fhir/) pages and the Integration Toolkit linked from them.
- **WHO data quality:** the [WHO Data Quality Assurance toolkit](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa) and the WHO Data Quality Tool documentation on docs.dhis2.org.
- **Standards from Part 12:** [IHE mADX](https://profiles.ihe.net/QRPH/mADX), the WHO [SMART Guidelines immunization IG](https://build.fhir.org/ig/WorldHealthOrganization/smart-immunizations/), and on this site the [FHIR guide](../../fhir/) and the [CQL guide](../../cql/).
- **On this site:**
  - The [FHIR guide](../../fhir/) for the records your integration reads.
  - The [CQL guide](../../cql/) for writing indicator logic over those records.
  - The [clinical terminologies guide](../../terminology/) for the codes behind data elements and option sets.
  - The [CDS Hooks guide](../../cds-hooks/) for decision support at the point of care, the other half of a programme's digital tools.
  - The [HIE guide](../../hie/) for the exchange that collects records from facilities and feeds national reporting.
  - The [DICOM guide](../../dicom/) for imaging, which reaches DHIS2 only as counts.
  - The [WHO SMART Guidelines guide](../../smart/) for indicators defined in WHO's digital guidelines.
  - The [analytics and privacy guide](../../analytics/) for computing indicators from records, checking their quality and publishing them without exposing patients.

A suggested path after this guide: pick a real data set from your country's HMIS (or a WHO metadata package installed on a test instance), write the mapping table for one programme's numbers, and run the capstone's preflight against it. The questions you cannot answer from metadata are the ones to take to the HMIS team.

---
title: "Where to learn more"
description: "A suggested path after this guide: rebuild the Part 15(../worked-example/) measure from scratch in the Playground or VS Code, without looking. Then add a denominator exclusion and a stratifier."
sidebar:
  order: 23
  label: "Where to learn more"
---

- **The specification:** [cql.hl7.org](https://cql.hl7.org). Read the Author’s Guide (chapter 2) next, and keep Appendix B, the operator reference, open while you write.
- **Using CQL with FHIR IG:** [hl7.org/fhir/uv/cql](https://hl7.org/fhir/uv/cql/), with the conventions for CQL over FHIR, FHIRHelpers and FHIRCommon.
- **CQL Playground:** [cqframework.org/clinical\_quality\_language/playground](https://www.cqframework.org/clinical_quality_language/playground/), for trying expressions in the browser.
- **Reference tooling:** [github.com/cqframework/clinical\_quality\_language](https://github.com/cqframework/clinical_quality_language), including the engine documentation in `engine/*.md`.
- **CQL Formatting and Usage Wiki:** [github.com/cqframework/CQL-Formatting-and-Usage-Wiki](https://github.com/cqframework/CQL-Formatting-and-Usage-Wiki/wiki), with a getting-started page and the “Cooking with CQL” session examples.
- **eCQI Resource Center CQL tools page:** [ecqi.healthit.gov/cql/tools-resources](https://ecqi.healthit.gov/cql/tools-resources).
- **Conformance tests:** [github.com/cqframework/cql-tests](https://github.com/cqframework/cql-tests).
- **Community:** the `#cql` stream on [chat.fhir.org](https://chat.fhir.org), where the spec authors and tool maintainers answer questions.
- **On this site:**
  - The [FHIR guide](../../fhir/) for the data CQL reads.
  - The [clinical terminologies guide](../../terminology/) for the value sets it tests against.
  - The [CDS Hooks guide](../../cds-hooks/) for running CQL rules behind a decision support service.
  - The [HIE guide](../../hie/) for the shared record that population logic can run over.
  - The [DICOM guide](../../dicom/) for imaging, which CQL rarely touches directly but whose results end up as FHIR Observations.
  - The [DHIS2 guide](../../dhis2/) for CQL indicators reported to a national HMIS.
  - The [WHO SMART Guidelines guide](../../smart/) for CQL in WHO's digital guidelines.
  - The [analytics and privacy guide](../../analytics/) for computing indicators over whole populations and releasing them safely.

A suggested path after this guide: rebuild the [Part 15](../worked-example/) measure from scratch in the Playground or VS Code, without looking. Then add a denominator exclusion and a stratifier. Then read one published measure, or a WHO SMART Guidelines IG, from top to bottom.

---
title: "Where to learn more"
description: "Where to go after this guide: the specification, the community, courses and tools, and a suggested path of labs, a local server, one small app and one real IG."
sidebar:
  order: 26
  label: "Where to learn more"
---

- **The specification.** [hl7.org/fhir/R4](https://hl7.org/fhir/R4/), and [hl7.org/fhir](https://hl7.org/fhir/) for the current release. Start with the “Getting Started” and “Developer’s Introduction” pages.
- **The community chat.** [chat.fhir.org](https://chat.fhir.org) is where implementers and spec authors answer questions. The #implementers stream is friendly to beginners.
- **FHIR for Research** by MITRE: [mitre.github.io/fhir-for-research](https://mitre.github.io/fhir-for-research/), a clear free course with exercises.
- **HAPI FHIR documentation**: [hapifhir.io](https://hapifhir.io), for the Java library and server.
- **SMART Health IT**: [docs.smarthealthit.org](https://docs.smarthealthit.org), with sandboxes for testing SMART apps.
- **FHIR Shorthand**: [fshschool.org](https://fshschool.org), with tutorials, the SUSHI documentation and an online playground (FSH Online). For publishing, Elliot Silver's [How to Publish a FHIR Implementation Guide](https://build.fhir.org/ig/ElliotSilver/how-to-publish/) walks through a release step by step.
- **HL7 courses and Connectathons**: HL7 runs paid fundamentals courses and regular Connectathons; see [hl7.org](https://www.hl7.org).
- **On this site:**
  - The [CQL guide](../../cql/) for logic over FHIR data.
  - The [clinical terminologies guide](../../terminology/) for the code systems and value sets.
  - The [CDS Hooks guide](../../cds-hooks/) for decision support delivered into an EHR, with FHIR data and SMART tokens.
  - The [HIE guide](../../hie/) for FHIR servers as a client registry, facility registry and shared record across organisations.
  - The [DICOM guide](../../dicom/) for medical images and how ImagingStudy links them to the record.
  - The [DHIS2 guide](../../dhis2/), whose [Part 12](../../dhis2/dhis2-and-fhir/) shows where FHIR meets a national HMIS.
  - The [WHO SMART Guidelines guide](../../smart/) for guidelines published as FHIR IGs.
  - The [analytics and privacy guide](../../analytics/) for turning FHIR data into indicators and sharing them safely.

A suggested path after this guide: do every lab, starting with [Part 16](../labs-curl/), load Synthea data into a local server, then build one small app end to end. A patient list with a lab-results chart, using SMART login, is a good first project. After that, read one real IG closely, such as the International Patient Summary, and extend the example IG from [Part 12](../writing-an-ig/) with a profile of your own.

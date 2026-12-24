---
title: "Where to learn more"
description: "Where to go after this guide: WHO's SMART Guidelines pages and IGs, the starter kit, the HL7 specifications SMART IGs build on, engines to try, and the community."
sidebar:
  order: 22
  label: "Where to learn more"
---

- **WHO SMART Guidelines:** the [overview on who.int](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines), and [smart.who.int](https://smart.who.int/), which lists every published DAK and IG. Pick a second guideline you care about and read its DAK and IG with Parts 4 to 9 beside you; the second one goes much faster. Prefer one with a released IG, such as HIV: some, antenatal care among them, have only a continuous build so far ([Part 2](../the-five-layers/#which-who-igs-are-released)).
- **A second IG to read:** the [HIV IG](https://smart.who.int/hiv/), released as 1.0.0 in July 2025. Reading it after immunizations shows which patterns are SMART-wide and which belong to one programme. [Part 2](../the-five-layers/#which-who-igs-are-released) lists which other IGs are released.
- **The DAK documents:** each DAK is a WHO publication with its spreadsheets as web annexes, on the WHO publications site and IRIS, WHO's repository. The immunizations DAK is [here](https://www.who.int/publications/i/item/9789240099456).
- **SMART Base:** [smart.who.int/base](https://smart.who.int/base/), for the shared definitions every SMART IG uses, including the structure of a DAK.
- **The starter kit:** [smart.who.int/ig-starter-kit](https://smart.who.int/ig-starter-kit/), the SOPs for authors. Read it before you change or adapt an IG, and read its versioning and L4 pages before you claim compliance.
- **The source repositories:** [github.com/WorldHealthOrganization](https://github.com/WorldHealthOrganization), where every SMART IG is developed in the open. Issues and pull requests show what is changing and why, and are the place to report a problem in the content.
- **HL7 specifications** that SMART IGs build on: [Clinical Practice Guidelines](https://hl7.org/fhir/uv/cpg/) (CPG), [Structured Data Capture](https://hl7.org/fhir/uv/sdc/) (SDC), [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/), [Canonical Resource Management Infrastructure](https://hl7.org/fhir/uv/crmi/) (CRMI), and the [clinical reasoning module](https://hl7.org/fhir/R4/clinicalreasoning-module.html) of FHIR R4.
- **Engines to try:** the [HAPI FHIR](https://hapifhir.io/) server with clinical reasoning enabled (as in Part 13); the [Android FHIR SDK](https://github.com/google/android-fhir) and its workflow library for offline apps; [OpenSRP](https://opensrp.io/); the [Firely CQL SDK](https://github.com/FirelyTeam/firely-cql-sdk) for .NET; and [matchbox](https://github.com/ahdis/matchbox) for StructureMaps and validation.
- **Authoring tools:** [FSH School](https://fshschool.org/) for FHIR Shorthand and SUSHI, and the [IG Publisher documentation](https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation).
- **Community:** WHO runs a SMART Guidelines Community of Practice, with regular calls; the starter kit's [community page](https://smart.who.int/ig-starter-kit/cop.html) says how to join. Questions go to the SMART Guidelines channel on the [chat.fhir.org](https://chat.fhir.org/) Zulip, whose current name is on that community page (the `cql` and `implementers` channels help too), or to SMART@who.int. HL7's Clinical Decision Support work group maintains CPG.
- **On this site:**
  - The [FHIR guide](../../fhir/) for the data model.
  - The [CQL guide](../../cql/) for the logic.
  - The [clinical terminologies guide](../../terminology/) for the code systems behind the value sets.
  - The [CDS Hooks guide](../../cds-hooks/) for delivering decision support like WHO's into a clinician's workflow.
  - The [HIE guide](../../hie/) for the exchange whose shared record a guideline's logic can read.
  - The [DICOM guide](../../dicom/) for imaging, outside the scope of the current guidelines.
  - The [DHIS2 guide](../../dhis2/) for where indicators end up.
  - The [analytics and privacy guide](../../analytics/) for computing indicators over populations and publishing them safely.

A suggested path after this guide: choose one decision table from a DAK your country uses, write three test patients for it from the table's rows, and run them through the capstone's `apply.mjs` (save each as a `tests-….json` bundle in `who/tests/` and pass the table's PlanDefinition id) or a HAPI server. Then change one input to a code from your national system and see whether the logic still recognises it. That one exercise tells you most of what an adaptation project will need.

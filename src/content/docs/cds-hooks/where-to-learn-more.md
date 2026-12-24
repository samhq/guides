---
title: "Where to learn more"
description: "Where to go after this guide: the CDS Hooks specification and hook library, the sandbox and other tools, the clinical reasoning specifications, real-world uses, the research on decision support, and the community."
sidebar:
  order: 20
  label: "Where to learn more"
---

- **The specification:** [cds-hooks.hl7.org](https://cds-hooks.hl7.org/), the current published release (2.0.1), and its [change history](https://cds-hooks.hl7.org/changes.html). The [continuous build](https://build.fhir.org/ig/HL7/cds-hooks/) shows release 3.0 as it is balloted, with its list of changes. Read the specification's sections on prefetch and security once more after this guide: they will make more sense now.
- **The hooks:** the [CDS Hooks Library](https://cds-hooks.hl7.org/hooks/STU1/), with each hook's definition, context and maturity. Its [continuous build](https://build.fhir.org/ig/HL7/cds-hooks-library/) shows hooks in progress.
- **The sandbox:** [sandbox.cds-hooks.org](https://sandbox.cds-hooks.org) and its [source](https://github.com/cds-hooks/sandbox), and the project's other repositories at [github.com/cds-hooks](https://github.com/cds-hooks), including example services.
- **Clinical reasoning:** the [clinical reasoning module](https://hl7.org/fhir/R4/clinicalreasoning-module.html) of FHIR R4, [Clinical Practice Guidelines](https://hl7.org/fhir/uv/cpg/) (CPG), [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/), and HAPI FHIR's [clinical reasoning documentation](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/overview.html).
- **SMART App Launch:** the [specification](https://hl7.org/fhir/smart-app-launch/), for the apps a card's link opens and for the scopes in `fhirAuthorization`. [FHIR Part 21](../../fhir/smart-app-launch/) builds such an app.
- **Real-world uses:** the HL7 Da Vinci [Coverage Requirements Discovery](https://hl7.org/fhir/us/davinci-crd/) implementation guide, for CDS Hooks at scale in prior authorisation; and the CDC's [opioid prescribing guideline as computable content](https://fhir.org/guides/cdc/opioid-cds/), with CQL, PlanDefinitions and CDS Hooks.
- **Designing decision support:** Osheroff and colleagues' *Improving Outcomes with Clinical Decision Support: An Implementer's Guide* (HIMSS, 2nd edition 2012), the source of the five rights; Bates and colleagues, *Ten commandments for effective clinical decision support* (J Am Med Inform Assoc 2003); and the research on alert overriding in [Sources](../sources/#decision-support-research).
- **Regulation:** the US FDA's guidance on [clinical decision support software](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software), revised January 2026; and, in Europe, the Medical Device Coordination Group's guidance on qualifying and classifying software.
- **Community:** the `#cds hooks` stream on the [chat.fhir.org](https://chat.fhir.org/) Zulip, where the specification's authors and implementers answer questions; HL7's Clinical Decision Support work group, which maintains the specification and the hook library; and HL7 FHIR connectathons, which usually have a CDS Hooks track.
- **On this site:**
  - The [FHIR guide](../../fhir/) for the data and its API.
  - The [CQL guide](../../cql/) for writing and testing logic.
  - The [clinical terminologies guide](../../terminology/) for the codes and value sets rules depend on.
  - The [HIE guide](../../hie/) for the shared record and consent rules a service may sit behind.
  - The [DICOM guide](../../dicom/) for imaging results a rule might act on.
  - The [DHIS2 guide](../../dhis2/) for national reporting, where the counts behind a rule's targets end up.
  - The [WHO SMART Guidelines guide](../../smart/) for guidelines published as computable content.
  - The [analytics and privacy guide](../../analytics/) for measuring outcomes and protecting data.

A suggested next step: take a rule your own clinic cares about, write it down in words with a clinician, write its tests from the words ([Part 14](../testing-a-service/)), and only then write its CQL and its card. Run it over a month of de-identified data and count how often it would fire before anyone sees a card.

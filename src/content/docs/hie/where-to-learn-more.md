---
title: "Where to learn more"
description: "Where to go after this guide: the OpenHIE architecture, OpenHIM, IHE's identity, facility and document profiles, client registries, record linkage books and tools, FHIR workflow, subscriptions and consent, and the community."
sidebar:
  order: 21
  label: "Where to learn more"
---

- **The architecture:** the [OpenHIE Architecture Specification](https://guides.ohie.org/arch-spec/), with its components, workflows and the standards for each, and the [OpenHIE community](https://ohie.org/), with its communities of practice for each component and its [forum](https://discourse.ohie.org/).
- **OpenHIM:** the [OpenHIM documentation](https://openhim.org/docs/introduction/about), including [mediators](https://openhim.org/docs/configuration/mediators), [channels](https://openhim.org/docs/configuration/channels) and the [API](https://openhim.org/docs/api/introduction/welcome); the source of [OpenHIM core](https://github.com/jembi/openhim-core-js) and [its console](https://github.com/jembi/openhim-console), both MPL-2.0.
- **IHE profiles** for exchanges, free to read at [profiles.ihe.net](https://profiles.ihe.net/ITI/): [PIXm](https://profiles.ihe.net/ITI/PIXm/), [PDQm](https://profiles.ihe.net/ITI/PDQm/), [PMIR](https://profiles.ihe.net/ITI/PMIR/), [mCSD](https://profiles.ihe.net/ITI/mCSD/), [MHD](https://profiles.ihe.net/ITI/MHD/), [BALP](https://profiles.ihe.net/ITI/BALP/) and [IUA](https://profiles.ihe.net/ITI/IUA/). IHE's white paper *Health Information Exchange: Enabling Document Sharing Using IHE Profiles* explains XDS, XCA and their relatives. IHE's [Connectathons](https://www.ihe.net/participate/connectathon/) test products against each other.
- **Client registries:** HAPI FHIR's [MDM documentation](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm.html), with the rules file, the operations and the link model; [OpenCR](https://intrahealth.github.io/client-registry/), built on HAPI FHIR, with its own matching and steward interface; [SanteMPI](https://help.santesuite.org/santempi/), from SanteSuite.
- **Record linkage, the theory:** Fellegi and Sunter, "A Theory for Record Linkage", *Journal of the American Statistical Association* 64 (1969), the paper behind Parts 7 and 8. Peter Christen, *Data Matching* (Springer, 2012), the standard book on the whole process, from standardising to evaluation. Herzog, Scheuren and Winkler, *Data Quality and Record Linkage Techniques* (Springer, 2007), with many worked examples from statistical agencies.
- **Record linkage, the tools:** [Splink's documentation](https://moj-analytical-services.github.io/splink/), with tutorials that go well beyond Part 8 (term frequencies, charts, labelled data, Spark); its [user guide](https://moj-analytical-services.github.io/splink/topic_guides/topic_guides_index.html) (record linkage theory, blocking, comparisons, training, evaluation) is a readable introduction to the Fellegi-Sunter model in its own right. Robin Linacre, one of Splink's authors, has written interactive explanations of the model on [his website](https://www.robinlinacre.com/).
- **Names:** transliteration and naming conventions differ by country and community. For South Asian names, national registration and civil-registration agencies' rules for romanisation are worth reading before writing standardisation rules; for any population, a sample of real records reviewed by people who know the names beats any rule written from outside.
- **FHIR for exchanges:** the [workflow](https://hl7.org/fhir/R4/workflow.html) and [workflow management](https://hl7.org/fhir/R4/workflow-management.html) pages for ServiceRequest and Task; [Subscription](https://hl7.org/fhir/R4/subscription.html) in R4 and the [Subscriptions R5 Backport](https://hl7.org/fhir/uv/subscriptions-backport/) implementation guide; [Consent](https://hl7.org/fhir/R4/consent.html) and the [security labels](https://hl7.org/fhir/R4/security-labels.html) page; the [International Patient Summary](https://hl7.org/fhir/uv/ips/). The [FHIR guide](../../fhir/) on this site covers FHIR from the start, including summaries, consent and provenance in Parts 26 and 27.
- **Community:** the IHE and implementers streams on [chat.fhir.org](https://chat.fhir.org/), where profile authors answer questions; OpenHIE's forum; HAPI FHIR's [Google group](https://groups.google.com/g/hapi-fhir).
- **On this site:**
  - The [FHIR guide](../../fhir/) for the records the exchange carries.
  - The [CQL guide](../../cql/) for logic over the shared record.
  - The [clinical terminologies guide](../../terminology/) for the codes inside them.
  - The [CDS Hooks guide](../../cds-hooks/) for decision support that can use the shared record.
  - The [DICOM guide](../../dicom/) for imaging, which exchanges share through the same document registries.
  - The [DHIS2 guide](../../dhis2/) for national reporting fed by the exchange.
  - The [WHO SMART Guidelines guide](../../smart/) for the recommendations an exchange's data can support.
  - The [analytics and privacy guide](../../analytics/) for using exchange data safely.

A suggested next step: take a sample of real, de-identified registrations from your own setting (with permission), run Part 7's linkage on them, and have someone who knows the names review fifty pairs at each score band. The disagreements between the model and the reviewer are the most useful thing you will learn about matching in your population.

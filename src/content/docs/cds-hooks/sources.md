---
title: "Sources"
description: "The specifications, hook definitions, research, tools and test runs this guide was written and checked against, in December 2026, with their versions and licences."
sidebar:
  order: 21
  label: "Sources"
---

Checked in December 2026. Every request, response and log line in the guide comes from running the examples in `examples/cds`, between 21 and 26 December 2026. Every printed output that CI can produce is marked on its page and compared with a fresh run, against the versions below, on every change ([Test runs](#test-runs)); the pages say which few it cannot produce. Dates in the examples' output are relative to the day they were run, so yours will differ.

## Versions used

| What | Version |
|---|---|
| CDS Hooks | **2.0.1** (STU 2 Release 2, 12 March 2025); `3.0.0-ballot` ("R3 Normative Ballot", 15 December 2025) for the 3.0 changes the pages mention |
| CDS Hooks Library | 1.0.1 |
| FHIR | R4 (4.0.1) |
| HAPI FHIR | Docker image `hapiproject/hapi:v9.0.0-1`, with `HAPI_FHIR_CR_ENABLED=true` and the CQL compiler's date range optimisation off ([CQL guide, Part 15](../../cql/worked-example/#known-limits-of-hapi-900)) |
| Node.js | 22 |
| CQL translator and engine | `@cqframework/cql` 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0 (from `examples/cql`) |
| Python | 3.12, with `requests` 2.34.2 and `cryptography` 51.0.1 |
| CDS Hooks sandbox | source at commit `72aaef8` (14 November 2026), read for its token format; not run in CI |

## Specifications

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/): discovery, calling a service, prefetch, responses, feedback, security and safety, and the hook maturity model. Its [change history](https://cds-hooks.hl7.org/changes.html) for releases 1.0 to 2.0.1.
- HL7, [CDS Hooks 3.0.0-ballot](https://cds-hooks.hl7.org/2026Jan/en/changes.html), "R3 Normative Ballot", generated 15 December 2025: its change log, for the 3.0 changes the pages mention; and the specification's [list of published versions](https://cds-hooks.hl7.org/package-list.json), for the dates of 2.0.1 and the ballot; checked 26 December 2026.
- HL7, [CDS Hooks Library 1.0.1](https://cds-hooks.hl7.org/hooks/STU1/): the definitions of [patient-view](https://cds-hooks.hl7.org/hooks/STU1/patient-view.html), [order-select](https://cds-hooks.hl7.org/hooks/STU1/order-select.html), [order-sign](https://cds-hooks.hl7.org/hooks/STU1/order-sign.html) and the other hooks, with their maturity.
- HL7, [FHIR R4](https://hl7.org/fhir/R4/): Observation, MedicationRequest, ServiceRequest, DetectedIssue, Bundle, OperationOutcome; and the [clinical reasoning module](https://hl7.org/fhir/R4/clinicalreasoning-module.html): PlanDefinition, `$apply`, Library, RequestGroup.
- HL7, [Clinical Practice Guidelines 2.0.0](https://hl7.org/fhir/uv/cpg/), for the `cpg-action-condition-result` extension.
- HL7, [SMART App Launch 2.2.0](https://hl7.org/fhir/smart-app-launch/) (STU 2.2), for `smart` links and the scopes in `fhirAuthorization`, checked 27 December 2026.
- IETF: [RFC 7515](https://www.rfc-editor.org/rfc/rfc7515) (JSON Web Signature), [RFC 7517](https://www.rfc-editor.org/rfc/rfc7517) (JSON Web Key), [RFC 7518](https://www.rfc-editor.org/rfc/rfc7518) (algorithms, including ES384's signature format), [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519) (JSON Web Token), [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638) (JWK thumbprint), [RFC 2818](https://www.rfc-editor.org/rfc/rfc2818) (HTTP over TLS).
- HL7 Da Vinci, [Coverage Requirements Discovery](https://hl7.org/fhir/us/davinci-crd/), and the CDC's [opioid prescribing implementation guide](https://fhir.org/guides/cdc/opioid-cds/), for the examples of use.

## Codes

- [LOINC](https://loinc.org/): 85354-9, 8480-6, 8462-4, [98979-8](https://loinc.org/98979-8) and 62238-1. LOINC is copyright Regenstrief Institute, Inc., and free to use under the [LOINC licence](https://loinc.org/license/).
- [RxNorm](https://www.nlm.nih.gov/research/umls/rxnorm/), from the US National Library of Medicine: 197361, 314076, 198014 and 198440, checked with the [RxNav API](https://lhncbc.nlm.nih.gov/RxNav/APIs/). RxNorm content is non-proprietary, and NLM's APIs for it need no licence ([RxNav terms of service](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html)).
- [SNOMED CT](https://www.snomed.org/): 46973005 (Blood pressure taking). SNOMED CT is copyright SNOMED International. Its identifiers and terms are free worldwide through the Global Patient Set (CC BY-ND 4.0); using its hierarchy or relationships in a system needs an Affiliate Licence, free in member countries and low-income countries and paid elsewhere. The [terminologies guide's licence notes](../../terminology/snomed-ct-the-model/) say more.

## Decision support research

- van der Sijs H, Aarts J, Vulto A, Berg M. *Overriding of drug safety alerts in computerized physician order entry.* J Am Med Inform Assoc 2006;13(2):138–147 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/16357358/)). The source of "49% to 96%".
- Isaac T, Weissman JS, Davis RB, et al. *Overrides of medication alerts in ambulatory care.* Arch Intern Med 2009;169(3):305–311 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/19204222/)).
- Osheroff JA, Teich JM, Levick D, et al. *Improving Outcomes with Clinical Decision Support: An Implementer's Guide.* 2nd edition, HIMSS, 2012. The source of the CDS five rights.
- Bates DW, Kuperman GJ, Wang S, et al. *Ten commandments for effective clinical decision support: making the practice of evidence-based medicine a reality.* J Am Med Inform Assoc 2003;10(6):523–530.
- National Institute for Health and Care Excellence, [*Hypertension in adults: diagnosis and management* (NG136)](https://www.nice.org.uk/guidance/ng136), linked from the example card. The example's thresholds are for teaching, not taken from it.

## Regulation

- ASTP/ONC, [HTI-4 overview and key dates](https://healthit.gov/wp-content/uploads/2025/10/HTI-4-Overview-and-Key-Dates_OCT2025.pdf), October 2025: §170.315(j)(20) names CDS Hooks 2.0.1; (g)(31) to (g)(33) name Da Vinci CRD, DTR and PAS 2.0.1; effective 1 October 2025.
- CMS, [Interoperability and Prior Authorization final rule (CMS-0057-F)](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f), 17 January 2024: payers' prior authorisation APIs generally from 1 January 2027.
- Regulation (EU) 2017/745 of 5 April 2017 on medical devices, on [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32017R0745): Annex VIII, Rule 11, the classification of software; checked 26 December 2026.
- [The Medical Devices Regulations 2002](https://www.legislation.gov.uk/uksi/2002/618/contents) (SI 2002/618), on legislation.gov.uk; checked 26 December 2026.
- US Department of Health and Human Services, [Sample business associate agreement provisions](https://www.hhs.gov/hipaa/for-professionals/covered-entities/sample-business-associate-agreement-provisions/index.html), for what a business associate agreement is; checked 26 December 2026.
- US Food and Drug Administration, [*Clinical Decision Support Software: Guidance for Industry and Food and Drug Administration Staff*](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software), issued 6 January 2026 and re-issued 29 January 2026, superseding the September 2022 guidance; on its single-recommendation enforcement discretion, Covington's [summary](https://www.cov.com/en/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance), January 2026.

## Browsers and web security

- Chrome for Developers, [Local Network Access](https://developer.chrome.com/blog/local-network-access): the permission prompt from Chrome 142, replacing Private Network Access; checked 24 December 2026.
- OWASP, [Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html), for rendering cards safely: the guide's own choice. The CDS Hooks specification says nothing on rendering card content, and mentions OWASP only in its section on CORS.

## Tools

- [HAPI FHIR](https://hapifhir.io/) and its [clinical reasoning documentation](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/overview.html). The finding in Part 15, that `$apply` against the server's own data fails for this library and keeps the action with an unknown result, was observed with `hapiproject/hapi:v9.0.0-1`; so was the start-up failure with `HAPI_FHIR_CDSHOOKS_ENABLED=true`.
- [CDS Hooks sandbox](https://github.com/cds-hooks/sandbox), Apache 2.0 licence: its token format (issuer, key id, `jku`, ES384) was read from `src/retrieve-data-helpers/jwt-generator.js`, and its default FHIR server from `src/reducers/fhir-server-reducers.js`.
- [cql-execution](https://github.com/cqframework/cql-execution), [cql-exec-fhir](https://github.com/cqframework/cql-exec-fhir) and the [CQL translator](https://github.com/cqframework/clinical_quality_language), through the CQL guide's `examples/cql/cql.mjs`.

## Test runs

On every change to the repository, CI starts the workbench with the `cds` profile and runs, inside it:

- `npm test` in `examples/cds/service`: 74 tests of the rules, the token checks, prefetch and medicine references, requests the service must refuse, the PlanDefinition bridge and the hello service;
- `bash check.sh` in `examples/cds/solutions/potassium`: the answer to [Part 12](../building-the-service/#add-a-service-of-your-own)'s exercise, with those tests and five of its own, on a scratch copy of the service;
- `python3 run.py` in `examples/cds/client`, twice: 49 checks of discovery, both hooks, a shared `hookInstance`, medicines by reference, draft orders and signing, prefetch and fetching, suggestions, system actions, feedback, the PlanDefinition service, actions the client refuses and refused requests, against HAPI FHIR;
- `python3 check.py` in `examples/cds/pages`: the pages' own commands, the capstone's clinic morning through `ehr.py`, the `curl` calls of [Parts 5](../hooks-and-context/) to [10](../security/) and the token of [Part 10](../security/#see-the-checks-work), with their key lines checked;
- `python3 scripts/check-outputs.py --guide cds-hooks`: every marked output on the pages, compared with a fresh run of its command.

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| CDS Hooks specification and CDS Hooks Library (HL7) | Copyright HL7 International and Boston Children's Hospital; licensed under CC BY 4.0 | Reuse and adapt it, including commercially, with attribution. Field names and short descriptions in this guide come from it |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| SMART App Launch 2.2.0 (HL7) | CC BY 4.0, as its package's metadata and its `ImplementationGuide` resource declare | Reuse and adapt it, including commercially, with attribution |
| Clinical Practice Guidelines 2.0.0 (HL7) | CC0 1.0, as its package's metadata declares: the same terms as FHIR | Free to read, implement and reuse |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide](../../terminology/loinc/#licence) |
| RxNorm and the RxNav API (US National Library of Medicine) | RxNorm content is non-proprietary; the RxNav APIs need no licence, except for SNOMED CT content in RxClass; 20 requests a second per address by default | Use the codes freely. A product built on NLM data should say that it uses publicly available NLM data and that NLM does not endorse it |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets needs an Affiliate Licence. See the [terminologies guide](../../terminology/snomed-ct-in-practice/#licensing) |
| HAPI FHIR | Apache-2.0 | Free to use and change, including commercially |
| CQL translator, `cql-execution`, `cql-exec-fhir` | Apache-2.0 | Free to use and change |
| CDS Hooks sandbox | Apache-2.0 | Free to use and change; read here for its token format, not run |
| Node.js, Python, `requests`, `cryptography` | MIT (Node.js); PSF licence (Python); Apache-2.0 (requests); Apache-2.0 or BSD (cryptography) | Free to use |
| NICE guideline NG136 | Copyright NICE; linked, not quoted | Read it on NICE's site; reusing its text has NICE's own conditions |

Where these terms come from:

- HL7, [CDS Hooks](https://cds-hooks.hl7.org/), copyright and licence statement on the specification's home page, checked 24 December 2026.
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)).
- `license` in the `package.json` of `hl7.fhir.uv.smart-app-launch#2.2.0` (`CC-BY-4.0`, also in its `ImplementationGuide` resource) and `hl7.fhir.uv.cpg#2.0.0` (`CC0-1.0`), from [packages.fhir.org](https://packages.fhir.org/), read 27 December 2026.
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- US National Library of Medicine, [RxNorm](https://www.nlm.nih.gov/research/umls/rxnorm/) and the [RxNav terms of service](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html).
- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)) and *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)).
- The projects' own repositories for HAPI FHIR, the CQL tools, the CDS Hooks sandbox, Node.js, requests and cryptography.

The guide's own text is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and its code under the MIT licence. Request and response examples were produced by running the guide's own code.

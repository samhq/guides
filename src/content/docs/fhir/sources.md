---
title: "Sources"
description: "Version and release facts in this guide were checked in December 2026 against:"
sidebar:
  order: 34
  label: "Sources"
---

## Versions used

| What | Version |
|---|---|
| FHIR | R4 (4.0.1); R5 (5.0.0) for the comparisons in [Part 26](../versions-in-practice/) |
| HAPI FHIR | Server image `hapiproject/hapi:v9.0.0-1`; libraries 9.0.0 in Lab C |
| FHIR validator, SUSHI, IG Publisher | 7.0.10; 3.21.1 (FSH 3.0.0); 3.0.11, with `fhir2.base.template` 1.1.1 |
| Implementation guides | IPS 2.0.1, SDC 4.0.0, HL7 Version 2 to FHIR 1.0.0, Bulk Data Access 4.0.0, SMART App Launch 2.2.0 |
| SMART launcher | 2.0.1 (`smartonfhir/smart-launcher-2`, pinned by digest) |
| Python and its packages | Python 3.11 or later; `requests` 2.34.2, `simplejson` 4.3.0, `cryptography` 51.0.1, `fhir.resources` 8.4.0, `fhirpy` 2.3.3, `fhirpathpy` 3.0.3 |
| JavaScript | Node.js 22; `fhirclient` 3.0.2; LHC-Forms 45.0.0 |
| Synthea | v4.0.0 |
| Code systems | LOINC 2.83; SNOMED CT International Edition 20260701, on `tx.fhir.org` |

## Test runs

Every lab, exercise answer and printed output was run against the versions above in the workbench, from empty servers, in December 2026. The most recent run, on 27 December 2026, covered the labs of Parts 3, 7 to 9, 13, 16, 17, 19 to 22, 24 and 27 to 29, and every printed output that CI checks. CI runs the labs again on every push (`.github/workflows/deploy.yml`, job "Verify the FHIR labs, IGs and capstone"). The browser steps in [Part 22](../smart-app-launch/), [Part 24](../labs-javascript/) and [Part 27](../forms/), and the full IG Publisher builds of [Part 12](../writing-an-ig/), are not run by CI; the parts say so.

## Sources by kind

Version and release facts in this guide were checked in December 2026 against:

- [FHIR R6 ballot: version history page](https://hl7.org/fhir/6.0.0-ballot5/versions.html)
- [HL7 Germany FHIR R6 workshop notes, June 2026](https://www.ina.gematik.de/fileadmin/Round_Table_FHIR_R6/FHIR_R6_Workshopreihe_3.pdf)
- [MITRE FHIR for Research: FHIR versions](https://mitre.github.io/fhir-for-research/modules/fhir-versions)
- [fhir.resources on PyPI](https://pypi.org/project/fhir.resources/) (R5 default, R4B sub-package), tested with version 8.4.0
- [Smile CDR / HAPI FHIR 8.12.0 release webinar, August 2026](https://www.smiledigitalhealth.com/events/smile-cdr-2026-08-r01-evolution-webinar)
- [HAPI FHIR 9.0.0 on Maven Central](https://central.sonatype.com/artifact/ca.uhn.hapi.fhir/hapi-fhir-client/9.0.0), used in Lab C and inside the `hapiproject/hapi:v9.0.0-1` server image
- [SQL on FHIR 2.0.0](https://sql-on-fhir.org/ig/2.0.0/), and its continuous build towards version 3 ([build.fhir.org/ig/HL7/sql-on-fhir](https://build.fhir.org/ig/HL7/sql-on-fhir/))
- The tools in [Part 12](../writing-an-ig/), with the versions used: [SUSHI](https://www.npmjs.com/package/fsh-sushi) 3.21.1 (FSH 3.0.0), the [FHIR validator](https://github.com/hapifhir/org.hl7.fhir.core) 7.0.10, the [IG Publisher](https://github.com/HL7/fhir-ig-publisher) 3.0.11, and the base template `fhir2.base.template` 1.1.1 from the FHIR package registry; in [Part 13](../designing-an-ig/), also IPS 2.0.1 (`hl7.fhir.uv.ips`), the public terminology server `tx.fhir.org`, and the HAPI FHIR server image `hapiproject/hapi:v9.0.0-1`

- [SMART App Launch 2.2.0](https://hl7.org/fhir/smart-app-launch/), and in [Part 22](../smart-app-launch/) the [SMART launcher](https://github.com/smart-on-fhir/smart-launcher-v2) 2.0.1 (image `smartonfhir/smart-launcher-2`, pinned by digest), with Python's `requests` 2.34.2 and `cryptography` 51.0.1

- [Structured Data Capture 4.0.0](https://hl7.org/fhir/uv/sdc/), [LHC-Forms](https://lhncbc.github.io/lforms/) 45.0.0 and [fhirpathpy](https://github.com/beda-software/fhirpath-py) 3.0.3, in [Part 27](../forms/)
- [HL7 Version 2 to FHIR 1.0.0](https://hl7.org/fhir/uv/v2mappings/), in [Part 28](../hl7-v2/)
- [International Patient Summary 2.0.1](https://hl7.org/fhir/uv/ips/), with HAPI FHIR's IPS generation (`hapi.fhir.ips_enabled`), in [Part 29](../patient-summaries/)
- FHIR R4 [Consent](https://hl7.org/fhir/R4/consent.html), [Provenance](https://hl7.org/fhir/R4/provenance.html) and [AuditEvent](https://hl7.org/fhir/R4/auditevent.html), IHE [PCF](https://profiles.ihe.net/ITI/PCF/) and [BALP](https://profiles.ihe.net/ITI/BALP/), and HAPI FHIR's [consent interceptor](https://hapifhir.io/hapi-fhir/docs/security/consent_interceptor.html), in [Part 30](../consent-and-provenance/)
- HAPI FHIR's [AuthorizationInterceptor](https://hapifhir.io/hapi-fhir/docs/security/authorization_interceptor.html) and the Open Health Stack's [FHIR Info Gateway](https://developers.google.com/open-health-stack/fhir-info-gateway), in [Part 23](../securing-a-server/)
- The Android FHIR SDK's [FHIR Engine Library](https://developers.google.com/open-health-stack/android-fhir/fhir-engine) and its [sync documentation](https://google.github.io/android-fhir/use/FEL/Sync-data-with-FHIR-server), in [Part 31](../offline-first-apps/)

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| HL7 Terminology (THO) | CC0 for content HL7 developed; third-party code systems listed there keep their own terms | Free to use; check each external code system separately |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets (value sets by rule, subsumption, decision support) needs an Affiliate Licence. See the [terminologies guide, Part 4](../../terminology/snomed-ct-in-practice/#licensing) |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide, Part 5](../../terminology/loinc/#licence) |
| ICD-11 and ICD-10 (WHO) | ICD-11: CC BY-ND 3.0 IGO and WHO's ICD-11 licence agreement; systems must show code, title and URI; mappings, crosswalks and translations need a separate written agreement with WHO. ICD-10: copyright WHO, not openly licensed; WHO licenses it for commercial products, for internal use in an organisation's systems, and for non-commercial research, and some national bodies sublicense it | ICD-11 can be used in any system with attribution, but not modified and redistributed. Building ICD-10 into a system needs a licence from WHO or a national body. See the [terminologies guide, Part 6](../../terminology/icd-10-and-icd-11/#licence) |
| UCUM | Copyright Regenstrief Institute, free under the UCUM licence; no modified versions | Keep the copyright notice and use the units unchanged |
| Public HAPI FHIR test server | Free, open test server; its operators state it is not for production, must not hold personal health information, and is regularly purged and reloaded | Never send real patient data; expect your test data to disappear |
| tx.fhir.org and HL7's other public terminology servers | The FHIR terminology server registry says they support design-time and publication use, not production or operational systems | Fine for learning and testing; using a server does not license you to the content it serves |
| Ontoserver (CSIRO) | Commercial licence; evaluation licences available; free in Australia through the Australian Digital Health Agency | Budget for a licence outside Australia |
| SUSHI, the FHIR validator and the IG Publisher | Apache 2.0; the base IG template `fhir2.base.template` is CC0 | Free to use, including in CI; the IGs you build with them are yours to license (the example IG in Part 12 is CC BY 4.0) |
| SMART launcher (SMART Health IT) | Apache 2.0 | Free to run locally for testing, as in [Part 22](../smart-app-launch/); it is a test tool, never a production authorization server |
| HAPI FHIR (server and libraries) | Apache 2.0 | Free to use, change and build into products, including commercial ones |
| HL7 Version 2 (HL7) | HL7 licenses the standard free of charge, but only to those who register and accept its licence; non-members may build products that implement it, but not copy its text into them. Unlike FHIR, it is not public domain | Register with HL7 before you download v2; implementing it costs nothing. [Part 28](../hl7-v2/) shows only short message examples |
| HL7 implementation guides (IPS, SDC, HL7 Version 2 to FHIR, Bulk Data Access, SMART App Launch) | The packages declare their licence: CC0 1.0 for IPS 2.0.1, SDC 4.0.0, Version 2 to FHIR 1.0.0 and Bulk Data 4.0.0; CC BY 4.0 for SMART App Launch 2.2.0. Third-party code systems inside them keep their own terms | Free to read and implement; credit HL7 when you copy from SMART App Launch |
| IHE profiles (PIXm, PDQm, PMIR, MHD, BALP, PCF and the others named here) | Copyright IHE International, which grants everyone a royalty-free licence to reproduce and distribute its technical documents; the base standards keep their own rights | Read, copy and implement without fees |
| ISO 27269 (the International Patient Summary standard) | Copyright ISO; sold by ISO and national standards bodies (ISO 27269:2025, CHF 204 at ISO's store); reproduction needs ISO's written permission | Buy it if you need the standard itself; the IPS IG ([Part 29](../patient-summaries/)) is free |
| ATC classification (WHO Collaborating Centre, Oslo) | Copyright of the Centre; a reference to the Centre is required; no commercial copying or distribution of the index, and no changes to it | Ask the Centre before building the index into a product. [Part 3](../anatomy-of-a-resource/), [Part 26](../versions-in-practice/) and [Part 29](../patient-summaries/) use ATC codes as examples |
| fhirclient (SMART Health IT) | Apache 2.0 | Free to use and change, in any app |
| LHC-Forms (US National Library of Medicine) | A BSD-style licence: redistribution allowed, with the notice kept; no use of NLM's or NIH's names to promote products; a citation in research that used it; LOINC and UCUM content inside keeps its own terms | Free to use in apps, as [Part 27](../forms/) does; keep the notice |
| Android FHIR SDK (Google) | Apache 2.0 | Free to use and change in your own apps |
| Synthea | Software under Apache 2.0; generated data described by the project as public domain; the records contain SNOMED CT, LOINC and RxNorm codes, which keep their own terms | Use the synthetic records freely for learning and examples; the codes inside them follow the rows above |

Where these terms come from:

- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)).
- HL7, *THO License* ([terminology.hl7.org](https://terminology.hl7.org/license.html)).
- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)), *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)) and the GPS expansion announcement, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- WHO, *ICD-11 Terms of Use and License Agreement*, sections 1.2–1.3 ([icd.who.int](https://icd.who.int/en/docs/ICD11-license.pdf)); WHO, *Frequently asked questions: licensing ICD-10* ([cdn.who.int](https://cdn.who.int/media/docs/default-source/publishing-policies/copyright/who-faq-licensing-icd-10.pdf)); WHO, *Copyright, licensing and permissions* ([who.int](https://www.who.int/copyright)).
- Regenstrief Institute, *UCUM License* ([ucum.org](https://ucum.org/license)).
- HAPI FHIR public test server home page ([hapi.fhir.org](https://hapi.fhir.org/)).
- FHIR IG registry, terminology server list and its user warning ([fhir.github.io](https://fhir.github.io/ig-registry/tx-servers.json)); HL7, *FHIR Terminology Ecosystem IG* ([hl7.org](https://hl7.org/fhir/uv/tx-ecosystem/ecosystem.html)).
- CSIRO, *Ontoserver licences* ([ontoserver.csiro.au](https://ontoserver.csiro.au/docs/6/licenses.html)) and *FAQs* ([ontoserver.csiro.au](https://ontoserver.csiro.au/site/faqs/)).
- HAPI FHIR, `LICENSE.txt` ([github.com/hapifhir/hapi-fhir](https://github.com/hapifhir/hapi-fhir/blob/master/LICENSE.txt)).
- HL7, *Web IP and Licensing Statement* ([cimi.hl7.org](https://cimi.hl7.org/IP_for_web.html)), which points to HL7's IP policy at hl7.org/legal/ippolicy.cfm (not reachable from here on 26 December 2026).
- The `license` element of each package's `package.json`, from the FHIR package registry ([packages.fhir.org](https://packages.fhir.org)); IPS 2.0.1, *Copyrights* ([hl7.org/fhir/uv/ips](https://hl7.org/fhir/uv/ips/en/copyrights.html)).
- IHE, *General Introduction*, chapter 9, *Copyright Licenses* ([profiles.ihe.net](https://profiles.ihe.net/GeneralIntro/ch-9.html)).
- ISO, *ISO 27269:2025 Health informatics: International patient summary* ([iso.org](https://www.iso.org/standard/84639.html)).
- WHO Collaborating Centre for Drug Statistics Methodology, *Copyright and disclaimer* ([atcddd.fhi.no](https://atcddd.fhi.no/copyright_disclaimer/)).
- fhirclient 3.0.2, `package.json` (`"license": "Apache-2.0"`), from npm.
- LHC-Forms, `LICENSE.md` ([github.com/lhncbc/lforms](https://github.com/lhncbc/lforms/blob/master/LICENSE.md)).
- Android FHIR SDK, `LICENSE` ([github.com/google/android-fhir](https://github.com/google/android-fhir/blob/master/LICENSE)).
- Synthea licence and NOTICE ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea/blob/master/NOTICE)); Synthea wiki, *Digital Public Good* page, on the public-domain status of generated data ([github.com](https://github.com/synthetichealth/synthea/wiki/DPG)).

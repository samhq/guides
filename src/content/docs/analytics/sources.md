---
title: "Sources"
description: "The specifications, software, guidance, laws, papers and test runs this guide was written and checked against, in December 2026, with their versions."
sidebar:
  order: 23
  label: "Sources"
---

Checked in December 2026. Every count, table and output in the guide comes from the software below, run on the capstone's synthetic data in December 2026. Each page lists the sources it relies on; this page collects them.

## Versions used

| What | Version |
|---|---|
| Synthea | v4.0.0 (jar reports `v3.4.0-18-ga07a65555`), seeds 2026 and 1800, reference and end date 1 December 2026 |
| Java | 21 (Synthea needs 17 or later) |
| Python | 3.13 locally; 3.12 in CI |
| DuckDB | 2.0.1 LTS (20 November 2026) |
| fhirpathpy | 3.0.3 |
| pysof | 0.2.13 |
| scikit-learn | 1.10.0, with SciPy 1.18.1 and NumPy 2.5.5 (Part 16) |
| fhir.resources | 8.4.0, its R4B models (Part 16) |
| SQL on FHIR | 2.0.0 (9 October 2024); 3.0.0 ballot and 3.1.0 continuous build read for what is changing |
| SQL on FHIR test suite | github.com/FHIR/sql-on-fhir.js, commit 7fba790, 144 tests |
| FHIR | R4 (4.0.1) |
| OMOP CDM | 5.5 and 5.4; Eunomia `GiBleed` (CDM 5.5) and `Synthea27NjParquet` (CDM 5.4) samples, EunomiaDatasets commit 3d349dc |
| PostgreSQL | 19 (named, not run) |
| Apache Spark | 4.2.0 (named, not run) |

## Specifications

- *SQL on FHIR* 2.0.0 ([sql-on-fhir.org/ig/2.0.0](https://sql-on-fhir.org/ig/2.0.0/)); HL7 3.0.0 ballot and continuous build ([build.fhir.org/ig/HL7/sql-on-fhir](https://build.fhir.org/ig/HL7/sql-on-fhir/)); implementations ([sql-on-fhir.org](https://sql-on-fhir.org/extra/impls.html)).
- HL7, FHIR R4: `Patient`, `Immunization`, `Condition`, `Observation`, `Measure`, `MeasureReport`, references and data types ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)); FHIRPath ([hl7.org/fhirpath](https://hl7.org/fhirpath/)).
- HL7, *FHIR Bulk Data Access* ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/)); NDJSON ([github.com/ndjson/ndjson-spec](https://github.com/ndjson/ndjson-spec)).
- HL7, *FHIR to OMOP* IG 1.0.0, informative, April 2026 ([hl7.org/fhir/uv/omop](https://hl7.org/fhir/uv/omop/INFORMATIVE1/en/)).
- HL7, *Quality Measure Implementation Guide* ([hl7.org/fhir/us/cqfmeasures](https://hl7.org/fhir/us/cqfmeasures/)).
- OHDSI, *OMOP Common Data Model* 5.4 and 5.5, and its data model conventions ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/)); *OMOP CDM v5.5 release*, OHDSI Forums, 28 August 2026 ([forums.ohdsi.org](https://forums.ohdsi.org/t/omop-cdm-v5-5-release/25881)).
- Apache Parquet file format ([parquet.apache.org/docs](https://parquet.apache.org/docs/)).
- DHIS2, *Data value sets* API ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-master/data.html)).
- Krawczyk H, Bellare M, Canetti R. *HMAC: Keyed-Hashing for Message Authentication*. RFC 2104, 1997 ([rfc-editor.org](https://www.rfc-editor.org/rfc/rfc2104)).

## Software

- Synthea ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)), release v4.0.0 ([github.com](https://github.com/synthetichealth/synthea/releases/tag/v4.0.0)), Apache 2.0, generated data in the public domain; Walonoski J, et al. *JAMIA* 2018;25(3):230–238. doi:10.1093/jamia/ocx079.
- DuckDB ([duckdb.org](https://duckdb.org/docs/stable/)), MIT; release announcements for 1.4.0, 1.5.2 and 2.0.1 ([2.0.1 LTS, 20 November 2026](https://duckdb.org/2026/11/20/announcing-duckdb-201)); JSON functions ([duckdb.org/docs](https://duckdb.org/docs/stable/data/json/overview)).
- fhirpathpy ([pypi.org/project/fhirpathpy](https://pypi.org/project/fhirpathpy/)); pysof ([pypi.org/project/pysof](https://pypi.org/project/pysof/)).
- OHDSI Data Quality Dashboard (version 2.9.1: 24 check types, about 4,000 checks), Achilles, ATLAS, HADES, WhiteRabbit and Rabbit-in-a-Hat, Usagi, Athena, EunomiaDatasets ([github.com/OHDSI](https://github.com/OHDSI)).
- OpenDP ([docs.opendp.org](https://docs.opendp.org)), MIT.
- fhir.resources ([pypi.org/project/fhir.resources](https://pypi.org/project/fhir.resources/)), BSD licence according to its package metadata.
- scikit-learn ([scikit-learn.org](https://scikit-learn.org/stable/)), BSD-3-Clause; Pedregosa F, et al. Scikit-learn: machine learning in Python. *JMLR* 2011;12:2825–2830. SciPy and NumPy, BSD-3-Clause.
- τ-ARGUS ([github.com/sdcTools/tauargus](https://github.com/sdcTools/tauargus)); sdcTable 0.34.0 ([cran.r-project.org](https://cran.r-project.org/web/packages/sdcTable/refman/sdcTable.html)).
- PostgreSQL 19 ([postgresql.org](https://www.postgresql.org/about/news/postgresql-19-released-3449/)); Apache Spark 4.2.0 ([spark.apache.org](https://spark.apache.org/releases/spark-release-4-2-0.html)).

## Guidance

- WHO, *Data quality assurance*, module 1 (framework and metrics) and module 2 (desk review), 2023 ([who.int](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa)).
- WHO, *Measles vaccines: WHO position paper*, April 2017 ([who.int](https://www.who.int/publications/i/item/who-wer9217)); *WHO/UNICEF estimates of national immunization coverage*, questions and answers ([who.int](https://www.who.int/news-room/questions-and-answers/item/who-unicef-estimates-of-national-immunization-coverage)); *Analysis and use of health facility data: guidance for immunization programme managers* ([who.int](https://www.who.int/publications/m/item/analysis-and-use-of-health-facility-data-guidance-for-immunization-programme-managers)).
- DHIS2, *Data quality* and outlier detection documentation ([docs.dhis2.org](https://docs.dhis2.org/en/implement/data-quality/principles.html)).
- NIST/SEMATECH, *e-Handbook of Statistical Methods*, detection of outliers ([itl.nist.gov](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm)).
- US Department of Health and Human Services, *Guidance Regarding Methods for De-identification of Protected Health Information in Accordance with the HIPAA Privacy Rule* ([hhs.gov](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)).
- Garfinkel S, Guttman B, Near J, Dajani AN, Singer P. *De-Identifying Government Datasets: Techniques and Governance*. NIST SP 800-188, September 2023 ([doi.org](https://doi.org/10.6028/NIST.SP.800-188)).
- European Data Protection Board, Guidelines 01/2025 on pseudonymisation, and stakeholder event discussion paper, 12 December 2025 ([edpb.europa.eu](https://www.edpb.europa.eu/system/files/2025-12/stakeholder-event-20251212-discussion-paper_en.pdf)).
- UK Information Commissioner's Office, *Anonymisation and pseudonymisation*, 28 March 2025 ([ico.org.uk](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/about-this-guidance/)).
- Centers for Medicare & Medicaid Services, *CMS Cell Size Suppression Policy*, via ResDAC, 26 January 2024 ([resdac.org](https://resdac.org/node/1506)).
- OECD, *Recommendation of the Council on Health Data Governance*, OECD/LEGAL/0433, 2016 ([legalinstruments.oecd.org](https://legalinstruments.oecd.org/en/instruments/OECD-LEGAL-0433)).
- CIOMS in collaboration with WHO, *International Ethical Guidelines for Health-related Research Involving Humans*, 2016 ([paho.org](https://www.paho.org/en/documents/international-ethical-guidelines-health-related-research-involving-humans)).
- US Food and Drug Administration: *Clinical Decision Support Software*, January 2026 ([fda.gov](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)); the final guidance on predetermined change control plans for AI-enabled device software functions, August 2025 ([fda.gov](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/marketing-submission-recommendations-predetermined-change-control-plan-artificial)); the draft guidance on lifecycle management of AI-enabled device software functions, January 2025 ([fda.gov](https://fda.gov/regulatory-information/search-fda-guidance-documents/artificial-intelligence-enabled-device-software-functions-lifecycle-management-and-marketing)) (Part 16).
- European Data Protection Board, *Opinion 28/2024* on AI models, 17 December 2024 ([edpb.europa.eu](https://edpb.europa.eu/system/files/2024-12/edpb_opinion_202428_ai-models_en.pdf)) (Part 16).
- Indian Council of Medical Research, *Ethical guidelines for application of artificial intelligence in biomedical research and healthcare*, 2023 ([icmr.gov.in](https://www.icmr.gov.in/ethical-guidelines-for-application-of-artificial-intelligence-in-biomedical-research-and-healthcare)); African Union, *Continental Artificial Intelligence Strategy*, 2024 ([au.int](https://au.int/en/node/44004)); WHO, *Ethics and governance of artificial intelligence for health*, 2021 ([who.int](https://who.int/publications/i/item/9789240029200)) (Part 16).
- US Census Bureau, *Disclosure Avoidance and the 2020 Census: How the TopDown Algorithm Works*, C2020BR-04, 2023 ([census.gov](https://www.census.gov/library/publications/2023/decennial/c2020br-04.html)).

## Laws and cases

- Regulation (EU) 2016/679, General Data Protection Regulation ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2016/679/oj)).
- Court of Justice of the European Union, *EDPS v SRB*, C-413/23 P, 4 September 2025, ECLI:EU:C:2025:645 ([curia.europa.eu](https://curia.europa.eu/juris/documents.jsf?num=C-413/23%20P)).
- US HIPAA Privacy Rule, 45 CFR 164.514 ([ecfr.gov](https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-E/section-164.514)).
- African Union, *Convention on Cyber Security and Personal Data Protection* (Malabo Convention), adopted 27 June 2014 (status list, [au.int](https://au.int/sites/default/files/treaties/29560-sl-AFRICAN_UNION_CONVENTION_ON_CYBER_SECURITY_AND_PERSONAL_DATA_PROTECTION.pdf)), in force 8 June 2023 (African Union Commission press release, 16 April 2024, [au.int](https://au.int/sites/default/files/pressreleases/43711-pr-Cyber_diplomacy_april_16_2024_REV.pdf)); Council of Europe, Convention 108 and Convention 108+ ([coe.int](https://www.coe.int/en/web/data-protection/convention108/modernised)).
- Regulation (EU) 2025/327, the European Health Data Space ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2025/327/oj)) (Part 8).
- Regulation (EU) 2024/1689, the Artificial Intelligence Act ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)); Regulation (EU) 2026/1744, the Digital Omnibus on AI ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2026/1744/oj)); Regulation (EU) 2017/745 on medical devices ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2017/745/oj)) and Regulation (EU) 2017/746 on in vitro diagnostic medical devices ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2017/746/oj)) (Part 16).
- United Kingdom: the UK GDPR ([legislation.gov.uk](https://www.legislation.gov.uk/eur/2016/679/contents)), the Data Protection Act 2018 ([legislation.gov.uk](https://www.legislation.gov.uk/ukpga/2018/12/contents)) and the Data (Use and Access) Act 2025 ([legislation.gov.uk](https://www.legislation.gov.uk/ukpga/2025/18/contents)) (Part 8).
- India: the Digital Personal Data Protection Act 2023, Act No. 22 of 2023 ([indiacode.nic.in](https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf)), and the DPDP Rules 2025 ([pib.gov.in](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)) (Part 8).
- Kenya: the Data Protection Act 2019, No. 24 of 2019 ([odpc.go.ke](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf)); Nigeria: the Nigeria Data Protection Act 2023, listed by the Nigeria Data Protection Commission ([ndpc.gov.ng](https://ndpc.gov.ng/resources/)); South Africa: the Protection of Personal Information Act 4 of 2013 ([gov.za](https://www.gov.za/documents/protection-personal-information-act)); Bangladesh: the Personal Data Protection Act 2026, Act No. 63 of 2026 ([bdlaws.minlaw.gov.bd](https://bdlaws.minlaw.gov.bd/act-details-1692.html)), read 26 December 2026; Brazil: Lei nº 13.709 of 14 August 2018, the LGPD ([planalto.gov.br](https://planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/L13709.htm)) (Part 8).
- Greenleaf G. 172 countries with data privacy laws – year by year 1973–2025. *Privacy Laws & Business International Report* 195, June 2025; UNCTAD, *Data protection and privacy legislation worldwide* ([unctad.org](https://unctad.org/page/data-protection-and-privacy-legislation-worldwide)).

## Papers and books

- Grimes J, Brush R, Rhyzhikov N, et al. SQL on FHIR: tabular views of FHIR data using FHIRPath. *npj Digital Medicine* 2025;8. doi:10.1038/s41746-025-01708-w.
- Kahn MG, et al. A harmonized data quality assessment terminology and framework for the secondary use of electronic health record data. *eGEMs* 2016;4(1):1244.
- Blacketer C, et al. Increasing trust in real-world evidence through evaluation of observational data quality. *JAMIA* 2021 ([PMC8449628](https://pmc.ncbi.nlm.nih.gov/articles/PMC8449628/)).
- Iglewicz B, Hoaglin DC. *How to Detect and Handle Outliers*. ASQC, 1993.
- Sweeney L. *Simple Demographics Often Identify People Uniquely*. Carnegie Mellon University, 2000; Golle P. Revisiting the uniqueness of simple demographics in the US population. WPES 2006.
- Sweeney L. k-anonymity: a model for protecting privacy. *IJUFKS* 2002;10(5):557–570.
- Machanavajjhala A, et al. l-diversity: privacy beyond k-anonymity. *ACM TKDD* 2007;1(1):3.
- Dwork C, McSherry F, Nissim K, Smith A. Calibrating noise to sensitivity in private data analysis. TCC 2006.
- Mironov I. On significance of the least significant bits for differential privacy. ACM CCS 2012.
- Abowd JM, et al. The 2020 Census Disclosure Avoidance System TopDown Algorithm. *Harvard Data Science Review* 2022.
- Hundepool A, et al. *Statistical Disclosure Control*. Wiley, 2012.
- Desai T, Ritchie F, Welpton R. *Five Safes: designing data access for research*. UWE, 2016; Green E, Ritchie F. The present and future of the Five Safes framework. *Journal of Privacy and Confidentiality* 2023;13(2).
- OHDSI, *The Book of OHDSI*, CC0 ([book.ohdsi.org](https://book.ohdsi.org/)): chapters 4 to 6 (data model, vocabularies, ETL), 10 and 11 (cohorts, characterisation), 12 (population-level estimation) and 15 (data quality).

## Test runs

- The capstone in [examples/analytics](https://github.com/samhq/guides/tree/main/examples/analytics): `run.py` from scratch in 10 to 15 minutes on two CPU cores; `verify.py` matches all eight outputs; `omop/run.py` and `omop/verify.py` match all 23 OMOP outputs; 4 model tests pass; the view runner passes 136 of 144 official tests, with the 8 failures limited to `lowBoundary` and `highBoundary`; pysof 0.2.13 produces identical tables for all four views; `ml/check.py` matches every Part 16 output on its page, and the Part 16 scripts print the same in UTC and in two time zones far from it. CI repeats all of this on every change.

## Licences and terms of use

This guide links to, quotes from and shows you how to use the resources below. Their owners set the terms, and terms change. This is a summary checked in December 2026, not legal advice: read the current terms before you use a resource in a real system, and ask a legal adviser when the use is commercial or the terms are unclear. Material quoted in this guide stays under its owners' terms; the repository's [NOTICE](https://github.com/samhq/guides/blob/main/NOTICE) lists it.

| Resource | Terms | What it means for you |
|---|---|---|
| Synthea | Software under Apache 2.0; generated data described by the project as public domain; the records contain SNOMED CT, LOINC and RxNorm codes, which keep their own terms | Use the synthetic records freely for learning and examples; the codes inside them follow the rows above |
| SQL on FHIR | The 2.0.0 package used here declares CC0-1.0; the 3.0 ballot is CC0; the reference implementation and test suite are MIT | Free to use and implement |
| DuckDB, fhirpathpy, pysof | MIT | Free to use and embed, keeping the licence notice |
| scikit-learn, SciPy, NumPy | BSD-3-Clause | Free to use and embed, keeping the licence notice |
| fhir.resources | BSD licence, according to its package metadata | Free to use and embed, keeping the licence notice |
| FHIR specification (HL7) | CC0 1.0 public domain dedication; third-party content in it excluded. “FHIR” and the flame logo are HL7 trademarks | Copy and reuse the specification and its files freely. Using “FHIR” in a product or event name needs HL7's written permission |
| CDS Hooks specification (HL7) | Copyright HL7 International and Boston Children's Hospital; licensed under CC BY 4.0 | Reuse and adapt it, including commercially, with attribution |
| UCUM | Copyright Regenstrief Institute, free under the UCUM licence; no modified versions | Keep the copyright notice and use the units unchanged |
| OMOP Standardized Vocabularies (OHDSI Athena) | OHDSI's content under Apache 2.0, intended for building OMOP databases for analytics and not for individual patient care. Several vocabularies need their own licence: CPT-4 descriptions only through a UMLS key, and for use limited to OHDSI programmes unless you hold an AMA licence; MedDRA and other commercial vocabularies only with proof of a licence. SNOMED CT inside the download keeps SNOMED's terms | Free for research analytics; deselect the restricted vocabularies unless you hold their licences, and check SNOMED CT for your country. See [Part 5](../research-data-models/) |
| RxNorm, NDC and ICD-10-CM codes inside the Eunomia samples | Part of the Standardized Vocabularies subsets; none of the three is on OHDSI's list of licence-restricted vocabularies | Use them for practice as the OMOP row says; in a product, check the terms of each vocabulary's publisher |
| Eunomia (OHDSI) | R package and EunomiaDatasets repository under Apache 2.0; the `GiBleed` and `Synthea27NjParquet` samples used here are Synthea-derived and include subsets of the Standardized Vocabularies. GiBleed's subset includes `concept_ancestor`, which for conditions is SNOMED CT's hierarchy | Free for practice; the vocabulary subsets follow the OMOP row above. In a real system, SNOMED CT's hierarchy needs a SNOMED CT licence: the free Global Patient Set does not include it. See [Part 13](../omop-vocabularies/#the-hierarchy) |
| SNOMED CT | Free in member countries with an Affiliate Licence; annual fees in many non-member countries. Concept identifiers, fully specified names and preferred terms are free worldwide in the Global Patient Set, under CC BY-ND 4.0 | Exchanging, storing and displaying codes is open to all; using the hierarchy, relationships or reference sets (value sets by rule, subsumption, decision support) needs an Affiliate Licence. See the [terminologies guide, Part 4](../../terminology/snomed-ct-in-practice/#licensing) |
| LOINC | Free, including commercial use, under the LOINC licence, with its copyright notice | Keep the notice in products. See the [terminologies guide, Part 5](../../terminology/loinc/#licence) |
| CVX (CDC) | Public domain | Free to use |
| WHO publications | CC BY-NC-SA 3.0 IGO unless stated otherwise | Non-commercial reuse with attribution; commercial use needs WHO's permission |
| OpenDP | MIT | Free to use |
| τ-ARGUS (Statistics Netherlands) | EUPL-1.2 | Free to use; changes you distribute stay under the EUPL |
| Laws, court judgments and government guidance (GDPR, HIPAA, HHS, NIST, CMS, FDA, EDPB) | Public legal and government texts | Read and quote freely; they are not legal advice for your case either |
| Data quality and de-identification tools named in Parts [7](../data-quality/#tools-for-checks) and [9](../de-identification/#tools-for-real-releases) (dbt, Great Expectations, Soda Core, ARX, sdcMicro and others) | Each is listed with its licence in those parts | Check the licence there before you build on one: some are not open source |

Where these terms come from:

- Synthea licence and NOTICE ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea/blob/master/NOTICE)); Synthea wiki, *Digital Public Good* page, on the public-domain status of generated data ([github.com](https://github.com/synthetichealth/synthea/wiki/DPG)).
- *SQL on FHIR* 2.0.0 package metadata (`org.sql-on-fhir.ig`); HL7, *SQL on FHIR* 3.0.0 ballot change log, on the licences ([build.fhir.org](https://build.fhir.org/ig/HL7/sql-on-fhir/en/changes.html)).
- package metadata on PyPI, and the fhirpath-py repository licence ([github.com](https://github.com/beda-software/fhirpath-py)).
- HL7 Terminology, *OHDSI Standardized Vocabularies*, licence notes ([terminology.hl7.org](https://build.fhir.org/ig/HL7/UTG/en/ECS_MR-OMOP.html)); OHDSI, CPT-4 end-user agreement ([ohdsi.org](https://www.ohdsi.org/?p=3672)) and MedDRA end-user agreement ([ohdsi.org](https://www.ohdsi.org/?p=3678)).
- OHDSI, *Eunomia* package description and README ([github.com/OHDSI/Eunomia](https://github.com/OHDSI/Eunomia)).
- SNOMED International, *Licensing* ([snomed.org](https://www.snomed.org/licensing)), *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)) and the GPS expansion announcement, 11 March 2026 ([snomed.org](https://www.snomed.org/news/snomed-international-significantly-expands-the-scope-of-the-global-patient-set)).
- Regenstrief Institute, *LOINC License* ([loinc.org](https://loinc.org/license/)).
- NLM, *CVX source information*: restriction level 0, public domain ([nlm.nih.gov](https://www.nlm.nih.gov/research/umls/rxnorm/sourcereleasedocs/cvx.html)).
- WHO, *Copyright, licensing and permissions* ([who.int](https://www.who.int/copyright)); WHO, *Data quality assurance* modules, licence statements ([who.int](https://www.who.int/data/data-collection-tools/health-service-data/data-quality-assurance-dqa)).
- OpenDP repository licence ([github.com/opendp/opendp](https://github.com/opendp/opendp)).
- The scikit-learn, SciPy and NumPy repositories' licence files, and their package metadata on PyPI; the package metadata of fhir.resources 8.4.0.
- HL7, *FHIR License and Legal Terms* ([hl7.org](https://hl7.org/fhir/license.html)); HL7, [CDS Hooks](https://cds-hooks.hl7.org/), copyright and licence statement on the specification's home page; Regenstrief Institute, *UCUM License* ([ucum.org](https://ucum.org/license)).
- τ-ARGUS repository licence ([github.com/sdcTools/tauargus](https://github.com/sdcTools/tauargus)).

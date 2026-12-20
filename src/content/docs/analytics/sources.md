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
| SQL on FHIR | 2.0.0 (9 October 2024); 3.0.0 ballot and 3.1.0 continuous build read for what is changing |
| SQL on FHIR test suite | github.com/FHIR/sql-on-fhir.js, commit 7fba790, 144 tests |
| FHIR | R4 (4.0.1) |
| OMOP CDM | 5.4; Eunomia `Synthea27NjParquet` sample |
| PostgreSQL | 19 (named, not run) |
| Apache Spark | 4.2.0 (named, not run) |
| OpenDP | 0.15.1 (named, not run) |

## Specifications

- *SQL on FHIR* 2.0.0 ([sql-on-fhir.org/ig/2.0.0](https://sql-on-fhir.org/ig/2.0.0/)); HL7 3.0.0 ballot and continuous build ([build.fhir.org/ig/HL7/sql-on-fhir](https://build.fhir.org/ig/HL7/sql-on-fhir/)); implementations ([sql-on-fhir.org](https://sql-on-fhir.org/extra/impls.html)).
- HL7, FHIR R4: `Patient`, `Immunization`, `Condition`, `Observation`, `Measure`, `MeasureReport`, references and data types ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/)); FHIRPath ([hl7.org/fhirpath](https://hl7.org/fhirpath/)).
- HL7, *FHIR Bulk Data Access* ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/)); NDJSON ([github.com/ndjson/ndjson-spec](https://github.com/ndjson/ndjson-spec)).
- HL7, *FHIR to OMOP* IG 1.0.0, informative, April 2026 ([hl7.org/fhir/uv/omop](https://hl7.org/fhir/uv/omop/INFORMATIVE1/en/)).
- HL7, *Quality Measure Implementation Guide* ([hl7.org/fhir/us/cqfmeasures](https://hl7.org/fhir/us/cqfmeasures/)).
- OHDSI, *OMOP Common Data Model* 5.4 ([ohdsi.github.io/CommonDataModel](https://ohdsi.github.io/CommonDataModel/)).
- Apache Parquet file format ([parquet.apache.org/docs](https://parquet.apache.org/docs/)).
- DHIS2, *Data value sets* API ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-master/data.html)).
- Krawczyk H, Bellare M, Canetti R. *HMAC: Keyed-Hashing for Message Authentication*. RFC 2104, 1997 ([rfc-editor.org](https://www.rfc-editor.org/rfc/rfc2104)).

## Software

- Synthea ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)), Apache 2.0, generated data in the public domain; Walonoski J, et al. *JAMIA* 2018;25(3):230–238. doi:10.1093/jamia/ocx079.
- DuckDB ([duckdb.org](https://duckdb.org/docs/stable/)), MIT; release announcements for 1.4.0, 1.5.2 and 2.0.1.
- fhirpathpy ([pypi.org/project/fhirpathpy](https://pypi.org/project/fhirpathpy/)); pysof ([pypi.org/project/pysof](https://pypi.org/project/pysof/)).
- OHDSI Data Quality Dashboard, Athena, EunomiaDatasets ([github.com/OHDSI](https://github.com/OHDSI)).
- OpenDP ([docs.opendp.org](https://docs.opendp.org)), MIT.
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
- US Census Bureau, *Disclosure Avoidance and the 2020 Census: How the TopDown Algorithm Works*, C2020BR-04, 2023 ([census.gov](https://www.census.gov/library/publications/2023/decennial/c2020br-04.html)).

## Laws and cases

- Regulation (EU) 2016/679, General Data Protection Regulation ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2016/679/oj)).
- Court of Justice of the European Union, *EDPS v SRB*, C-413/23 P, 4 September 2025, ECLI:EU:C:2025:645 ([curia.europa.eu](https://curia.europa.eu/juris/documents.jsf?num=C-413/23%20P)).
- US HIPAA Privacy Rule, 45 CFR 164.514.
- African Union, Malabo Convention, in force 8 June 2023; Council of Europe, Convention 108 and Convention 108+ ([coe.int](https://www.coe.int/en/web/data-protection/convention108/modernised)).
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
- OHDSI, *The Book of OHDSI* ([book.ohdsi.org](https://book.ohdsi.org/)).

## Test runs

- The capstone in [examples/analytics](https://github.com/samhq/guides/tree/main/examples/analytics): `run.py` from scratch in about five and a half minutes on two CPU cores; `verify.py` matches all eight outputs; 4 model tests pass; the view runner passes 136 of 144 official tests, with the 8 failures limited to `lowBoundary` and `highBoundary`; pysof 0.2.13 produces identical tables for all four views. CI repeats all of this on every change.

---
title: "Glossary"
description: "Glossary for the clinical terminologies guide: the terms used for code systems, SNOMED CT, LOINC, ICD, value sets, maps and terminology servers."
sidebar:
  order: 20
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| `$expand` | The FHIR operation that returns the codes in a value set, as an expansion ([Part 10](../10-terminology-server-operations/)) |
| `$lookup` | The FHIR operation that returns a code's display and properties |
| `$subsumes` | The FHIR operation that says whether one code is a kind of another |
| `$translate` | The FHIR operation that translates a code with a concept map |
| `$validate-code` | The FHIR operation that checks a code, and optionally its display, against a code system or a value set |
| Affiliate Licence | The licence an organisation or person needs to use SNOMED CT; free in member countries and low-income economies ([Part 4](../04-snomed-ct-in-practice/#licensing)) |
| Answer list | A LOINC list of answers for a question, with codes starting `LA` and a list code starting `LL`; normative, preferred or example ([Part 5](../05-loinc/#answer-lists)) |
| ATC | Anatomical Therapeutic Chemical classification: medicines grouped by organ system and class, in five levels, maintained by a WHO Collaborating Centre |
| Attribute | In SNOMED CT, a relationship type used to define concepts, such as *Causative agent* or *Finding site* |
| Binding | The link between a data element and the value set its codes must come from |
| Binding strength | How strictly a binding applies: `required`, `extensible`, `preferred` or `example` ([Part 8](../08-value-set-design/#binding-strengths)) |
| Category (ICD) | A code in ICD, such as `O14` in ICD-10 or `JA24` in ICD-11, which may have subcategories |
| Check digit | A last digit computed from the others, to catch typing mistakes: SNOMED CT uses the Verhoeff algorithm, LOINC a mod 10 algorithm |
| Classification | A code system built for counting: every case goes into exactly one category, with residual categories for the rest. ICD is a classification ([Part 6](../06-icd-10-and-icd-11/#classification-versus-terminology)) |
| Cluster (ICD-11) | A stem code joined to extension codes or other stem codes with `&` or `/`, such as `NC72.2&XK8G` |
| Code | A short identifier for a concept in a code system |
| Code system | A managed set of codes and their meanings, such as SNOMED CT or LOINC; in FHIR, also the `CodeSystem` resource that describes one |
| `Coding` | The FHIR data type holding one code: `system`, `version`, `code`, `display` |
| `CodeableConcept` | The FHIR data type holding one or more `Coding`s for the same meaning, plus text |
| Compositional grammar | SNOMED CT's syntax for writing post-coordinated expressions |
| Concept | A clinical idea with one meaning. In SNOMED CT, each concept has an identifier, descriptions and relationships |
| Concept map | A set of mappings from codes in one code system to codes in another; in FHIR, the `ConceptMap` resource ([Part 9](../09-mapping/)) |
| Concept model | The rules for which attributes may define which kinds of SNOMED CT concepts |
| CQL | Clinical Quality Language, the HL7 language for clinical logic, which refers to value sets by URL ([CQL guide](../../cql/)) |
| CVX | Vaccines Administered, a code set from the US CDC, used in immunization software |
| Description | A term for a SNOMED CT concept: a fully specified name, a preferred term or a synonym |
| Designation | Any term for a code in a FHIR `CodeSystem`: the display, synonyms, or terms in other languages |
| Display | The human-readable text for a code, as given by the code system |
| ECL | Expression Constraint Language: SNOMED CT's query language for sets of concepts, such as `<< 398254007` ([Part 4](../04-snomed-ct-in-practice/#the-expression-constraint-language)) |
| Edition | A SNOMED CT release for a country or organisation: the International Edition plus that country's extensions |
| Entity id (ICD-11) | The numeric identifier of an ICD-11 entity in the foundation, such as `479404771`; some FHIR guidance puts it in `Coding.code` |
| Equivalence | In an R4 `ConceptMap`, how a target relates to its source: `equivalent`, `wider`, `narrower` and others ([Part 9](../09-mapping/#saying-how-source-and-target-relate)) |
| Expansion | The list of codes a value set contains at a point in time, with the code system versions used ([Part 8](../08-value-set-design/#expansions)) |
| Extension (SNOMED CT) | Content added to SNOMED CT by a member country or organisation, in its own namespace and modules |
| Extension code (ICD-11) | An ICD-11 code starting with `X` that adds detail to a stem code: laterality, severity, a medicament and more |
| Foundation (ICD-11) | The large underlying collection of ICD-11 entities, from which linearisations are drawn |
| Fully specified name (FSN) | The unique, unambiguous description of a SNOMED CT concept, ending in a semantic tag such as `(disorder)` |
| Global Patient Set (GPS) | A free subset of SNOMED CT (identifiers, fully specified names and preferred terms, without the hierarchy), under CC BY-ND 4.0 |
| Extensional definition | A value set defined by listing its codes one by one ([Part 2](../02-core-ideas/)) |
| Hierarchy | The structure of *is a* relationships that places each concept under more general ones |
| ICD-10 | The tenth revision of WHO's International Classification of Diseases, still the most used for statistics |
| ICD-11 | The eleventh revision, in effect since 1 January 2022 |
| ICD-API | WHO's web API for ICD-11 (and ICD-10), also available as a container to run yourself ([Part 6](../06-icd-10-and-icd-11/#the-who-icd-11-api)) |
| Implicit value set | A value set defined by a URL pattern rather than a resource, such as `http://snomed.info/sct?fhir_vs=ecl/…` |
| Inactive concept | A concept withdrawn from active use; it keeps its code, so old records stay readable ([Part 4](../04-snomed-ct-in-practice/#inactive-concepts)) |
| Intensional definition | A value set defined by rules, such as “Pre-eclampsia and everything under it”, so its contents follow the code system ([Part 2](../02-core-ideas/)) |
| Is a | The subtype relationship: Severe pre-eclampsia *is a* Pre-eclampsia |
| Linearisation (ICD-11) | A classification drawn from the foundation for one purpose; the MMS is the main one |
| LOINC | Logical Observation Identifiers Names and Codes: codes for tests, measurements and questions ([Part 5](../05-loinc/)) |
| LOINC part | A building block of LOINC names, such as a component or a specimen, with a code starting `LP` |
| Map | See concept map |
| MLDS | Member Licensing and Distribution Service: where SNOMED CT releases are licensed and downloaded |
| MMS | Mortality and Morbidity Statistics, the ICD-11 linearisation used for coding |
| MRCM | Machine Readable Concept Model: SNOMED CT's concept model in a form software can check expressions against |
| Module | A SNOMED CT unit of content with its own identifier, such as the international core module or a national extension |
| Namespace | A seven-digit number SNOMED International gives an organisation, so the identifiers it creates in its extension never clash with anyone else's |
| National release centre | The body that manages SNOMED CT in a member country |
| Normalised code | The form a terminology server converts a code into, such as an ICD-11 entity id for a short code |
| Panel | A LOINC code that groups other LOINC codes, for a set of tests or a form |
| Post-coordination | Combining codes to express a meaning that has no single code ([Part 2](../02-core-ideas/)) |
| Pre-coordination | One code that holds a whole meaning, such as *Severe pre-eclampsia* |
| Preferred term | The description of a SNOMED CT concept shown to users in a given language |
| Reference set (refset) | A SNOMED CT list of components (usually concepts) for a purpose, distributed with the release ([Part 4](../04-snomed-ct-in-practice/#reference-sets)) |
| Refinement | In SNOMED CT, the part of an expression or ECL query after `:` that adds or requires attribute values |
| Residual category | An ICD category for “other specified” or “unspecified” cases; in ICD-11 codes ending in `Y` or `Z` |
| RF2 | Release Format 2: the tab-separated files SNOMED CT is distributed in |
| SCTID | A SNOMED CT identifier: up to 18 digits, with a partition identifier and a check digit |
| SDC | Structured Data Capture, the HL7 FHIR implementation guide for forms built on `Questionnaire` |
| Semantic tag | The word in brackets at the end of an FSN that says which hierarchy the concept is in |
| SNOMED CT | The most comprehensive clinical terminology, with more than 360,000 concepts ([Part 3](../03-snomed-ct-the-model/)) |
| Stem code (ICD-11) | An ICD-11 code that can be used alone, such as `JA24.1` |
| Subsumption | One concept containing another through the hierarchy: Pre-eclampsia subsumes Severe pre-eclampsia |
| Synonym | Another accepted term for a SNOMED CT concept |
| Terminology | A code system whose concepts are defined and related to each other; often used for any code system |
| Terminology server | A server that knows code systems, value sets and maps, and answers standard operations about them ([Part 10](../10-terminology-server-operations/), [Part 11](../11-running-a-terminology-server/)) |
| tx.fhir.org | The public FHIR terminology server for the FHIR community, used in this guide's examples |
| UCUM | Unified Code for Units of Measure: case-sensitive codes for units, such as `mm[Hg]` ([Part 7](../07-other-code-systems/#ucum-units-of-measure)) |
| Value set | A selection of codes, from one or more code systems, for a purpose; in FHIR, the `ValueSet` resource ([Part 8](../08-value-set-design/)) |
| Version URI | A SNOMED CT edition and version written as a URI, such as `http://snomed.info/sct/900000000000207008/version/20260701` |

---
title: "Glossary"
description: "Glossary for the terminologies guide: the terms used for code systems, SNOMED CT, LOINC, ICD, value sets, maps and terminology servers."
sidebar:
  order: 20
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| Affiliate Licence | The licence an organisation or person needs to use SNOMED CT; free in member countries and low-income economies ([Part 4](../snomed-ct-in-practice/#licensing)) |
| Answer list | A LOINC list of answers for a question, with codes starting `LA` and a list code starting `LL`; normative, preferred or example ([Part 5](../loinc/#answer-lists)) |
| Antibody | A protein the body makes against an infection; laboratory tests detect IgM and IgG antibodies |
| Antigen | The part of a germ or vaccine that the immune system recognises; vaccines are grouped by the antigens they contain |
| Association reference set | A SNOMED CT reference set that links an inactive concept to active ones, such as REPLACED BY or ALTERNATIVE; outside the Global Patient Set |
| ATC | Anatomical Therapeutic Chemical classification: medicines grouped by organ system and class, in five levels, maintained by a WHO Collaborating Centre |
| Attribute | In SNOMED CT, a relationship type used to define concepts, such as *Causative agent* or *Finding site* |
| Binding | The link between a data element and the value set its codes must come from |
| Binding strength | How strictly a binding applies: `required`, `extensible`, `preferred` or `example` ([Part 8](../value-set-design/#binding-strengths)) |
| Canonical URL | The URL that identifies a definition, such as a value set or code system, wherever it is used; with a version, one exact version |
| Category (ICD) | A code in ICD, such as `O14` in ICD-10 or `JA24` in ICD-11, which may have subcategories |
| Check digit | A last digit computed from the others, to catch typing mistakes: SNOMED CT uses the Verhoeff algorithm, LOINC a mod 10 algorithm |
| CIEL | Columbia International eHealth Laboratory's concept dictionary, used by OpenMRS and Bahmni and distributed through Open Concept Lab |
| ClaML | Classification Markup Language, the XML format in which WHO distributes ICD-10 |
| Classification | A code system built for counting: every case goes into exactly one category, with residual categories for the rest. ICD is a classification ([Part 6](../icd-10-and-icd-11/#classification-versus-terminology)) |
| Cluster (ICD-11) | A stem code joined to extension codes or other stem codes with `&` or `/`, such as `NC72.2&XK8G` |
| Code | A short identifier for a concept in a code system |
| Code system | A managed set of codes and their meanings, such as SNOMED CT or LOINC; in FHIR, also the `CodeSystem` resource that describes one |
| `CodeableConcept` | The FHIR data type holding one or more `Coding`s for the same meaning, plus text |
| CodeSystem supplement | A CodeSystem with `content` `supplement` that adds names or properties to another code system's concepts without changing it |
| `Coding` | The FHIR data type holding one code: `system`, `version`, `code`, `display` |
| Compositional grammar | SNOMED CT's syntax for writing post-coordinated expressions |
| Concept | A clinical idea with one meaning. In SNOMED CT, each concept has an identifier, descriptions and relationships |
| Concept map | A set of mappings from codes in one code system to codes in another; in FHIR, the `ConceptMap` resource ([Part 9](../mapping/)) |
| Concept model | The rules for which attributes may define which kinds of SNOMED CT concepts |
| CQL | Clinical Quality Language, the HL7 language for clinical logic, which refers to value sets by URL ([CQL guide](../../cql/)) |
| CRVS | Civil registration and vital statistics: the registration of births and deaths, and the statistics made from them |
| CVX | Vaccines Administered, a code set from the US CDC, used in immunisation software |
| Description | A term for a SNOMED CT concept: a fully specified name, a preferred term or a synonym |
| Designation | Any term for a code in a FHIR `CodeSystem`: the display, synonyms, or terms in other languages |
| Display | The human-readable text for a code, as given by the code system |
| DORIS | WHO's tool that selects the underlying cause of death from a death certificate with ICD-11's mortality rules |
| ECL | Expression Constraint Language: SNOMED CT's query language for sets of concepts, such as `<< 398254007` ([Part 4](../snomed-ct-in-practice/#the-expression-constraint-language)) |
| Eclampsia | Pre-eclampsia with seizures; the capstone's pre-eclampsia value set leaves it out on purpose ([Part 8](../value-set-design/#document-the-value-set)) |
| Edition | A SNOMED CT release for a country or organisation: the International Edition plus that country's extensions |
| ELISA | Enzyme-linked immunosorbent assay, a common immunoassay |
| Entity id (ICD-11) | The numeric identifier of an ICD-11 entity in the foundation, such as `479404771`; some FHIR guidance puts it in `Coding.code` |
| Equivalence | In an R4 `ConceptMap`, how a target relates to its source: `equivalent`, `wider`, `narrower` and others ([Part 9](../mapping/#saying-how-source-and-target-relate)) |
| `$expand` | The FHIR operation that returns the codes in a value set, as an expansion ([Part 10](../terminology-server-operations/)) |
| Expansion | The list of codes a value set contains at a point in time, with the code system versions used ([Part 8](../value-set-design/#expansions)) |
| Extension (FHIR) | An element added to a FHIR resource outside the base specification, identified by a URL |
| Extension (SNOMED CT) | Content added to SNOMED CT by a member country or organisation, in its own namespace and modules |
| Extension code (ICD-11) | An ICD-11 code starting with `X` that adds detail to a stem code: laterality, severity, a medicament and more |
| Extensional definition | A value set defined by listing its codes one by one ([Part 2](../core-ideas/)) |
| Foundation (ICD-11) | The large underlying collection of ICD-11 entities, from which linearisations are drawn |
| Fully specified name (FSN) | The unique, unambiguous description of a SNOMED CT concept, ending in a semantic tag such as `(disorder)` |
| Global Patient Set (GPS) | A free subset of SNOMED CT (identifiers, fully specified names and preferred terms, without the hierarchy), under CC BY-ND 4.0 |
| HELLP syndrome | A form of pre-eclampsia with haemolysis, elevated liver enzymes and low platelets; ICD-10 and ICD-11 give it its own code, beside severe pre-eclampsia |
| Hierarchy | The structure of *is a* relationships that places each concept under more general ones |
| History supplement | An ECL filter, such as `{{ +HISTORY-MIN }}`, that adds inactive concepts associated with the results |
| HL7 version 2 (HL7 v2) | The older, pipe-delimited messaging standard still used inside most hospitals for admissions, orders and results |
| ICD-10 | The tenth revision of WHO's International Classification of Diseases, still the most used for statistics |
| ICD-11 | The eleventh revision, in effect since 1 January 2022 |
| ICD-API | WHO's web API for ICD-11 (and ICD-10), also available as a container to run yourself ([Part 6](../icd-10-and-icd-11/#the-who-icd-11-api)) |
| ICPC | WONCA's International Classification of Primary Care (ICPC-2, ICPC-3) |
| IgG | The antibody that lasts after infection or vaccination; it shows immunity and does not confirm a current case |
| IgM | The antibody that appears early in an infection; measles IgM in serum confirms a recent measles infection |
| IHE (Integrating the Healthcare Enterprise) | An organisation that writes profiles: specifications of how to use standards such as HL7, FHIR and DICOM together for one job, such as sharing documents or finding a patient's records |
| Immunoassay | A laboratory method that detects a substance, such as an antibody, by its binding to another; abbreviated IA in LOINC names |
| Implicit value set | A value set defined by a URL pattern rather than a resource, such as `http://snomed.info/sct?fhir_vs=ecl/…` |
| Inactive concept | A concept withdrawn from active use; it keeps its code, so old records stay readable ([Part 4](../snomed-ct-in-practice/#inactive-concepts)) |
| Intensional definition | A value set defined by rules, such as “Pre-eclampsia and everything under it”, so its contents follow the code system ([Part 2](../core-ideas/)) |
| Is a | The subtype relationship: in the guide's invented teaching codes, `T-1213` *Severe form of example disorder A* *is a* `T-1211` *Example disorder A* |
| JSON-LD | JSON for linked data; the format of the WHO ICD-API's answers |
| Linearisation (ICD-11) | A classification drawn from the foundation for one purpose; the MMS is the main one |
| Linguistic variant | A LOINC translation of names into another language |
| Live attenuated | A vaccine made from a weakened living virus, such as measles vaccine |
| LOINC | Logical Observation Identifiers Names and Codes: codes for tests, measurements and questions ([Part 5](../loinc/)) |
| LOINC part | A building block of LOINC names, such as a component or a specimen, with a code starting `LP` |
| `$lookup` | The FHIR operation that returns a code's display and properties |
| Map | See concept map |
| MapTo | LOINC's table of replacements for deprecated codes |
| MLDS | Member Licensing and Distribution Service: where SNOMED CT releases are licensed and downloaded |
| MMS | Mortality and Morbidity Statistics, the ICD-11 linearisation used for coding |
| Module | A SNOMED CT unit of content with its own identifier, such as the international core module or a national extension |
| Monovalent | A vaccine against one disease; combination vaccines such as MMR protect against several |
| MRCM | Machine Readable Concept Model: SNOMED CT's concept model in a form software can check expressions against |
| NAA | Nucleic acid amplification, the LOINC method class for tests such as PCR that detect a germ's genetic material |
| Namespace | A seven-digit number SNOMED International gives an organisation, so the identifiers it creates in its extension never clash with anyone else's |
| National release centre | The body that manages SNOMED CT in a member country |
| Normal form | The standard way a terminology server writes an expression, so that two ways of writing the same meaning compare equal, such as `80146002:{260870009=25876001}` ([Part 3](../snomed-ct-the-model/#post-coordinated-expressions)) |
| Normalised code | The form a terminology server converts a code into, such as an ICD-11 entity id for a short code |
| OMOP | The OHDSI Common Data Model for observational research, which maps source codes to standard concepts ([analytics guide](../../analytics/omop-vocabularies/)) |
| Option set | DHIS2's list of the allowed coded answers for a data element: a local code list ([Part 12](../terminology-in-practice/#forms-capturing-codes-at-the-source)) |
| Panel | A LOINC code that groups other LOINC codes, for a set of tests or a form |
| Parameters | The FHIR resource that carries an operation's inputs and outputs as named values |
| Polyhierarchy | A hierarchy in which a concept can have more than one parent, as in SNOMED CT; not a tree ([Part 2](../core-ideas/#hierarchies-and-subsumption)) |
| Post-coordination | Combining codes to express a meaning that has no single code ([Part 2](../core-ideas/)) |
| Pre-coordination | One code that holds a whole meaning, such as *Severe pre-eclampsia* |
| Pre-eclampsia | High blood pressure in pregnancy with signs of organ damage, often protein in the urine; one of the guide's two running examples |
| Preferred term | The description of a SNOMED CT concept shown to users in a given language |
| Proteinuria | Protein in the urine, one of the signs of pre-eclampsia |
| Puerperium | The weeks after childbirth |
| Reference set (refset) | A SNOMED CT list of components (usually concepts) for a purpose, distributed with the release ([Part 4](../snomed-ct-in-practice/#reference-sets)) |
| Refinement | In SNOMED CT, the part of an expression or ECL query after `:` that adds or requires attribute values |
| Residual category | An ICD category for “other specified” or “unspecified” cases; in ICD-11 codes ending in `Y` or `Z` |
| RF2 | Release Format 2: the tab-separated files SNOMED CT is distributed in |
| Roll-up | Grouping coded data by hierarchy, so that a count for a concept includes every kind of it ([Part 12](../terminology-in-practice/#analytics-grouping-by-hierarchy)) |
| SCTID | A SNOMED CT identifier: up to 18 digits, with a partition identifier and a check digit |
| SDC | Structured Data Capture, the HL7 FHIR implementation guide for forms built on `Questionnaire` |
| Semantic tag | The word in brackets at the end of an FSN that says which hierarchy the concept is in |
| Serum | The liquid part of blood after clotting; the specimen (LOINC system `Ser`) for most antibody tests |
| Situation with explicit context | The SNOMED CT hierarchy (`243796009`) for concepts that carry their own context, such as family history or past history |
| SNOMED CT | The most comprehensive clinical terminology, with more than 360,000 concepts ([Part 3](../snomed-ct-the-model/)) |
| Stem code (ICD-11) | An ICD-11 code that can be used alone, such as `JA24.1` |
| `$subsumes` | The FHIR operation that says whether one code is a kind of another |
| Subsumption | One concept containing another through the hierarchy: in the guide's invented teaching codes, `T-1211` *Example disorder A* subsumes `T-1213` *Severe form of example disorder A* |
| Synonym | Another accepted term for a SNOMED CT concept |
| Teaching codes | The guide's invented code system (`T-1000` and so on), with made-up names such as *Example disorder A*, that copies only the structure of a clinical terminology, to teach hierarchy, subsumption and attributes on a local server; not SNOMED CT ([How to use this guide](../#the-teaching-codes)) |
| Terminology | A code system whose concepts are defined and related to each other; often used for any code system |
| Terminology server | A server that knows code systems, value sets and maps, and answers standard operations about them ([Part 10](../terminology-server-operations/), [Part 11](../running-a-terminology-server/)) |
| TerminologyCapabilities | The resource a FHIR server returns for `metadata?mode=terminology`, listing the code systems and versions it holds |
| Titre | A measured amount of antibody, reported as a number, not as positive or negative |
| `$translate` | The FHIR operation that translates a code with a concept map |
| tx-resource | An operation parameter that sends a CodeSystem or ValueSet with one request, so the server can use it without holding it |
| tx.fhir.org | The public FHIR terminology server for the FHIR community, used in this guide's examples |
| UCUM | Unified Code for Units of Measure: case-sensitive codes for units, such as `mm[Hg]` ([Part 7](../other-code-systems/#ucum-units-of-measure)) |
| Underlying cause of death | The condition that started the chain of events leading to death, chosen by WHO's coding rules; the cause mortality statistics count |
| `$validate-code` | The FHIR operation that checks a code, and optionally its display, against a code system or a value set |
| Value set | A selection of codes, from one or more code systems, for a purpose; in FHIR, the `ValueSet` resource ([Part 8](../value-set-design/)) |
| Verification status | In FHIR, `Condition.verificationStatus`: whether a diagnosis is provisional, confirmed, refuted or entered in error |
| Version URI | A SNOMED CT edition and version written as a URI, such as `http://snomed.info/sct/900000000000207008/version/20260701` |

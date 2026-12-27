---
title: "Glossary"
description: "Glossary for the WHO SMART Guidelines guide: the layers, DAK components, L3 artifacts, operations and tools, with the few FHIR and CQL terms the guide uses."
sidebar:
  order: 20
  label: "Glossary"
---

Some words mean different things in different guides: [Words that change meaning](../../words/) lists them.

| Term | Meaning |
| --- | --- |
| ActivityDefinition | A FHIR template for one kind of action, such as “propose a measles vaccine”; `$apply` turns it into a request resource |
| ADX | Aggregate Data Exchange, IHE's XML format for aggregate counts, which DHIS2 accepts; mADX is its FHIR sibling |
| Alias | In FSH, a short name such as `$ICD11` for a long canonical URL, defined in `Aliases.fsh`; in CQL, the short name given to an included library with `called` |
| Antigen | In this guide, as in the DAK, the disease a vaccine protects against, such as measles; the DAK groups its tables by antigen, one sheet each from BCG to varicella, with one or more tables per antigen |
| Applicability condition | A condition on a `PlanDefinition` action, usually the name of a CQL expression; the action is proposed only when it is true |
| `$apply` | The FHIR operation that runs a `PlanDefinition` (or `ActivityDefinition`) for a patient and returns the proposed actions: in R4, a `CarePlan` with a `RequestGroup` |
| ATC | The Anatomical Therapeutic Chemical classification of medicines, maintained by the WHO Collaborating Centre for Drug Statistics Methodology in Oslo; WHO's vaccine value sets include ATC codes such as `J07BD` |
| bOPV | Bivalent oral polio vaccine, a live vaccine; see OPV |
| BPMN | Business Process Model and Notation, the diagram standard the DAK uses for workflows |
| Bundle | A FHIR resource that holds other resources, such as a patient's record for a test, or the result of `$r5.apply` |
| Business process | A DAK workflow, such as *D. Administer vaccine*, drawn in BPMN with numbered steps |
| Canonical URL | The permanent identifier of a knowledge resource, such as `http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission`; it does not need to resolve on the web |
| CarePlan | The FHIR resource R4 `$apply` returns, containing the `RequestGroup` and the proposed requests |
| Category option combo | In DHIS2, one cell of a split of a data element, such as *Fixed, <1y* |
| Clinical reasoning | The part of FHIR (and of servers such as HAPI FHIR) that runs knowledge artifacts: `$apply`, `$evaluate-measure` and related operations |
| Code system | A set of codes and their meanings. SMART IGs define their own, such as `IMMZ.Z`, for DAK concepts |
| CodeableConcept | The FHIR data type for a coded value: a list of codings for the same meaning, plus optional text; `Immunization.vaccineCode` is one |
| Coding | One code in a CodeableConcept: a `system` (the code system's URL), a `code` and an optional `display` |
| Cold chain | The refrigerated storage and transport that keeps vaccines usable from manufacturer to clinic |
| CommunicationRequest | A request to tell someone something; SMART IGs use it to carry guidance text for the health worker |
| Concept map | A FHIR resource that records how codes in one system relate to codes in another, such as DAK codes to ICD-11 |
| Contained resource | A resource kept inside another, with an id that starts with `#` when referred to; R4 `$apply` returns its requests contained in the CarePlan |
| Continuous build | The latest, unreleased build of an IG, published automatically on every change at `build.fhir.org`; not for building on |
| Contraindication | A condition that makes a vaccine unsafe or needs clinical judgement, such as pregnancy or severe immunosuppression for measles vaccine; checked by the D5 tables |
| CPG | The HL7 FHIR Clinical Practice Guidelines IG (version 2.0.0), which defines how to represent guidelines as recommendation, strategy and pathway definitions |
| CQL | Clinical Quality Language, the HL7 language for clinical logic; see the [CQL guide](../../cql/) |
| CRMI | The HL7 Canonical Resource Management Infrastructure IG, which defines how knowledge artifacts are versioned, packaged and published |
| D2, D5, D18 | Activities in the immunisations DAK: D2 determines which vaccines are due, D5 checks for contraindications, D18 determines when the next dose is due |
| DAK | Digital Adaptation Kit, the L2 layer: a guideline's personas, workflows, data, logic, indicators and requirements, written for people and independent of software |
| Data dictionary | The DAK component listing every data element, with its type, valid values, conditions and code mappings |
| Data element | One item in the data dictionary, such as *Date of birth*; identified as `IMMZ.C.DE.10` in the DAK spreadsheet and code `DE10` in the IG's `IMMZ.C` code system |
| Data set | In DHIS2, a reporting form, such as a monthly child health report |
| DDCC | WHO's *Digital Documentation of COVID-19 Certificates* IG; the immunizations IG points to its actor and transaction definitions |
| Decision table | The DAK's form for decision logic: rows of inputs and the output they lead to, plus guidance and references |
| Defaulter | A person who missed a dose that was due; scheduling logic and overdue dates exist partly to find defaulters |
| DMN | Decision Model and Notation, an OMG standard for decision tables; the DAK's tables adapt it |
| Dose 0 | A *Type of dose* in the DAK: an early dose outside the primary series, such as MCV0, which the DAK's measles table considers at 6 to 9 months. WHO's measles decision logic does not count it towards the primary series |
| Draft (request) | A request with `status` `draft`: proposed, not yet acted on. WHO's D2 plans propose doses as draft MedicationRequests, which D5 reads back |
| Dynamic value | An expression on a `PlanDefinition` action that sets a field of the resulting request, such as the guidance text |
| ECA rule | Event-condition-action rule, the kind of `PlanDefinition` that SMART decision tables use |
| Effective data requirements | A contained `Library` on a published PlanDefinition that lists every CQL expression the plan depends on, across all included libraries |
| EIR | Electronic immunisation registry: the system that holds each person's immunisation record |
| ELM | Expression Logical Model, the compiled form of CQL, as XML or JSON, that engines run |
| Encounter | A FHIR resource for one visit or contact between a patient and a health service |
| EPI | Expanded Programme on Immunization, a country's national immunisation programme |
| `$evaluate-measure` | The FHIR operation that evaluates a `Measure` for a period and returns a `MeasureReport` |
| Expansion | The full list of codes in a value set, worked out from its rules; WHO's IG stores one in 190 of its 192 value sets |
| Extension | A FHIR element added beyond the base specification, defined with a `StructureDefinition` |
| `$extract` | The SDC operation that turns a completed `QuestionnaireResponse` into FHIR resources |
| FHIR | HL7 Fast Healthcare Interoperability Resources, the data standard SMART IGs use; see the [FHIR guide](../../fhir/) |
| FHIR package | A `.tgz` file of an IG's resources, published to a registry such as packages.fhir.org and identified as `id#version` |
| FHIRPath | A path language for FHIR data, used in SDC Questionnaires for conditions and calculations |
| Fluent function | A CQL function called with a dot, as if it were a property, such as `X.getDose('1')` |
| FML | FHIR Mapping Language, the text form of a `StructureMap` |
| FSH | FHIR Shorthand, a compact language for writing FHIR profiles and instances, compiled to JSON by SUSHI |
| GDHCN | WHO's Global Digital Health Certification Network, through which countries verify each other's digital health certificates; the SMART Trust IG specifies it |
| HAPI FHIR | An open-source Java FHIR server and library; its clinical reasoning module runs `$apply` and `$evaluate-measure` in Parts 13 and 14 |
| HL7 | Health Level Seven International, the standards organisation that publishes FHIR, CQL and the CPG, CRMI and SDC IGs |
| HMIS | Health management information system, a country's aggregate reporting system, often DHIS2 |
| ICD-11 | WHO's International Classification of Diseases, 11th revision; it also has codes for vaccines, such as `XM8TF3` for MMR |
| IG | Implementation guide: a published set of FHIR resources and pages for a purpose |
| IG Publisher | HL7's Java tool that validates and builds an IG into a website and package |
| IHE (Integrating the Healthcare Enterprise) | An organisation that writes profiles: specifications of how to use standards such as HL7, FHIR and DICOM together for one job, such as sharing documents or finding a patient's records |
| Immunization | The FHIR resource for one vaccine dose given (or not given): which vaccine, when, and which dose in which series |
| Indicator | A DAK measure of performance with a numerator, a denominator and disaggregations, such as IMMZ.IND.12 |
| IPS (International Patient Summary) | An HL7 standard for a short summary of a patient's health (problems, medicines, allergies, immunisations) as a FHIR document, for care across borders and organisations |
| ISCO | The International Standard Classification of Occupations; the DAK's personas carry ISCO codes so countries can match them to job titles |
| Jekyll | A Ruby static site generator that the IG Publisher uses to render an IG's pages |
| Karate | A test framework the immunizations IG uses to state the expected `$apply` result for each test patient |
| Knowledge capability | An extension that states what a knowledge artifact is fit for: `computable`, `shareable`, `publishable`, `executable`. The current one is `cqf-knowledgeCapability`; WHO's plans use the older `cpg-knowledgeCapability` |
| L1 to L5 | The five layers: narrative guidelines (L1), DAK (L2), machine-readable IG (L3), executable software (L4), dynamic, data-driven updates (L5) |
| L4 compliance | WHO's term for software that is compliant with both the L2 requirements and the L3 content; self-attested, with no certification |
| Library | A FHIR resource that holds a CQL library, its compiled ELM and its dependencies |
| Live vaccine | A vaccine made from weakened, living organisms, such as measles, yellow fever or oral polio vaccine; WHO's measles logic checks the value set `IMMZ.Z.LiveAttenuated` for the 4-week rule |
| Logical model | A `StructureDefinition` that describes data independent of FHIR resources; SMART IGs have one per DAK activity, such as `IMMZD2` |
| LOINC | A code system for laboratory tests and other observations, from the Regenstrief Institute; one LOINC code is in WHO's measles value sets |
| mADX | Mobile Aggregate Data Exchange, an IHE profile for sending aggregate counts as FHIR MeasureReports |
| matchbox | An open-source FHIR server that runs StructureMap transformations and validation |
| MCV0, MCV1, MCV2 | Measles-containing vaccine doses: MCV0 is a dose given before 9 months, outside the routine series; MCV1 and MCV2 are the first and second doses of the primary series |
| Measure | The FHIR resource for an indicator: its populations, stratifiers and scoring, with CQL behind each |
| MeasureReport | The result of evaluating a `Measure`: the counts per population and stratum |
| MedicationRequest | The request resource SMART immunisation logic uses to propose (or advise against) a vaccine |
| MR, MMR, MMRV | Combination vaccines: measles–rubella; measles–mumps–rubella; and MMR with varicella |
| Observation | The FHIR resource for a measurement or finding, such as a recorded contraindication |
| Operation | A FHIR function called on a server with `$` and its name, such as `$apply`; it can take and return a `Parameters` resource |
| OPV | Oral polio vaccine, a live vaccine; bOPV is the bivalent form. WHO's guidance lets it be given at any interval from measles vaccine, but WHO's measles logic treats it like any live vaccine |
| Org unit | In DHIS2, a place in the health system's hierarchy, usually a facility |
| Parameters | A FHIR resource that carries the inputs or outputs of an operation; HAPI 9.0.0 returns `$r5.apply`'s Bundle inside one |
| Patient | The FHIR resource for the person receiving care: here, the child, with a birth date |
| Pentavalent | A combination vaccine against five diseases: diphtheria, tetanus, pertussis, hepatitis B and Hib |
| Persona | A DAK description of a type of user or client, often with an ISCO occupation code |
| PlanDefinition | A FHIR resource describing actions and when to take them; a decision table becomes one |
| Population | A group of patients or events in a `Measure`: initial population, denominator, numerator and exclusions |
| Population basis | Whether a `Measure` counts patients (`boolean`, as IMMZ.IND.12 does) or resources such as immunisations |
| Primary series | A *Type of dose* in the DAK: the routine doses of a vaccine's schedule, such as MCV1 and MCV2. The data sits in `Immunization.protocolApplied.series`, and the measles logic counts only doses whose series is `Primary series` |
| Profile | A constrained version of a FHIR resource, such as `IMMZImmunization` (id `IMMZ.Immunization`) |
| Proportion | A `Measure` scoring: numerator divided by denominator |
| Questionnaire | A FHIR form definition; SMART IGs have one per data-capture step |
| `$r5.apply` | HAPI FHIR's version of `$apply` that returns the requests in a Bundle, as CPG describes, instead of a CarePlan. HAPI 9.0.0 sends the Bundle inside a `Parameters` resource ([Part 13](../capstone/#step-8-the-same-on-a-real-engine)) |
| Recommendation definition | The CPG profile of `PlanDefinition` used for a single recommendation; SMART decision tables use it |
| RequestGroup | A set of proposed requests that belong together; `RequestOrchestration` in FHIR R5 |
| Retrieve | A CQL expression in square brackets, such as `[Immunization]`, that fetches the patient's data of one type |
| Rule set | In FSH, a named, reusable block of rules, applied with `insert`, such as `AddWithExpand` |
| Scheduling logic | The DAK component that computes when doses are due, not just whether they are |
| SDC | The HL7 Structured Data Capture IG (version 3.0.0): advanced Questionnaire features, population and extraction |
| Semantic versioning | Version numbers as major.minor.patch, which the starter kit requires for IGs |
| SMART Base | WHO's base IG for all SMART Guidelines, with shared definitions such as the nine DAK components |
| SMART Guidelines | WHO's approach to Standards-based, Machine-readable, Adaptive, Requirements-based and Testable guidelines |
| SMART Trust | WHO's IG for the GDHCN: how countries sign and verify digital health certificates |
| `smart-work` | The folder at the root of this guide's repository where the labs keep WHO's clone and packages; git ignores it |
| SNOMED CT | A large clinical terminology owned by SNOMED International; WHO's measles value set lists one SNOMED CT code |
| Starter kit | WHO's guide for IG authors: SOPs for setting up, writing and validating an IG |
| Stratifier | A breakdown of a `Measure`'s counts, such as by sex or age group |
| StructureMap | A FHIR resource that maps data from one structure to another, such as Questionnaire answers to resources |
| Subpotent | A dose recorded as given below full strength or volume; WHO's measles logic does not count subpotent doses |
| Supplementary dose | A *Type of dose* in the DAK: an extra dose beyond the routine schedule; the DAK's measles table for it considers one only once the primary series is complete |
| SUSHI | The compiler from FSH to FHIR JSON |
| Template | The package of layouts and scripts the IG Publisher uses to render an IG, such as `who.template.root` or `fhir2.base.template` |
| Terminology server | A FHIR server that answers questions about codes, such as expanding a value set or checking whether a code is in one |
| Test scenario | A DAK case with input data and the expected result, the ninth DAK component |
| TLS (Transport Layer Security) | The encryption behind HTTPS. It protects data on the network and, with certificates, proves who the server (and, with mutual TLS, the client) is |
| Value set | A selection of codes for a purpose, such as *Measles-containing vaccines*; CQL tests codes against value sets |
| Web annex | A spreadsheet published with a DAK document, such as the data dictionary or the decision-support logic |

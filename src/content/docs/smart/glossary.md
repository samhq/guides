---
title: "Glossary"
description: "Glossary for the WHO SMART Guidelines guide: the layers, DAK components, L3 artifacts, operations and tools, with the few FHIR and CQL terms the guide uses."
sidebar:
  order: 20
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| `$apply` | The FHIR operation that runs a `PlanDefinition` (or `ActivityDefinition`) for a patient and returns the proposed actions: in R4, a `CarePlan` with a `RequestGroup` |
| `$evaluate-measure` | The FHIR operation that evaluates a `Measure` for a period and returns a `MeasureReport` |
| `$extract` | The SDC operation that turns a completed `QuestionnaireResponse` into FHIR resources |
| `$populate` | The SDC operation that pre-fills a `Questionnaire` from existing data |
| `$r5.apply` | HAPI FHIR's version of `$apply` that returns a Bundle of requests, as CPG describes, instead of a CarePlan |
| ActivityDefinition | A FHIR template for one kind of action, such as “propose a measles vaccine”; `$apply` turns it into a request resource |
| Applicability condition | A condition on a `PlanDefinition` action, usually the name of a CQL expression; the action is proposed only when it is true |
| BPMN | Business Process Model and Notation, the diagram standard the DAK uses for workflows |
| Business process | A DAK workflow, such as *D. Administer vaccine*, drawn in BPMN with numbered steps |
| Canonical URL | The permanent identifier of a knowledge resource, such as `http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission`; it does not need to resolve on the web |
| CarePlan | The FHIR resource R4 `$apply` returns, containing the `RequestGroup` and the proposed requests |
| Code system | A set of codes and their meanings. SMART IGs define their own, such as `IMMZ.Z`, for DAK concepts |
| CommunicationRequest | A request to tell someone something; SMART IGs use it to carry guidance text for the health worker |
| Concept map | A FHIR resource that records how codes in one system relate to codes in another, such as DAK codes to ICD-11 |
| CPG | The HL7 FHIR Clinical Practice Guidelines IG (version 2.0.0), which defines how to represent guidelines as recommendation, strategy and pathway definitions |
| CQL | Clinical Quality Language, the HL7 language for clinical logic; see the [CQL guide](../../cql/) |
| CRMI | The HL7 Canonical Resource Management Infrastructure IG, which defines how knowledge artifacts are versioned, packaged and published |
| DAK | Digital Adaptation Kit, the L2 layer: a guideline's personas, workflows, data, logic, indicators and requirements, written for people and independent of software |
| Data dictionary | The DAK component listing every data element, with its type, valid values, conditions and code mappings |
| Data element | One item in the data dictionary, such as *Date of birth*; identified as `IMMZ.C.DE.10` in the DAK spreadsheet and code `DE10` in the IG's `IMMZ.C` code system |
| Decision table | The DAK's form for decision logic: rows of inputs and the output they lead to, plus guidance and references |
| Dynamic value | An expression on a `PlanDefinition` action that sets a field of the resulting request, such as the guidance text |
| ECA rule | Event-condition-action rule, the kind of `PlanDefinition` that SMART decision tables use |
| ELM | Expression Logical Model, the compiled, JSON form of CQL that engines run |
| Extension | A FHIR element added beyond the base specification, defined with a `StructureDefinition` |
| FHIR | HL7 Fast Healthcare Interoperability Resources, the data standard SMART IGs use; see the [FHIR guide](../../fhir/) |
| FHIR package | A `.tgz` file of an IG's resources, published to a registry such as packages.fhir.org and identified as `id#version` |
| FML | FHIR Mapping Language, the text form of a `StructureMap` |
| FSH | FHIR Shorthand, a compact language for writing FHIR profiles and instances, compiled to JSON by SUSHI |
| HMIS | Health management information system, a country's aggregate reporting system, often DHIS2 |
| IG | Implementation guide: a published set of FHIR resources and pages for a purpose |
| IG Publisher | HL7's Java tool that validates and builds an IG into a website and package |
| Indicator | A DAK measure of performance with a numerator, a denominator and disaggregations, such as IMMZ.IND.12 |
| Karate | A test framework the immunizations IG uses to state the expected `$apply` result for each test patient |
| L1 to L5 | The five layers: narrative guidelines (L1), DAK (L2), machine-readable IG (L3), executable software (L4), dynamic, data-driven updates (L5) |
| L4 compliance | WHO's term for software that is compliant with both the L2 requirements and the L3 content; self-attested, with no certification |
| Library | A FHIR resource that holds a CQL library, its compiled ELM and its dependencies |
| Logical model | A `StructureDefinition` that describes data independent of FHIR resources; SMART IGs have one per DAK activity, such as `IMMZD2` |
| Measure | The FHIR resource for an indicator: its populations, stratifiers and scoring, with CQL behind each |
| MeasureReport | The result of evaluating a `Measure`: the counts per population and stratum |
| MedicationRequest | The request resource SMART immunization logic uses to propose (or advise against) a vaccine |
| Persona | A DAK description of a type of user or client, often with an ISCO occupation code |
| PlanDefinition | A FHIR resource describing actions and when to take them; a decision table becomes one |
| Population | A group of patients or events in a `Measure`: initial population, denominator, numerator and exclusions |
| Profile | A constrained version of a FHIR resource, such as `IMMZImmunization` (id `IMMZ.Immunization`) |
| Questionnaire | A FHIR form definition; SMART IGs have one per data-capture step |
| Recommendation definition | The CPG profile of `PlanDefinition` used for a single recommendation; SMART decision tables use it |
| RequestGroup | A set of proposed requests that belong together; `RequestOrchestration` in FHIR R5 |
| Scheduling logic | The DAK component that computes when doses are due, not just whether they are |
| SDC | The HL7 Structured Data Capture IG (version 3.0.0): advanced Questionnaire features, population and extraction |
| Semantic versioning | Version numbers as major.minor.patch, which the starter kit requires for IGs |
| SMART Base | WHO's base IG for all SMART Guidelines, with shared definitions such as the nine DAK components |
| SMART Guidelines | WHO's approach to Standards-based, Machine-readable, Adaptive, Requirements-based and Testable guidelines |
| Starter kit | WHO's guide for IG authors: SOPs for setting up, writing and validating an IG |
| Stratifier | A breakdown of a `Measure`'s counts, such as by sex or age group |
| StructureMap | A FHIR resource that maps data from one structure to another, such as Questionnaire answers to resources |
| SUSHI | The compiler from FSH to FHIR JSON |
| Test scenario | A DAK case with input data and the expected result, the ninth DAK component |
| Value set | A selection of codes for a purpose, such as *Measles-containing vaccines*; CQL tests codes against value sets |

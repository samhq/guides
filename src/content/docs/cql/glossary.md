---
title: "Glossary"
description: "Glossary for the CQL guide."
sidebar:
  order: 21
  label: "Glossary"
---

| Term | Meaning |
| --- | --- |
| Alias | The name for the current item in a query, such as `O` in `[Observation] O` |
| ANTLR4 | The parser generator whose grammar files (`cql.g4`, `fhirpath.g4`) define CQL’s syntax |
| Bundle | A FHIR resource that holds other resources: a collection, a transaction to apply together, or search results |
| Canonical URL | The permanent URL that identifies a FHIR definition, such as a value set, library or measure, wherever it is stored |
| Care gap | A patient for whom a measure shows recommended care has not happened; `$care-gaps` lists them as open or closed |
| CDS Hooks | A standard for calling decision support services from clinical systems at set moments |
| CodeableConcept | The FHIR type for a coded value: one or more codings (system and code) plus optional text |
| Compartment | The set of FHIR resources that belong to one patient (or practitioner), used to scope Patient context |
| Context | Whose data expressions see: Patient, Unfiltered, Practitioner and others |
| Data provider | The engine component that reads properties of data and answers retrieves |
| Data requirements | The resource types, codes and date ranges a library needs, computed from its ELM |
| Definition | A named expression: `define "Name": ...` |
| DEQM | Da Vinci Data Exchange for Quality Measures, a US FHIR IG for reporting measures and care gaps |
| Direct reference code | A single code declared with `code "Name": '...' from "System"` |
| eCQM / dQM | Electronic clinical quality measure / digital quality measure |
| EHR | Electronic health record: the clinical system where most data CQL reads is recorded |
| ELM | Expression Logical Model: the machine-readable tree form of CQL, in JSON or XML |
| Engine | Software that evaluates ELM against data |
| Equivalence (`~`) | A looser equality: ignores case for strings and display for codes, and never returns null |
| FHIRHelpers | The standard library that converts FHIR types to CQL types |
| Fluent function | A function called with dot syntax: `X.latest()` |
| HAPI FHIR | An open-source Java FHIR server and library; its clinical reasoning module evaluates CQL |
| HL7 | Health Level Seven International, the standards body that publishes FHIR and CQL |
| HMIS | Health management information system: a national system for aggregate health statistics, often DHIS2 |
| IG | Implementation Guide: a published set of FHIR profiles, value sets, examples and rules for one use |
| Interval | A range of ordered values with open or closed boundaries |
| LCOV | A text format for code coverage reports, which the Java CQL engine can write |
| Library | A named, versioned unit of CQL; in FHIR, stored in a Library resource |
| LOINC | The code system for laboratory tests and clinical observations, such as 4548-4 for HbA1c |
| Measure | A FHIR resource defining a quality measure’s populations by CQL definition names |
| MeasureReport | The FHIR resource holding a measure’s results |
| Model info | An XML file describing a data model’s types to the translator |
| Mutation testing | Checking a test suite by making small deliberate mistakes in the code and seeing whether a test fails |
| Negation (not done) | A record that something did not happen, and why, such as a Procedure with status `not-done` and a reason |
| OID | Object identifier: a dotted number such as `2.16.840.1.113883...`, used to identify VSAC value sets |
| PlanDefinition | A FHIR resource describing actions and the CQL conditions for them |
| Population basis | What a measure counts: patients (Boolean populations) or items such as encounters (list populations) |
| Prefetch | In CDS Hooks, data the service asks the client to send with each call, so it need not query the record |
| QI-Core | The FHIR profile set used for US quality measures |
| Retrieve | The `[Type: codes]` expression that brings data into CQL |
| Retrieve provider | The engine component that fetches data for retrieves |
| Snapshot test | A test that compares results with the results saved last time; it catches change, not mistakes |
| SNOMED CT | The large clinical terminology for findings, disorders and procedures, such as 44054006 for type 2 diabetes |
| Stratifier | A measure element that breaks results into groups, such as age bands |
| System types | CQL’s built-in types: Boolean, Integer, Decimal, String, Date, DateTime, Quantity and others |
| Terminology provider | The engine component that expands value sets and checks membership |
| Three-valued logic | Boolean logic with true, false and null (unknown) |
| Translator | Software that turns CQL into ELM; also called the compiler |
| UCUM | Unified Code for Units of Measure: the unit codes CQL quantities use, such as `'%'` and `'mg/dL'` |
| Uncertainty | The result of comparing values of different precision, which may be unknown |
| Value set | A named set of codes, possibly from several code systems |
| VSAC | Value Set Authority Center: the US NLM service that publishes value sets for US measures; needs a free UMLS licence |

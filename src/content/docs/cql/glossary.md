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
| CDS Hooks | A standard for calling decision support services from clinical systems at set moments |
| Context | Whose data expressions see: Patient, Unfiltered, Practitioner and others |
| Data provider | The engine component that reads properties of data and answers retrieves |
| Data requirements | The resource types, codes and date ranges a library needs, computed from its ELM |
| Definition | A named expression: `define "Name": ...` |
| Direct reference code | A single code declared with `code "Name": '...' from "System"` |
| ELM | Expression Logical Model: the machine-readable tree form of CQL, in JSON or XML |
| Engine | Software that evaluates ELM against data |
| eCQM / dQM | Electronic clinical quality measure / digital quality measure |
| Equivalence (`~`) | A looser equality: ignores case for strings and display for codes, and never returns null |
| FHIRHelpers | The standard library that converts FHIR types to CQL types |
| Fluent function | A function called with dot syntax: `X.latest()` |
| Interval | A range of ordered values with open or closed boundaries |
| Library | A named, versioned unit of CQL; in FHIR, stored in a Library resource |
| Measure | A FHIR resource defining a quality measure’s populations by CQL definition names |
| MeasureReport | The FHIR resource holding a measure’s results |
| Model info | An XML file describing a data model’s types to the translator |
| Mutation testing | Checking a test suite by making small deliberate mistakes in the code and seeing whether a test fails |
| PlanDefinition | A FHIR resource describing actions and the CQL conditions for them |
| QI-Core | The FHIR profile set used for US quality measures |
| Retrieve | The `[Type: codes]` expression that brings data into CQL |
| Retrieve provider | The engine component that fetches data for retrieves |
| Snapshot test | A test that compares results with the results saved last time; it catches change, not mistakes |
| System types | CQL’s built-in types: Boolean, Integer, Decimal, String, Date, DateTime, Quantity and others |
| Terminology provider | The engine component that expands value sets and checks membership |
| Three-valued logic | Boolean logic with true, false and null (unknown) |
| Translator | Software that turns CQL into ELM; also called the compiler |
| Uncertainty | The result of comparing values of different precision, which may be unknown |
| Value set | A named set of codes, possibly from several code systems |

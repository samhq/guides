---
title: "Validation and FHIRPath"
description: "Validation checks that a resource follows the base spec and any profiles it should conform to. Run it early and often: most interoperability bugs are invalid data that nobody checked."
sidebar:
  order: 11
  label: "11. Validation and FHIRPath"
---

Validation checks that a resource follows the base spec and any profiles it should conform to. Run it early and often: most interoperability bugs are invalid data that nobody checked. FHIRPath is the small expression language that FHIR uses to state rules and to navigate resources, and you will meet it everywhere.

## What validation checks

A full validator checks several layers, from simple to deep:

1. **Syntax.** Is it valid JSON or XML?
2. **Structure.** Are all the element names real? Is `birthdate` misspelled? Are there unknown elements?
3. **Cardinality.** Are required elements present, and do single elements appear only once?
4. **Data types.** Is `birthDate` a valid date? Is the id a legal id?
5. **Terminology.** Is the code in the bound value set, at the binding’s strength?
6. **Invariants.** Do the FHIRPath rules hold? For example, Patient rule `pat-1` says a contact must have a name, telecom, address or organisation.
7. **Profiles.** Does the resource meet every constraint in the profiles it claims, or that you ask about?
8. **References.** Optionally, do references resolve, and do targets conform to the expected profiles?

Business rules, such as “no appointments on public holidays,” are outside FHIR validation. Your application handles those.

## The official HL7 validator

HL7 maintains a free validator, written in Java. It is the reference implementation, and the IG Publisher uses it. Download `validator_cli.jar` from the [releases of hapifhir/org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core/releases) and run it:

```bash
# Validate against base R4
java -jar validator_cli.jar amina.json -version 4.0.1

# Validate against a profile from an IG package
java -jar validator_cli.jar amina.json -version 4.0.1 \
  -ig hl7.fhir.uv.ips#1.1.0 \
  -profile http://hl7.org/fhir/uv/ips/StructureDefinition/Patient-uv-ips
```

It downloads packages automatically and checks codes against the public terminology server `tx.fhir.org`. Add `-tx n/a` to work offline, at the cost of skipping most code checks. There is also a web version at [validator.fhir.org](https://validator.fhir.org). Both are for development: tx.fhir.org is not meant for production systems, so a validator in a live pipeline needs a terminology server of your own ([terminologies guide, Part 11](../../terminology/11-running-a-terminology-server/)).

The output is an OperationOutcome-style list of errors, warnings and information messages. **Errors** mean the resource is invalid. **Warnings** are worth reading, since many point at real interoperability problems.

## Validating on a server

Many servers offer the `$validate` operation:

```
POST [base]/Patient/$validate?profile=http://example.org/fhir/StructureDefinition/clinic-patient
Content-Type: application/fhir+json

{ "resourceType": "Patient", "...": "..." }
```

The response is an OperationOutcome. Some servers can also validate every incoming write automatically. That is convenient but slows writes down, so many teams validate in a pipeline instead.

## Validating in code

The main libraries have validators built in. HAPI FHIR in Java and Firely SDK in .NET are the most complete. [Part 14](../14-labs-curl/) shows HAPI. In Python, model libraries such as `fhir.resources` check structure and types, not profiles or terminology. Python projects often call the HL7 validator or a server’s `$validate` for full checks.

## FHIRPath in 15 minutes

**FHIRPath** is a path-based expression language for navigating and querying FHIR data. It looks a bit like XPath or JavaScript property access, and it always works on **collections**.

Given Amina’s Patient:

| Expression | Result |
| --- | --- |
| `Patient.name.family` | `'Rahman'` |
| `Patient.name.given` | `'Amina'``  (a collection of one item `) |
| `Patient.name.where(use = 'official').given.first()` | `'Amina'` |
| `Patient.telecom.where(system = 'phone').exists()` | `true` |
| `Patient.birthDate < @2000-01-01` | `true` |
| `Patient.identifier.where(system = 'http://example.org/national-id').value` | `'1988123456789'` |
| `Patient.name.count()` | `1` |
| `Patient.photo.empty()` | `true` |

And on Observations and Bundles:

| Expression | What it does |
| --- | --- |
| `Observation.value.ofType(Quantity).value` | The number, if the value is a Quantity |
| `Observation.component.where(code.coding.code = '8480-6').value.ofType(Quantity).value` | The systolic value from a blood pressure |
| `Bundle.entry.resource.ofType(Patient)` | All Patients in a Bundle |
| `Patient.extension('http://example.org/fhir/StructureDefinition/preferred-script').value` | An extension’s value |
| `Observation.subject.resolve()` | Follow a reference, where the engine can |

A few ideas make FHIRPath predictable:

- **Everything is a collection.** A single value is a collection of one. A missing value is an empty collection, not an error.
- **Empty propagates.** An operation on an empty collection usually returns empty. `Patient.deceased.not()` on a patient with no `deceased` gives empty, not `true`.
- **Paths flatten.** `Patient.name.given` collects the given names of every name into one list.
- **Useful functions:** `where()`, `select()`, `exists()`, `empty()`, `all()`, `first()`, `last()`, `count()`, `ofType()`, `iif()`, `distinct()`, `matches()` and `resolve()`.

## Where FHIRPath shows up

- **Invariants** in profiles and the core spec.
- **SearchParameter definitions.** Each search parameter’s `expression` is FHIRPath, saying which element it indexes.
- **FHIRPath Patch** for partial updates.
- **SDC forms**, for calculated fields and enable-when logic.
- **SQL on FHIR** view definitions, for analytics ([Part 13](../13-beyond-basic-rest/), and the [analytics guide](../../analytics/03-sql-on-fhir/)).
- **CQL**, which shares much of its path syntax with FHIRPath.

Good libraries exist for most stacks: [fhirpath.js](https://github.com/HL7/fhirpath.js) for JavaScript, HAPI’s FHIRPath engine for Java and Kotlin, and `fhirpathpy` for Python. The spec is at [hl7.org/fhirpath](https://hl7.org/fhirpath/).

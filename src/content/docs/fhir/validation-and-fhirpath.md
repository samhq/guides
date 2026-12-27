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

HL7 maintains a free validator, written in Java. It is the reference implementation, and the IG Publisher uses it. In the workbench it is installed as `validator`. Elsewhere, download `validator_cli.jar` (the guide uses 7.0.10) from the [releases of hapifhir/org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core/releases) and type `java -jar validator_cli.jar` wherever this page types `validator`.

`examples/fhir/validate/amina.json` is the Patient from [Part 3](../anatomy-of-a-resource/), without its made-up profile. From `examples/fhir/validate`:

```bash
validator amina.json -version 4.0.1
```

```text
*FAILURE*: 1 errors, 0 warnings, 0 notes
  Error @ Patient.identifier[0].system (line 23, col49): Example URLs are not allowed in this context (http://example.org/national-id), validating against Base FHIR Standard
```

The guide's early parts use `http://example.org/...` for identifier systems, so the examples are obviously not real. The validator refuses example URLs in places where a real system belongs. A real record uses a URI its owner controls, as the clinic's IG does from [Part 12](../writing-an-ig/) on; for learning, tell the validator to allow them:

```bash
validator amina.json -version 4.0.1 -allow-example-urls true

# Validate against a profile from an IG package
validator amina.json -version 4.0.1 -allow-example-urls true \
  -ig hl7.fhir.uv.ips#2.0.1 \
  -profile http://hl7.org/fhir/uv/ips/StructureDefinition/Patient-uv-ips
```

```text
Success: 0 errors, 0 warnings, 1 notes
  Information: All OK
...
Success: 0 errors, 0 warnings, 1 notes
  Information @ Patient.extension[0] (line 13, col6): This element does not match any known slice defined in the profile http://hl7.org/fhir/uv/ips/StructureDefinition/Patient-uv-ips|2.0.1 (this may not be a problem, but you should check that it's not intended to match a slice), validating against International Patient Summary Implementation Guide v2.0.1
```

The note is about the birthplace extension, which the IPS profile does not name; an open profile allows it. The first run loads packages and takes 15 seconds or more. `validate/run.sh` runs these three commands and checks the results; CI runs it.

It downloads packages automatically and checks codes against the public terminology server `tx.fhir.org`. Add `-tx n/a` to work offline, at the cost of skipping most code checks. There is also a web version at [validator.fhir.org](https://validator.fhir.org). Both are for development: tx.fhir.org is not meant for production systems, so a validator in a live pipeline needs a terminology server of your own ([terminologies guide, Part 11](../../terminology/running-a-terminology-server/)).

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

The main libraries have validators built in. HAPI FHIR in Java and Firely SDK in .NET are the most complete. [Part 18](../labs-java-kotlin/) shows HAPI's, in step C5. In Python, model libraries such as `fhir.resources` check structure and types, not profiles or terminology. Python projects often call the HL7 validator or a server’s `$validate` for full checks.

## FHIRPath in 15 minutes

**FHIRPath** is a path-based expression language for navigating and querying FHIR data. It looks a bit like XPath or JavaScript property access, and it always works on **collections**.

Given Amina’s Patient:

| Expression | Result |
| --- | --- |
| `Patient.name.family` | `'Rahman'` |
| `Patient.name.given` | `'Amina'` (a collection of one item) |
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

To try an expression yourself, the Python library `fhirpathpy` (in the workbench) evaluates it on a resource, from `examples/fhir`:

```bash
python3 -c "import json; from fhirpathpy import evaluate; print(evaluate(json.load(open('validate/amina.json')), 'Patient.birthDate'))"
```

It prints `['1988-04-12']`: a collection, as the next point explains.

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
- **SQL on FHIR** view definitions, for analytics ([Part 15](../beyond-basic-rest/), and the [analytics guide](../../analytics/sql-on-fhir/)).
- **CQL** (Clinical Quality Language), the language for clinical rules and quality measures, which shares much of its path syntax with FHIRPath. The [CQL guide](../../cql/) teaches it.

Good libraries exist for most stacks: [fhirpath.js](https://github.com/HL7/fhirpath.js) for JavaScript, HAPI’s FHIRPath engine for Java and Kotlin, and `fhirpathpy` for Python. The spec is at [hl7.org/fhirpath](https://hl7.org/fhirpath/).

## Things to try

1. Write a FHIRPath expression that is true when a Patient has an official name with a family name, and test it with `fhirpathpy` on `validate/amina.json`.

   <details><summary>What you should see</summary>

   `name.where(use = 'official').family.exists()`, which gives `[True]` for Amina. In Python, from `examples/fhir`: `import json; from fhirpathpy import evaluate; print(evaluate(json.load(open("validate/amina.json")), "name.where(use = 'official').family.exists()"))`.

   </details>

2. In a copy of `validate/amina.json`, change `"gender": "female"` to `"gender": "f"` and validate it. Which kind of check catches it?

   <details><summary>What you should see</summary>

   A terminology check: `gender` is bound to a required value set (`male`, `female`, `other`, `unknown`), and `f` is not in it. The validator reports that the value is not in the value set. Structure and types are fine; this is item 5 in the list at the top of this part.

   </details>

## Sources

- HL7 FHIR R4, *Validation* and the `$validate` operation ([hl7.org/fhir/R4/validation.html](https://hl7.org/fhir/R4/validation.html)); FHIRPath normative release ([hl7.org/fhirpath](https://hl7.org/fhirpath/)).
- The HL7 FHIR validator 7.0.10 ([github.com/hapifhir/org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core/releases)), run with `validate/run.sh` in December 2026.

---
title: "Data types"
description: "Resources are built from a fixed set of data types. Primitive types hold single values such as a date or a number. Complex types bundle several values, such as a name or a quantity with its unit."
sidebar:
  order: 4
  label: "4. Data types"
---

Resources are built from a fixed set of **data types**. Primitive types hold single values such as a date or a number. Complex types bundle several values, such as a name or a quantity with its unit. The same types appear in every resource, so learning them pays off quickly.

## Primitive types

| Type | Example | Notes |
| --- | --- | --- |
| `boolean` | `true` |  |
| `integer` | `42` | 32-bit signed. R5 adds `integer64`. |
| `unsignedInt` / `positiveInt` | `0` / `1` | Integers ≥ 0 and ≥ 1 |
| `decimal` | `72.50` | Precision matters: keep trailing zeros |
| `string` | `"Amina"` | Plain text, up to 1 MB |
| `markdown` | `"**Take** with food"` | A string that may hold Markdown |
| `code` | `"female"` | A string from a fixed list of values |
| `id` | `"amina-01"` | Letters, digits, `-`, `.`; up to 64 characters |
| `uri` | `"http://loinc.org"` | Any URI, used as an identifier; it may not resolve |
| `url` | `"https://example.org/report.pdf"` | A URI that is meant to be fetched |
| `canonical` | `"http://hl7.org/fhir/StructureDefinition/vitalsigns\|4.0.1"` | A URI that names a conformance resource (a resource that describes rules, such as a profile or a value set; [Part 10](../profiles-and-igs/)), optionally with `\|version` |
| `uuid` / `oid` | `"urn:uuid:53fefa32-..."` / `"urn:oid:1.2.3"` |  |
| `base64Binary` | `"SGVsbG8="` | Binary content, encoded |
| `date` | `"1988"`, `"1988-04"`, `"1988-04-12"` | Year, year-month or full date. No time zone. |
| `dateTime` | `"2026-11-03T09:30:00+06:00"` | May be partial like a date. **If a time is given, a time zone is required.** |
| `instant` | `"2026-11-03T09:30:00.123+06:00"` | Always complete, always with a time zone. Used for system timestamps. |
| `time` | `"14:30:00"` | A time of day, no date or zone |

Two rules trip up many beginners:

- **Partial dates are legal and meaningful.** A birth date of `"1988"` means “sometime in 1988.” Your code must not turn it into 1 January 1988 without thinking. That changes the meaning.
- **Decimals are not floats.** `0.1` must stay exactly `0.1`, and `1.50` must stay `1.50`, because it says the value was measured to two decimal places. Parse FHIR decimals into an exact decimal type (`Decimal` in Python, `BigDecimal` in Java), never into a binary float.

## The complex types you will use daily

**Identifier**: a business identifier.

```json
{ "use": "official", "system": "http://example.org/national-id", "value": "1988123456789" }
```

**HumanName**: a person’s name. `given` is an array, because people have several given names.

```json
{ "use": "official", "family": "Rahman", "given": ["Amina", "Begum"], "text": "Amina Begum Rahman" }
```

Names vary hugely across cultures. Many people have no family name, and many write names in more than one script. Always fill `text` when you have it, and never assume a fixed “first name, last name” structure.

**Address** and **ContactPoint**: postal address and phone or email.

```json
{ "line": ["House 12, Road 5"], "city": "Dhaka", "postalCode": "1209", "country": "BD" }
{ "system": "email", "value": "amina@example.org", "use": "home" }
```

**Coding**: one code from one code system.

```json
{ "system": "http://snomed.info/sct", "code": "44054006", "display": "Type 2 diabetes mellitus" }
```

**CodeableConcept**: a concept, expressed as one or more codings plus optional text. This is how FHIR represents almost every coded field.

```json
{
  "coding": [
    { "system": "http://snomed.info/sct", "code": "44054006", "display": "Type 2 diabetes mellitus" },
    { "system": "http://hl7.org/fhir/sid/icd-10", "code": "E11", "display": "Type 2 diabetes mellitus" }
  ],
  "text": "Type 2 diabetes"
}
```

Several codings are allowed because different systems need different code systems for the *same* idea. `text` holds what the user actually saw or typed.

**Quantity**: a number with a unit.

```json
{ "value": 6.8, "comparator": "<", "unit": "%", "system": "http://unitsofmeasure.org", "code": "%" }
```

`unit` is for humans. `system` + `code` are for computers, and the system is nearly always **UCUM**, the Unified Code for Units of Measure. `comparator` handles results like “< 6.8”. FHIR also defines restricted kinds of Quantity: `SimpleQuantity` (no comparator), `Age`, `Duration`, `Distance` and `Count`. `Money` is a separate R4 data type, with a `value` and a `currency`.

**Period** and **Range**: a span of time, and a span of quantities.

```json
{ "start": "2026-10-01", "end": "2026-10-07" }
{ "low": { "value": 4.0, "unit": "mmol/L" }, "high": { "value": 6.0, "unit": "mmol/L" } }
```

A Period with no `end` means it is still ongoing.

**Reference**: a link to another resource. [Part 5](../references/) is all about these.

**Annotation**: a note with author and time. **Attachment**: a file, either inline as base64 or by URL. **Timing**: a schedule such as “twice a day for 7 days.” **Dosage**: how a medicine is taken.

## Choice types: `value[x]`

Some elements can hold one of several types. The spec writes them with `[x]`, for example `Observation.value[x]` or `Patient.deceased[x]`.

In JSON, you replace `[x]` with the type name, starting with a capital letter:

```json
"valueQuantity": { "value": 128, "unit": "mmHg" }
"valueCodeableConcept": { "text": "Positive" }
"valueString": "Patient reports mild pain"
"deceasedBoolean": false
"deceasedDateTime": "2025-02-01"
```

Only one choice may appear at a time. A resource with both `valueQuantity` and `valueString` is invalid. The spec lists which types each choice element allows.

When you write code, choice types are where libraries differ most. Some give you `observation.value` with a type check. Others give you `observation.valueQuantity`, `observation.valueString` and so on as separate fields. Check your library’s approach early.

## Extensions and ids on primitives: the underscore

Primitive values can carry an `id` and extensions too. JSON cannot attach properties to a plain string or number. FHIR therefore puts them in a sibling property with the same name prefixed by `_`:

```json
"birthDate": "1988-04-12",
"_birthDate": {
  "extension": [{
    "url": "http://hl7.org/fhir/StructureDefinition/patient-birthTime",
    "valueDateTime": "1988-04-12T06:15:00+06:00"
  }]
}
```

For repeating primitives, the two arrays line up by position, and `null` fills the gaps. This is the only place FHIR JSON allows `null`:

```json
"given": ["Amina", "Begum"],
"_given": [null, { "extension": [{ "url": "http://example.org/name-script", "valueCode": "latin" }] }]
```

A primitive can even have an extension and *no value*. For example, `_birthDate` alone with a “data absent reason” extension says the birth date is unknown. You will rarely write these by hand, but a FHIR parser must handle them. Many home-made parsers break here.

## Missing data

FHIR has no `null`. If you do not know something, leave the element out. When you must say *why* it is missing, which some profiles require, use the [data-absent-reason](https://hl7.org/fhir/R4/extension-data-absent-reason.html) extension with codes such as `unknown`, `asked-unknown` or `not-performed`. Some resources also have their own element for this, such as `Observation.dataAbsentReason`.

## Things to try

1. A lab sends a creatinine (a blood test of how well the kidneys work) of `1.10` mg/dL. Your code stores it, then sends it on. What should the receiver see, and what goes wrong if your code reads it into a float?

   <details><summary>What you should see</summary>

   `1.10`: two decimal places, saying it was measured to a hundredth. A float stores `1.1` and the precision is gone, silently. [Part 28](../hl7-v2/) keeps it with Python's `Decimal`, and checks that the server returns `1.10`.

   </details>

2. Which of these are valid FHIR `dateTime` values: `2026`, `2026-11`, `2026-11-03`, `2026-11-03T09:30`, `2026-11-03T09:30:00+06:00`?

   <details><summary>What you should see</summary>

   All but `2026-11-03T09:30`. A `dateTime` may be a year, a year and month, or a date, but if it has a time it must have seconds and a time zone. Partial dates are how FHIR records "sometime in 2026" honestly, instead of inventing a day.

   </details>

## Sources

- HL7 FHIR R4, *Data Types*, including primitive types, decimals and precision, dates with partial precision, and the complex types ([hl7.org/fhir/R4/datatypes.html](https://hl7.org/fhir/R4/datatypes.html)).

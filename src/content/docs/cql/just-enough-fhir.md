---
title: "Just enough FHIR for CQL"
description: "FHIR stores health data as small, typed JSON documents called resources, linked by references and labelled with standard codes. That is most of what CQL needs to know."
sidebar:
  order: 2
  label: "2. Just enough FHIR"
---

FHIR stores health data as small, typed JSON documents called **resources**, linked by references and labelled with standard codes. That is most of what CQL needs to know. This part covers the essentials; the FHIR guide covers each topic in depth.

The site's shared primer, [FHIR for the other guides](../../fhir-primer/), covers the same ground in a few more pages, and [Words that change meaning](../../words/) lists words, such as *transaction* and *population*, that mean different things in different guides.

## Resources

A resource is one unit of health data with a fixed structure. Here are a patient and one of her lab results:

```json
{
  "resourceType": "Patient",
  "id": "amina-01",
  "name": [{ "family": "Rahman", "given": ["Amina"] }],
  "gender": "female",
  "birthDate": "1988-04-12"
}
```

```json
{
  "resourceType": "Observation",
  "id": "a1c-oct",
  "status": "final",
  "code": { "coding": [{ "system": "http://loinc.org", "code": "4548-4" }] },
  "subject": { "reference": "Patient/amina-01" },
  "effectiveDateTime": "2026-10-02T09:00:00+06:00",
  "valueQuantity": { "value": 9.4, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%" }
}
```

The resources CQL authors use most:

| Resource | Holds | Fields CQL often uses |
| --- | --- | --- |
| Patient | Demographics | `birthDate`, `gender`, `deceased[x]` |
| Condition | Diagnoses and problems | `code`, `clinicalStatus`, `verificationStatus`, `onset[x]`, `abatement[x]` |
| Observation | Lab results, vital signs, survey answers | `code`, `status`, `effective[x]`, `value[x]`, `component` |
| Encounter | Visits | `type`, `class`, `status`, `period` |
| Procedure | Things done to the patient | `code`, `status`, `performed[x]` |
| MedicationRequest | Prescriptions | `medication[x]`, `status`, `intent`, `authoredOn`, `dosageInstruction` |
| Immunization | Vaccines given | `vaccineCode`, `status`, `occurrence[x]` |
| ServiceRequest | Orders and referrals | `code`, `status`, `authoredOn` |

See [FHIR guide, Part 3](../../fhir/anatomy-of-a-resource/), for the anatomy of resources.

## Codes

Coded fields use a **CodeableConcept**: one or more **Codings**, each a `system` (which code system) plus a `code`:

```json
"code": {
  "coding": [{ "system": "http://snomed.info/sct", "code": "44054006", "display": "Type 2 diabetes mellitus" }],
  "text": "Type 2 diabetes"
}
```

Common code systems: **LOINC** for tests and measurements, **SNOMED CT** for clinical terms, **ICD-10** for diagnoses, **RxNorm** for US medicines and **UCUM** for units. A **value set** is a named list of codes, possibly from several code systems, such as “all codes that mean diabetes.” CQL leans heavily on value sets. See [FHIR guide, Part 6](../../fhir/terminology/).

## References

Resources point to each other with references such as `"subject": {"reference": "Patient/amina-01"}`. Clinical resources point *to* the patient. That is how a CQL engine knows which Observations belong to which patient. See [FHIR guide, Part 5](../../fhir/references/).

A resource can also carry another inside it, in its **`contained`** list, when the inner one has no life of its own; a reference to it starts with `#`. [Part 15](../worked-example/#known-limits-of-hapi-900) meets one: a MeasureReport with an error report contained in it.

## Choice elements: `[x]`

Some elements can hold different types. `Observation.effective[x]` can be a dateTime, a Period, a Timing or an instant. In JSON the type is part of the name: `effectiveDateTime`, `effectivePeriod`. In CQL you see one element, `effective`, whose type is a **choice**, and you pick a type with `as` or test it with `is`. [Part 11](../working-with-fhir-data/) covers this in detail, because it is a common stumbling block.

## Primitives are objects

In FHIR, even a simple value like `birthDate` can carry an id and extensions. FHIR’s model therefore treats `"1988-04-12"` as a small object of type `FHIR.date` with a `value` inside, not as a plain date.

This matters a lot in CQL. CQL has its own built-in **System** types (`System.Date`, `System.String`, `System.Quantity` and so on). FHIR has its own types (`FHIR.date`, `FHIR.string`, `FHIR.Quantity`). A small standard library called **FHIRHelpers** converts between them, mostly automatically. You will see why this matters in [Part 11](../working-with-fhir-data/).

## Status fields

Many resources have a status that changes their meaning. An Observation with status `entered-in-error` was a mistake. A Condition with clinical status `resolved` is no longer active. Good CQL always filters on status. Amina’s fourth HbA1c test, recorded in November 2026, is `entered-in-error`, and the examples in this guide exclude it.

## Bundles: how data travels

A **Bundle** is a resource that holds other resources. Its `type` says what it is for:

- **collection:** just a set of resources. Every test patient in `examples/cql/data/` is one, and the local runner reads them as each patient’s whole record.
- **transaction:** a set of changes a server applies all together or not at all. `server/build.py` turns each test patient into one, with a `PUT` per resource, so loading it twice replaces the record instead of duplicating it ([Part 15](../worked-example/#step-7-load-and-evaluate-on-hapi) loads them).
- **searchset:** what a server returns for a search.

```json
{
  "resourceType": "Bundle",
  "type": "collection",
  "entry": [
    { "resource": { "resourceType": "Patient", "id": "amina-01", "...": "..." } },
    { "resource": { "resourceType": "Condition", "id": "dm", "...": "..." } }
  ]
}
```

See [FHIR guide, Part 9](../../fhir/bundles-and-transactions/).

## Amina’s record

The running example in this guide is Amina Rahman, born 12 April 1988, with type 2 diabetes. Her record, `examples/cql/data/amina.json`, is a collection Bundle with ten resources. Many results in later parts come straight from it, so it helps to know what is there:

| Resource | id | What it says |
| --- | --- | --- |
| Patient | `amina-01` | Amina Rahman, female, born 1988-04-12, with a birth-place extension (used in [Part 11](../working-with-fhir-data/)) |
| Condition | `dm` | Type 2 diabetes (SNOMED CT 44054006), clinical status active |
| Observation | `a1c-2025` | HbA1c (LOINC 4548-4) 8.8 % on 20 November 2025, final |
| Observation | `a1c-mar` | HbA1c 8.1 % on 14 March 2026, final |
| Observation | `a1c-oct` | HbA1c 9.4 % on 2 October 2026, final |
| Observation | `a1c-err` | HbA1c 5.0 % on 1 November 2026, **entered in error** |
| Observation | `bp-period` | Blood pressure panel (LOINC 85354-9), systolic 128 mmHg (the higher number, the pressure while the heart beats), with an `effectivePeriod` instead of a date |
| Encounter | `enc-mar` | Check-up (SNOMED CT 185349003) on 14 March 2026, finished |
| Encounter | `enc-jul` | Check-up on 20 July 2026, finished |
| MedicationRequest | `metformin` | Metformin 500 mg tablets (RxNorm 861007), a medicine for type 2 diabetes; active order from 14 March 2026 |

Three rows are traps on purpose: the entered-in-error test, the blood pressure with a period, and the 2025 test that falls outside a 2026 measurement period. Her most recent valid HbA1c in 2026 is 9.4 %, above 9 %, which is why she lands in the measure's numerator, the patients it counts as having poor control, in [Part 15](../worked-example/) ([Part 14](../cql-in-the-fhir-ecosystem/#the-populations-of-a-measure) explains the populations of a measure). Times carry Dhaka’s offset, `+06:00`. The other test patients (Tariq, Purnima, Zahid, Nadia, Salma and Faisal) are smaller files beside hers, each built to test one rule.

## Servers and search

FHIR data usually lives on a FHIR server with a REST API. Requests are written against the server's base address, shown as **`[base]`**: in the workbench, `[base]` is `http://localhost:8080/fhir`, so `GET [base]/Patient/amina-01` reads Amina's Patient resource. When a CQL engine runs a **retrieve** such as `[Observation: "HbA1c"]`, it often turns it into a FHIR search like `GET [base]/Observation?subject=Patient/amina-01&code=http://loinc.org|4548-4`. See the FHIR guide's [Part 7](../../fhir/the-rest-api/) and [Part 8](../../fhir/search/).

Work that is not a plain read, search or write is an **operation**, named with a `$`, such as `$cql` ([Part 3](../first-library/#running-cql-on-a-local-fhir-server)) or `$evaluate-measure` ([Part 15](../worked-example/)). An operation takes its input as a **Parameters** resource, a list of named values, or, when every input is a simple value, in the URL of a `GET`. It returns a Parameters resource too, except when its only output is one resource, which comes back on its own: `$evaluate-measure` returns a MeasureReport. When a request fails, the server answers with an **OperationOutcome**, a resource that lists what went wrong; read it, because it usually names the problem.

## Profiles and IGs

Real projects tighten FHIR with **profiles**, published in **Implementation Guides (IGs)**. In US quality measurement, the main profile set is **QI-Core**, built on US Core. Internationally, WHO SMART Guidelines and national IGs define their own. CQL can be written against base FHIR, as in this guide, or against a profile-aware model such as QI-Core ([Part 11](../working-with-fhir-data/#base-fhir-or-a-profile-model) compares them). See [FHIR guide, Part 10](../../fhir/profiles-and-igs/).

## FHIR versions

CQL names the FHIR version explicitly: `using FHIR version '4.0.1'`. That loads the model info for FHIR R4. Model info also exists for other FHIR versions, but R4 is what nearly all published CQL uses today.

## Things to try

1. Using the table of Amina's record, predict how many of her Observations have status `final`. You will write a definition that counts them, and run it, in [Part 3](../first-library/#things-to-try).

   <details><summary>What you should see</summary>

   Four: the three valid HbA1c results and the blood pressure. The fifth, `a1c-err`, is entered in error.

   </details>

2. `server/build.py` loads each patient with a transaction Bundle of `PUT` requests. What would happen on a second load if it used `POST` instead?

   <details><summary>What you should see</summary>

   Every resource would be created again with a new id, so Amina would have two of everything and the measure counts would double for her records. A `PUT` to `Observation/a1c-oct` replaces the resource with that id, so loading twice leaves one copy ([FHIR guide, Part 9](../../fhir/bundles-and-transactions/)).

   </details>

## Sources

- HL7, [FHIR R4](https://hl7.org/fhir/R4/): the Bundle, Patient, Observation, Condition, Encounter and MedicationRequest resource pages.
- HL7, [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG, on FHIRHelpers and model info.
- `examples/cql/data/amina.json`. Checked with the workbench engine (reference translator 5.9.0, `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0) on 26 December 2026.

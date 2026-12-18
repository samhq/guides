---
title: "Just enough FHIR for CQL"
description: "FHIR stores health data as small, typed JSON documents called resources, linked by references and labelled with standard codes. That is most of what CQL needs to know."
sidebar:
  order: 2
  label: "2. Just enough FHIR"
---

FHIR stores health data as small, typed JSON documents called **resources**, linked by references and labelled with standard codes. That is most of what CQL needs to know. This part covers the essentials; the FHIR guide covers each topic in depth.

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

See [FHIR guide, Part 3](../../fhir/03-anatomy-of-a-resource/), for the anatomy of resources.

## Codes

Coded fields use a **CodeableConcept**: one or more **Codings**, each a `system` (which code system) plus a `code`:

```json
"code": {
  "coding": [{ "system": "http://snomed.info/sct", "code": "44054006", "display": "Diabetes mellitus type 2" }],
  "text": "Type 2 diabetes"
}
```

Common code systems: **LOINC** for tests and measurements, **SNOMED CT** for clinical terms, **ICD-10** for diagnoses, **RxNorm** for US medicines and **UCUM** for units. A **value set** is a named list of codes, possibly from several code systems, such as “all codes that mean diabetes.” CQL leans heavily on value sets. See [FHIR guide, Part 6](../../fhir/06-terminology/).

## References

Resources point to each other with references such as `"subject": {"reference": "Patient/amina-01"}`. Clinical resources point *to* the patient. That is how a CQL engine knows which Observations belong to which patient. See [FHIR guide, Part 5](../../fhir/05-references/).

## Choice elements: `[x]`

Some elements can hold different types. `Observation.effective[x]` can be a dateTime, a Period, a Timing or an instant. In JSON the type is part of the name: `effectiveDateTime`, `effectivePeriod`. In CQL you see one element, `effective`, whose type is a **choice**, and you pick a type with `as` or test it with `is`. [Part 11](../11-working-with-fhir-data/) covers this in detail, because it is a common stumbling block.

## Primitives are objects

In FHIR, even a simple value like `birthDate` can carry an id and extensions. FHIR’s model therefore treats `"1988-04-12"` as a small object of type `FHIR.date` with a `value` inside, not as a plain date.

This matters a lot in CQL. CQL has its own built-in **System** types (`System.Date`, `System.String`, `System.Quantity` and so on). FHIR has its own types (`FHIR.date`, `FHIR.string`, `FHIR.Quantity`). A small standard library called **FHIRHelpers** converts between them, mostly automatically. You will see why this matters in [Part 11](../11-working-with-fhir-data/).

## Status fields

Many resources have a status that changes their meaning. An Observation with status `entered-in-error` was a mistake. A Condition with clinical status `resolved` is no longer active. Good CQL always filters on status. Amina’s fourth HbA1c test, recorded in November 2026, is `entered-in-error`, and the examples in this guide exclude it.

## Servers and search

FHIR data usually lives on a FHIR server with a REST API. When a CQL engine runs a **retrieve** such as `[Observation: "HbA1c"]`, it often turns it into a FHIR search like `GET /Observation?subject=Patient/amina-01&code=http://loinc.org|4548-4`. See FHIR guide, Parts 7 and 8.

## Profiles and IGs

Real projects tighten FHIR with **profiles**, published in **Implementation Guides (IGs)**. In US quality measurement, the main profile set is **QI-Core**, built on US Core. Internationally, WHO SMART Guidelines and national IGs define their own. CQL can be written against base FHIR, as in this guide, or against a profile-aware model such as QI-Core. See [FHIR guide, Part 10](../../fhir/10-profiles-and-igs/).

## FHIR versions

CQL names the FHIR version explicitly: `using FHIR version '4.0.1'`. That loads the model info for FHIR R4. Model info also exists for other FHIR versions, but R4 is what nearly all published CQL uses today.

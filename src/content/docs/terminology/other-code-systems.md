---
title: "Other code systems you will meet"
description: "UCUM for units of measure, ATC for medicines, CVX for vaccines, and national and local code lists: what each is for, how its codes work, and where each fits next to SNOMED CT, LOINC and ICD."
sidebar:
  order: 7
  label: "7. Other code systems"
---

SNOMED CT, LOINC and ICD cover most clinical meaning, but real data uses other code systems too. This chapter covers the four kinds you are most likely to meet. For each: what it is for, how its codes work, and where it fits.

| Code system | Covers | Owner | FHIR system URI |
|---|---|---|---|
| UCUM | Units of measure | Regenstrief Institute and the UCUM Organization | `http://unitsofmeasure.org` |
| ATC | Medicines, by what they act on and how | WHO Collaborating Centre for Drug Statistics Methodology, Oslo | `http://www.whocc.no/atc` |
| CVX | Vaccines administered | US Centers for Disease Control and Prevention (CDC) | `http://hl7.org/fhir/sid/cvx` |
| National and local lists | Whatever a country, programme or system needs | The country, programme or system | Its own URI |

## UCUM: units of measure

The **Unified Code for Units of Measure** (UCUM) gives every unit a code that computers can parse and compare. It is not a list: it is a grammar. A small set of base units, prefixes and operators combine into any unit you need, and every valid expression has a precise meaning. *Milligrams per decilitre* is `mg/dL`; *per minute* is `/min`; *millimetres of mercury* is `mm[Hg]`; *grams per 24 hours* is `g/(24.h)`. The brackets matter: UCUM reads `.` and `/` from left to right with equal weight, so `g/24.h` is a valid code that means (grams ÷ 24) × hours, not grams per 24 hours.

In FHIR, a measurement is a `Quantity` with a value, a human-readable unit, and the UCUM code:

```json
"valueQuantity": { "value": 150, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]" }
```

The `unit` is for display and can be anything; the `code` must be valid UCUM. LOINC gives an example UCUM unit for each quantitative code, `mm[Hg]` for systolic blood pressure, so you rarely have to work units out yourself.

UCUM codes are **case-sensitive**, and their spelling is strict. Checked on tx.fhir.org (UCUM 2.2):

| Code | Valid? | Why |
|---|---|---|
| `mm[Hg]` | Yes | Millimetre of mercury |
| `mmHg` | No | The common abbreviation is not a UCUM code |
| `mg/dL` | Yes | |
| `mg/dl` | Yes | UCUM accepts both `L` and `l` for litre |
| `MG/DL` | No | Capital `MG` is not milligram |
| `Mg` | Yes, but… | It is valid: it means *megagram*, a tonne |
| `Cel` | Yes | Degree Celsius |
| `°C` | No | UCUM uses `Cel` |
| `[iU]/L` | Yes | International units per litre |
| `IU/L` | No | International units need square brackets |
| `{beats}/min` | Yes | Curly braces hold an annotation, ignored in meaning: this is the same as `/min` |

Two lessons. First, validate unit codes as strictly as clinical codes: `Mg` for `mg` passes a syntax check and is wrong by a factor of a billion. Second, keep units in UCUM all the way through. A system that stores “mmHg” as text cannot compare it with a system that stores `mm[Hg]`.

UCUM is free to use under the UCUM licence from the Regenstrief Institute.

## ATC: medicines by class

The **Anatomical Therapeutic Chemical** (ATC) classification groups medicines by the organ or system they act on and their therapeutic, pharmacological and chemical properties. It is maintained by the WHO Collaborating Centre for Drug Statistics Methodology at the Norwegian Institute of Public Health in Oslo, and updated every year. Its purpose is drug utilisation research: comparing medicine use between places and over time, often with the **defined daily dose** (DDD) that the Centre assigns to many substances.

An ATC code has five levels. The measles vaccine codes show them:

| Level | Code | Name |
|---|---|---|
| 1 Anatomical main group | `J` | Anti-infectives for systemic use |
| 2 Therapeutic subgroup | `J07` | Vaccines |
| 3 Pharmacological subgroup | `J07B` | Viral vaccines |
| 4 Chemical subgroup | `J07BD` | Measles vaccines |
| 5 Chemical substance | `J07BD52` | Measles, combinations with mumps and rubella, live attenuated |

The other level-5 codes under `J07BD` are `J07BD01` (measles, live attenuated), `J07BD51` (with mumps), `J07BD53` (with rubella) and `J07BD54` (with mumps, rubella and varicella). Because the code is hierarchical, a value set can include “`J07BD` and everything under it” with an `is-a` filter, as the capstone does.

What ATC is **not**: a list of products. It has no strengths, forms, brands or pack sizes, and a substance used for different purposes can have several codes. Use ATC to group and analyse medicines. To record what was prescribed or given, use a medicinal product terminology: SNOMED CT's product hierarchy, a national product list, or both, and add the ATC code for analysis.

The Centre's copyright notice requires a reference to the Centre when you use the material, and does not allow commercial copying and distribution of the index, or changes to it. Ask the Centre before you include the ATC index in a commercial product.

## CVX: vaccines administered

**CVX** is a list of vaccine codes maintained by the CDC's National Center for Immunization and Respiratory Diseases for immunization registries in the United States. Codes are short numbers: `03` MMR, `04` M/R (measles and rubella), `05` measles, `94` MMRV. With an **MVX** manufacturer code, a CVX code can identify a trade-named vaccine.

Each code has a status about availability **in the United States**:

| Status | Meaning |
|---|---|
| Active | Currently available |
| Inactive | No longer available, but found in historical records; also used for a vaccine whose exact formulation is unknown |
| Non-US | Available outside the United States only |
| Pending | Expected to become available |
| Never Active | Never available and not planned |

`04` and `05` are *Inactive*, because monovalent measles and measles-rubella vaccines are no longer used in the United States. They are still valid codes for a dose given anywhere, which is why the capstone's value set accepts them. The status describes the vaccine's US market, not whether the code is valid.

CVX appears in many FHIR examples and in software from the United States, including the [DHIS2 guide's capstone](../../dhis2/capstone/). Outside the United States, expect national vaccine lists, ICD-11 extension codes (as in the WHO SMART Guidelines) or SNOMED CT vaccine products instead, and be ready to map between them.

## National and local code lists

Every real system has codes that no international standard provides: national drug product codes, a ministry's list of health facility types, a programme's list of reasons for a missed vaccination, a laboratory's internal test codes, the answers to a DHIS2 data element's option set. These are legitimate code systems, and they deserve the same care as the standards:

- **Give each one its own system URI**, one you control, such as `https://healthdataguides.com/terminology/CodeSystem/riverside-clinic` in the capstone. Never put local codes under a standard's URI: a local code `MR` under `http://snomed.info/sct` is a lie that no validator can catch.
- **Publish it as a code system**, with codes, displays and, where it helps, definitions. In FHIR that is a `CodeSystem` resource, which terminology servers can load.
- **Version it**, and never reuse a code for a different meaning.
- **Map it to the standard** where a standard exists ([Part 9](../mapping/)), and send both codes when you exchange data: the local code for the local system, the standard code for everyone else. FHIR's `CodeableConcept` holds several codings for exactly this.

Some lists in this category are internationally important. The WHO SMART Guidelines define their own code systems for every data element of a digital adaptation kit (the WHO document that turns a guideline into data elements, workflows and decision rules), such as `IMMZ.Z` for the immunization vaccine library, and map them to ICD-11, SNOMED CT, LOINC and ATC with concept maps ([WHO SMART Guidelines guide](../../smart/reading-an-l3-ig/#code-systems-the-daks-own-vocabulary)). DHIS2's option sets are local code lists too, and the codes in them are what an integration must map ([DHIS2 guide](../../dhis2/dhis2-and-fhir/)).

## Others worth recognising

A few more you may see, briefly:

- **RxNorm** (United States) and **dm+d** (United Kingdom): national medicinal product terminologies.
- **ICF**, WHO's classification of functioning and disability, and **ICHI**, WHO's classification of health interventions; both are built on the same foundation as ICD-11.
- **ICD-O**, the classification of tumour site and morphology used by cancer registries.
- **DICOM's own codes** (coding scheme `DCM`), for imaging: modalities, measurement report concepts and de-identification methods. Imaging reports also use SNOMED CT and LOINC heavily; the [DICOM guide](../../dicom/structured-reports-and-segmentations/#coded-concepts) shows them together.
- **HL7 code systems**, at `http://terminology.hl7.org/CodeSystem/…`, and the code systems built into FHIR itself, such as `http://hl7.org/fhir/administrative-gender`. The FHIR guide covers [where these fit](../../fhir/terminology/#the-code-systems-you-will-meet).

## Sources

- Regenstrief Institute and the UCUM Organization, *The Unified Code for Units of Measure*, version 2.2, 17 June 2024, the version on tx.fhir.org in December 2026; the specification at [ucum.org](https://ucum.org/ucum) is now at version 2.3 (8 December 2026), and the *UCUM Copyright Notice and License* ([ucum.org/license](https://ucum.org/license)).
- WHO Collaborating Centre for Drug Statistics Methodology, *ATC structure and principles* and *Copyright/Disclaimer* ([atcddd.fhi.no](https://atcddd.fhi.no/atc/)); WHO, *The Anatomical Therapeutic Chemical Classification System with Defined Daily Doses* ([who.int](https://www.who.int/standards/classifications/other-classifications/the-anatomical-therapeutic-chemical-classification-system-with-defined-daily-doses)).
- CDC, *IIS: Current HL7 Standard Code Set, CVX – Vaccines Administered* ([cdc.gov](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx)); HL7 Terminology, *Vaccine Administered Code Set (CVX)* ([terminology.hl7.org](https://terminology.hl7.org/CodeSystem-CVX.html)).
- HL7 FHIR R4, `Quantity` and `CodeableConcept` data types ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/datatypes.html)).
- UCUM 2.2, ATC 2026 and CVX (15 July 2025) through tx.fhir.org: `$validate-code` of the unit codes above; `$lookup` of `J07BD`, `J07BD52`, `03`, `04`, `05`, `94`, December 2026.

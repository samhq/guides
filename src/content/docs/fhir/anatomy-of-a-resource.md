---
title: "Anatomy of a resource"
description: "Every resource shares the same skeleton: a type, an id, some metadata, a human-readable summary, optional extensions, then the elements specific to that resource."
sidebar:
  order: 3
  label: "3. Anatomy of a resource"
---

Every resource shares the same skeleton: a type, an id, some metadata, a human-readable summary, optional extensions, then the elements specific to that resource. Learn the skeleton once and every resource becomes easier to read.

## A fuller Patient

```json
{
  "resourceType": "Patient",
  "id": "amina-01",
  "meta": {
    "versionId": "3",
    "lastUpdated": "2026-11-03T10:15:00+06:00",
    "profile": ["http://example.org/fhir/StructureDefinition/my-patient"]
  },
  "text": {
    "status": "generated",
    "div": "<div xmlns=\"http://www.w3.org/1999/xhtml\">Amina Rahman, female, born 12 April 1988</div>"
  },
  "extension": [{
    "url": "http://hl7.org/fhir/StructureDefinition/patient-birthPlace",
    "valueAddress": { "city": "Sylhet", "country": "BD" }
  }],
  "identifier": [{
    "system": "http://example.org/national-id",
    "value": "1988123456789"
  }],
  "active": true,
  "name": [{
    "use": "official",
    "family": "Rahman",
    "given": ["Amina"]
  }],
  "telecom": [{ "system": "phone", "value": "+8801700000000", "use": "mobile" }],
  "gender": "female",
  "birthDate": "1988-04-12",
  "address": [{ "city": "Dhaka", "country": "BD" }],
  "managingOrganization": { "reference": "Organization/clinic-7" }
}
```

Let’s walk through it from top to bottom.

## The common parts

**`resourceType`** names the type. It is required in JSON and always comes first by convention.

**`id`** is the **logical id**: the resource’s name on *this* server. It may contain letters, digits, `-` and `.`, up to 64 characters. The server usually assigns it when you create the resource. The same patient on another server will have a different id. That is what identifiers are for (below).

**`meta`** holds data *about* the resource rather than about the patient:

- `versionId` changes every time the resource is updated. The server manages it.
- `lastUpdated` is when that version was stored.
- `profile` lists the profiles the resource claims to conform to.
- `security` and `tag` carry labels, such as confidentiality levels or workflow tags.
- `source` records where the data came from.

**`text`** is the **narrative**: a human-readable XHTML summary of the resource. The idea is that any system can at least *display* a resource, even one it does not understand. `status` says how the narrative was made: `generated` from the data, `extensions` (generated, including extension data), `additional` (contains more than the data) or `empty`. The narrative is optional on most resources, but some profiles require it.

**`extension`** adds data the base resource does not have. Here it records her birthplace using an extension defined in the core spec. Each extension has a `url` that identifies its definition, and a `value[x]`. [Part 10](../profiles-and-igs/) covers extensions properly.

**`contained`** (not shown) holds resources that exist only inside this resource and have no id of their own on the server. Use it sparingly, only when the inner resource cannot stand on its own.

## Logical ids versus identifiers

This is one of the most important distinctions in FHIR, and a common source of bugs.

- The **`id`** is assigned by a server. It is technical, local and can differ between servers.
- An **`identifier`** is a business identifier from the real world: a national ID, a hospital medical record number, a passport number. It has a `system` (a URI naming who issued it) and a `value`.

When you need to find “the same patient” across systems, match on identifiers, never on ids. When you design a system, always store the identifiers you receive.

## The resource family tree

Resources inherit from each other:

```mermaid
flowchart TD
  R["Resource<br/>id, meta, implicitRules, language"] --> DR["DomainResource<br/>+ text, contained, extension, modifierExtension"]
  R --> B[Bundle]
  R --> Bin[Binary]
  R --> Par[Parameters]
  DR --> Pat[Patient]
  DR --> Obs[Observation]
  DR --> Enc[Encounter]
  DR --> More["... about 140 more"]
```

- **Resource** is the base. It defines `id`, `meta`, `implicitRules` and `language`.
- **DomainResource** extends Resource. It adds `text`, `contained`, `extension` and `modifierExtension`. Almost every resource is a DomainResource.
- A few resources inherit directly from Resource, without narrative or extensions at the top level: `Bundle`, `Binary` and `Parameters`.

## Modifier elements: the ones you must not ignore

Some elements change the meaning of everything else in the resource. They are flagged **?!** in the spec and are called **modifier elements**.

Examples:

- `Patient.active = false` means the record is no longer in use.
- `Observation.status = entered-in-error` means the observation was a mistake and should be treated as if it never existed.
- `AllergyIntolerance.verificationStatus = refuted` means the patient does *not* have the allergy.

The rule for software: you may ignore elements you do not understand, *except* modifiers. If your app shows observations, it must check `status`. Showing an `entered-in-error` result as a real one is a patient-safety problem.

The same idea applies to extensions. A `modifierExtension` changes meaning, so a system that does not understand one must not process the resource as if it were absent.

## JSON rules worth knowing early

FHIR JSON is ordinary JSON with a few strict rules:

1. **No empty values.** `""`, `null`, `[]` and `{}` are not allowed. If you have no value, leave the element out.
2. **Repeating elements are always arrays.** Any element with a maximum cardinality of `*` is an array, even when it holds one item. `name` is an array; `gender` is not.
3. **Property names are case-sensitive.** `birthDate` works; `birthdate` does not.
4. **No comments.** JSON has none, and FHIR does not add them.
5. **Order does not matter in JSON.** It does matter in FHIR XML, which is one reason most developers prefer JSON.
6. **Decimals keep their precision.** `1.50` and `1.5` are different values in FHIR, because precision carries meaning. [Part 4](../data-types/) has more.

## A deeper look at Observation

Observation is the workhorse of clinical data. It holds lab results, vital signs, survey answers, social history and much more. Here is a blood pressure reading done properly:

```json
{
  "resourceType": "Observation",
  "id": "bp-2026-11-03",
  "status": "final",
  "category": [{
    "coding": [{
      "system": "http://terminology.hl7.org/CodeSystem/observation-category",
      "code": "vital-signs"
    }]
  }],
  "code": {
    "coding": [{ "system": "http://loinc.org", "code": "85354-9" }],
    "text": "Blood pressure"
  },
  "subject": { "reference": "Patient/amina-01" },
  "encounter": { "reference": "Encounter/visit-551" },
  "effectiveDateTime": "2026-11-03T09:30:00+06:00",
  "performer": [{ "reference": "Practitioner/nurse-12" }],
  "component": [
    {
      "code": { "coding": [{ "system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure" }] },
      "valueQuantity": { "value": 128, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]" }
    },
    {
      "code": { "coding": [{ "system": "http://loinc.org", "code": "8462-4", "display": "Diastolic blood pressure" }] },
      "valueQuantity": { "value": 84, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]" }
    }
  ]
}
```

The key Observation elements:

| Element | What it holds |
| --- | --- |
| `status` | registered, preliminary, final, amended, corrected, cancelled, entered-in-error, unknown. A modifier. |
| `category` | A broad grouping: vital-signs, laboratory, survey, social-history, imaging and so on |
| `code` | **What** was observed. Usually a LOINC code. |
| `subject` | **Who** it is about, usually a Patient |
| `effective[x]` | **When** it was true: a dateTime, a Period, an instant or a Timing |
| `value[x]` | **The result**: a Quantity, CodeableConcept, string, boolean, integer, Range, Ratio and more |
| `component` | Sub-results that only make sense together, such as systolic and diastolic |
| `interpretation` | High, low, normal, abnormal and so on |
| `referenceRange` | The normal range used to interpret the value |
| `hasMember` / `derivedFrom` | Links to related observations, for panels and calculated values |

Blood pressure uses `component` because a systolic value without its diastolic partner is not useful. A lab panel, such as a full blood count, instead uses one Observation per test, grouped by `hasMember` or by a DiagnosticReport.

## The resources you will meet first

About twenty resources cover most real projects. Get to know these:

| Resource | Use it for |
| --- | --- |
| Patient | The person receiving care: demographics and identifiers |
| Practitioner | A health worker as a person |
| PractitionerRole | What a practitioner does, where and for which organisation |
| Organization | A hospital, clinic, lab, insurer or department |
| Location | A physical place: a ward, a room, a village health post |
| Encounter | A visit or contact: outpatient, inpatient, home visit, teleconsult |
| EpisodeOfCare | A longer period of care, such as an antenatal care programme |
| Observation | Measurements and findings: vitals, labs, answers, social history |
| Condition | A diagnosis, problem or health concern |
| Procedure | Something done to the patient: surgery, counselling, a test procedure |
| AllergyIntolerance | Allergies and intolerances |
| MedicationRequest | A prescription or medication order |
| MedicationStatement | A record of medicine the patient is taking or took |
| Immunization | A vaccine given (or not given) |
| ServiceRequest | An order for a lab test, imaging, referral or other service |
| DiagnosticReport | The report that groups lab or imaging results |
| ImagingStudy | A DICOM imaging study: its series, instances and where to fetch the images. The [DICOM guide](../../dicom/dicom-and-fhir/) builds them |
| CarePlan | Planned care for a patient |
| Questionnaire / QuestionnaireResponse | A form definition, and one filled-in copy of it |
| DocumentReference | A pointer to a document, such as a PDF or a scanned referral letter |
| Composition | The structure of a clinical document, used inside FHIR document Bundles |
| Task | A unit of work to do, with status and owner |
| Provenance / AuditEvent | Who created or changed data, and who accessed it |

For each new resource, read its **Scope and Usage** and **Boundaries and Relationships** sections in the spec. They explain when to use it and, just as useful, when to use something else.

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

When you need to find “the same patient” across systems, match on identifiers, never on ids. When you design a system, always store the identifiers you receive. And when two systems have no identifier in common, which is most of the time, matching becomes a problem of its own: the HIE guide's [patient identity part](../../hie/patient-identity/) starts there.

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
| `component` | Sub-results that only make sense together, such as systolic and diastolic blood pressure (the pressure while the heart beats, and while it rests between beats) |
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
| MedicationStatement | A record of medicine the patient is taking or took (with MedicationDispense and MedicationAdministration, see [Medicines](#medicines-four-resources-not-one) below) |
| Immunization | A vaccine given (or not given) |
| ServiceRequest | An order for a lab test, imaging, referral or other service |
| DiagnosticReport | The report that groups lab or imaging results |
| ImagingStudy | A DICOM imaging study (DICOM is the standard for medical images and the machines that make them): its series, instances and where to fetch the images. The [DICOM guide](../../dicom/dicom-and-fhir/) builds them |
| CarePlan | Planned care for a patient |
| Questionnaire / QuestionnaireResponse | A form definition, and one filled-in copy of it |
| DocumentReference | A pointer to a document, such as a PDF or a scanned referral letter |
| Composition | The structure of a clinical document, used inside FHIR document Bundles |
| Task | A unit of work to do, with status and owner |
| Provenance / AuditEvent | Who created or changed data, and who accessed it |

For each new resource, read its **Scope and Usage** and **Boundaries and Relationships** sections in the spec. They explain when to use it and, just as useful, when to use something else.

## Medicines: four resources, not one

Observation covers most measurements with one resource. Medicines need several, because each records a different fact, made by a different person at a different time. Mixing them up is one of the commonest modelling errors in FHIR.

| Resource | Records | Who usually creates it | Example |
| --- | --- | --- | --- |
| **MedicationRequest** | An order or prescription: what should be given, how much, how often | The prescriber's system | "Amlodipine 5 mg once a day" |
| **MedicationDispense** | That a pharmacy handed out a supply, against a request | The pharmacy system | "30 tablets handed over on 3 November" |
| **MedicationAdministration** | That a dose was actually given or taken, at a time | A nurse, in a ward or clinic | "5 mg given at 08:00" |
| **MedicationStatement** | What someone says the patient is taking or took, from any source | Whoever takes the history: the patient, a relative, a record | "She says she stopped after two weeks" |

A fifth resource, **Medication**, describes the product itself (its code, form, strength and ingredients). The four above name the medicine in a choice element, `medication[x]`: either `medicationCodeableConcept` with a code, or `medicationReference` pointing at a Medication. Both are valid, and systems use both. That matters as soon as you search or write rules: in R4, the `code` search parameter on MedicationRequest matches only the CodeableConcept form, so a prescription that names its medicine through a reference is invisible to `MedicationRequest?code=…`. To find both, also search through the reference, with `MedicationRequest?medication.code=…`, and combine the results. The [CQL](../../cql/) and [CDS Hooks](../../cds-hooks/) guides meet the same trap when they look for a patient's medicines.

The difference between a request and a statement is the one that bites: a list of MedicationRequests is what was *ordered*, not what the patient takes. A summary of current medicines, such as the IPS medication section in [Part 29](../patient-summaries/), is usually built from MedicationStatements, or from requests and dispenses that someone has reconciled. R5 replaces `medication[x]` with a single `medication` element of the new type CodeableReference, which holds either form, but keeps the four resources.

## Things to try

1. Model this in FHIR: Amina's doctor prescribes amlodipine 5 mg once a day for Amina on 3 November; the pharmacy hands her 30 tablets the same day; at her next visit she says she stopped after two weeks because her ankles swelled. Which resources, and which status on each? `try/medications.py` in `examples/fhir` is one answer; run it against the local server (from `examples/fhir`: `python3 try/medications.py`).

   <details><summary>What you should see</summary>

   Three resources: a MedicationRequest (`status: active`, `intent: order`, with a `dosageInstruction`), a MedicationDispense (`status: completed`, `quantity` 30, `authorizingPrescription` pointing at the request) and a MedicationStatement (`status: stopped`, `effectivePeriod` 3 to 17 November, `informationSource` the patient, a `statusReason`). No MedicationAdministration: nobody watched her take a dose. The script prints `ok` for each check. The request stays `active` until someone acts on what she said; whether it should then become `stopped` is a clinical decision, recorded by a person.

   </details>

2. The script also stores a second prescription whose medicine is a reference to a Medication resource. How many prescriptions does `MedicationRequest?subject=Patient/<id>&code=http://www.whocc.no/atc|C08CA01` find, and how many does `medication.code=` find? (`code=http://www.whocc.no/atc|C08CA01` searches for that code in that code system, the WHO's ATC classification of medicines: [Part 8](../search/#token-search-in-detail) explains the `system|code` form, and [Part 6](../terminology/) the code systems.)

   <details><summary>What you should see</summary>

   One each, out of two prescriptions for the same medicine: `code=` finds the one written with a code, `medication.code=` the one that points at a Medication. Code that searches only one way misses the other without any error.

   </details>

3. Look at the `status` element of Observation in the spec. Why is it a modifier element (`?!`), and what should an app do with an Observation whose status is `entered-in-error`?

   <details><summary>What you should see</summary>

   Because it changes the meaning of everything else in the resource: an `entered-in-error` Observation is a mistake and must be treated as if it never existed. An app that lists results must check `status` and leave such Observations out, or show them clearly struck through. The section on modifier elements above says why ignoring a modifier is a patient-safety problem.

   </details>

## Sources

- HL7 FHIR R4, *Resource*, *DomainResource*, *Narrative*, *Extensibility* (including modifier extensions), *JSON representation* and the *Patient* and *Observation* resources ([hl7.org/fhir/R4/resource.html](https://hl7.org/fhir/R4/resource.html), [json.html](https://hl7.org/fhir/R4/json.html)).
- HL7 FHIR R4, the medication resources and their *Medications module* overview ([hl7.org/fhir/R4/medications-module.html](https://hl7.org/fhir/R4/medications-module.html)).

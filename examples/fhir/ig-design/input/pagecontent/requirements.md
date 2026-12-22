### The setting

Clinics in the network see adults with hypertension every few months. At each visit a
health worker measures blood pressure and, when hypertension is first diagnosed, records
the diagnosis. Each clinic uses its own app. A **district server** collects the data so
that clinics can see a patient's history wherever they are seen, and so that the district
can follow up patients with hypertension.

### Actors

| Actor | Role |
|---|---|
| Clinic app | Registers patients, sends readings and diagnoses, reviews a patient's readings. A FHIR client. |
| District server | Stores the data and answers searches. A FHIR server. |

### Use cases

| Id | Use case | Who | FHIR interactions |
|---|---|---|---|
| UC1 | Register a patient, or find the one already registered, by clinic number | Clinic app | Conditional create; search Patient by `identifier` |
| UC2 | Record a follow-up visit: a blood pressure reading, and a diagnosis when it is first made | Clinic app | Create Observation; create Condition |
| UC3 | Review a patient's readings over time, newest first; find standing readings | Clinic app | Search Observation by `patient`, `code`, `date`, `position`; sort by date |
| UC4 | List patients with hypertension | District team | Search Patient with `_has:Condition` and `code` |

### Data

The data a visit records is the [Hypertension follow-up visit](StructureDefinition-HypertensionFollowUp.html)
logical model. Its mappings show where each item lives in the FHIR profiles. Every item
marked required in the logical model is required, or required through a slice, in the profile it maps to.

### Decisions

* **Patients are IPS patients.** Building on the International Patient Summary keeps the
  clinic data usable in a patient summary, and in any national IG that builds on IPS.
* **Diagnoses use SNOMED CT.** The [hypertension value set](ValueSet-hypertension.html)
  includes every SNOMED CT concept that is a kind of hypertensive disorder, rather than a
  list of codes that would need updating.
* **Readings use the core blood pressure profile**, so any system that understands FHIR
  vital signs understands them.
* **The district server's requirements are a CapabilityStatement**
  ([District server](CapabilityStatement-district-server.html)), so they can be tested
  against a real server.

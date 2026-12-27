---
title: "Designing an IG for a real setting"
description: "Grow the Part 12 IG into one designed for a real need: write the requirements, describe the data in a logical model, build on IPS, use SNOMED CT value sets, state what the server must support in a CapabilityStatement, and test the design on a real FHIR server."
sidebar:
  order: 13
  label: "13. Designing an IG"
---

[Part 12](../writing-an-ig/) showed how to write an IG. It did not ask why the IG should contain what it does: the profiles came first, and the reasons were never written down. Real IGs work the other way round. They start from a setting, the people in it and what they need to exchange, and every profile, value set and rule is there because a requirement needs it.

This part grows the [Part 12](../writing-an-ig/) IG into version 0.2.0, designed for a specific job: **hypertension follow-up** in the same imaginary network of clinics. It writes the requirements first, describes the data the way the clinics do, builds on the International Patient Summary, uses SNOMED CT for diagnoses, states what the server must support, and then tests the whole design on a real FHIR server.

The source is in `examples/fhir/ig-design/`: the [Part 12](../writing-an-ig/) IG with the changes below. Every push compiles it, validates its instances and broken test resources, and runs its use cases on a local HAPI FHIR server.

## Start from the setting

Before any FSH, write down four things, in plain language, on a page of the IG. This IG's [Requirements page](#the-requirements-page) has them:

- **The setting.** Clinics see adults with hypertension every few months. At each visit a health worker measures blood pressure and, the first time, records the diagnosis. Each clinic uses its own app. A district server collects the data, so that clinics can see a patient's history wherever the patient is seen, and the district can follow up patients with hypertension.
- **The actors**: the systems that exchange data, and their roles. Here, the clinic app is a FHIR client and the district server is a FHIR server.
- **The use cases**: what each actor needs to do, one sentence each.
- **The decisions**: choices you made and why, so nobody has to rediscover them.

The use cases drive everything after them:

| Id | Use case | FHIR interactions |
|---|---|---|
| UC1 | Register a patient, or find the one already registered, by clinic number | Conditional create; search Patient by `identifier` |
| UC2 | Record a follow-up visit: a blood pressure reading, and a diagnosis when it is first made | Create Observation; create Condition |
| UC3 | Review a patient's readings over time, newest first; find standing readings | Search Observation by `patient`, `code`, `date`, `position`; sort by date |
| UC4 | List patients with hypertension | Search Patient with `_has:Condition` and `code` |

Each row becomes three things later in this part: requirements in the CapabilityStatement, profiles for the data it carries, and a test that runs it on a server. A use case without a test is a wish.

The answers come from the people in the setting, not from FHIR. Questions worth asking them:

- Who records each item, when, and on which system? What happens when a system is offline?
- Which items are always known, and which only sometimes? (That decides `1..1` against `0..1`.)
- Which code lists do they use today, and who maintains them?
- Which national standards, registries or base IGs must the data follow?
- Who needs the data afterwards, and for what: care, reporting, research?

### The requirements page

The Requirements page is Markdown in `input/pagecontent/requirements.md`, added to `pages` and `menu` in `sushi-config.yaml` like any other page. It holds the setting, the actors and use cases above, a pointer to the logical model, and the decisions:

```markdown
### Decisions

* **Patients are IPS patients.** Building on the International Patient Summary keeps the
  clinic data usable in a patient summary, and in any national IG that builds on IPS.
* **Diagnoses use SNOMED CT.** The hypertension value set includes every SNOMED CT concept
  that is a kind of hypertensive disorder, rather than a list of codes that would need updating.
* **Readings use the core blood pressure profile**, so any system that understands FHIR
  vital signs understands them.
* **The district server's requirements are a CapabilityStatement**, so they can be tested
  against a real server.
```

## Describe the data before FHIR: a logical model

Clinicians and programme managers cannot review a FHIR profile; its element names and slices mean nothing to them. They can review a list of the data a visit records. A **logical model** is that list, written as a StructureDefinition, so it is part of the IG and the IG Publisher renders it like a profile:

```fsh
Logical: HypertensionFollowUp
Id: HypertensionFollowUp
Title: "Hypertension follow-up visit"
Description: "The data a clinic records at a hypertension follow-up visit, as the clinics describe it, before any FHIR design."
* clinicNumber 1..1 string "Clinic number" "The number the clinic gave the patient at registration."
* name 1..1 string "Patient name" "The patient's name."
* sex 1..1 code "Sex" "The patient's sex, as recorded at registration."
* birthDate 1..1 date "Date of birth" "The patient's date of birth."
* preferredScript 0..1 code "Preferred script" "The script the patient prefers for written material."
* visitDate 1..1 dateTime "Visit date and time" "When the reading was taken."
* systolic 1..1 Quantity "Systolic pressure" "In mmHg."
* diastolic 1..1 Quantity "Diastolic pressure" "In mmHg. Lower than the systolic pressure."
* position 0..1 code "Position" "Sitting, standing or lying."
* takenBy 1..1 string "Taken by" "The health worker who took the reading."
* diagnosis 0..1 BackboneElement "New diagnosis" "Filled in only at the visit where hypertension is first diagnosed."
  * kind 1..1 CodeableConcept "Kind of hypertension" "For example, essential hypertension."
  * onset 1..1 date "Onset" "The date of diagnosis."
```

Each line is an element: name, cardinality, type, a short label and a definition. Nesting (`diagnosis`, then `kind` and `onset`) groups elements; a group like `diagnosis` has the type **BackboneElement**, FHIR's name for an element that only holds other elements. The model knows nothing about FHIR resources: it is one visit, as the clinic sees it.

The **mapping** then says where each item lives in FHIR. It is part of the IG too, shown on the logical model's Mappings page:

```fsh
Mapping: HypertensionFollowUpToFHIR
Source: HypertensionFollowUp
Target: "http://hl7.org/fhir/R4"
Id: fhir-r4
Title: "FHIR R4"
* -> "Patient, Observation, Condition"
* clinicNumber -> "ClinicPatient: Patient.identifier:clinicNumber.value"
* visitDate -> "ClinicBloodPressure: Observation.effectiveDateTime"
* systolic -> "ClinicBloodPressure: Observation.component:SystolicBP.valueQuantity"
* position -> "ClinicBloodPressure: Observation.extension:position.valueCodeableConcept"
* diagnosis -> "ClinicHypertension: Condition"
* diagnosis.onset -> "ClinicHypertension: Condition.onsetDateTime"
...
```

The mapping is the review point between the two worlds. One visit becomes three resources; every item the clinics marked required must be required in the profile it maps to, or the profile must say why not. The [Part 12](../writing-an-ig/) profiles already covered most items. The mapping showed what was missing: a place for the diagnosis, and a required date of birth.

One detail the full build caught: give a logical model a CamelCase `Id`. Its element paths start with the id, and a path such as `hypertension-follow-up.clinicNumber` breaks the rule that element names are simple alphanumerics (*eld-20*), which code generators rely on.

## Build on what exists

Before writing a profile, look for one to build on. In order:

1. **A national base IG**, if your country has one. National systems will expect its profiles.
2. **An international IG** for the use case: the International Patient Summary (IPS) for patient summaries ([Part 29](../patient-summaries/)), IHE profiles for documents and registries, WHO SMART Guidelines for guideline-based care ([WHO SMART Guidelines guide](../../smart/)).
3. **The core specification's own profiles**, such as vital signs.

The FHIR package registry at `packages.fhir.org` and Simplifier.net let you search published IGs and their profiles. Building on another IG means its rules become yours, its future versions may change under you, and implementers must load its package too. In return, systems that already implement it understand your data without new work.

This IG builds on **IPS 2.0.1**. The dependency goes in `sushi-config.yaml`:

```yaml
dependencies:
  hl7.fhir.uv.ips: 2.0.1
```

SUSHI and the IG Publisher download the package, and its profiles can be parents. The clinic patient is now an IPS patient:

```fsh
Profile: ClinicPatient
Parent: $ips-patient
Id: clinic-patient
Title: "Clinic Patient"
Description: "A patient registered at a clinic in the example network: an IPS patient who also has a clinic number."
* identifier 1..* MS
...
```

with `$ips-patient` an alias for `http://hl7.org/fhir/uv/ips/StructureDefinition/Patient-uv-ips`. The rules are the same as in [Part 12](../writing-an-ig/); the parent brings new ones. IPS requires a **date of birth** (`birthDate 1..1`), which the clinics' logical model also requires, so the two agree. But a clinic app that conformed to version 0.1.0 and sent a patient without a birth date is no longer conformant. That is a breaking change: in a released IG (1.0 or later) it would need a new major version. Before 1.0, versions promise nothing, which is one reason to stay below 1.0 until real implementers have tried the IG.

The diagnosis builds on the IPS condition:

```fsh
Profile: ClinicHypertension
Parent: $ips-condition
Id: clinic-hypertension
Title: "Clinic Hypertension Diagnosis"
Description: "A diagnosis of hypertension, recorded when it is first made: an IPS condition, for a clinic patient, with a code from the hypertension value set and a date of onset."
* subject only Reference(ClinicPatient)
* code from HypertensionVS (required)
* clinicalStatus 1..1
* onset[x] 1..1
* onset[x] only dateTime
```

`subject only Reference(ClinicPatient)` works only because `ClinicPatient` is now based on the IPS patient. The IPS condition allows its subject to be an IPS patient; a profile can narrow that to a profile *of* an IPS patient, but not to an unrelated patient profile. If `ClinicPatient` still had `Patient` as its parent, SUSHI would reject the rule. Choosing a base for one profile can force the base of another.

## Use real terminology

[Part 12](../writing-an-ig/) invented a code system for measurement positions. Diagnoses must use a standard terminology, or nobody else can use them. The value set for hypertension is written as a rule, not a list:

```fsh
ValueSet: HypertensionVS
Id: hypertension
Title: "Hypertensive disorders"
Description: "SNOMED CT's hypertensive disorder of systemic arterial circulation, and every more specific kind of it."
* ^experimental = false
* include codes from system $sct where concept is-a #38341003 "Hypertensive disorder"
```

`is-a` includes the concept and every concept below it in SNOMED CT's hierarchy, including concepts SNOMED CT adds in future releases. The example diagnosis uses `59621000` *Essential hypertension*. The [terminologies guide](../../terminology/value-set-design/) covers when to use rules and when to list codes.

Two consequences:

- **You need a terminology server.** No tool can check whether a diagnosis code is in this value set without SNOMED CT's hierarchy. For this IG, the validator uses HL7's public server, `tx.fhir.org`, which is meant for development and testing, not production. The [Part 12](../writing-an-ig/) IG ran the validator with `-tx n/a`; this one cannot.
- **Licensing.** SNOMED CT's concept identifiers, with their fully specified names and preferred terms in international English, are free worldwide through SNOMED International's Global Patient Set, but using the full terminology, including the hierarchy that expands an `is-a` rule, needs an Affiliate Licence: free in SNOMED International's member countries, with fees in many others ([terminologies guide](../../terminology/snomed-ct-in-practice/#licensing)). Settle this before a real system goes live.

A diagnosis coded as type 2 diabetes now fails:

```text
Error @ Condition.code: None of the codings provided are in the value set 'Hypertensive disorders'
(https://healthdataguides.com/ig/clinic/ValueSet/hypertension), and a coding from this value set
is required) (codes = http://snomed.info/sct#44054006)
```

## State what the server must support

Profiles describe data. They say nothing about which systems must do what with it. That is a **CapabilityStatement** with `kind = #requirements`: not a description of one server, but what any conforming server must support. It lists the use cases' interactions, resource by resource:

```fsh
Instance: district-server
InstanceOf: CapabilityStatement
Title: "District server"
Description: "What a district server must support so that clinic apps can send and review hypertension follow-up data."
Usage: #definition
* name = "DistrictServer"
* status = #draft
* date = "2026-12-22"
* kind = #requirements
* fhirVersion = #4.0.1
* format[+] = #json
* rest[+].mode = #server

// UC1: register a patient, or find the one already registered
* rest[=].resource[+].type = #Patient
* rest[=].resource[=].extension[+].url = $expectation
* rest[=].resource[=].extension[=].valueCode = #SHALL
* rest[=].resource[=].supportedProfile = Canonical(ClinicPatient)
* rest[=].resource[=].interaction[+].code = #read
* rest[=].resource[=].interaction[+].code = #create
* rest[=].resource[=].interaction[+].code = #search-type
* rest[=].resource[=].conditionalCreate = true
* rest[=].resource[=].searchParam[+].name = "identifier"
* rest[=].resource[=].searchParam[=].definition = "http://hl7.org/fhir/SearchParameter/Patient-identifier"
* rest[=].resource[=].searchParam[=].type = #token

// UC2 and UC3: send readings, and review a patient's readings over time
* rest[=].resource[+].type = #Observation
...
* rest[=].resource[=].searchParam[+].name = "position"
* rest[=].resource[=].searchParam[=].definition = Canonical(observation-position)
* rest[=].resource[=].searchParam[=].type = #token
```

`[+]` and `[=]` are FSH **soft indexes**: `[+]` starts the next item of a list, `[=]` keeps adding to the current one. They save counting array positions by hand. The `capabilitystatement-expectation` extension, here `SHALL`, says how strong each requirement is; HL7 IGs mark each resource, interaction and search parameter this way. `Canonical(ClinicPatient)` inserts the profile's URL.

### A search parameter of your own

UC3 needs to find standing readings, and FHIR has no search parameter for an extension it does not know. The IG defines one:

```fsh
Instance: observation-position
InstanceOf: SearchParameter
Title: "Search by measurement position"
Description: "Finds blood pressure readings by the patient's position, for example all standing readings."
Usage: #definition
* url = "https://healthdataguides.com/ig/clinic/SearchParameter/observation-position"
* name = "ObservationPosition"
* status = #draft
* description = "Search blood pressure readings by the patient's position when they were taken."
* code = #position
* base = #Observation
* type = #token
* expression = "Observation.extension('https://healthdataguides.com/ig/clinic/StructureDefinition/measurement-position').value"
```

`code` is what goes in the URL (`?position=...`); `expression` is FHIRPath that picks the value to index; `type = #token` means it is searched like a code, as `system|code`. `name` must be a machine-friendly name, starting with a capital letter (the validator's rule *spd-0*). Define your own search parameters sparingly: each one is something every server must add before it conforms.

## Test the design on a real server

The CapabilityStatement says what a server must do; only a server can show that the design works. `examples/fhir/check_api.py` runs the use cases against a local HAPI FHIR server ([Part 19](../your-own-server/)). From `examples/fhir`:

```bash
docker run -d --name fhir -p 127.0.0.1:8080:8080 hapiproject/hapi:v9.0.0-1
python3 check_ig.py ig-design     # compiles the IG first
python3 check_api.py
```

:::note[In the workbench]
The `fhir` profile already runs this server; skip this command. See [running the examples](../../run-the-examples/).
:::

It loads the IG's search parameter and examples, makes each use case's requests, and compares the server's own CapabilityStatement with the IG's requirements. It removes the patient UC1 registers before it starts, so it runs as often as you like. The patient id varies; on a server where other labs have run (the capstone registers its own Rina, with standing readings, and later parts store more patients with essential hypertension), the three counts are higher:

<!-- check-output dir=examples/fhir run="python3 check_api.py" mask="position': HTTP \d+" mask="\['Patient', '\d+'\]" mask=": \d+ found" -->
```text
ok   load the search parameter 'position': HTTP 201
ok   load the examples in a transaction: HTTP 200
ok   UC1 first registration creates the patient: HTTP 201
ok   UC1 registering again finds the same patient: HTTP 200, ['Patient', '1006']
ok   UC1 find a patient by clinic number: 1 found
ok   UC3 a patient's readings, newest first: ['2027-01-05', '2026-12-01']
ok   UC3 readings since a date: ['bp-rina-standing']
ok   UC3 standing readings, with the IG's own search parameter: 1 found
ok   UC4 patients with essential hypertension include Rina: 1 found
ok   server supports what the IG requires for Patient
note Observation search 'position' works, but the server's CapabilityStatement does not list it
ok   server supports what the IG requires for Observation
ok   server supports what the IG requires for Condition
```

The UC1 requests are the heart of registration:

```http
POST [base]/Patient
If-None-Exist: identifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000456
```

The first time, the server creates the patient (`201 Created`). The second time, it finds the patient with that clinic number and returns it (`200 OK`), with the same id in the `Location` header. A clinic app that retries after a network failure cannot create a duplicate. The Guidance page now requires this.

Three things the test taught, none of which reading the specification would have:

- **Servers use only active search parameters.** The IG's search parameter is a `draft`, like everything else in it. HAPI ignores draft search parameters, so the test loads an active copy. A server also indexes only data stored after the parameter arrives: load it first.
- **The server did more than it said.** The `position` search worked, but HAPI's CapabilityStatement did not list it. A conformance check that trusted the CapabilityStatement alone would have reported a failure; the test tries each unlisted search for real. Test behaviour, not only declarations.
- **The use cases needed nothing but standard searches**, except one. `_has` (UC4) and `_sort` (UC3) are standard FHIR search features ([Part 8](../search/)), so any FHIR server that supports them supports the IG.

## Test the rules

As in [Part 12](../writing-an-ig/), broken resources in `examples/fhir/ig-design-tests/` must fail for the right reason. `check_ig.py ig-design` runs them, with IPS loaded and `tx.fhir.org` as the terminology server:

| Test resource | What is wrong | Validator error |
|---|---|---|
| `condition-diabetes.json` | Coded as type 2 diabetes | *None of the codings provided are in the value set 'Hypertensive disorders'* |
| `condition-no-onset.json` | No date of diagnosis | *Condition.onset[x]: minimum required = 1, but only found 0* |
| `patient-no-birthdate.json` | No date of birth | *Patient.birthDate: minimum required = 1, but only found 0* |

The third is the breaking change from IPS, caught by a test: the same patient was valid in version 0.1.0.

## What a real project adds

This part covers the design work you can do at a desk. A real IG also needs:

- **Review by the people in the setting.** Walk clinicians through the logical model and the Requirements page, not the profiles. Most of their corrections will be about the data, not FHIR.
- **Implementers trying it.** Connectathons, where developers of real systems exchange data against the IG for a day or two, find more problems than any review. Version 0.x is for this.
- **Comment and approval.** HL7 IGs go through ballot; national IGs through their own governance. Either way, record each comment and what you did about it.
- **Security and privacy.** Who may read and write what, and how ([Part 14](../security/)). The CapabilityStatement can require SMART on FHIR.
- **A change log and versions** that follow the rules in [Part 12](../writing-an-ig/#publish-and-version).

## What to take from this part

- Write the setting, actors, use cases and decisions first, on a page of the IG. Every profile and rule should trace back to a use case.
- Describe the data in a logical model that non-FHIR people can review, and map it to the profiles.
- Build on a national or international IG when one fits, and know that its rules, and its changes, become yours.
- Use standard terminologies, with value sets written as rules where you can; plan for a terminology server and for licences.
- State what servers must support in a requirements CapabilityStatement, and test every use case on a real server.

## Things to try

1. The clinic wants to record smoking status at every visit. Following this part's method, what do you write first: the profile, or something else?

   <details><summary>What you should see</summary>

   The requirement, in words: who records it, when, which answers they choose from, who reads it and for what. Then look for an existing profile (IPS has one for smoking status, built on Observation and LOINC 72166-2) before writing your own.

   </details>

2. Why does this part's IG keep resources that *must fail* validation, next to its examples?

   <details><summary>What you should see</summary>

   Because a rule that never fails proves nothing: a typo in an invariant, or a slice that matches nothing, lets every resource through and the examples still pass. A broken resource that fails for the right reason shows that the rule works, and keeps working after changes.

   </details>

## Sources

- HL7, *FHIR R4*: CapabilityStatement, including `kind` and the `capabilitystatement-expectation` extension ([hl7.org/fhir/R4/capabilitystatement.html](https://hl7.org/fhir/R4/capabilitystatement.html)); SearchParameter ([hl7.org/fhir/R4/searchparameter.html](https://hl7.org/fhir/R4/searchparameter.html)); conditional create ([hl7.org/fhir/R4/http.html#ccreate](https://hl7.org/fhir/R4/http.html#ccreate)); `_has` and `_sort` ([hl7.org/fhir/R4/search.html](https://hl7.org/fhir/R4/search.html)).
- HL7, *FHIR Shorthand* 3.0.0: logical models, mappings and soft indexing ([hl7.org/fhir/uv/shorthand](https://hl7.org/fhir/uv/shorthand/)).
- HL7, *International Patient Summary* 2.0.1: the Patient (IPS) and Condition (IPS) profiles ([hl7.org/fhir/uv/ips/STU2](https://hl7.org/fhir/uv/ips/STU2/)).
- HL7, terminology server registry and `tx.fhir.org` terms ([hl7.org/fhir/tx](https://tx.fhir.org/)); SNOMED International, *Global Patient Set* ([snomed.org/gps](https://www.snomed.org/gps)).
- HAPI FHIR JPA server starter, Docker image `hapiproject/hapi:v9.0.0-1` ([github.com/hapifhir/hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter)).
- The example IG in `examples/fhir/ig-design/`, compiled with SUSHI 3.21.1, validated with validator 7.0.10 against IPS 2.0.1 and `tx.fhir.org`, and tested on HAPI FHIR 9.0.0, December 2026.

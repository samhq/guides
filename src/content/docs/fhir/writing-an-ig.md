---
title: "Writing an IG from scratch"
description: "Build a small implementation guide from an empty folder with FHIR Shorthand: project settings, profiles with slicing, extensions, a code system and value set, an invariant, examples and pages, then compile with SUSHI, test with the validator and build the site with the IG Publisher."
sidebar:
  order: 12
  label: "12. Writing an IG"
---

[Part 10](../profiles-and-igs/) explained what profiles and implementation guides are, and showed a few lines of FHIR Shorthand. [Part 11](../validation-and-fhirpath/) showed how the validator checks a resource against a profile. This part puts both together: it builds a small IG from an empty folder, tests it, and turns it into a website and a package.

The IG is for an imaginary network of clinics, the Riverside clinic and its sister clinics (the guide's [running example](../#the-running-example)). It defines a patient with a clinic number and a blood pressure reading that records who took it and in what position. It is deliberately small, but it uses most of the parts real IGs use: a profile with slicing, extensions, a code system and value set with a binding, a profile built on another profile, an invariant, examples and pages.

The finished source is in `examples/fhir/ig/` in this guide's repository. Every push compiles it and validates its examples; a weekly job runs the full IG Publisher build.

## What you need

- **SUSHI**, the FSH compiler, which needs Node.js: `npm install -g fsh-sushi`. This part used SUSHI 3.21.1, which implements FSH 3.0.0.
- **Java 17 or later**, for the FHIR validator and the IG Publisher.
- **Ruby and Jekyll** (`gem install jekyll`), only for the last step of the full build, which renders the website.

You can write and test FSH with SUSHI and the validator alone. Most of the time, that is all you run.

In the workbench all of this is installed: `sushi`, and the validator and the IG Publisher as the commands `validator` and `publisher`. Outside it, type `java -jar validator_cli.jar` and `java -jar publisher.jar` where this page types `validator` and `publisher`.

## Start the project

SUSHI creates an empty project for you. Work in a folder of your own: from `examples/fhir`, folders named `my-…` are ignored by git.

```bash
sushi init ExampleClinic --default --auto-initialize \
  --config id:healthdataguides.example.clinic --config canonical:https://healthdataguides.com/ig/clinic
mv ExampleClinic my-ig && cd my-ig
rm _build.sh _build.bat
```

Without `--default` and `--auto-initialize`, `sushi init` asks for each value in turn and then for confirmation, which needs an interactive terminal. With them it takes defaults for what you did not give and writes a working skeleton: `sushi-config.yaml`, `ig.ini`, an example profile in `input/fsh/patient.fsh`, a home page in `input/pagecontent/index.md`, an empty `input/ignoreWarnings.txt`, a `.gitignore`, and two build scripts, `_build.sh` and `_build.bat`. The `rm` deletes the scripts: the IG Publisher reports scripts in an IG's folder as an error, because they arrive with every pull and people run them out of habit, so anyone who can change the repository could run code on the computer of everyone who builds the IG. Run `sushi .` in the folder and it compiles.

Now replace the skeleton with the clinic's IG. **Every file of the IG is on this page**: each code block that belongs to it starts with a comment naming its file, such as `// file: input/fsh/aliases.fsh` (all but `ig.ini`, whose block is introduced in the text instead). Where one file is shown in several blocks, put them one after the other. CI rebuilds the IG from this page's blocks (`ig_from_page.py`) and checks that they match `examples/fhir/ig/`, the finished copy in the repository. The finished IG has this shape:

```text
ig/
├── sushi-config.yaml         the IG's identity, settings and menu
├── ig.ini                    tells the IG Publisher where the IG is and which template to use
└── input/
    ├── fsh/                  the FHIR Shorthand source
    │   ├── aliases.fsh
    │   ├── patient.fsh
    │   ├── blood-pressure.fsh
    │   ├── terminology.fsh
    │   └── examples.fsh
    ├── pagecontent/          the narrative pages, in Markdown
    │   ├── index.md
    │   └── guidance.md
    └── ignoreWarnings.txt    QA messages you have checked and accepted
```

SUSHI writes its output to `fsh-generated/`, and the IG Publisher writes to `output/`, `temp/` and `input-cache/`. None of these go in version control.

### The settings

`sushi-config.yaml` is the IG's identity:

```yaml
# file: sushi-config.yaml
# The IG's identity and settings. SUSHI reads this file and writes the
# ImplementationGuide resource; the IG Publisher reads that resource.
id: healthdataguides.example.clinic
canonical: https://healthdataguides.com/ig/clinic
name: ExampleClinicIG
title: Example Clinic Implementation Guide
description: A small teaching IG from the Health Data Guides FHIR guide. Not for real use.
status: draft
version: 0.1.0
fhirVersion: 4.0.1
copyrightYear: 2026+
releaseLabel: ci-build
license: CC-BY-4.0
jurisdiction: http://unstats.un.org/unsd/methods/m49/m49.htm#001 "World"
publisher:
  name: Health Data Guides
  url: https://healthdataguides.com

# Packages this IG builds on. None beyond the FHIR core spec here; a real IG
# would usually depend on a national base IG, or on IPS.
# dependencies:
#   hl7.fhir.uv.ips: 2.0.1

pages:
  index.md:
    title: Home
  guidance.md:
    title: Guidance

menu:
  Home: index.html
  Guidance: guidance.html
  Artifacts: artifacts.html
```

Three of these settings are hard to change later, so choose them first:

- **`id`** is the package name, which others will use to depend on your IG, like `hl7.fhir.uv.ips`. Use a prefix you own. Prefixes such as `hl7.` and `ihe.` belong to those organisations, and the package registry only accepts them from their own publishers.
- **`canonical`** is the base of the URL of every profile, extension, code system and value set the IG defines. `ClinicPatient` becomes `https://healthdataguides.com/ig/clinic/StructureDefinition/clinic-patient`, and that URL is what resources put in `meta.profile` and what other IGs reference. It should be a URL you control, where you will publish the IG. Avoid `example.org`: it reads as a placeholder, and the validator rejects example URLs in some places. Testing this IG with an `example.org` identifier system gave *Example URLs are not allowed in this context*.
- **`fhirVersion`** fixes the FHIR version, R4 (4.0.1) here, which is still what most systems run ([Part 26](../versions-in-practice/)).

The rest can change freely. `status` and `version` describe this release. `releaseLabel` is shown on every page: `ci-build` says it is work in progress. `pages` and `menu` decide the site's pages and navigation.

`dependencies` (commented out here) lists other IGs this one builds on, by package and version, for example `hl7.fhir.uv.ips: 2.0.1`. A national IG usually depends on its country's base IG, so its profiles can build on those profiles. SUSHI and the IG Publisher download dependencies from the FHIR package registry.

### Aliases

An **alias** is a short name for a long URL, used anywhere in the FSH files. This IG keeps them in one file:

```fsh
// file: input/fsh/aliases.fsh
Alias: $loinc = http://loinc.org
Alias: $ucum = http://unitsofmeasure.org
Alias: $obs-category = http://terminology.hl7.org/CodeSystem/observation-category
Alias: $bp = http://hl7.org/fhir/StructureDefinition/bp
```

Delete the skeleton's `input/fsh/patient.fsh`; the next section writes a new one.

## A profile with a slice

`input/fsh/patient.fsh` starts with the profile from [Part 10](../profiles-and-igs/), now with a required clinic number:

```fsh
// file: input/fsh/patient.fsh
Profile: ClinicPatient
Parent: Patient
Id: clinic-patient
Title: "Clinic Patient"
Description: "A patient registered at a clinic in the example network. Every patient has a clinic number."
* identifier 1..* MS
* identifier ^slicing.discriminator.type = #value
* identifier ^slicing.discriminator.path = "system"
* identifier ^slicing.rules = #open
* identifier ^slicing.description = "Slice by identifier system"
* identifier contains clinicNumber 1..1 MS
* identifier[clinicNumber].system = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
* identifier[clinicNumber].value 1..1 MS
* name 1..* MS
* gender 1..1 MS
* birthDate MS
* extension contains PreferredScript named preferredScript 0..1 MS
```

The header names the profile and its parent. `Id` becomes the last part of its URL. Each rule after it, a line starting with `*`, narrows the parent:

- **`1..*`, `1..1`** set cardinality: a clinic patient must have at least one identifier, at least one name, and exactly one gender.
- **`MS`** marks an element **Must Support**. FHIR leaves its meaning to each IG, so the IG must say what it means; this one does on its Guidance page.
- **The slicing rules** ([Part 10](../profiles-and-igs/#slicing-in-plain-words)) divide `identifier` into named slices, told apart by the value of `system`. The slicing is `#open`, so patients can carry other identifiers too (a national ID, an insurance number) as long as one of them is the clinic number.
- **`^`** sets a property of the StructureDefinition itself, rather than a rule on the data: here, the slicing metadata.
- **`contains ... named`** adds the extension, defined next.

The identifier system, `.../sid/clinic-number`, is a URL that names the clinic network's numbering scheme. Like the canonical, it should be one you control. The IG also describes it, as a **NamingSystem**, so that readers and tools can look the system up. In FSH, any FHIR resource that is not a profile, extension or terminology is written as an `Instance`:

```fsh
// file: input/fsh/patient.fsh
Instance: clinic-number
InstanceOf: NamingSystem
Title: "Clinic number"
Description: "The numbering scheme for the clinic numbers given to patients at registration."
Usage: #definition
* name = "ClinicNumber"
* status = #draft
* kind = #identifier
* date = "2026-12-22"
* uniqueId.type = #uri
* uniqueId.value = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
* uniqueId.preferred = true
```

`Usage: #definition` says this instance is part of the IG's definitions, not an example. Without it, the IG Publisher warns that it can find no definition for the identifier system used in the examples.

## Extensions

The preferred script extension is the one from [Part 10](../profiles-and-igs/); it ends `patient.fsh`:

```fsh
// file: input/fsh/patient.fsh
Extension: PreferredScript
Id: preferred-script
Title: "Preferred script"
Description: "The script the patient prefers for written material, as an ISO 15924 code such as Beng or Latn."
Context: Patient
* value[x] only code
* value[x] 1..1
```

The second extension records the patient's position during a measurement. It starts `input/fsh/blood-pressure.fsh`:

```fsh
// file: input/fsh/blood-pressure.fsh
Extension: MeasurementPosition
Id: measurement-position
Title: "Measurement position"
Description: "The patient's position when the measurement was taken."
Context: Observation
* value[x] only CodeableConcept
* value[x] 1..1
* value[x] from MeasurementPositionVS (required)
```

`Context` says which resources the extension may appear on. `value[x] only` chooses the value's type. `from ... (required)` is a **binding**: the value must be a code from the value set `MeasurementPositionVS`, and nothing else. The binding strengths ([Part 6](../terminology/)) apply here as anywhere: `required` rejects any other code; `extensible` allows another only if no code in the value set fits.

Before you write an extension, check whether one exists. The FHIR core specification and HL7's extensions package define hundreds, and a shared extension means other systems already understand your data. Patient position is a real example: the FHIR core spec has an extension for the body position of an observation, with a SNOMED CT value set. This IG defines its own only to show how.

## A code system and a value set

`input/fsh/terminology.fsh`:

```fsh
// file: input/fsh/terminology.fsh
CodeSystem: MeasurementPositionCS
Id: measurement-position
Title: "Measurement position codes"
Description: "Positions a patient can be in when a measurement is taken."
* ^caseSensitive = true
* ^experimental = false
* #sitting "Sitting" "The patient was seated."
* #standing "Standing" "The patient was standing."
* #lying "Lying" "The patient was lying down."

ValueSet: MeasurementPositionVS
Id: measurement-position
Title: "Measurement positions"
Description: "All the measurement positions in this IG."
* ^experimental = false
* include codes from system MeasurementPositionCS
```

A **code system** defines codes; a **value set** chooses codes, from one or more code systems, for a use. Bindings always point to value sets. Here the value set includes every code of one small code system; real value sets often pick codes from LOINC or SNOMED CT instead, with rules such as "this concept and its descendants" ([terminologies guide, Part 8](../../terminology/value-set-design/)).

Define your own codes only for things no standard covers, such as a local category. Each local code system is one more thing every receiving system must learn, and one more mapping for anyone who analyses the data later.

## A profile built on another profile

The blood pressure profile does not start from `Observation`. FHIR R4 already defines a **vital signs** profile for blood pressure, with the LOINC codes for the panel and its systolic and diastolic components, and units in mmHg. Starting from it inherits all of that. The rest of `blood-pressure.fsh`:

```fsh
// file: input/fsh/blood-pressure.fsh
Profile: ClinicBloodPressure
Parent: $bp
Id: clinic-blood-pressure
Title: "Clinic Blood Pressure"
Description: "A blood pressure reading taken at a clinic: the core FHIR blood pressure profile, plus who took it, for which clinic patient, and in what position."
* subject only Reference(ClinicPatient)
* subject MS
* effective[x] only dateTime
* performer 1..* MS
* extension contains MeasurementPosition named position 0..1 MS
* obeys clinic-bp-1
// The core blood pressure profile requires a LOINC coding through slices, but leaves
// each coding list at 0..*. The IG Publisher reports that as an error, so tighten it here.
* code.coding 1..*
* component[SystolicBP].code.coding 1..*
* component[DiastolicBP].code.coding 1..*

Invariant: clinic-bp-1
Description: "Systolic pressure must be higher than diastolic pressure."
Expression: "component.where(code.coding.exists(code = '8480-6')).value.ofType(Quantity).value > component.where(code.coding.exists(code = '8462-4')).value.ofType(Quantity).value"
Severity: #error
```

`$bp` is one of the aliases. `only Reference(ClinicPatient)` says the subject must be a clinic patient, not just any patient. A profile can only narrow its parent: it could not make `performer` optional again if the parent required it.

`obeys` attaches an **invariant**: a rule written in FHIRPath ([Part 11](../validation-and-fhirpath/)) that every instance must satisfy. This one catches the commonest blood pressure data entry error, systolic and diastolic values typed into each other's fields. Invariants express rules that cardinality and bindings cannot: comparisons between elements, "this or that" requirements, conditions on dates. Write them defensively: `code.coding.exists(code = '8480-6')` is true when *any* coding has that code, where `code.coding.code = '8480-6'` compares a whole list and can fail when a component has more than one coding. The IG Publisher warns about the second form.

The three `coding 1..*` lines are explained in [What the first full build found](#what-the-first-full-build-found).

This profile takes its units from the core profile, which already fixes them to `mm[Hg]`. To fix a unit yourself, set the Quantity's code system and code with `=`, for example `* valueQuantity.system = $ucum` and `* valueQuantity.code = #kg` (`$ucum` is one of the aliases). You will need that in the exercises below.

## Examples

Every profile needs at least one example. Examples show readers what conforming data looks like, and the IG Publisher validates each one, so they test the profiles too. In FSH an example is an `Instance`. `input/fsh/examples.fsh` holds a clinic patient, the nurse, and Rina's reading:

```fsh
// file: input/fsh/examples.fsh
Instance: patient-rina
InstanceOf: ClinicPatient
Title: "Rina, a clinic patient"
Description: "An example patient with a clinic number and a preferred script."
Usage: #example
* identifier[clinicNumber].value = "CN-000123"
* name.given = "Rina"
* name.family = "Akter"
* gender = #female
* birthDate = "1990-04-12"
* extension[preferredScript].valueCode = #Beng

Instance: practitioner-nurse
InstanceOf: Practitioner
Title: "A clinic nurse"
Description: "The nurse who took the reading."
Usage: #example
* name.given = "Selim"
* name.family = "Hossain"

Instance: bp-rina
InstanceOf: ClinicBloodPressure
Title: "Rina's blood pressure"
Description: "A seated blood pressure reading of 128/82 mmHg."
Usage: #example
* status = #final
* category[VSCat] = $obs-category#vital-signs
* code = $loinc#85354-9
* subject = Reference(patient-rina)
* effectiveDateTime = "2026-12-01T09:30:00+06:00"
* performer = Reference(practitioner-nurse)
* extension[position].valueCodeableConcept = MeasurementPositionCS#sitting
* component[SystolicBP].code = $loinc#8480-6
* component[SystolicBP].valueQuantity = 128 'mm[Hg]' "mmHg"
* component[DiastolicBP].code = $loinc#8462-4
* component[DiastolicBP].valueQuantity = 82 'mm[Hg]' "mmHg"
```

Slices are addressed by name: `identifier[clinicNumber]` is the slice this IG defined, and `category[VSCat]` and `component[SystolicBP]` are the names the parent profile gave its slices. SUSHI fills in what a slice fixes, such as the clinic number's `system`. `'mm[Hg]'` is the UCUM unit code, with the text shown to people after it. `Reference(patient-rina)` points at another instance by its id.

## Pages

The pages in `input/pagecontent/` are Markdown, and become the narrative of the site. This IG has two: a home page saying what the IG is for, and a Guidance page with the rules that do not fit in a profile. Copy both from `examples/fhir/ig/input/pagecontent/`, or write your own: SUSHI needs a file for each page that `sushi-config.yaml` lists. The heart of the Guidance page:

```markdown
Systems that record blood pressure for clinic patients:

* SHALL send each reading as a [Clinic Blood Pressure](StructureDefinition-clinic-blood-pressure.html)
  observation, with systolic and diastolic values in mmHg.
* SHALL reference the patient as a [Clinic Patient](StructureDefinition-clinic-patient.html),
  and the person who took the reading as a Practitioner.
* SHOULD record the patient's position, using the
  [measurement positions](ValueSet-measurement-position.html) value set.
```

Links point to the pages the IG Publisher will generate, named after each resource's type and id. **SHALL**, **SHOULD** and **MAY** are conformance words, used as in all HL7 specifications: a SHALL is a requirement, a SHOULD a strong recommendation.

The pages matter more than they seem. Profiles say what the data must look like; only the pages can say why, when to send it, and what to do with it. Most of the questions implementers ask about an IG are answered, or should be, in its pages.

## Compile with SUSHI

From the IG folder:

```bash
sushi .
```

```text
info  Converted 4 FHIR StructureDefinitions.
info  Converted 1 FHIR CodeSystems.
info  Converted 1 FHIR ValueSets.
info  Converted 4 FHIR instances.
info  Exported 10 FHIR resources as JSON.
info  Generated ImplementationGuide-healthdataguides.example.clinic.json
...
| |    Profiles   |  Extensions  |   Logicals   |   Resources   | |
| |       2       |      2       |      0       |       0       | |
| |      ValueSets     |    CodeSystems    |     Instances      | |
| |         1          |         1         |         4          | |
...                                            0 Errors      0 Warnings
```

SUSHI turns each FSH item into a FHIR resource in `fsh-generated/resources/`: four StructureDefinitions (two profiles, two extensions), the code system, the value set, four instances (the NamingSystem and three examples), and an ImplementationGuide resource built from `sushi-config.yaml`. It takes a few seconds and catches most mistakes: a misspelled element, a slice that does not exist, a value of the wrong type. Run it after every change.

## Test with the validator

SUSHI checks that the FSH makes sense; it does not check the examples against every rule. The FHIR validator does ([Part 11](../validation-and-fhirpath/#the-official-hl7-validator)). Load the compiled IG with `-ig` and validate the examples. From `examples/fhir`, on the repository's copy (for your own, put `my-ig` in place of `ig`; the `sushi` line compiles it first, since `fsh-generated` is not kept in git):

```bash
sushi ig > /dev/null
validator ig/fsh-generated/resources/Observation-bp-rina.json \
  -version 4.0.1 -ig ig/fsh-generated/resources -tx n/a
```

The last lines of its output start with the summary:

<!-- check-output dir=examples/fhir run="sushi ig > /dev/null && validator ig/fsh-generated/resources/Observation-bp-rina.json -version 4.0.1 -ig ig/fsh-generated/resources -tx n/a" -->
```text
...
Success: 0 errors, 3 warnings, 2 notes
...
```

The warnings and notes say what the validator could not check, or checked in passing: `-tx n/a` runs it without a terminology server, so it cannot confirm the UCUM unit of either pressure (two warnings); the example has no narrative yet, which the IG Publisher generates (one warning); and the notes say the position code comes from a draft code system, and that the example was checked against FHIR's core blood pressure profile too, because of its LOINC code. With a terminology server, the unit checks run as well.

A test that only passes proves little. The repository also keeps a broken resource for each rule, in `examples/fhir/ig-tests/`, and checks that each fails for the right reason:

| Test resource | What is wrong | Validator error |
|---|---|---|
| `bp-swapped.json` | Systolic 82, diastolic 128 | *Constraint failed: clinic-bp-1: 'Systolic pressure must be higher than diastolic pressure.'* |
| `bp-unknown-position.json` | Position `kneeling` | *Unknown code 'kneeling' in the CodeSystem ...* and *None of the codings provided are in the value set 'Measurement positions'* |
| `patient-no-number.json` | Only a national ID, no clinic number | *Slice 'Patient.identifier:clinicNumber': a matching slice is required, but not found* |

From `examples/fhir`, `python3 check_ig.py ig` runs all of this on the repository's copy of the IG: SUSHI (with 0 errors and 0 warnings required), the validator on every example (0 errors required), and the validator on each broken resource in `ig-tests/` (exactly the expected errors required). It checks only the IGs in the repository, with their own lists of expected errors; it does not run on your `my-ig`. It is the check every push runs, and the kind of check worth having for any IG you maintain: when you change a profile, it tells you whether the examples still pass and whether the rules still catch what they should.

## Slicing, hands-on

Slicing is the part of profiling that people find hardest, so practise it on its own. **Slicing** divides a repeating element into named groups, called slices, each with its own rules. Three settings make it work:

| Setting | Says | Values |
| --- | --- | --- |
| **discriminator** | how a validator tells which slice an item belongs to: a `path` inside the item, and a `type` saying how to look at it | `value` or `pattern` (the item's value at the path equals, or contains, the slice's), `type` (its data type), `profile` (it conforms to a profile), `exists` (the path is present or not) |
| **rules** | whether items that match no slice are allowed | `open` (allowed), `closed` (refused), `openAtEnd` (allowed, after the slices) |
| **cardinality** of each slice | how many items of that kind | `1..1` required and single, `0..1` optional, `0..*` any |

`ClinicPatient` above slices `identifier` by the `value` of `system`. The core blood pressure profile slices `component` by the `pattern` of `code`, which is how `component[SystolicBP]` finds the right item.

**Your turn.** From `examples/fhir`, copy the exercise's folder and remove the answer:

```bash
cp -r slicing my-slicing && rm my-slicing/input/fsh/slicing.fsh
```

In `my-slicing/input/fsh/`, write two profiles:

1. `Id: bp-from-scratch`, a blood pressure built on plain `Observation`, not on the core profile: code LOINC 85354-9, and `component` sliced by code into `systolic` (8480-6) and `diastolic` (8462-4), each required exactly once, each a Quantity in `mm[Hg]`. Other components (a heart rate, say) stay allowed.
2. `Id: patient-with-national-id`, a Patient whose identifiers are sliced by system into a required `clinicNumber` (system `https://healthdataguides.com/ig/clinic/sid/clinic-number`) and an optional `nationalId` (system `https://healthdataguides.com/ig/clinic/sid/national-id`), at most one of each.

Then check them against resources that must pass and resources that must fail:

```bash
python3 check_slicing.py my-slicing
```

```text
ok   SUSHI compiled the IG with 0 errors
ok   bp-ok.json: must pass: 0 errors
ok   bp-with-heart-rate.json: must pass: 0 errors
ok   bp-no-diastolic.json: must fail on diastolic: Error @ Observation (line 1, col2): Slice 'Observation.component:diastolic': a matching slice is required, but not found (from https://healthdataguides.co
ok   bp-two-systolic.json: must fail on systolic: Error @ Observation (line 1, col2): Observation.component:systolic: max allowed = 1, but found 2 (from https://healthdataguides.com/ig/slicing/StructureDefiniti
ok   bp-wrong-unit.json: must fail on diastolic: Error @ Observation.component[1].value.ofType(Quantity).code (line 60, col22): Value is 'kPa' but is fixed to 'mm[Hg]' in the profile https://healthdataguides.c
ok   patient-ok.json: must pass: 0 errors
ok   patient-two-national-ids.json: must fail on nationalId: Error @ Patient (line 1, col2): Patient.identifier:nationalId: max allowed = 1, but found 2 (from https://healthdataguides.com/ig/slicing/StructureDefinition/pa
ok   patient-national-id-only.json: must fail on clinicNumber: Error @ Patient (line 1, col2): Slice 'Patient.identifier:clinicNumber': a matching slice is required, but not found (from https://healthdataguides.com/ig/slici

All checks passed
```

The checker compiles your folder, validates the nine resources in `slicing-tests/` in one run of the validator, and looks for errors from *your* profiles; it takes a minute. `python3 check_slicing.py` with no folder checks the answer, and CI runs that on every push.

<details><summary>One answer</summary>

```fsh
Alias: $loinc = http://loinc.org

// 1. A blood pressure profile written from Observation, without the core bp profile:
//    the components are sliced by their code.
Profile: BloodPressureFromScratch
Parent: Observation
Id: bp-from-scratch
Title: "Blood pressure, sliced by hand"
Description: "A blood pressure Observation with exactly one systolic and one diastolic component."
* code = $loinc#85354-9
* component ^slicing.discriminator.type = #pattern
* component ^slicing.discriminator.path = "code"
* component ^slicing.rules = #open
* component ^slicing.description = "One component for each pressure, told apart by its LOINC code"
* component contains systolic 1..1 and diastolic 1..1
* component[systolic].code = $loinc#8480-6
* component[systolic].value[x] only Quantity
* component[systolic].valueQuantity = http://unitsofmeasure.org#mm[Hg]
* component[diastolic].code = $loinc#8462-4
* component[diastolic].value[x] only Quantity
* component[diastolic].valueQuantity = http://unitsofmeasure.org#mm[Hg]

// 2. A patient with an optional national ID next to the required clinic number:
//    the identifiers are sliced by their system.
Profile: PatientWithNationalId
Parent: Patient
Id: patient-with-national-id
Title: "Patient with a national ID"
Description: "A clinic patient who may also have a national ID, but never more than one."
* identifier ^slicing.discriminator.type = #value
* identifier ^slicing.discriminator.path = "system"
* identifier ^slicing.rules = #open
* identifier contains clinicNumber 1..1 and nationalId 0..1
* identifier[clinicNumber].system = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
* identifier[clinicNumber].value 1..1
* identifier[nationalId].system = "https://healthdataguides.com/ig/clinic/sid/national-id"
* identifier[nationalId].value 1..1
```

</details>

Two things surprise most people:

- **FHIR applies its own vital signs profiles too.** The validator reports errors "from `http://hl7.org/fhir/StructureDefinition/bp`" as well as from your profile, because FHIR R4 says every Observation with a vital sign's LOINC code must also conform to the core profile for it. A blood pressure without `category` *vital-signs* fails, whatever your profile says; that is why the test resources have it.
- **Open slicing lets other items through.** `bp-with-heart-rate.json` passes with a third component, because the slicing is `open`. Change `#open` to `#closed` and it fails. Closed slicing is safer for data you control and unfriendly to data from elsewhere; most IGs choose open.

## Build the IG

The **IG Publisher** turns the IG into a website and a package. `ig.ini` tells it where the ImplementationGuide resource is and which template to use. This is the whole file; unlike the other files on this page, it has no comment line naming it, because the IG Publisher 3.0.11 cannot read an `ig.ini` that starts with a comment (it stops with "unable to find an ig.ini"):

<!-- file: ig.ini -->
```ini
[IG]
ig = fsh-generated/resources/ImplementationGuide-healthdataguides.example.clinic.json
template = fhir2.base.template#1.1.1
```

`sushi init` writes `fhir2.base.template#current`, the newest version of the base template that anyone may use; HL7 and some other organisations have templates of their own. This IG pins a version, so builds do not change when the template does: change the `template` line in your `ig.ini` to the one above. From the IG's folder, in the workbench:

```bash
publisher -ig .
```

Outside the workbench, download the release this guide used and run it:

```bash
mkdir -p input-cache
curl -L -o input-cache/publisher.jar \
  https://github.com/HL7/fhir-ig-publisher/releases/download/3.0.11/publisher.jar
java -jar input-cache/publisher.jar -ig .
```

HL7's `ig-publisher-scripts` repository also has small scripts (`_genonce.sh`, `_updatePublisher.sh` and their Windows twins) that fetch the newest publisher and run it, if you prefer always to build with the latest.

The publisher runs SUSHI first, then loads the IG and its dependencies, validates every resource and example, generates narratives and the pages for each artifact (the formal views of each profile, tables, examples in JSON, XML and Turtle, spreadsheets), and finally runs Jekyll to render the site. For this IG, the whole build took about a minute; a large IG takes many minutes and several gigabytes of memory ([SMART Guidelines guide, Part 11](../../smart/the-tooling/#step-2-build-the-ig)).

When it finishes, `output/` holds:

- `index.html` and the pages for every artifact: the website. Even this small IG gets over a thousand HTML pages, because each artifact gets several views, in each format, and the publisher checks every link in them.
- `package.tgz`: the package, which other IGs and tools load by its id and version.
- `qa.html`: the **QA report**, every error, warning and hint the publisher found (also as `qa.txt` and, with the counts, `qa.json`). Fix the errors; read the warnings; record the ones you have checked and accepted in `input/ignoreWarnings.txt`, with a comment saying why. The [SMART Guidelines guide's Part 11](../../smart/the-tooling/#reading-the-qa-report) describes what to look for.

### What the first full build found

SUSHI and the validator passed, yet the first full build of this IG, in GitHub Actions, ended with **4 errors, 9 warnings and 7 hints**. The errors:

- *There are multiple resources with the same title [Measurement positions].* The code system and the value set had the same title, which would give two identical entries in the table of contents. The code system is now *Measurement position codes*.
- *The slice definition for Observation.code.coding has a minimum of 0 but the slices add up to a minimum of 1*, and the same for the systolic and diastolic codes. This one comes from the parent: FHIR R4's core blood pressure profile requires a LOINC coding through a slice, but leaves the coding list itself optional. The fix is three lines in `ClinicBloodPressure` that make each coding list required, as the slices already imply. A profile inherits its parent's problems along with its rules.

Among the warnings were the two shown above: the invariant comparing a list, and no definition for the clinic number's identifier system. After the fixes, the QA report has no errors. Four of the warnings asked the home page to include standard fragments the template provides: the dependency table, the cross-version analysis, the global profiles and the intellectual property statements. Adding them to `index.md`, one line each such as `{% include dependency-table.xhtml %}`, cleared them. The only messages left about the IG's resources are two warnings that it should have OIDs assigned, which IGs often leave. (An **OID**, object identifier, is a dotted string of numbers from a registered tree, which older HL7 standards use to name code systems and identifier systems.) Two lessons: run the full build before you share an IG, because it checks more than SUSHI and the validator; and keep the QA report at zero errors from the start, when each one is easy to trace.

Some templates run build scripts of their own, and the publisher refuses to run them until you say you trust the template, with `-trust-template <template id>`. The WHO SMART Guidelines template is one of them. The base template used here needed no such option.

This guide's repository runs the full build in a separate GitHub Actions workflow, `ig-publisher.yml`, weekly and on demand, and keeps the website, package and QA report from each run for 30 days. It is too slow to run on every push; `check_ig.py` covers the everyday changes.

## Publish and version

A built IG is a folder of files. Publishing it means putting the website at its canonical URL and making the package available to tools.

**While you work**, share continuous builds. HL7 runs an automatic builder that builds IGs kept in public GitHub repositories and publishes the result at `build.fhir.org`, which is how most IGs share work in progress. Or host `output/` yourself, on any static web host.

**For a release**, the IG Publisher has a publication process. A `publication-request.json` file describes the release: package id, version, the permanent path it will live at, and the kind of release. The publisher's `-go-publish` mode then builds the release into a web root that keeps every earlier version, updates `package-list.json` (the IG's history, published at its canonical) and the RSS feed that package registries read. You upload the web root to your website.

**For the package**, the FHIR package registry at `packages.fhir.org` collects packages from **package feeds**. HL7's balloted IGs are in HL7's feeds, and packages created on Simplifier.net in Simplifier's. Anyone else can publish an RSS feed of their own packages and register it with a pull request to the FHIR `ig-registry` repository on GitHub; the registry then checks the feed regularly for new packages.

**Versioning** follows the same rules as software. Never change a released package: release a new version instead. Use semantic versions (a new major version when a change will break existing implementations), keep `status` honest (`draft` until it is ready), and say on the home page which version is current. Implementers will build against a specific version and expect it to stay the same.

## Build your own IG

Now build a small IG of your own, from `sushi init`, as this part did. The clinic wants to record **body weight**. In a folder named `my-weight` (in `examples/fhir`), write an IG with:

- a profile of `Observation` with the code LOINC **29463-7** *Body weight* and the category *vital-signs*;
- a required patient (`subject`) and a required time (`effectiveDateTime`);
- a required value, a Quantity in **kilograms** (UCUM `kg`) and nothing else;
- an invariant that refuses weights of 0 or less and of 500 kg or more, the commonest typing error;
- an example that conforms.

Then run the checker on it:

```bash
python3 check_own_ig.py my-weight
```

It compiles your IG, finds your profile by its code, validates your example, and validates five resources from `own-ig-tests/` against your profile: a correct weight that must pass, and four that must fail (a weight in pounds, no value, no patient, and 5840 kg).

<details><summary>What you should see, and one answer</summary>

When everything is right:

```text
ok   SUSHI compiles the IG with 0 errors: 0 Errors
ok   a profile of Observation fixes the code to LOINC 29463-7: https://healthdataguides.com/ig/weight/StructureDefinition/clinic-body-weight
ok   the IG has at least one example of it: Observation-weight-rina.json
ok   weight-ok.json passes: 0 errors
ok   weight-in-pounds.json fails on your profile: Error @ Observation.value.ofType(Quantity).code (line 36, col22): Value is '[lb_av]' but is fixed to 'kg' in the profile https://healthdataguides.com/ig/weight/StructureD
ok   weight-no-value.json fails on your profile: Error @ Observation (line 1, col2): Observation.value[x]: minimum required = 1, but only found 0 (from https://healthdataguides.com/ig/weight/StructureDefinition/clinic-b
ok   weight-no-patient.json fails on your profile: Error @ Observation (line 1, col2): Observation.subject: minimum required = 1, but only found 0 (from https://healthdataguides.com/ig/weight/StructureDefinition/clinic-bo
ok   weight-typo.json fails on your profile: Error @ Observation (line 1, col2): Constraint failed: weight-1: 'A weight must be more than 0 and less than 500 kg.' (defined in https://healthdataguides.com/ig/weight/S
ok   example-Observation-weight-rina.json passes: 0 errors

All checks passed: the IG does what was asked
```

A `FAIL` line names what is missing. A profile that only fixes the code passes the correct weight and fails to catch the other four, because FHIR's own body weight profile allows pounds, allows a missing value with a reason, and has no upper limit. The answer in `examples/fhir/own-ig/`, which CI checks:

```fsh
Alias: $loinc = http://loinc.org
Alias: $ucum = http://unitsofmeasure.org
Alias: $obs-category = http://terminology.hl7.org/CodeSystem/observation-category

Profile: ClinicBodyWeight
Parent: Observation
Id: clinic-body-weight
Title: "Clinic body weight"
Description: "A body weight measured at a clinic, in kilograms."
* status MS
* category 1..* MS
* category = $obs-category#vital-signs
* code = $loinc#29463-7
* subject 1..1 MS
* subject only Reference(Patient)
* effective[x] 1..1 MS
* effective[x] only dateTime
* value[x] 1..1 MS
* value[x] only Quantity
* valueQuantity = $ucum#kg
* valueQuantity.value 1..1
* obeys weight-1

Invariant: weight-1
Description: "A weight must be more than 0 and less than 500 kg."
Expression: "value.ofType(Quantity).value > 0 and value.ofType(Quantity).value < 500"
Severity: #error

Instance: weight-rina
InstanceOf: ClinicBodyWeight
Title: "Rina's weight"
Description: "Rina Akter weighed 58.4 kg at the clinic."
Usage: #example
* status = #final
* category = $obs-category#vital-signs
* code = $loinc#29463-7
* subject.display = "Rina Akter"
* effectiveDateTime = "2026-12-01T09:30:00+06:00"
* valueQuantity = 58.4 'kg' "kg"
```

</details>

## What to take from this part

- `sushi init --default --auto-initialize` gives you a working project without questions. Choose the package id, the canonical and the FHIR version first; they are hard to change later.
- Write profiles, extensions, terminology, invariants and examples in FSH. Build on existing profiles and extensions where you can.
- Run SUSHI after every change, and test with the validator: examples that must pass, and broken resources that must fail for the right reason.
- Slicing needs a discriminator, rules and a cardinality for each slice; FHIR's own vital signs profiles apply on top of yours.
- The IG Publisher builds the website, the package and the QA report. Pin its version and the template's, and read the QA report before every release.
- Publish the site at its canonical, publish the package through a feed, and never change a released version.

[Part 13](../designing-an-ig/) takes the same IG further: from a real setting's requirements to a design tested on a FHIR server.

## Sources

- HL7, *FHIR Shorthand*, version 3.0.0 ([hl7.org/fhir/uv/shorthand](https://hl7.org/fhir/uv/shorthand/)); FSH School, *SUSHI documentation*, including project configuration ([fshschool.org/docs/sushi](https://fshschool.org/docs/sushi/)).
- HL7, *IG Publisher*, release 3.0.11 ([github.com/HL7/fhir-ig-publisher](https://github.com/HL7/fhir-ig-publisher)), its documentation ([confluence.hl7.org](https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation)), and its helper scripts ([github.com/HL7/ig-publisher-scripts](https://github.com/HL7/ig-publisher-scripts)).
- HL7, *FHIR validator*, release 7.0.10 ([github.com/hapifhir/org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core)).
- HL7, *FHIR R4*: the vital signs and blood pressure profiles ([hl7.org/fhir/R4/observation-vitalsigns.html](https://hl7.org/fhir/R4/observation-vitalsigns.html)); conformance language ([hl7.org/fhir/R4/conformance-rules.html](https://hl7.org/fhir/R4/conformance-rules.html)).
- FHIR Foundation, *Creating and publishing FHIR packages* ([registry.fhir.org/submit](https://registry.fhir.org/submit)); the FHIR IG registry ([github.com/FHIR/ig-registry](https://github.com/FHIR/ig-registry)).
- E. Silver, *How to Publish a FHIR Implementation Guide*, continuous build ([build.fhir.org/ig/ElliotSilver/how-to-publish](https://build.fhir.org/ig/ElliotSilver/how-to-publish/publication.html)).
- The example IG in `examples/fhir/ig/`, compiled with SUSHI 3.21.1, validated with validator 7.0.10, and built with IG Publisher 3.0.11 and fhir2.base.template 1.1.1, December 2026.

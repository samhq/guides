---
title: "Writing an IG from scratch"
description: "Build a small implementation guide from an empty folder with FHIR Shorthand: project settings, profiles with slicing, extensions, a code system and value set, an invariant, examples and pages, then compile with SUSHI, test with the validator and build the site with the IG Publisher."
sidebar:
  order: 12
  label: "12. Writing an IG"
---

[Part 10](../profiles-and-igs/) explained what profiles and implementation guides are, and showed a few lines of FHIR Shorthand. [Part 11](../validation-and-fhirpath/) showed how the validator checks a resource against a profile. This part puts both together: it builds a small IG from an empty folder, tests it, and turns it into a website and a package.

The IG is for an imaginary network of clinics. It defines a patient with a clinic number and a blood pressure reading that records who took it and in what position. It is deliberately small, but it uses most of the parts real IGs use: a profile with slicing, extensions, a code system and value set with a binding, a profile built on another profile, an invariant, examples and pages.

The finished source is in `examples/fhir/ig/` in this guide's repository. Every push compiles it and validates its examples; a weekly job runs the full IG Publisher build.

## What you need

- **SUSHI**, the FSH compiler, which needs Node.js: `npm install -g fsh-sushi`. This part used SUSHI 3.21.1, which implements FSH 3.0.0.
- **Java 17 or later**, for the FHIR validator and the IG Publisher.
- **Ruby and Jekyll** (`gem install jekyll`), only for the last step of the full build, which renders the website.

You can write and test FSH with SUSHI and the validator alone. Most of the time, that is all you run.

## Start the project

SUSHI creates an empty project for you:

```bash
sushi init ExampleClinic
```

It asks for a few values (or takes them as `--config` options) and writes a working skeleton: `sushi-config.yaml`, `ig.ini`, one example FSH file, a home page, and `_build.sh` and `_build.bat`, scripts that download and run the IG Publisher. The finished IG has this shape:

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
- **`fhirVersion`** fixes the FHIR version, R4 (4.0.1) here, which is still what most systems run ([Part 23](../versions-in-practice/)).

The rest can change freely. `status` and `version` describe this release. `releaseLabel` is shown on every page: `ci-build` says it is work in progress. `pages` and `menu` decide the site's pages and navigation.

`dependencies` (not used here) lists other IGs this one builds on, by package and version, for example `hl7.fhir.uv.ips: 2.0.1`. A national IG usually depends on its country's base IG, so its profiles can build on those profiles. SUSHI and the IG Publisher download dependencies from the FHIR package registry.

## A profile with a slice

`input/fsh/patient.fsh` starts with the profile from Part 10, now with a required clinic number:

```fsh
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

The preferred script extension is the one from Part 10. The second extension records the patient's position during a measurement:

```fsh
Extension: PreferredScript
Id: preferred-script
Title: "Preferred script"
Description: "The script the patient prefers for written material, as an ISO 15924 code such as Beng or Latn."
Context: Patient
* value[x] only code
* value[x] 1..1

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

The blood pressure profile does not start from `Observation`. FHIR R4 already defines a **vital signs** profile for blood pressure, with the LOINC codes for the panel and its systolic and diastolic components, and units in mmHg. Starting from it inherits all of that:

```fsh
Alias: $bp = http://hl7.org/fhir/StructureDefinition/bp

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

An **alias** (`$bp`) is a short name for a long URL; this IG keeps them in `aliases.fsh`. `only Reference(ClinicPatient)` says the subject must be a clinic patient, not just any patient. A profile can only narrow its parent: it could not make `performer` optional again if the parent required it.

`obeys` attaches an **invariant**: a rule written in FHIRPath ([Part 11](../validation-and-fhirpath/)) that every instance must satisfy. This one catches the commonest blood pressure data entry error, systolic and diastolic values typed into each other's fields. Invariants express rules that cardinality and bindings cannot: comparisons between elements, "this or that" requirements, conditions on dates. Write them defensively: `code.coding.exists(code = '8480-6')` is true when *any* coding has that code, where `code.coding.code = '8480-6'` compares a whole list and can fail when a component has more than one coding. The IG Publisher warns about the second form.

The three `coding 1..*` lines are explained in [What the first full build found](#what-the-first-full-build-found).

## Examples

Every profile needs at least one example. Examples show readers what conforming data looks like, and the IG Publisher validates each one, so they test the profiles too. In FSH an example is an `Instance`:

```fsh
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

Slices are addressed by name, `category[VSCat]` and `component[SystolicBP]`, the names the parent profile gave them. `'mm[Hg]'` is the UCUM unit code, with the text shown to people after it. `examples.fsh` also defines `patient-rina`, a clinic patient with a clinic number and `Beng` as her preferred script, and `practitioner-nurse`.

## Pages

The pages in `input/pagecontent/` are Markdown, and become the narrative of the site. This IG has two: a home page saying what the IG is for, and a Guidance page with the rules that do not fit in a profile:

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

SUSHI checks that the FSH makes sense; it does not check the examples against every rule. The FHIR validator does ([Part 11](../validation-and-fhirpath/#the-official-hl7-validator)). Load the compiled IG with `-ig` and validate the examples:

```bash
java -jar validator_cli.jar ig/fsh-generated/resources/Observation-bp-rina.json \
  -version 4.0.1 -ig ig/fsh-generated/resources -tx n/a
```

```text
Success: 0 errors, 5 warnings, 5 notes
```

The warnings and notes say what the validator could not check: `-tx n/a` runs it without a terminology server, so it cannot confirm the UCUM unit or the LOINC codes, and the examples have no narrative yet (the IG Publisher generates it). With a terminology server, those checks run too.

A test that only passes proves little. The repository also keeps a broken resource for each rule, in `examples/fhir/ig-tests/`, and checks that each fails for the right reason:

| Test resource | What is wrong | Validator error |
|---|---|---|
| `bp-swapped.json` | Systolic 82, diastolic 128 | *Constraint failed: clinic-bp-1: 'Systolic pressure must be higher than diastolic pressure.'* |
| `bp-unknown-position.json` | Position `kneeling` | *Unknown code 'kneeling' in the CodeSystem ...* and *None of the codings provided are in the value set 'Measurement positions'* |
| `patient-no-number.json` | Only a national ID, no clinic number | *Slice 'Patient.identifier:clinicNumber': a matching slice is required, but not found* |

`examples/fhir/check_ig.py` runs all of this: SUSHI (with 0 errors and 0 warnings required), the validator on every example (0 errors required), and the validator on each broken resource (exactly the expected errors required). It is the check every push runs, and the kind of check worth having for any IG you maintain: when you change a profile, it tells you whether the examples still pass and whether the rules still catch what they should.

## Build the IG

The **IG Publisher** turns the IG into a website and a package. `ig.ini` tells it where the ImplementationGuide resource is and which template to use:

```ini
[IG]
ig = fsh-generated/resources/ImplementationGuide-healthdataguides.example.clinic.json
template = fhir2.base.template#1.1.1
```

`sushi init` writes `fhir2.base.template#current`, the newest version of the base template that anyone may use; HL7 and some other organisations have templates of their own. This IG pins a version, so builds do not change when the template does. The `_build.sh` script that `sushi init` creates downloads the newest publisher and runs it; to run a fixed version yourself:

```bash
mkdir -p input-cache
curl -L -o input-cache/publisher.jar \
  https://github.com/HL7/fhir-ig-publisher/releases/download/3.0.11/publisher.jar
java -jar input-cache/publisher.jar -ig .
```

The publisher runs SUSHI first, then loads the IG and its dependencies, validates every resource and example, generates narratives and the pages for each artifact (the formal views of each profile, tables, examples in JSON, XML and Turtle, spreadsheets), and finally runs Jekyll to render the site. For this IG, the whole build took about a minute; a large IG takes many minutes and several gigabytes of memory ([SMART Guidelines guide, Part 11](../../smart/the-tooling/#step-2-build-the-ig)).

When it finishes, `output/` holds:

- `index.html` and the pages for every artifact: the website. For this small IG, the publisher generated 1,373 HTML pages (each artifact gets several views, in each format) and checked 46,322 links in them.
- `package.tgz`: the package, which other IGs and tools load by its id and version.
- `qa.html`: the **QA report**, every error, warning and hint the publisher found (also as `qa.txt` and, with the counts, `qa.json`). Fix the errors; read the warnings; record the ones you have checked and accepted in `input/ignoreWarnings.txt`, with a comment saying why. The [SMART Guidelines guide's Part 11](../../smart/the-tooling/#reading-the-qa-report) describes what to look for.

### What the first full build found

SUSHI and the validator passed, yet the first full build of this IG, in GitHub Actions, ended with **4 errors, 9 warnings and 7 hints**. The errors:

- *There are multiple resources with the same title [Measurement positions].* The code system and the value set had the same title, which would give two identical entries in the table of contents. The code system is now *Measurement position codes*.
- *The slice definition for Observation.code.coding has a minimum of 0 but the slices add up to a minimum of 1*, and the same for the systolic and diastolic codes. This one comes from the parent: FHIR R4's core blood pressure profile requires a LOINC coding through a slice, but leaves the coding list itself optional. The fix is three lines in `ClinicBloodPressure` that make each coding list required, as the slices already imply. A profile inherits its parent's problems along with its rules.

Among the warnings were the two shown above: the invariant comparing a list, and no definition for the clinic number's identifier system. After the fixes, the QA report has no errors. Four of the warnings asked the home page to include standard fragments the template provides: the dependency table, the cross-version analysis, the global profiles and the intellectual property statements. Adding them to `index.md`, one line each such as `{% include dependency-table.xhtml %}`, cleared them. The only messages left about the IG's resources are hints, such as suggestions to assign OIDs, which IGs often leave. Two lessons: run the full build before you share an IG, because it checks more than SUSHI and the validator; and keep the QA report at zero errors from the start, when each one is easy to trace.

Some templates run build scripts of their own, and the publisher refuses to run them until you say you trust the template, with `-trust-template <template id>`. The WHO SMART Guidelines template is one of them. The base template used here needed no such option.

This guide's repository runs the full build in a separate GitHub Actions workflow, `ig-publisher.yml`, weekly and on demand, and keeps the website, package and QA report from each run for 30 days. It is too slow to run on every push; `check_ig.py` covers the everyday changes.

## Publish and version

A built IG is a folder of files. Publishing it means putting the website at its canonical URL and making the package available to tools.

**While you work**, share continuous builds. HL7 runs an automatic builder that builds IGs kept in public GitHub repositories and publishes the result at `build.fhir.org`, which is how most IGs share work in progress. Or host `output/` yourself, on any static web host.

**For a release**, the IG Publisher has a publication process. A `publication-request.json` file describes the release: package id, version, the permanent path it will live at, and the kind of release. The publisher's `-go-publish` mode then builds the release into a web root that keeps every earlier version, updates `package-list.json` (the IG's history, published at its canonical) and the RSS feed that package registries read. You upload the web root to your website.

**For the package**, the FHIR package registry at `packages.fhir.org` collects packages from **package feeds**. HL7's balloted IGs are in HL7's feeds, and packages created on Simplifier.net in Simplifier's. Anyone else can publish an RSS feed of their own packages and register it with a pull request to the FHIR `ig-registry` repository on GitHub; the registry then checks the feed regularly for new packages.

**Versioning** follows the same rules as software. Never change a released package: release a new version instead. Use semantic versions (a new major version when a change will break existing implementations), keep `status` honest (`draft` until it is ready), and say on the home page which version is current. Implementers will build against a specific version and expect it to stay the same.

## What to take from this part

- `sushi init` gives you a working project. Choose the package id, the canonical and the FHIR version first; they are hard to change later.
- Write profiles, extensions, terminology, invariants and examples in FSH. Build on existing profiles and extensions where you can.
- Run SUSHI after every change, and test with the validator: examples that must pass, and broken resources that must fail for the right reason.
- The IG Publisher builds the website, the package and the QA report. Pin its version and the template's, and read the QA report before every release.
- Publish the site at its canonical, publish the package through a feed, and never change a released version.

[Part 13](../designing-an-ig/) takes the same IG further: from a real setting's requirements to a design tested on a FHIR server.

## Sources

- HL7, *FHIR Shorthand*, version 3.0.0 ([hl7.org/fhir/uv/shorthand](https://hl7.org/fhir/uv/shorthand/)); FSH School, *SUSHI documentation*, including project configuration ([fshschool.org/docs/sushi](https://fshschool.org/docs/sushi/)).
- HL7, *IG Publisher*, release 3.0.11 ([github.com/HL7/fhir-ig-publisher](https://github.com/HL7/fhir-ig-publisher)), its documentation ([confluence.hl7.org](https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation)), and the build scripts `_build.sh` and `_build.bat` ([github.com/HL7/ig-publisher-scripts](https://github.com/HL7/ig-publisher-scripts)).
- HL7, *FHIR validator*, release 7.0.10 ([github.com/hapifhir/org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core)).
- HL7, *FHIR R4*: the vital signs and blood pressure profiles ([hl7.org/fhir/R4/observation-vitalsigns.html](https://hl7.org/fhir/R4/observation-vitalsigns.html)); conformance language ([hl7.org/fhir/R4/conformance-rules.html](https://hl7.org/fhir/R4/conformance-rules.html)).
- FHIR Foundation, *Creating and publishing FHIR packages* ([registry.fhir.org/submit](https://registry.fhir.org/submit)); the FHIR IG registry ([github.com/FHIR/ig-registry](https://github.com/FHIR/ig-registry)).
- E. Silver, *How to Publish a FHIR Implementation Guide*, continuous build ([build.fhir.org/ig/ElliotSilver/how-to-publish](https://build.fhir.org/ig/ElliotSilver/how-to-publish/publication.html)).
- The example IG in `examples/fhir/ig/`, compiled with SUSHI 3.21.1, validated with validator 7.0.10, and built with IG Publisher 3.0.11 and fhir2.base.template 1.1.1, December 2026.

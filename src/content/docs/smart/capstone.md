---
title: "Capstone: one recommendation, from guideline to running code"
description: "Follow WHO's MCV1 recommendation from guideline to DAK table to PlanDefinition and CQL, run it on WHO's test patients, check WHO's expected results, and repeat on a HAPI FHIR server."
sidebar:
  order: 13
  label: "13. Capstone"
---

This part puts the whole guide together. We take one recommendation, follow it through every layer, then run WHO's L3 content against WHO's example patients and check that we get WHO's expected answers. Along the way you will build a small, readable version of `$apply`, so nothing about it stays mysterious, and then run the same thing on a real clinical reasoning engine.

The code is in [examples/smart/capstone](https://github.com/samhq/guides/tree/main/examples/smart/capstone) (MIT licence). It downloads WHO's content when you run it rather than copying it into this repository, because WHO's content has its own licence. Everything shown here was run in December 2026 against the immunizations IG **1.0.0**.

```mermaid
flowchart LR
  L1["L1 position paper<br/>MCV1 at 9 months"] --> L2["L2 decision table<br/>IMMZ.D2.DT.Measles.<br/>Ongoing transmission"]
  L2 --> L3["L3 PlanDefinition + CQL<br/>IMMZD2DTMeaslesOngoingTransmission"]
  L3 --> RUN["apply.mjs<br/>(and HAPI FHIR)"]
  T["WHO test patients<br/>Measles08.1 … 14.1"] --> RUN
  RUN --> CHECK["verify.mjs<br/>vs WHO's expected results"]
```

## Step 1: The recommendation (L1)

WHO's 2017 measles position paper, in its section on the optimal timing of routine doses, says that in countries with ongoing transmission where the risk of measles mortality among infants remains high, “MCV1 should be administered at 9 months of age.”

Elsewhere, WHO guidance adds the general rule that live vaccines are given either on the same day or at least four weeks apart, with an exception for oral polio vaccine, which can be given at any time before or after measles vaccine; and the position paper explains that doses given before 9 months count as MCV0, outside the routine series. A system needs all of these.

## Step 2: The decision table (L2)

In the DAK, the recommendation becomes table `IMMZ.D2.DT.Measles.Ongoing transmission`, used at workflow step D2 (*Determine required vaccination(s)*). Its MCV1 rows, condensed (see [Part 5](../reading-a-dak-data-and-logic/#component-6a-decision-support-tables) for all seven):

| MCV primary series doses | Age | Live vaccine in last 4 weeks | Output |
|---|---|---|---|
| – | < 9 months | – | Not due for MCV1 |
| 0 | ≥ 9 months | no | **Due for MCV1** |
| 0 | ≥ 9 months | yes | Not due for MCV1 |

The annotation on the first row quotes the recommendation and the live-vaccine rule; the reference is WHO's summary tables of routine immunisation recommendations. That is the L2 → L1 link.

## Step 3: The PlanDefinition and CQL (L3)

In the IG, the table is `PlanDefinition/IMMZD2DTMeaslesOngoingTransmission`, a CPG recommendation definition with three actions: propose MCV1, propose MCV2, show guidance. The MCV1 action applies when the CQL expression *Client is due for MCV1* is true:

```cql
/*
@output: Client is due for MCV1
@pseudocode: "Immunization recommendation status" = "Due"
*/
define "Client is due for MCV1":
  Encounter."No measles primary series doses were administered"
    and Encounter."Client's age is more than or equal to 9 months"
    and Encounter."No live vaccine was administered in the last 4 weeks"
```

The comment repeats the DAK row's output, and each input is a `define` whose comment repeats the DAK's input label and pseudocode. That is the L3 → L2 link. [Part 7](../decision-support/) walks through the PlanDefinition and the CQL in detail.

## Step 4: Get the content and the test patients

The IG's repository includes test patients for each decision table, one per row: `Measles08.1` is a 6-month-old (row 8 of the spreadsheet's *Measles* sheet, not due; [Part 5](../reading-a-dak-data-and-logic/#component-9-test-scenarios) explains the names), `Measles09.3` a 9-month-old with no vaccines (due), `Measles10.3` a 9-month-old who had a live influenza vaccine two weeks ago (not due), and so on to `Measles14.1`, who has had both doses. Its Karate test file states what `$apply` should return for each, on a fixed date, 12 November 2025.

From the root of the guides repository (in the workbench, `/workspace`):

```bash
cd examples/smart/capstone
node fetch.mjs
```

Outside the workbench, clone the repository first (`git clone https://github.com/samhq/guides.git`, then `cd guides`) and install the CQL translator and engine, shared with the CQL guide, with `(cd examples/cql && npm ci)`.

```text
package smart.who.int.immunizations#1.0.0 from packages.fhir.org
8 test files from the IG source at v1.0.0
```

`fetch.mjs` downloads the 1.0.0 package from the FHIR package registry and the seven test bundles and the Karate file from the IG source at tag `v1.0.0`, into `who/` (ignored by git). `who.mjs` reads what the capstone needs from the package: the CQL text of every `Library`, the expansions of every `ValueSet`, and the PlanDefinition and ActivityDefinitions.

## Step 5: Run the decision

```bash
node apply.mjs                     # IMMZD2DTMeaslesOngoingTransmission, 2025-11-12, all patients
```

<!-- check-output dir=examples/smart/capstone run="node apply.mjs 2>/dev/null" -->
```text
Measles08.1: CommunicationRequest("Should not vaccinate client as client's age is less than 9 m…")
Measles09.3: MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV1 as no measles doses were a…")
Measles10.3: CommunicationRequest("Should not vaccinate client with MCV1 as live vaccine was ad…")
Measles11.2: CommunicationRequest("Should not vaccinate client with MCV2 as client's age is les…")
Measles12.3: MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV2 as client is within approp…")
Measles13.3: CommunicationRequest("Should not vaccinate client with MCV2 as live vaccine was ad…")
Measles14.1: CommunicationRequest("Measles primary series is complete. Two measles primary seri…")
```

Each script also prints a harmless `kotlin-logging: initializing...` line to the error stream ([Part 12](../implementing-l3-in-software/#what-an-app-does-with-a-decision)).

Two children are due for a dose; every child gets a guidance message. The full result for `Measles09.3` (`node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-11-12 Measles09.3`), trimmed, with WHO's guidance text shortened:

```json
{
  "resourceType": "CarePlan",
  "instantiatesCanonical": ["http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission"],
  "status": "draft",
  "intent": "proposal",
  "subject": { "reference": "Patient/Measles09.3" },
  "contained": [
    { "resourceType": "RequestGroup", "id": "request-group", "status": "draft", "intent": "proposal",
      "action": [
        { "title": "Determine if the client is due for MCV1 in countries with ongoing transmission.",
          "resource": { "reference": "#MedicationRequest-1" } },
        { "title": "Check for Guidance for the patient regarding IMMZ.D2.DT.Measles.Ongoing transmission.",
          "resource": { "reference": "#CommunicationRequest-2" } } ] },
    { "resourceType": "MedicationRequest", "id": "MedicationRequest-1",
      "meta": { "profile": ["http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-immunizationrequest"] },
      "status": "draft", "intent": "proposal", "doNotPerform": false,
      "medicationCodeableConcept": { "coding": [{ "system": "http://smart.who.int/immunizations/CodeSystem/IMMZ.Z",
        "code": "DE9", "display": "Measles-containing vaccines" }], "text": "Measles-containing vaccines" } },
    { "resourceType": "CommunicationRequest", "id": "CommunicationRequest-2",
      "meta": { "profile": ["http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-communicationrequest"] },
      "status": "active", "intent": "proposal",
      "payload": [{ "contentString": "Should vaccinate client with MCV1 as no measles doses were administered, …" }],
      "category": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/communication-category", "code": "alert" }] }],
      "priority": "routine" }
  ],
  "activity": [{ "reference": { "reference": "#request-group" } }]
}
```

Change the date and the answers change. Three months earlier, on 12 August 2025, `Measles09.3` is only 6 months old:

```bash
node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-08-12 | grep Measles09.3
```

<!-- check-output dir=examples/smart/capstone run="node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-08-12 2>/dev/null | grep Measles09.3" -->
```text
Measles09.3: CommunicationRequest("Should not vaccinate client as client's age is less than 9 m…")
```

## Step 6: How `apply.mjs` works

`apply.mjs` is about 160 lines. It follows the steps of `$apply` from [Part 7](../decision-support/#what-apply-does):

1. **Load the plan.** Read the PlanDefinition, and find its library from `PlanDefinition.library`.
2. **Collect the expressions.** Conditions and dynamic values written as `text/cql-identifier` are names of expressions in that library. Those written as `text/cql-expression` are inline CQL, such as `'proposal'` or `Code { system: '…', code: 'alert' }`.
3. **Evaluate.** The inline expressions must be evaluated in the context of the plan's library. A plain CQL engine has no such option, so the script appends them as extra named expressions to a copy of the library, then evaluates that copy for every patient with the CQL engine from the [CQL guide](../../cql/existing-tooling/):

   ```js
   const source = readFileSync(cqlFile(logic.name), "utf8")
     .replace(new RegExp(`library\\s+${logic.name}\\b`), `library ${logic.name}Apply`);
   const extra = inline.map((e, i) => `\ndefine "Inline ${i + 1}":\n  ${e}\n`).join("");
   ```

4. **Apply each action.** If every applicability condition is `true` (a `null` counts as false), instantiate the action's ActivityDefinition (its `kind`, `intent`, `profile`, `doNotPerform` and product), then set each dynamic value at its path.
5. **Collect.** Put the requests in a RequestGroup and wrap it in a CarePlan, the R4 form the IG's tests expect.

It handles only what this IG uses: seven dynamic-value paths, applicability conditions, one library. A real engine handles nested actions, other condition kinds, timing, participants and much more. But the core is exactly this.

Why translate WHO's CQL again, when WHO's Library resources already carry the translated ELM? First, because the capstone could not use it: release 1.0.0 ships its ELM as XML only (every Library has `text/cql` and `application/elm+xml` content, and none has `application/elm+json`), and `cql-execution` runs JSON ELM. Second, Step 3 needs a changed copy of the library, with the inline expressions added, and a changed library has to be translated anyway. And WHO's ELM was produced by WHO's build with its own translator version and options; translating here, with the translator `cql-execution` is tested against, removes one way for the two to disagree. An engine that reads the form of ELM an IG ships would normally use it, after checking it was built with options it supports ([CQL guide, Part 15](../../cql/worked-example/)).

## Step 7: Check against WHO's own tests

`verify.mjs` reads WHO's Karate test file and checks every scenario: the number of resources in the result, the exact guidance text, and the vaccine proposed. It also checks the indicator report from Step 9.

```bash
node verify.mjs
```

<!-- check-output dir=examples/smart/capstone run="node verify.mjs 2>/dev/null" -->
```text
ok   Measles08.1: 2 contained, guidance as expected
ok   Measles09.3: 3 contained, proposes DE9, guidance as expected
ok   Measles10.3: 2 contained, guidance as expected
ok   Measles11.2: 2 contained, guidance as expected
ok   Measles12.3: 3 contained, proposes DE9, guidance as expected
ok   Measles13.3: 2 contained, guidance as expected
ok   Measles14.1: 2 contained, guidance as expected
ok   IMMZ.IND.12 MeasureReport for 2025 matches expected

All checks pass: the capstone reproduces WHO's expected results.
```

The site's CI runs this on every change. It is the same idea as L4 compliance testing in [Part 12](../implementing-l3-in-software/#what-who-means-by-l4-compliance): your implementation, WHO's test cases, WHO's expected answers.

## Step 8: The same on a real engine

To see that this matches a production engine, run HAPI FHIR with its clinical reasoning module, load the same content and patients, and call `$apply` for each patient:

```bash
docker run -d --name hapi -p 127.0.0.1:8080:8080 -e HAPI_FHIR_CR_ENABLED=true \
  -e SPRING_APPLICATION_JSON='{"hapi":{"fhir":{"cr":{"cql":{"compiler":{"enable_date_range_optimization":false}}}}}}' \
  hapiproject/hapi:v9.0.0-1
# wait until http://localhost:8080/fhir/metadata answers (about a minute), then:
node hapi.mjs                      # or: node hapi.mjs http://localhost:8080/fhir Measles09.3
```

The `SPRING_APPLICATION_JSON` setting turns off a CQL compiler optimisation that triggers a HAPI 9.0.0 bug when CQL runs against the server's own data ([CQL guide, Part 15](../../cql/worked-example/#known-limits-of-hapi-900)).

:::note[In the workbench]
The `smart` profile already runs this server; skip this command. See [running the examples](../../run-the-examples/).
:::

<!-- check-output dir=examples/smart/capstone run="node hapi.mjs 2>&1 | grep -v '^kotlin-logging'" -->
```text
loaded 482 knowledge resources
loaded the measles test patients

$apply:
  Measles08.1: CarePlan with RequestGroup, CommunicationRequest("Should not vaccinate client as client's …")
  Measles09.3: CarePlan with RequestGroup, MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV1 as no …")
  Measles10.3: CarePlan with RequestGroup, CommunicationRequest("Should not vaccinate client with MCV1 as…")
  Measles11.2: CarePlan with RequestGroup, CommunicationRequest("Should not vaccinate client with MCV2 as…")
  Measles12.3: CarePlan with RequestGroup, MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV2 as cli…")
  Measles13.3: CarePlan with RequestGroup, CommunicationRequest("Should not vaccinate client with MCV2 as…")
  Measles14.1: CarePlan with RequestGroup, CommunicationRequest("Measles primary series is complete. Two …")

$r5.apply:
  Measles08.1: Parameters(Bundle) with RequestGroup, CommunicationRequest("Should not vaccinate client as client's …")
  Measles09.3: Parameters(Bundle) with RequestGroup, MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV1 as no …")
...

$evaluate-measure IMMZIND12, 2025: initial-population 7, denominator 7, numerator 3, score 0.42857142857142855
  stratifier DE32: (no value): initial-population 0, denominator 0, numerator 0
  stratifier DE31: (no value): initial-population 0, denominator 0, numerator 0
  stratifier DE33: (no value): initial-population 0, denominator 0, numerator 0
  stratifier DE33: (no value): initial-population 0, denominator 0, numerator 0
...
```

The script ends with its checks, which the site's CI runs on every change:

<!-- check-output dir=examples/smart/capstone run="node hapi.mjs 2>&1 | grep -v '^kotlin-logging'" -->
```text
...
ok   HAPI makes the same decisions as apply.mjs for all seven patients
ok   populations 7, 7 and 3, as indicator.mjs computes: initial-population 7, denominator 7, numerator 3
ok   HAPI 9.0.0 returns each of the four stratifiers as one stratum with no value (a known limit; Part 13, Step 9): (no value), (no value), (no value), (no value)
```

HAPI (tested December 2026) makes the same decisions as `apply.mjs` for all seven patients. Note the two output shapes from [Part 7](../decision-support/#what-comes-out): `$apply` gives a CarePlan with contained resources; `$r5.apply` gives a Bundle, wrapped here in a `Parameters` resource. The last lines are the indicator, which Step 9 comes back to. When you have finished with the server (Step 11 uses it again), `docker rm -f hapi` removes it.

With the content and the patients loaded, you can send the requests of Parts 7 and 8 yourself. Part 7's `$apply`, for Measles09.3, with `jq` keeping only the shape of the answer:

```bash
curl -s -X POST 'http://localhost:8080/fhir/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/$apply' \
  -H 'Content-Type: application/fhir+json' \
  -d '{"resourceType": "Parameters", "parameter": [
        {"name": "subject", "valueString": "Patient/Measles09.3"},
        {"name": "parameters", "resource": {"resourceType": "Parameters",
          "parameter": [{"name": "Today", "valueDate": "2025-11-12"}]}}]}' \
  | jq -c '[.resourceType, (.contained | map(.resourceType))]'
```

<!-- check-output dir=examples/smart/capstone run="curl -s -X POST 'http://localhost:8080/fhir/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/$apply' -H 'Content-Type: application/fhir+json' -d '{\"resourceType\": \"Parameters\", \"parameter\": [{\"name\": \"subject\", \"valueString\": \"Patient/Measles09.3\"}, {\"name\": \"parameters\", \"resource\": {\"resourceType\": \"Parameters\", \"parameter\": [{\"name\": \"Today\", \"valueDate\": \"2025-11-12\"}]}}]}' | jq -c '[.resourceType, (.contained | map(.resourceType))]'" -->
```text
["CarePlan",["RequestGroup","MedicationRequest","CommunicationRequest"]]
```

A CarePlan holding the RequestGroup, the vaccine proposal and the guidance, as Part 7 describes. Part 8's `$evaluate-measure`, keeping the report's type and its three population counts:

```bash
curl -s 'http://localhost:8080/fhir/Measure/IMMZIND12/$evaluate-measure?periodStart=2025-01-01&periodEnd=2025-12-31' \
  | jq -c '[.type, [.group[0].population[].count]]'
```

<!-- check-output dir=examples/smart/capstone run="curl -s 'http://localhost:8080/fhir/Measure/IMMZIND12/$evaluate-measure?periodStart=2025-01-01&periodEnd=2025-12-31' | jq -c '[.type, [.group[0].population[].count]]'" -->
```text
["summary",[7,7,3]]
```

Here HAPI evaluates WHO's CQL against the patients stored on the server, and it works. Do not take that as a rule: the same server image fails on another library whose queries ask the server for different searches ([CDS Hooks guide, Part 15](../../cds-hooks/plandefinition-and-apply/#read-the-answer-carefully) shows the failure and how to catch it). Test each library on the engine you will run it on, and treat an error or an empty result as a failure, never as "nothing to do".

:::caution[A decision-support server holds patient data]
This lab loads test patients into a server with no authentication, on your own machine. A real decision-support server receives full immunisation histories, so it needs what any FHIR server with patient data needs: authentication, access control, TLS and audit ([FHIR guide, Part 23](../../fhir/securing-a-server/)). Part 12's pitfalls come back to this ([Part 12](../implementing-l3-in-software/#common-pitfalls)).
:::

## Step 9: The indicator

The same patients feed the indicator IMMZ.IND.12. `indicator.mjs` is a minimal `$evaluate-measure` for patient-based proportion measures:

```bash
node indicator.mjs IMMZIND12 2025-01-01 2025-12-31
```

It produces the summary MeasureReport shown in [Part 8](../indicators/#evaluating-a-measure-the-measurereport): initial population 7, denominator 7, numerator 3, with all three numerator children in the *1–2 years* age stratum because ages are taken at the end of the year. Part 8 explains why only the numerator means anything here.

HAPI's `$evaluate-measure`, at the end of Step 8's output, gives the same populations (7, 7 and 3). In the version tested, though, each of the four stratifiers came back as a single stratum with no value and zero counts. Engines differ most in the less-used corners, so check stratified results against a case you have worked out by hand before you rely on them.

## Step 10: Beyond one table

A real visit runs more than one decision table. WHO's immunisation workflow ([Part 4](../reading-a-dak-context/)) decides which vaccines are due (**D2**), then checks each one for contraindications (**D5**), and keeps a schedule for when each dose falls due (**D18**). Each table has its own PlanDefinition and library, and they pass work to each other through the record, not by calling each other: D2's proposal is saved as a **draft** MedicationRequest, and D5's logic reads drafts back with `[MedicationRequest] MR where MR.status = 'draft'`.

`workflow.mjs` runs that chain for one child, Measles09.3, with the same `apply.mjs`:

```bash
node workflow.mjs
```

<!-- check-output dir=examples/smart/capstone run="node workflow.mjs 2>/dev/null" -->
```text

1. Which measles doses are due (D2)
  IMMZD2DTMeaslesOngoingTransmission: MedicationRequest(DE9, id MedicationRequest-1),
    CommunicationRequest("Should vaccinate client with MCV1 as no measles doses were administered, client is within appropriate age range and no live vaccine administered in the past 4 weeks. Check for contraindications.")
ok   D2 proposes a measles-containing vaccine (MCV1)

2. Any contraindications (D5), none recorded
  IMMZD5DTMeaslesContraindications: (no requests)
ok   D5 returns no requests: the draft MCV1 stands

3. Any contraindications (D5), severely immunosuppressed
  IMMZD5DTMeaslesContraindications: MedicationRequest(DE9, do not perform, id mcv1-draft),
    CommunicationRequest("Do not vaccinate client with measles as measles vaccination is contraindicated for severely immunosuppressed client.")
ok   D5 returns a do-not-perform MedicationRequest with the draft's id, to replace it
ok   D5's guidance says why

4. The schedule (D18)
  IMMZD18SMeaslesOngoingTransmission: CommunicationRequest("The client is due for MCV1 if the client is at least 9 months of age. Due Date: 2025-11-12")
ok   D18 describes when MCV1 is due

All workflow checks pass.
```

Between steps 1 and 2 the script does what an app would: it saves D2's MedicationRequest in the child's record, as a draft with today's date. In step 3 it also records the contraindication the way WHO's data dictionary models it: an Observation coded *Potential contraindications* (`DE161`) whose value is *Severely immunosuppressed* (`DE165`). D5 then answers with a MedicationRequest that has `doNotPerform: true` and **the draft's id**, set by a dynamic value with the path `id`: the app is meant to replace its draft with it, so the dose is not given. None of WHO's measles test patients has a contraindication, which is why D5 returns nothing for all seven of them.

Four things follow for anyone building on this:

- **The app owns the hand-over.** No table saves anything. If the app does not store D2's draft, D5 has nothing to stop.
- **Order matters.** D5 must run after D2, on a record that already holds the draft; running them in parallel gives D5 nothing to check.
- **A schedule has many tables.** The IG has 59 D2 tables, one or more per antigen (measles alone has four), and a country uses only those in its schedule. An app runs each applicable D2 plan for the child, collects the proposals into one list for the health worker, then runs the matching D5 plan for each proposed vaccine. Merging is the app's job, including what to show first.
- **Not every table makes a decision.** D18 returns guidance text that describes the schedule; working out actual due dates for a reminder list is left to the system.

The site's CI runs `workflow.mjs` on every change. You can print any of these tables from WHO's spreadsheet with the guide's reader ([Part 5](../reading-a-dak-data-and-logic/)): `read_dak.py table "IMMZ.D5.DT.Measles contraindications"` and `read_dak.py schedule "IMMZ.D18.S.Measles.Ongoing transmission schedule"`.

## Step 11: Write a test patient yourself

WHO's test patients cover the rows of the table, but not every child a clinic sees. Write one more. A boy was born on 12 July 2024, so he is 16 months old on WHO's test date, 12 November 2025. During an outbreak, on 12 February 2025, at 7 months, he had one dose of measles and rubella vaccine (ICD-11 `XM21H2`, *Measles, combinations with rubella, live attenuated*). A dose that early is an MCV0 ([Part 1](../why-smart-guidelines/#one-sentence-many-decisions)), so record it as WHO's own Dose 0 test patients do: `protocolApplied` with `"series": "Dose 0"`, `"doseNumberString": "1"` and `"seriesDosesString": "1"`. He has had nothing since.

Write the bundle yourself, in `examples/smart/capstone/who/tests/tests-MCV0-16m-bundle.json`, in the shape of `Measles12.3` in [Part 3](../just-enough-fhir-cql-and-fsh/#what-a-patient-record-looks-like): a `transaction` Bundle with a Patient and one Immunization. Use the ids `MCV0-16m` for the Patient and `mcv0-MCV0-16m` for the Immunization, so that the commands below work. Part 3's bundle leaves out one thing a server needs: give each entry a `request` with `"method": "PUT"` and a `url` such as `"Patient/MCV0-16m"`, as WHO's test bundles do, so a server can store the bundle as a transaction. It comes to about 20 lines of JSON. The repository's answer is [`answers/tests-MCV0-16m-bundle.json`](https://github.com/samhq/guides/tree/main/examples/smart/capstone/answers/tests-MCV0-16m-bundle.json).

Before you run anything, decide from the decision table in [Part 5](../reading-a-dak-data-and-logic/#component-6a-decision-support-tables) what the logic should say for him today, and why.

Then run it on the small engine, still in `examples/smart/capstone`. `apply.mjs` reads every `tests-` bundle in `who/tests/`, so yours is an eighth patient:

```bash
node apply.mjs | grep MCV0-16m
```

And on HAPI, which Step 8 loaded with WHO's content: store the bundle, apply the plan for him, and delete his two resources again, so that the server holds only WHO's seven patients and Step 8's indicator check still counts seven. The `$apply` request is Part 7's, for another subject, and `jq` prints each resource that comes back, with the vaccine proposed or the first line of the guidance:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://localhost:8080/fhir \
  -H 'Content-Type: application/fhir+json' -d @who/tests/tests-MCV0-16m-bundle.json
curl -s -X POST 'http://localhost:8080/fhir/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/$apply' \
  -H 'Content-Type: application/fhir+json' \
  -d '{"resourceType": "Parameters", "parameter": [
        {"name": "subject", "valueString": "Patient/MCV0-16m"},
        {"name": "parameters", "resource": {"resourceType": "Parameters",
          "parameter": [{"name": "Today", "valueDate": "2025-11-12"}]}}]}' \
  | jq -r '.contained[] | [.resourceType, (.medicationCodeableConcept.coding[0].code // .payload[0].contentString // empty | split("\n")[0])] | join(" ")'
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://localhost:8080/fhir/Immunization/mcv0-MCV0-16m
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://localhost:8080/fhir/Patient/MCV0-16m
```

When you are done, delete your bundle, `rm who/tests/tests-MCV0-16m-bundle.json`: `verify.mjs` and `hapi.mjs` read every bundle in that folder, and their indicator checks count exactly WHO's seven patients.

<details><summary>What you should see</summary>

The small engine:

<!-- check-output dir=examples/smart/capstone run="cp answers/tests-MCV0-16m-bundle.json who/tests/ && node apply.mjs 2>/dev/null | grep MCV0-16m; s=$?; rm -f who/tests/tests-MCV0-16m-bundle.json; exit $s" -->
```text
MCV0-16m: MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV1 as no measles doses were a…")
```

HAPI, with the HTTP status of the load and of the two deletions:

<!-- check-output dir=examples/smart/capstone run="cp answers/tests-MCV0-16m-bundle.json who/tests/ && { curl -s -o /dev/null -w '%{http_code}\\n' -X POST http://localhost:8080/fhir -H 'Content-Type: application/fhir+json' -d @who/tests/tests-MCV0-16m-bundle.json; curl -s -X POST 'http://localhost:8080/fhir/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission/$apply' -H 'Content-Type: application/fhir+json' -d '{\"resourceType\": \"Parameters\", \"parameter\": [{\"name\": \"subject\", \"valueString\": \"Patient/MCV0-16m\"}, {\"name\": \"parameters\", \"resource\": {\"resourceType\": \"Parameters\", \"parameter\": [{\"name\": \"Today\", \"valueDate\": \"2025-11-12\"}]}}]}' | jq -r '.contained[] | [.resourceType, (.medicationCodeableConcept.coding[0].code // .payload[0].contentString // empty | split(\"\\n\")[0])] | join(\" \")'; curl -s -o /dev/null -w '%{http_code}\\n' -X DELETE http://localhost:8080/fhir/Immunization/mcv0-MCV0-16m; curl -s -o /dev/null -w '%{http_code}\\n' -X DELETE http://localhost:8080/fhir/Patient/MCV0-16m; }; s=$?; rm -f who/tests/tests-MCV0-16m-bundle.json; exit $s" -->
```text
200
RequestGroup
MedicationRequest DE9
CommunicationRequest Should vaccinate client with MCV1 as no measles doses were administered, client is within appropriate age range and no live vaccine administered in the past 4 weeks.
200
200
```

Both engines propose MCV1, with the guidance for the second row of the table. The table counts only *primary series* doses, and an MCV0 is not one, so for the logic he has had no measles doses; he is over 9 months old; and his one live vaccine was nine months ago, not in the last 4 weeks. The dose at 7 months does not start the routine series, so he is due for MCV1 now. If your bundle gives something else, compare it with the answer. The usual causes are a `series` other than `Dose 0` (with `Primary series` the dose would count, and the logic would turn to MCV2), a misspelt code, or a date in the wrong year. If the first `curl` prints `400` instead of `200`, HAPI refused the bundle: usually an entry has no `request`, and the server's message (shown if you leave out `-o /dev/null -w ...`) says the HTTP verb is missing.

</details>

## Things to try

The first three edit the downloaded test bundles in `who/tests/`. To undo an edit, delete the file and run `node fetch.mjs` again; it downloads only what is missing.

1. **Break the terminology.** In `who/tests/tests-Measles14.1-bundle.json`, change both occurrences of the measles vaccine code `XM8TF3` (ICD-11) to a made-up national code such as `NAT001`, and run `node apply.mjs` again. What happens to `Measles14.1`?

   <details><summary>What you should see</summary>

   `Measles14.1: MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV1 as no measles doses were a…")`. The child has had both doses, but neither code is in WHO's value set any more, so the logic sees no measles doses at all and proposes the first. Unmapped codes are the most common real-world failure ([Part 10](../country-adaptation/#what-countries-change)).

   </details>

2. **Break the dose type.** In `tests-Measles12.3-bundle.json`, change `"series":"Primary series"` to `"series":"DE259"`, the code the extraction map can leave behind ([Part 9](../data-capture/#where-the-details-matter)), and run `node apply.mjs` again.

   <details><summary>What you should see</summary>

   `Measles12.3` is now proposed MCV1 instead of MCV2: `Should vaccinate client with MCV1 as no measles doses were a…`. The logic counts only doses whose series is the primary series, so the dose the child had no longer counts.

   </details>

3. **Give a live vaccine the same day.** Measles09.3 is due for MCV1. Add a yellow fever vaccination given on the test date, by adding this entry to the `entry` array of `tests-Measles09.3-bundle.json`:

   ```json
   {"resource": {"resourceType": "Immunization", "id": "yf-Measles09.3", "status": "completed",
     "vaccineCode": {"coding": [{"system": "http://id.who.int/icd/release/11/mms", "code": "XM3418", "display": "Yellow fever, live attenuated"}]},
     "patient": {"reference": "Patient/Measles09.3"}, "occurrenceDateTime": "2025-11-12"}}
   ```

   Then run `node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-11-12 Measles09.3`.

   <details><summary>What you should see</summary>

   No MedicationRequest, and the guidance *Should not vaccinate client with MCV1 as live vaccine was administered in the past 4 weeks.* WHO's rule ([Part 1](../why-smart-guidelines/)) allows live vaccines on the same day or at least 4 weeks apart, but the CQL tests only "less than 4 weeks ago", and zero weeks is less than four. [Part 7](../decision-support/) and [Part 12](../implementing-l3-in-software/#common-pitfalls) discuss what to do about it. `node verify.mjs` now prints `FAIL` for Measles09.3, because WHO's expected answer is for the unchanged bundle.

   </details>

4. **Try another table.** Run `node apply.mjs IMMZD2DTMeaslesLowTransmission`: the same patients against the schedule for low transmission, where MCV1 is due at 12 months and MCV2 at 15. Which patients change? The summary cuts each message short; to read one in full, run one patient and pick out its guidance: `node apply.mjs IMMZD2DTMeaslesLowTransmission 2025-11-12 Measles08.1 | grep contentString`.

   <details><summary>What you should see</summary>

   Measles09.3 and Measles10.3, both 9 months old, are now *not due for MCV1 as client's age is less than 12 months*, and so is Measles08.1, with that wording instead of "less than 9 months", as its full guidance shows:

   <!-- check-output dir=examples/smart/capstone run="node apply.mjs IMMZD2DTMeaslesLowTransmission 2025-11-12 Measles08.1 2>/dev/null | grep contentString" -->
   ```text
             "contentString": "Should not vaccinate client with MCV1 as client's age is less than 12 months.\nCheck for any vaccines due and inform the caregiver of when to come back for MCV1."
   ```

   The MCV2 patients decide as before, because both tables give MCV2 at 15 months. These patients were written for the other table, so `verify.mjs` does not check this one.

   </details>

5. **Add a second contraindication.** In `workflow.mjs`, change the Observation's value from `DE165` to the code for pregnancy (find it with `grep -n "Currently pregnant" who/cql/IMMZConcepts.cql`), and run `node workflow.mjs`. Undo with `git checkout workflow.mjs`.

   <details><summary>What you should see</summary>

   The code is `DE162`, and D5 still returns a do-not-perform request, now with the guidance *Do not vaccinate client with measles as measles vaccination is contraindicated for pregnant client.* One check fails, because it looks for the immunosuppression text: `FAIL D5's guidance says why`. (The heading above it still says *severely immunosuppressed*; it is only a label in the script.) The decision is the same; only the reason changed, which is what the check is for.

   </details>

[Part 14](../adapting-for-a-country/) goes further: a national IG with MCV2 at 18 months, its own logic library and PlanDefinition, and tests that run these patients through both.

## Sources

- WHO, *Measles vaccines: WHO position paper – April 2017*, Weekly Epidemiological Record 92(17), section *Optimal timing for routine MCV1 and MCV2* ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/position-papers/measles)).
- WHO Immunizations IG 1.0.0, package `smart.who.int.immunizations#1.0.0` ([packages.fhir.org](https://packages.fhir.org/smart.who.int.immunizations)); source at tag `v1.0.0`: test bundles and `IMMZD2DTMeaslesOngoingTransmission.feature` in `input/testing/features/plandefinition/IMMZMeasles/` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input/testing/features/plandefinition)).
- DAK decision-support logic, `input/decision-logic/IMMZ DAK_decision-support logic.xlsx` (sheet *Measles*), same source.
- HL7 FHIR R4, `PlanDefinition/$apply` ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/plandefinition-operation-apply.html)); HAPI FHIR clinical reasoning documentation ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/plan_definitions.html)).
- Capstone code: [examples/smart/capstone](https://github.com/samhq/guides/tree/main/examples/smart/capstone).

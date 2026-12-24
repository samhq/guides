---
title: "Capstone: one recommendation, from guideline to running code"
description: "Follow WHO's MCV1 recommendation from the 2017 position paper (L1) through the DAK decision table (L2) to the L3 PlanDefinition and CQL, run it against WHO's example patients with a small $apply, check the results against WHO's own tests, repeat on a HAPI FHIR server, and compute the matching indicator."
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

Elsewhere, WHO guidance adds the rule that live vaccines are given either on the same day or at least four weeks apart, and the position paper explains that doses given before 9 months count as MCV0, outside the routine series. A system needs all of these.

## Step 2: The decision table (L2)

In the DAK, the recommendation becomes table `IMMZ.D2.DT.Measles.Ongoing transmission`, used at workflow step D2 (*Determine required vaccination(s)*). Its MCV1 rows, condensed (see [Part 5](../reading-a-dak-data-and-logic/#component-6a-decision-support-tables) for all seven):

| MCV primary series doses | Age | Live vaccine in last 4 weeks | Output |
|---|---|---|---|
| – | < 9 months | – | Not due for MCV1 |
| 0 | ≥ 9 months | no | **Due for MCV1** |
| 0 | ≥ 9 months | yes | Not due for MCV1 |

The annotation on the first row quotes the recommendation and the live-vaccine rule; the reference is WHO's summary tables of routine immunization recommendations. That is the L2 → L1 link.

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

The IG's repository includes test patients for each decision table, one per row: `Measles08.1` is a 6-month-old (row 8, not due), `Measles09.3` a 9-month-old with no vaccines (due), `Measles10.3` a 9-month-old who had a live influenza vaccine two weeks ago (not due), and so on to `Measles14.1`, who has had both doses. Its Karate test file states what `$apply` should return for each, on a fixed date, 12 November 2025.

```bash
git clone https://github.com/samhq/guides.git
cd guides/examples/cql && npm ci          # the CQL translator and engine, shared with the CQL guide
cd ../smart/capstone
node fetch.mjs
```

```text
package smart.who.int.immunizations#1.0.0 from packages.fhir.org
8 test files from the IG source at v1.0.0
```

`fetch.mjs` downloads the 1.0.0 package from the FHIR package registry and the seven test bundles and the Karate file from the IG source at tag `v1.0.0`, into `who/` (ignored by git). `who.mjs` reads what the capstone needs from the package: the CQL text of every `Library`, the expansions of every `ValueSet`, and the PlanDefinition and ActivityDefinitions.

## Step 5: Run the decision

```bash
node apply.mjs                     # IMMZD2DTMeaslesOngoingTransmission, 2025-11-12, all patients
```

```text
Measles08.1: CommunicationRequest("Should not vaccinate client as client's age is less than 9 m…")
Measles09.3: MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV1 as no measles doses were a…")
Measles10.3: CommunicationRequest("Should not vaccinate client with MCV1 as live vaccine was ad…")
Measles11.2: CommunicationRequest("Should not vaccinate client with MCV2 as client's age is les…")
Measles12.3: MedicationRequest(DE9), CommunicationRequest("Should vaccinate client with MCV2 as client is within approp…")
Measles13.3: CommunicationRequest("Should not vaccinate client with MCV2 as live vaccine was ad…")
Measles14.1: CommunicationRequest("Measles primary series is complete. Two measles primary seri…")
```

Each script also prints a line such as `kotlin-logging: initializing...` to the error stream when it loads the CQL translator. It is harmless.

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

```text
Measles09.3: CommunicationRequest("Should not vaccinate client as client's age is less than 9 m…")
```

## Step 6: How `apply.mjs` works

`apply.mjs` is about 150 lines. It follows the steps of `$apply` from [Part 7](../decision-support/#what-apply-does):

1. **Load the plan.** Read the PlanDefinition, and find its library from `PlanDefinition.library`.
2. **Collect the expressions.** Conditions and dynamic values written as `text/cql-identifier` are names of expressions in that library. Those written as `text/cql-expression` are inline CQL, such as `'proposal'` or `Code { system: '…', code: 'alert' }`.
3. **Evaluate.** The inline expressions must be evaluated in the context of the plan's library. A plain CQL engine has no such option, so the script appends them as extra named expressions to a copy of the library, then evaluates that copy for every patient with the CQL engine from the [CQL guide](../../cql/existing-tooling/):

   ```js
   const source = readFileSync(join(cqlDir, `${logic.name}.cql`), "utf8")
     .replace(new RegExp(`library\\s+${logic.name}\\b`), `library ${logic.name}Apply`);
   const extra = inline.map((e, i) => `\ndefine "Inline ${i + 1}":\n  ${e}\n`).join("");
   ```

4. **Apply each action.** If every applicability condition is `true` (a `null` counts as false), instantiate the action's ActivityDefinition (its `kind`, `intent`, `profile`, `doNotPerform` and product), then set each dynamic value at its path.
5. **Collect.** Put the requests in a RequestGroup and wrap it in a CarePlan, the R4 form the IG's tests expect.

It handles only what this IG uses: six dynamic-value paths, applicability conditions, one library. A real engine handles nested actions, other condition kinds, timing, participants and much more. But the core is exactly this.

## Step 7: Check against WHO's own tests

`verify.mjs` reads WHO's Karate test file and checks every scenario: the number of resources in the result, the exact guidance text, and the vaccine proposed. It also checks the indicator report from Step 9.

```bash
node verify.mjs
```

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
  …

$evaluate-measure IMMZIND12, 2025: initial-population 7, denominator 7, numerator 3, score 0.42857142857142855
  stratifier DE32: (no value): initial-population 0, denominator 0, numerator 0
  stratifier DE31: (no value): initial-population 0, denominator 0, numerator 0
  stratifier DE33: (no value): initial-population 0, denominator 0, numerator 0
  stratifier DE33: (no value): initial-population 0, denominator 0, numerator 0
```

HAPI (tested December 2026) makes the same decisions as `apply.mjs` for all seven patients. Note the two output shapes from [Part 7](../decision-support/#what-comes-out): `$apply` gives a CarePlan with contained resources; `$r5.apply` gives a Bundle, wrapped here in a `Parameters` resource. The last lines are the indicator, which Step 9 comes back to. When you are done, `docker rm -f hapi` removes the server.

## Step 9: The indicator

The same patients feed the indicator IMMZ.IND.12. `indicator.mjs` is a minimal `$evaluate-measure` for patient-based proportion measures:

```bash
node indicator.mjs IMMZIND12 2025-01-01 2025-12-31
```

It produces the summary MeasureReport shown in [Part 8](../indicators/#evaluating-a-measure-the-measurereport): initial population 7, denominator 7, numerator 3, with all three numerator children in the *1–2 years* age stratum because ages are taken at the end of the year. Part 8 explains why only the numerator means anything here.

HAPI's `$evaluate-measure`, at the end of Step 8's output, gives the same populations (7, 7 and 3). In the version tested, though, each of the four stratifiers came back as a single stratum with no value and zero counts. Engines differ most in the less-used corners, so check stratified results against a case you have worked out by hand before you rely on them.

## Things to try

These edit the downloaded test bundles in `who/tests/`. To undo an edit, delete the file and run `node fetch.mjs` again; it downloads only what is missing.

- **Break the terminology.** In `who/tests/tests-Measles14.1-bundle.json`, change both occurrences of the measles vaccine code `XM8TF3` (ICD-11) to a made-up national code and run `node apply.mjs` again. `Measles14.1`, who has had both doses, is now proposed MCV1: the logic no longer recognises either dose. Unmapped codes are the most common real-world failure ([Part 10](../country-adaptation/#what-countries-change)).
- **Break the dose type.** In `tests-Measles12.3-bundle.json`, change `"series":"Primary series"` to `"series":"DE259"`, the code the extraction map can leave behind ([Part 9](../data-capture/#where-the-details-matter)). The child is now proposed MCV1 again, because the dose they had no longer counts as a primary series dose.
- **Try another table.** Run `node apply.mjs IMMZD2DTMeaslesLowTransmission`: the same patients against the schedule for low transmission, where MCV1 is due at 12 months. The 9-month-olds are no longer due. These patients were written for the other table, so `verify.mjs` does not check this one.
- **Adapt it.** [Part 14](../adapting-for-a-country/) does this: a national IG with MCV2 at 18 months, its own logic library and PlanDefinition, and tests that run these patients through both.

## Sources

- WHO, *Measles vaccines: WHO position paper – April 2017*, Weekly Epidemiological Record 92(17), section *Optimal timing for routine MCV1 and MCV2* ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/position-papers/measles)).
- WHO Immunizations IG 1.0.0, package `smart.who.int.immunizations#1.0.0` ([packages.fhir.org](https://packages.fhir.org/smart.who.int.immunizations)); source at tag `v1.0.0`: test bundles and `IMMZD2DTMeaslesOngoingTransmission.feature` in `input/testing/features/plandefinition/IMMZMeasles/` ([GitHub](https://github.com/WorldHealthOrganization/smart-immunizations/tree/v1.0.0/input/testing/features/plandefinition)).
- DAK decision-support logic, `input/decision-logic/IMMZ DAK_decision-support logic.xlsx` (sheet *Measles*), same source.
- HL7 FHIR R4, `PlanDefinition/$apply` ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/plandefinition-operation-apply.html)); HAPI FHIR clinical reasoning documentation ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/plan_definitions.html)).
- Capstone code: [examples/smart/capstone](https://github.com/samhq/guides/tree/main/examples/smart/capstone).

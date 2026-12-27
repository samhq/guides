---
title: "Implementing L3 in software (L4)"
description: "How L3 content becomes running software: the two strategies, the engines that run PlanDefinitions and Measures, offline or on a server, L4 compliance, and the common pitfalls."
sidebar:
  order: 12
  label: "12. Implementing L3 in software"
---

L4 is software that runs in clinics and offices: a registry, a community health app, a reporting pipeline. This part is about getting from the L3 IG to such software. It names real engines and platforms so you know where to look, but the choices are yours: none of this depends on a particular stack.

## Two strategies

There are two ways to build on SMART Guidelines, and most real systems mix them.

**Build from L2, by hand.** Treat the DAK as a requirements document. Developers read the decision tables and write the logic in the system's own language and database. This is how most existing systems work, and the only option for systems that cannot read FHIR. The cost: every WHO or national update means re-reading tables and rewriting code, and fidelity depends on the developer's care.

**Run L3, with an engine.** Load the IG's PlanDefinitions, Libraries and value sets into a clinical reasoning engine and evaluate them at run time against the patient's FHIR data. Updates become content updates: load the new package, run the tests, deploy. The cost: you need FHIR data (or a reliable translation into FHIR), an engine that runs well where you deploy, and the discipline to keep data, terminology and content consistent.

A useful middle way: build by hand if you must, but **test against the L3 content**. Run WHO's test cases through an engine and through your system, and compare. The IG's tests then protect a hand-built system too.

## Engines and libraries

| Engine or platform | Language | Runs | Notes |
|---|---|---|---|
| **CQL reference translator and engine** (`clinical_quality_language`) | Kotlin Multiplatform / JVM | CQL → ELM, ELM evaluation | The reference implementation |
| **Clinical Reasoning** (`clinical-reasoning`) | Java | `PlanDefinition/$apply`, `Measure/$evaluate-measure`, `Library/$evaluate`, Questionnaire operations | Built on the reference engine; used inside HAPI FHIR and the Android FHIR SDK |
| **HAPI FHIR JPA server**, clinical reasoning module | Java | The operations above as a FHIR server, including `$r5.apply` | A common choice for a server-side CDS service; the IG's test servers use this family |
| **Android FHIR SDK** | Kotlin | Local FHIR storage and sync, SDC forms, a Workflow library with `$apply` and `$evaluate-measure` on the device | Developed in collaboration with WHO to run SMART Guidelines offline |
| **OpenSRP 2 (FHIR Core)** | Kotlin | A configurable Android application platform | Built on the Android FHIR SDK and HAPI FHIR; lists support for WHO SMART Guidelines among its goals |
| **Firely CQL SDK** | .NET | ELM evaluation, ELM compiled to .NET | From Firely and NCQA |
| **cql-execution** with `cql-exec-fhir` | JavaScript | ELM evaluation against FHIR data | No `$apply`; you write that part (the capstone does) |
| **matchbox** | Java | StructureMap transformations, validation | For SDC extraction ([Part 9](../data-capture/)) |

The [CQL guide's tooling part](../../cql/existing-tooling/) compares the CQL engines in depth. Two facts matter most for SMART Guidelines:

- **CQL must be compiled to ELM** before most engines can run it, and ELM comes as XML or JSON. Published IGs include ELM in their `Library` resources, but check which form: every Library in the immunizations IG 1.0.0 package carries the CQL and ELM as XML (`application/elm+xml`) only, and `cql-execution`, the engine the capstone uses, runs JSON ELM, so the capstone translates WHO's CQL again ([Part 13](../capstone/#step-6-how-applymjs-works)). If you translate yourself, use a translator version that supports the CQL in the IG (the immunizations libraries use fluent functions, a CQL 1.5 feature), and test the result as you would any other change.
- **`$apply` and `$evaluate-measure` are separate from CQL evaluation.** An engine that evaluates CQL is not automatically an engine that applies PlanDefinitions. Clinical Reasoning and the Android Workflow library do both; with a bare CQL engine you implement the plan-walking yourself, as in [Part 7](../decision-support/#what-apply-does).

## Offline or on a server

Where the logic runs is one of the first architecture decisions.

**On a server.** The client sends the patient's data, or the server already holds it, and calls `$apply`. Content is updated in one place, heavy computation is cheap, and every client gets the same answer. But every recommendation needs a connection, and a server outage stops decision support everywhere.

**On the device.** The app holds the content and the patient's data and evaluates locally, as the Android FHIR SDK does. It works without a connection, which matters in many of the settings SMART Guidelines target, and the immunizations DAK lists offline operation among its non-functional requirements. The costs: content must be shipped to and updated on every device; evaluation must be fast enough on low-cost phones; and **value sets must be expanded in advance**, because there is no terminology server to ask. (The immunizations IG's value sets include pre-computed expansions.)

Many systems do both: decisions on the device at the point of care, indicators on a server over synced data. Keeping a device's records in step with the server is its own problem: what to store, how to send changes made offline, and what to do when two people changed the same record. The FHIR guide's [offline-first part](../../fhir/offline-first-apps/) explains how such an app syncs, and the HIE guide's [in production](../../hie/in-production/#facilities-that-go-offline) part covers facilities that go offline.

## What WHO means by L4 compliance

WHO's starter kit sets out the current approach. Software is considered **L4 compliant** if it complies with **L2 and L3**. Compliance is **self-attested**: WHO provides the L2 and L3 SOPs, does not prequalify or certify software, and expects L3 compliance to be assessed in sandbox and test environments, with structured test plans under development. The starter kit also acknowledges legacy systems that use the DAK as a product requirements document but cannot ingest L3.

In practice, a credible claim of compliance rests on what earlier parts described: traceability from your logic to the DAK, and evidence that your system passes the IG's test cases.

## What an app does with a decision

An engine returns a CarePlan; a health worker never sees one. Between them, the app runs a loop: **ask** for a decision when a record is opened, **show** it in words, let the health worker **act**, **record** what was done, and **ask again**. `examples/smart/capstone/app.mjs` runs that loop on WHO's test patient Measles12.3 (15 months old, one dose of measles vaccine), with the small engine from the capstone ([Part 13](../capstone/)). From the root of the guides repository:

```bash
cd examples/smart/capstone
node fetch.mjs && node app.mjs
```

Outside the workbench, install the CQL translator and engine once first, with `(cd examples/cql && npm ci)` from the root; the workbench has them already. Each script that loads the translator also prints a line such as `kotlin-logging: initializing...` to the error stream. It is harmless, and the outputs on these pages leave it out.

<!-- check-output dir=examples/smart/capstone run="node app.mjs 2>/dev/null" -->
```text
Opening Measles12.3's record on 2025-11-12
  Guidance: Should vaccinate client with MCV2 as client is within appropriate age range and no live vaccine administered in the past 4 weeks.
  Proposed: Measles-containing vaccines
Health worker gives MMR and records it
Asking again
  Guidance: Measles primary series is complete. Two measles primary series doses were administered.
  Proposed: nothing
ok   the series is now complete, and nothing more is proposed
```

The recording step is where most of the work is, and where pitfalls 1 and 2 below come from. The decision proposes a *type* of vaccine, WHO's code `DE9`, *Measles-containing vaccines*. The record must name the product actually given, here an MMR vaccine (ICD-11 `XM8TF3`), and say which dose of which series it was:

```js
{
  resourceType: "Immunization",
  status: "completed",
  vaccineCode: { coding: [{ system: "http://id.who.int/icd/release/11/mms", code: "XM8TF3",
    display: "Measles, combinations with mumps and rubella, live attenuated" }] },
  patient: { reference: "Patient/Measles12.3" },
  occurrenceDateTime: "2025-11-12",
  protocolApplied: [{ series: "Primary series", doseNumberString: "2", seriesDosesString: "2" }],
}
```

Leave out `protocolApplied`, and the logic, which counts *primary series* doses, does not count this one: the second decision still sees one dose, notices a live vaccine given today, and tells the health worker not to vaccinate yet, as if the child had to come back for a dose the child has just had (item 3 of [Things to try](#things-to-try) shows it). The second decision is the test that the record was written correctly. Build the same check into any app: after recording, ask again, and make sure the answer moved on.

## Common pitfalls

Most problems in SMART implementations are not in the CQL. They are where the CQL meets real data and real deployments.

1. **Data that does not match the profiles.** The logic reads exactly the elements the profiles define. If the dose type is not in `Immunization.protocolApplied.series`, or is written `"DE259"` instead of `"Primary series"`, doses are silently not counted ([Part 9](../data-capture/#where-the-details-matter)). The indicators read more: IMMZ.IND.12 counts a first dose only when `protocolApplied.doseNumber` is the string `"1"`, so a dose number recorded as an integer drops out of the coverage numerator while every decision still looks right ([Part 8](../indicators/#the-cql-behind-it)). Validate your data against the IG's profiles.
2. **Codes outside the value sets.** National product codes, misspelled systems (`http://` versus `https://`), or ICD-11 versions the value set does not list. The logic sees nothing and recommends doses already given. Map terminology first, and test with real field codes ([Part 10](../country-adaptation/)).
3. **Dates and time zones.** “Today” is a parameter; ages are counted in whole calendar months by `AgeInMonthsAt`; record dates may be date-only or full timestamps. Decide which date and time zone “today” means for a clinic, and test the boundaries (exactly 9 months, the last day of a month).
4. **Unresolved dependencies.** A decision library includes a chain of others (`…EncounterElements`, `IMMZCommon`, `WHOCommon`, `FHIRHelpers`). Load the whole package and its dependencies at consistent versions, or the engine fails, sometimes only for the patients who reach the missing expression.
5. **Different engines, different output shapes.** `$apply` may return a CarePlan with a RequestGroup or a Bundle, depending on the engine and the operation ([Part 7](../decision-support/#what-comes-out)). Code that reads the result must handle the shape your engine produces. Engines also differ in less-used features. Evaluating IMMZ.IND.12 on a HAPI FHIR server (v9.0.0, December 2026) gave the right populations, but every stratifier came back as one empty stratum with zero counts ([Part 13](../capstone/#step-9-the-indicator)). Even one engine can behave differently from one library to another: the same HAPI image runs WHO's measles logic against its stored patients, but fails on another library ([Part 13](../capstone/#step-8-the-same-on-a-real-engine)). Check each feature you rely on, with each library, against a case you have worked out by hand.
6. **Information only in text.** Some outputs exist only inside guidance strings, such as the due dates in the scheduling PlanDefinitions. If your system needs them as data, get them from the CQL expressions or extend the content.
7. **Performance.** The immunizations IG has 59 “what is due” decision tables. Evaluating all of them for every patient on a low-cost phone is slow. Evaluate only the antigens in the national schedule, cache compiled ELM, and measure on real devices.
8. **Treating demonstration content as final.** SMART IGs mark most content `draft` or as for demonstration. Test, review against national policy, and pin versions.
9. **Licences.** WHO's content is CC BY-NC-SA 3.0 IGO and its repository software BSD-licensed. The content licence is **share-alike**: an adaptation of WHO's content (a national IG, edited CQL, translated guidance) must carry the same or an equivalent licence, credit WHO, and not suggest WHO endorses it ([Part 14](../adapting-for-a-country/#the-licence-of-an-adaptation)). It is also **non-commercial**: a commercial product built on the content needs to ask WHO. Code that only calls WHO's content can carry your own licence.
10. **Rules the logic does not encode.** The CQL is narrower than the guidance in places. The measles tables block MCV1 if a live vaccine was given "less than 4 weeks ago", which includes the same day, while WHO's general rule allows live vaccines on the same day; and oral polio vaccine, though live, is in the value set the logic checks, although WHO says it can be given at any interval ([Part 7](../decision-support/), [Part 13](../capstone/#things-to-try)). Read the L1 rule beside the CQL, test the cases where they could differ, and decide with the programme what your system does.
11. **Decision support handles patient data.** A server that answers `$apply` receives full immunization histories; an app that evaluates on the device stores them on a phone that can be lost. Apply what any system with health data needs: authentication and access control for the server, TLS, audit of who asked about which patient, encryption on the device, and no patient data in logs or URLs ([FHIR guide, Part 23](../../fhir/securing-a-server/)).

## Things to try

All three work in `examples/smart/capstone`, after `node fetch.mjs`.

1. "Today" is a parameter. Run Measles08.1, a 6-month-old, a year later: `node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2026-11-12 Measles08.1`.

   <details><summary>What you should see</summary>

   The guidance is now *Should vaccinate client with MCV1 as no measles doses were administered…*, with a proposed MedicationRequest: at 18 months with no doses, the child is due. The same record gives a different answer on a different day, so the app must pass the right date, in the clinic's time zone.

   </details>

2. Test a boundary. Measles09.3 was born on 2025-02-12 and is exactly 9 months old on WHO's test date. Run it one day earlier: `node apply.mjs IMMZD2DTMeaslesOngoingTransmission 2025-11-11 Measles09.3`.

   <details><summary>What you should see</summary>

   *Should not vaccinate client as client's age is less than 9 months.* `AgeInMonthsAt` counts whole calendar months, so the child turns 9 months on the 12th and not a day before. Boundary days like this belong in every test set (pitfall 3).

   </details>

3. Record the dose without its place in the series. In `app.mjs`, delete the line that starts `protocolApplied:` (line 48), run `node app.mjs`, and read the second decision. Undo the change with `git checkout app.mjs` afterwards.

   <details><summary>What you should see</summary>

   <!-- check-output dir=examples/smart/capstone run="sed '/^ *protocolApplied: /d' app.mjs > app-try.mjs && node app-try.mjs 2>/dev/null; s=$?; rm -f app-try.mjs; exit $s" exit=1 -->
   ```text
   Opening Measles12.3's record on 2025-11-12
     Guidance: Should vaccinate client with MCV2 as client is within appropriate age range and no live vaccine administered in the past 4 weeks.
     Proposed: Measles-containing vaccines
   Health worker gives MMR and records it
   Asking again
     Guidance: Should not vaccinate client with MCV2 as live vaccine was administered in the past 4 weeks.
     Proposed: nothing
   FAIL the second decision should say the series is complete
   ```

   The dose is in the record, but without `protocolApplied` it is not a *primary series* dose, so the logic still counts one dose; the MMR given today is a live vaccine given less than 4 weeks ago, so the guidance says not to vaccinate. The script prints `FAIL`, and exits with status 1, because the answer did not move on to *series complete*: that is the check doing its job.

   </details>

## Sources

- SMART Guidelines Starter Kit, *On L4 Compliance* (`l4_compliance.md` in [smart-ig-starter-kit](https://github.com/WorldHealthOrganization/smart-ig-starter-kit)).
- Android FHIR SDK documentation: overview and Workflow library ([developers.google.com/open-health-stack](https://developers.google.com/open-health-stack/android-fhir); [google.github.io/android-fhir](https://google.github.io/android-fhir/use/WFL/)).
- WHO, *Enabling FHIR-based SMART guidelines natively on Android devices* ([who.int](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines/fhir-based-smart-guidelines)).
- OpenSRP FHIR Core ([github.com/opensrp/fhircore](https://github.com/opensrp/fhircore)).
- HAPI FHIR, *Clinical Reasoning* documentation ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/clinical_reasoning/plan_definitions.html)); CQF Clinical Reasoning ([github.com/cqframework/clinical-reasoning](https://github.com/cqframework/clinical-reasoning)).
- Firely CQL SDK ([github.com/FirelyTeam/firely-cql-sdk](https://github.com/FirelyTeam/firely-cql-sdk)); cql-execution ([github.com/cqframework/cql-execution](https://github.com/cqframework/cql-execution)); matchbox ([github.com/ahdis/matchbox](https://github.com/ahdis/matchbox)).
- Immunizations DAK non-functional requirements ([smart-dak-immz](https://github.com/WorldHealthOrganization/smart-dak-immz)) and IG source, tag `v1.0.0`.

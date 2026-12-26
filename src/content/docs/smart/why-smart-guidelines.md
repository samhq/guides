---
title: "Why SMART Guidelines exist"
description: "The gap between a WHO guideline on paper and what a digital system does, why every country and vendor used to fill it differently, and what SMART Guidelines change."
sidebar:
  order: 1
  label: "1. Why SMART Guidelines exist"
---

WHO publishes recommendations for almost every area of health care: antenatal care, immunization, HIV, tuberculosis, child health. They are written for people: guideline panels weigh evidence, and the result is a document that a trained health worker reads and applies with judgement.

Software has no judgement. When a ministry buys an electronic immunization registry or a community health app, someone has to turn those documents into rules a computer can follow. Until recently, every country and every software vendor did that translation separately, from the PDF, again and again. This part shows why that is harder than it looks, and what WHO SMART Guidelines change.

:::note[Two different “SMART”s]
WHO SMART Guidelines have nothing to do with **SMART on FHIR**, the standard for launching apps inside an electronic record that the FHIR guide covers in [SMART App Launch](../../fhir/smart-app-launch/). The names are a coincidence. In the workbench, the `smart` profile is for this guide; the “SMART launcher” in the `fhir` profile is for the other.
:::

## One sentence, many decisions

Take the recommendation this guide follows throughout. WHO's 2017 measles position paper says that where transmission continues and infant deaths from measles remain high, MCV1 should be given at 9 months of age.

A nurse reads that and knows what to do. A developer building the “vaccines due today” screen of a registry has to answer questions the sentence does not:

1. **What does “at 9 months” mean in code?** Due from the day the child turns 9 months? Counted in whole calendar months, or 274 days? What if the birth date is estimated?
2. **What counts as a measles-containing vaccine?** Measles alone, measles–rubella (MR), measles–mumps–rubella (MMR), or MMR with varicella (MMRV)? Which codes will the registry actually receive?
3. **Does an earlier dose count?** A dose given at 7 months during an outbreak is called **MCV0** and does not count towards the routine series. The system has to know which doses are which.
4. **What else stops the dose today?** As a general rule, live vaccines are given either on the same day or at least four weeks apart. A child who had a live vaccine two weeks ago is not due today, even at 10 months. But WHO's summary tables make an exception: oral polio vaccine can be given at any time before or after measles vaccine. Which vaccines count as “live” for this rule, and does “the same day” include a vaccine given an hour earlier at the same visit? [Part 13](../capstone/#things-to-try) shows how WHO's own logic answers, and where it is stricter than the guidance.
5. **What does the screen say?** “Due”, “not due”, and what should the health worker tell the caregiver?
6. **What is recorded, and what is reported?** Which data elements are stored for each dose, and how they add up to the coverage figures the national programme reports every month.
7. **What changes by country?** A country with low transmission gives MCV1 at 12 months instead. Which parts of the logic are WHO's, and which are national policy?

Each question has a right answer somewhere: in the position paper's remarks, in WHO's summary tables of routine immunization schedules, in the WHO handbook on immunization data, or in national policy. Finding and combining them is skilled work.

## What happens when everyone fills the gap alone

When each project answers these questions independently:

- **Fidelity suffers.** A subtly wrong rule, such as counting MCV0 as MCV1 or ignoring the live-vaccine interval, ends up in software used for millions of children, and nobody notices until an evaluation or an outbreak.
- **Work is repeated.** Every vendor, NGO and ministry pays for the same analysis, often with the same consultants, and the results cannot be shared because they are written in different forms.
- **Systems disagree.** Two apps in the same country count “fully immunized” differently, and their reports do not add up in the national health management information system (HMIS).
- **Updates are slow.** When WHO revises a recommendation, nobody can say which systems need changing, or where in their code.
- **Nothing can be tested.** Without a shared, precise statement of the expected behaviour, there is no way to check that a system follows the guideline.

## SMART: what the five letters promise

WHO's answer is **SMART Guidelines**: Standards-based, Machine-readable, Adaptive, Requirements-based and Testable. Each word answers one of the problems above.

- **Standards-based.** The content uses international standards: HL7 FHIR for data and workflow (HL7, Health Level Seven International, is the standards body that publishes FHIR), CQL for logic, and code systems for meaning: ICD-11 (WHO's International Classification of Diseases, 11th revision, which also has codes for vaccines), LOINC (codes for laboratory tests and other observations) and SNOMED CT (a large clinical terminology, owned by SNOMED International). The [clinical terminologies guide](../../terminology/) covers all three. Any vendor can read it, not just one product.
- **Machine-readable.** The logic is published as files a program can load, not only as prose.
- **Adaptive.** The content is a starting point. Countries change ages, add local vaccines, and map to their own codes, and the structure makes those changes visible.
- **Requirements-based.** The machine-readable content is built on an explicit set of requirements: who the users are, what workflows they follow, what data they record. Those requirements are useful even to a project that never touches FHIR.
- **Testable.** Each decision comes with test cases: example patients and the answer the logic should give. Software can be checked against them.

In practice, SMART Guidelines are a set of published products that sit between the guideline and the software. You will meet them in the next part as **layers**: the narrative guideline (L1), the **Digital Adaptation Kit** (L2), the **FHIR implementation guide** (L3), executable software (L4), and dynamic, data-driven extensions (L5).

## Where they came from

The idea of describing clinical knowledge in layers, from narrative text to software, predates WHO's work. Researchers described a four-level model in 2011: narrative, semi-structured, structured and executable. The HL7 Clinical Practice Guidelines IG (CPG), which SMART Guidelines build on, uses the same levels.

WHO set out its own approach in *The Lancet Digital Health* in 2021, and published the first DAK, for antenatal care, the same year. Since then it has published DAKs for family planning, HIV, tuberculosis, immunizations, postnatal care, child health in humanitarian emergencies and other areas, with FHIR implementation guides following for several of them. The list on [smart.who.int](https://smart.who.int/) is the current one.

## What SMART Guidelines are not

It helps to be clear about the limits early:

- **They are not software.** WHO publishes requirements, data models, logic and tests. It does not publish an electronic registry you can install, although others build such systems from the content (see [Part 12](../implementing-l3-in-software/)).
- **They do not replace national policy.** WHO content is generic. A ministry decides its own schedule, and adapts the content accordingly ([Part 10](../country-adaptation/)).
- **They are not finished.** The immunizations IG describes itself as still under development and for demonstration, even in its 1.0.0 release. Treat it as an excellent, carefully built reference, and test before you rely on it.

## Things to try

Both use the clone of WHO's IG from the [guide's first page](../#setting-up). From the root of the guides repository, `cd smart-work/smart-immunizations` first.

1. WHO's L1 rule on live vaccines has an exception for oral polio vaccine (question 4 above). Does the list of live vaccines that the measles logic checks include oral polio vaccine? Count with `grep -c Poliomyelitis input/fsh/valuesets/IMMZ.Z.LiveAttenuated.fsh`.

   <details><summary>What you should see</summary>

   `6`: three oral polio vaccines (monovalent, trivalent, bivalent), each with an ATC code (the Anatomical Therapeutic Chemical classification of medicines, maintained by the WHO Collaborating Centre for Drug Statistics Methodology in Oslo) and an ICD-11 code. So the logic treats a recent oral polio dose like any other live vaccine and holds back the measles dose, although WHO's rule says it need not. This is the kind of gap between L1 and L3 the guide keeps returning to; [Part 7](../decision-support/) tests it.

   </details>

2. The recommendation ends up as text a health worker reads. Print it with `grep -n -A1 "'Should vaccinate client with MCV1" input/cql/IMMZD2DTMeaslesOngoingTransmissionLogic.cql`. What does it tell the health worker to do next?

   <details><summary>What you should see</summary>

   Two hits, each split over two lines. The first, at line 68, is the guidance itself, and it ends with *Check for contraindications.* The second, at line 166, is the same text inside WHO's `"Test Validation"` expression, which checks the answer for the test patient `Measles09.3` ([Part 5](../reading-a-dak-data-and-logic/#component-9-test-scenarios) introduces WHO's test patients). The decision that a dose is due does not cover contraindications: those are a separate decision table, D5, run afterwards ([Part 13](../capstone/#step-10-beyond-one-table)).

   </details>

## Sources

- WHO, *SMART Guidelines* overview ([who.int](https://www.who.int/teams/digital-health-and-innovation/smart-guidelines)).
- Mehl GL, Tunçalp Ö, Ratanaprayul N, et al. *WHO SMART guidelines: optimising country-level use of guideline recommendations in the digital age.* The Lancet Digital Health 2021;3(4):e213–e216 ([thelancet.com](https://www.thelancet.com/journals/landig/article/PIIS2589-7500(21)00038-8/fulltext)).
- WHO, *Measles vaccines: WHO position paper – April 2017*, Weekly Epidemiological Record 92(17):205–228 ([who.int](https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/position-papers/measles)).
- WHO Immunizations IG 1.0.0: decision table IMMZ.D2.DT.Measles and its annotations ([smart.who.int/immunizations](https://smart.who.int/immunizations/decision-logic.html)).
- Boxwala AA, et al. *A multi-layered framework for disseminating knowledge for computer-based decision support.* J Am Med Inform Assoc 2011;18:i132–i139, as summarised in the CPG IG's levels of knowledge representation ([hl7.org](https://hl7.org/fhir/uv/cpg/documentation-approach-06-01-levels-of-knowledge-representation.html)).
- List of published DAKs and IGs ([smart.who.int](https://smart.who.int/)).

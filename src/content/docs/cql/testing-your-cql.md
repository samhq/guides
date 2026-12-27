---
title: "Testing your CQL"
description: "Write tests for a CQL library from its definition in words, run them with Node's test runner, and check the tests with mutation testing. On Part 15's measure they find three real bugs."
sidebar:
  order: 16
  label: "16. Testing your CQL"
---

[Part 13](../writing-good-cql/#testing-cql) said that every important definition needs tests, and listed the edges to test. [Part 15](../worked-example/) built a measure and checked it against six patients. This part writes real tests for that measure, runs them on every push, and then tests the tests.

The tests are written from the measure's **definition in words**, before looking at its CQL. That matters: tests written by reading the code test what the code does, and pass. Tests written from the words test what the code should do, and these found three bugs in the libraries of [Part 15](../worked-example/), which now shows the fixed versions.

The code is in `examples/cql/testing/`. You need Node.js 22, and nothing beyond what the other examples use: the tests run with Node's built-in test runner.

```bash
cd examples/cql
npm ci
npm test          # node --test, with the test file in testing/
npm run mutate    # mutation testing, below
```

## Two kinds of test

The guide's examples already have tests of one kind. `verify.mjs` runs every library against the sample patients and compares the results with **snapshots**: files holding what each library returned the last time someone checked. Snapshot tests are cheap and catch any change. But a snapshot records whatever the library produced, right or wrong, so it catches *change*, not *mistakes*.

**Specification tests** state what the result should be, from the requirements, for patients built to sit exactly on each edge. They catch mistakes. This part is about those.

All of the worked example's test patients, and all the snapshots, gave the same results before and after the fixes below. None of the sample patients sat on the edges where the bugs were.

## The pieces

| File | What it is |
|---|---|
| `testing/builders.mjs` | functions that build test patients: `patient`, `diabetes`, `visit`, `hba1c` |
| `testing/testkit.mjs` | `run` a library for one patient, `expectResults`, and `untested`, which lists the definitions no test has checked |
| `testing/DiabetesHbA1cPoorControl.test.mjs` | the tests, 48 of them |
| `testing/mutate.mjs` | mutation testing: break the library on purpose, and check that a test notices |

## Build patients that say only what matters

A test patient as a full FHIR Bundle is forty lines of JSON, and a reader cannot see which line the test is about. Builders fill in the ordinary parts, so each test states only what it is testing:

```js
/** An HbA1c result. value: a number in %, or null for a result with no value.
 *  unit: the UCUM code; label: the unit text people read, the code unless given. */
export const hba1c = (when, value, { status = "final", unit = "%", label = unit } = {}) => (pid) => ({
  resourceType: "Observation", id: id("a1c"), status, subject: ref(pid),
  code: { coding: [{ system: "http://loinc.org", code: "4548-4" }] },
  effectiveDateTime: when.includes("T") ? when : `${when}T09:00:00+06:00`,
  ...(value === null
    ? { dataAbsentReason: { coding: [{ system: "http://terminology.hl7.org/CodeSystem/data-absent-reason", code: "error" }] } }
    : { valueQuantity: { value, unit: label, system: "http://unitsofmeasure.org", code: unit } }),
});
```

`diabetes()` and `visit()` work the same way, and `patient(birthDate, ...)` puts them in one Bundle. A test patient then reads as its scenario:

```js
patient("1980-06-15", diabetes({ verification: "refuted" }))
patient("1980-06-15", diabetes(), visit("2026-05-10"), hba1c("2026-06-01", 9.0))
```

## Run a library, check its results

`run` evaluates a library for one patient with the guide's engine ([Part 18](../existing-tooling/#in-javascript)), with the fixed "now" of 18 December 2026 and the sample value sets, and returns each definition's value as plain JSON. `expectResults` compares the definitions a test names, and records that they were tested:

```js
export async function run(library, bundle, { parameters = {}, now } = {}) {
  const { patients } = await evaluate(library, { bundles: [bundle], valueSets, parameters, ...(now && { now }) });
  ...
}

export function expectResults(library, results, expected) {
  ...
  checked.get(library).add(name);          // for the coverage check, below
  assert.deepEqual(actual, expected);
}
```

## Write the tests from the words

The definition from [Part 15](../worked-example/#step-1-the-clinical-definition-in-words), which the test file repeats at its top:

| Population | Definition |
| --- | --- |
| Initial population | Patients aged 18 to 75 at the start of the year, with active diabetes and at least one finished office visit during the year |
| Denominator | Same as the initial population |
| Denominator exclusion | Patients who received palliative care (a completed procedure) during the year |
| Numerator | Patients whose most recent valid HbA1c in the year is above 9%, or who had no valid HbA1c in the year |
| Stratifier | Age at the start of the year: 18–44, 45–64, 65–75 |

Each phrase becomes a group of tests, with a patient on each side of every edge. For the age rule, that is the day someone turns 18 and the day they turn 76:

```js
describe("Initial population: age 18 to 75 at the start of the year", () => {
  for (const [birthDate, age, inPopulation] of [
    ["2008-01-01", "18 on 1 January", true],
    ["2008-01-02", "17 on 1 January, 18 the next day", false],
    ["1951-01-01", "75 on 1 January", true],
    ["1950-01-01", "76 on 1 January", false],
    ["1950-01-02", "75 on 1 January, 76 the next day", true],
  ]) {
    test(`born ${birthDate}: ${age}`, async () => {
      const r = await run(MEASURE, patient(birthDate, diabetes(), visit("2026-05-10")));
      expectResults(MEASURE, r, { "Initial Population": inPopulation, "Denominator": inPopulation });
    });
  }
});
```

The other phrases, and where each test came from:

| Phrase | Tests | From |
|---|---|---|
| active diabetes | active, resolved, recurrence, relapse, refuted, entered in error, no verification status, no clinical status, a code outside the value set, no diagnosis | the status rules of [Part 11](../working-with-fhir-data/#always-respect-status) |
| a finished office visit during the year | May; in progress; another visit type; 20:00 on 31 December; 00:10 on 1 January 2027; the previous year | the words, and the half-open periods of [Part 13](../writing-good-cql/#the-mistakes-that-catch-almost-everyone) |
| most recent valid HbA1c above 9% | 9.4%; a result in % whose unit text is not `%`; exactly 9.0%; results in the wrong order; entered in error; preliminary; a test with no result; a result with no value after a valid one | the words, and the edges of [Part 11](../working-with-fhir-data/) and [Part 13](../writing-good-cql/#testing-cql) |
| or no valid HbA1c | none in the year | the words |
| palliative care during the year | completed in the year; completed over a period that overlaps the year; not done; completed the year before | the words, and the choice of `overlaps` for a Period in [Part 15](../worked-example/#step-3-the-measure-library) |
| age group | 35; 44 and 45 on 1 January; 55; 70 | the words: each band and the edge between two |
| the year | 23:30 on 31 December, local time; 20:00 UTC on 31 December; the whole measure for 2025 | the time zones of [Part 8](../dates-times-and-intervals/#date-and-time-values) and the parameters of [Part 12](../functions-libraries-and-reuse/#parameters-across-libraries) |

Write down every expected value before running anything. If you run first, you will be tempted to accept what the engine says.

## The first run

Against the worked example's libraries as they were (this output, the failure below and the first mutation run further down come from the code before the fixes, so CI does not rerun them):

```text
▶ Initial population: age 18 to 75 at the start of the year
  ✖ born 2008-01-01: 18 on 1 January
  ✖ born 1950-01-01: 76 on 1 January
▶ Initial population: active diabetes
  ✖ a recurrence (clinical status recurrence)
  ✖ a relapse (clinical status relapse)
  ✖ a diagnosis later refuted
  ✖ a diagnosis entered in error
▶ Numerator: most recent valid HbA1c above 9%, or none
  ✖ a test with no result is not a valid HbA1c
  ✖ a result with no value after a valid one does not hide it
ℹ tests 36
ℹ pass 28
ℹ fail 8
```

(Only the failures are shown.) One more test failed on the very first run, and that one was the test's own fault: it expected the HbA1c quantity as `{ value, unit }`, but a FHIR Quantity also carries its `system` and `code`. When a test fails, check the test first. The other eight are three bugs in the library.

### 1. A birthday on 1 January gives no answer

```text
  + actual - expected
    {
  +   'Initial Population': null,
  +   Denominator: null
  -   'Initial Population': true,
  -   Denominator: true
    }
```

Someone born on 1 January 2008 is 18 on 1 January 2026, and should be in the population. The library said neither yes nor no: `null`.

The age was `AgeInYearsAt(start of "Measurement Period")`. The start of the period is a **DateTime**, midnight on 1 January, and the birth date is a **Date**, with no time. For this patient the engine returned the range 17 to 18, not a number: the patient might have been born late on 1 January, after midnight, so CQL cannot say whether the 18th birthday had arrived. That is CQL's rule for comparing values of different precision ([Part 8](../dates-times-and-intervals/#uncertainty-comparing-dates-of-different-precision)). And `between 18 and 75` on a value that may be 17 or 18 is `null`. A measure treats `null` as "not in the population", so everyone with a birthday on the first day of the period quietly dropped out, and everyone turning 76 on it stayed out by accident.

The fix is to compute the age as of a **Date**:

```cql
AgeInYearsAt(date from start of "Measurement Period") between 18 and 75
```

### 2. Recurrences missing, refuted diagnoses counted

`"Active Diabetes"` checked only `clinicalStatus ~ "Active"`. The rules of [Part 11](../working-with-fhir-data/#always-respect-status) say a condition also counts in `recurrence` or `relapse`, and does not count if its `verificationStatus` is `refuted` or `entered-in-error`. The fix:

```cql
define "Active Diabetes":
  [Condition: "Diabetes"] C
    where (C.clinicalStatus ~ "Active" or C.clinicalStatus ~ "Recurrence" or C.clinicalStatus ~ "Relapse")
      and not (C.verificationStatus ~ "Refuted" or C.verificationStatus ~ "Entered in Error")
```

with codes declared for the new statuses. `~` with a missing value is `false`, not `null`, so a diagnosis with no `verificationStatus` still counts. A test checks that too.

### 3. A test with no result made the patient disappear

A lab sometimes reports an HbA1c with no value, only a `dataAbsentReason`. The library took that as the most recent HbA1c, so `"Most Recent HbA1c" is null` was false, and `"Poor Control"` compared a missing value with 9%: `null`. The numerator was `null`, and the patient counted as having good control.

The words say "most recent *valid* HbA1c", and a result with no value is not valid. The fix keeps only results with a value:

```cql
define "HbA1c Tests":
  [Observation: "HbA1c"] O
    where O.status in { 'final', 'amended', 'corrected' }
      and (O.effective as dateTime) during "Measurement Period"
      and (O.value as Quantity) is not null
```

After the three fixes, all 36 tests of that first version pass (the exclusion, stratifier, unit and Reuse tests added since bring the total to 48). In a published library you would release the fix as a new version, such as 1.0.1 ([Part 12](../functions-libraries-and-reuse/#including-libraries)), because anyone who has `include`d version 1.0.0 is entitled to get exactly the logic they tested. This guide is a teaching copy that nobody includes, so it kept the version at 1.0.0 and changed it in place.

## Time and parameters

Three tests pin down the boundaries of the year:

- A result at 23:30 on 31 December, `+06:00`, is in 2026.
- A result at `2026-12-31T20:00:00Z` is not: in Dhaka it is already 02:00 on 1 January 2027. The period's boundaries are written without a time zone, so they take the evaluation's, `+06:00` here. Run the same measure with a UTC evaluation time and this test changes its answer. Pin the time zone in your tests, and know which one your production system uses.
- With `"Measurement Period"` set to 2025, the 2025 visit and result count, and the age is taken at 1 January 2025. This checks that the parameter reaches the included library, `DiabetesCare`, too. With this engine it does; [Part 12](../functions-libraries-and-reuse/#parameters-across-libraries) says to check what your engine does, and this test is that check.

## Is every definition tested?

`untested` reads the library's compiled ELM ([Part 17](../under-the-hood/)), lists every definition, and removes the ones some test passed to `expectResults`. The last test asserts that nothing is left:

```js
test("every definition in the three libraries is tested", () => {
  assert.deepEqual({ [MEASURE]: untested(MEASURE), [CARE]: untested(CARE), [REUSE]: untested(REUSE) },
    { [MEASURE]: [], [CARE]: [], [REUSE]: [] });
});
```

The third library, `Reuse.cql`, holds the examples of [Part 12](../functions-libraries-and-reuse/) and [Part 13](../writing-good-cql/#raising-a-warning-or-an-error), so they are tested too.

Run that test alone, `node --test --test-reporter=spec --test-name-pattern="every definition" testing/DiabetesHbA1cPoorControl.test.mjs`, and it fails with the full list, because no other test ran:

<!-- check-output dir=examples/cql run="node --test --test-reporter=spec --test-name-pattern='every definition' testing/DiabetesHbA1cPoorControl.test.mjs" exit=1 -->
```text
...
  +   DiabetesCare: [
  +     'Age at Start',
  +     'Is Adult',
  +     'Active Diabetes',
  ...
  +   DiabetesHbA1cPoorControl: [
  +     'Qualifying Visits',
  +     'Initial Population',
  ...
```

When someone adds a definition without a test, this test fails. It measures *definition* coverage: whether each definition is checked at all, not whether every branch inside it is. The reference engine can report line coverage too, in LCOV format ([Part 13](../writing-good-cql/#testing-cql)).

## Test the tests

Passing tests sound good. But would they notice a mistake? **Mutation testing** answers that: make one small, plausible mistake in the library, a **mutant**, run the tests, and see whether any fails. If one does, the mutant is *killed*. If none does, it *survives*, and there is a mistake your tests would let through.

`mutate.mjs` makes eleven such mistakes, one at a time. For each, it writes a changed copy of the library to a temporary folder and runs the tests with that folder searched first (`CQL_LIBRARY_PATH`, which `cql.mjs` reads):

```js
const mutants = [
  ["DiabetesCare", `> 9 '%'`, `>= 9 '%'`, "the threshold includes 9%"],
  ["DiabetesCare", `Last(`, `First(`, "the earliest result instead of the latest"],
  ...
  ["DiabetesHbA1cPoorControl", `E.period during "Measurement Period"`, `E.period overlaps "Measurement Period"`, "visits that overlap the year"],
  ["DiabetesHbA1cPoorControl", `is null\n    or DC."Poor Control"`, `is null\n    and DC."Poor Control"`, "or becomes and in the numerator"],
];
```

The first run:

```text
killed    DiabetesCare: the threshold includes 9%
            by: exactly 9.0% is not above 9%
killed    DiabetesCare: the earliest result instead of the latest
            by: the most recent result decides, whatever order the data comes in; the other DiabetesCare definitions
killed    DiabetesCare: no status filter on results
            by: an entered-in-error result is ignored; a preliminary result is not valid
...
killed    DiabetesHbA1cPoorControl: any visit not cancelled
            by: a visit still in progress
SURVIVED  DiabetesHbA1cPoorControl: visits that overlap the year
killed    DiabetesHbA1cPoorControl: or becomes and in the numerator
            by: 9.4%: poor control; no HbA1c in the year counts as poor control; and 3 more

1 mutant(s) survived: the tests miss these mistakes.
```

Ten killed, one survived: swapping `during` for `overlaps` changed nothing the tests could see. Every test visit lay wholly inside or wholly outside the year, so none could tell the two apart. The missing test is a visit that crosses midnight on 31 December.

Writing it raised a question the words do not answer: does a visit from 23:30 on 31 December 2025 to 00:30 on 1 January 2026 count as "during the year"? The library says no: `during` needs the whole visit inside the year. That is a reasonable reading, but it is a decision about the measure, so agree it with a clinician. Then record it as a test:

```js
// Added after mutation testing (mutate.mjs). "During the year" is read as: the whole
// visit falls in the year. That is a decision to agree with a clinician; this test records it.
["a visit from 23:30 on 31 December 2025 to 00:30 on 1 January 2026",
 visit("2025-12-31T23:30:00+06:00", { end: "2026-01-01T00:30:00+06:00" }), false],
```

Now:

<!-- check-output dir=examples/cql run="npm run mutate" timeout=900 -->
```text
...
All 11 mutants killed.
```

A surviving mutant does not always mean a bug. It means behaviour nobody has written down, and that is where measures go wrong: the point of [Part 15](../worked-example/#step-1-the-clinical-definition-in-words) that most measure bugs are ambiguities in the words.

The mutants here were chosen by hand, from the mistakes in the table of [Part 13](../writing-good-cql/#the-mistakes-that-catch-almost-everyone). Tools exist that make mutants automatically for general-purpose languages; for CQL, a short list like this, kept next to the tests, is enough to start.

## On every push

The CQL job in the site's CI runs `npm run verify` (the snapshots), `npm test` and `npm run mutate`. The mutation run takes a few minutes, because it runs the whole test suite once per mutant: two runs in the workbench on 27 December 2026, on a busy shared machine, took 190 and 243 seconds. A change that breaks a rule fails a test; a change that removes a test someone relied on lets a mutant survive. Either stops the deploy.

## Other ways to run CQL tests

The ideas carry over to other tools:

- AHRQ's **CQL Testing Framework** (`cql-testing` on npm, last released in 2023) describes each test patient and its expected results in YAML and runs them with Mocha on the same JavaScript engine. It reads compiled ELM and, per its documentation, supports only VSAC value sets, so it suits libraries that use VSAC.
- The **VS Code CQL extension** runs a library against test patients kept in folders next to the CQL (the layout is below), and measure authoring tools such as MADiE have test cases built in ([Part 13](../writing-good-cql/#testing-cql)).
- The [CDS Hooks guide](../../cds-hooks/testing-a-service/) tests CQL rules the same way, from inside a decision support service.
- To check that two engines agree, run the same test patients through both. The [conformance tests](../building-your-own/) check the engines themselves; tests like these check your logic.

### The folder layout IGs and VS Code use

Published CQL IGs, and the [VS Code CQL extension](https://marketplace.visualstudio.com/items?itemName=cqframework.cql) (Java engine, Apache 2.0), keep tests in a fixed layout beside the CQL: one folder per library, one sub-folder per test patient named with the patient’s id, holding that patient’s resources, and value sets in a vocabulary folder:

```text
input/cql/DiabetesCare.cql
input/tests/library/DiabetesCare/amina-01/Patient-amina-01.json
input/tests/library/DiabetesCare/amina-01/Observation-a1c-oct.json
input/vocabulary/valueset/ValueSet-diabetes.json
```

The folder name must match the `library` name in the CQL. Older projects put the library folders straight under `input/tests/`. `vscode_layout.py` copies this guide’s libraries, the test patients from `cases.json` and the value sets into that layout:

```bash
cd examples/cql
python3 vscode_layout.py
```

<!-- check-output dir=examples/cql run="python3 vscode_layout.py" mask="in /\\S+/examples/cql/vscode$" -->
```text
22 libraries, 4 value sets and 27 test patient folders in /workspace/examples/cql/vscode
```

It writes them to `vscode/` (ignored by git); the folder it names is the full path of `examples/cql/vscode` on your machine, here the workbench's `/workspace`. Open that folder in VS Code and use *Execute CQL* on a library to run it against its patients. CI runs the script, but has not run the extension on its output. The [Using CQL with FHIR](https://hl7.org/fhir/uv/cql/) IG and the [Common CQL Assets for FHIR (US-Based)](https://hl7.org/fhir/us/cql/) IG keep their own tests this way, with a test library whose `Test...` definitions are true when each test passes, and they are good examples to read.

## Things to try

These edit files in `examples/cql`; undo each one with `git checkout libraries/ testing/` afterwards, so later checks keep passing.

1. Suppose the measure's threshold changes to "9% or above". Change the *test* for exactly 9.0% first, run it and watch it fail, then change the library. Writing the test first proves the test can fail.

   <details><summary>What you should see</summary>

   Change the expected value in the `exactly 9.0% is not above 9%` test to `true` (and its name); `npm test` fails on that one test. Then change `> 9 '%'` to `>= 9 '%'` in `DiabetesCare.cql`, and all tests pass. While the change is in place, `npm run mutate` stops with `DiabetesCare.cql no longer contains: > 9 '%'`, because its first mutant looks for that text: undo both changes before running it.

   </details>

2. Add a mutant of your own to `testing/mutate.mjs`, for example `Avg(` to `Sum(` in `DiabetesCare`, and find the test that kills it.

   <details><summary>What you should see</summary>

   Add ``["DiabetesCare", `Avg(`, `Sum(`, "a sum instead of an average"]`` to the list. `npm run mutate` prints `killed    DiabetesCare: a sum instead of an average`, `by: the other DiabetesCare definitions`: that test expects `"Average HbA1c"` to be 8.5 for results of 8.0 and 9.0, and the sum is 17.

   </details>

3. Write a test for an HbA1c reported as 75 `mmol/mol`. Today the library says `"Poor Control"` is false. UCUM treats both `mmol/mol` and `%` as plain ratios, so the engine converts 75 mmol/mol to 7.5%: correct arithmetic, wrong medicine. The IFCC scale in mmol/mol (from the International Federation of Clinical Chemistry and Laboratory Medicine) and the NGSP scale in % (from the National Glycohemoglobin Standardization Program) are different measurements, and 75 mmol/mol is about 9.0% NGSP. IFCC results usually carry a LOINC code of their own (the [terminologies guide's LOINC part](../../terminology/loinc/) explains why one test can have several codes), but data has mistakes. Decide what the library should do with such a result, write the test, and make it pass.

   <details><summary>What you should see</summary>

   One defensible choice: only results in % are valid HbA1c results for this measure. In `"HbA1c Tests"`, replace `and (O.value as Quantity) is not null` with a test of the coded unit, as the `Message` guard of [Part 13](../writing-good-cql/#raising-a-warning-or-an-error) does: `and (O.value as Quantity).system = 'http://unitsofmeasure.org'` and `and (O.value as Quantity).code = '%'`, which imply it. Test the `code`, not `unit`: `unit` is only a label for people, and a result in % labelled `percent` must still count (the test `a result in % whose unit text is not '%' still counts` checks that). A patient whose only result is 75 mmol/mol then has no valid HbA1c: `"Poor Control"` is `null`, and the measure counts them in the numerator, as it does anyone untested. A patient with an earlier 8.0% result is judged on that, `false`. Both results were checked with the workbench engine.

   Doing this correctly makes two existing tests fail (`✖` in `npm test`): `Part 13's guard reports an HbA1c that is not in %, and passes the value through`, because a 75 mmol/mol result is no longer a valid HbA1c, so the guard never sees it; and `every definition in the three libraries is tested`, because the failed guard test stops before it records `"Checked HbA1c Value"` as tested. Both follow from your decision: change the guard test to say what the guard should see now. `npm run mutate` also stops, after three mutants, with `Error: DiabetesCare.cql no longer contains:` followed by the line you replaced, because its fourth mutant looks for that text; undo the change before running it. Another choice is converting IFCC to NGSP with the published master equation. Either way, agree it with a clinician and record it as tests.

   </details>

## Sources

- Node.js, [test runner](https://nodejs.org/docs/latest-v22.x/api/test.html) (`node:test`), version 22.
- HL7, [the CQL specification](https://cql.hl7.org/), on uncertainty and date precision, and the [FHIR R4](https://hl7.org/fhir/R4/) Condition clinical and verification status code systems.
- AHRQ CDS Connect, [CQL Testing Framework](https://github.com/AHRQ-CDS/CQL-Testing-Framework), version 2.6.1, README.
- The tests in `examples/cql/testing/`, run with `cql-execution` 3.3.2, `cql-exec-fhir` 2.2.0 and the reference translator 5.9.0, 26 December 2026.

// Tests for the measure in Part 15 of the CQL guide, written from its definition in words:
//
//   Initial population     Patients aged 18 to 75 at the start of the year, with active diabetes
//                          and at least one finished office visit during the year
//   Denominator            Same as the initial population
//   Denominator exclusion  Patients who received palliative care (a completed procedure) during
//                          the year
//   Numerator              Patients whose most recent valid HbA1c in the year is above 9%,
//                          or who had no valid HbA1c in the year
//   Stratifier             Age at the start of the year: 18-44, 45-64, 65-75
//
// and from the rules for clinical data in Part 11. Run: node --test testing/
import { describe, mock, test } from "node:test";
import assert from "node:assert/strict";
import { diabetes, hba1c, palliative, patient, visit } from "./builders.mjs";
import { expectResults, period, run, untested } from "./testkit.mjs";

const MEASURE = "DiabetesHbA1cPoorControl";
const CARE = "DiabetesCare";
const REUSE = "Reuse";

/** An adult with active diabetes and one office visit in 2026, plus whatever the test adds. */
const typical = (...more) => patient("1980-06-15", diabetes(), visit("2026-05-10"), ...more);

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

describe("Initial population: active diabetes", () => {
  const cases = [
    ["an active diagnosis", {}, true],
    ["a resolved diagnosis", { clinical: "resolved" }, false],
    ["a recurrence (clinical status recurrence)", { clinical: "recurrence" }, true],
    ["a relapse (clinical status relapse)", { clinical: "relapse" }, true],
    ["a diagnosis later refuted", { verification: "refuted" }, false],
    ["a diagnosis entered in error", { verification: "entered-in-error" }, false],
    ["a diagnosis with no verification status", { verification: null }, true],
    ["a diagnosis with no clinical status", { clinical: null }, false],
    ["a code that is not in the Diabetes value set", { code: "38341003" }, false],
  ];
  for (const [name, options, expected] of cases) {
    test(name, async () => {
      const r = await run(CARE, patient("1980-06-15", diabetes(options)));
      expectResults(CARE, r, { "Has Diabetes": expected });
    });
  }
  test("no diagnosis at all", async () => {
    const r = await run(MEASURE, patient("1980-06-15", visit("2026-05-10")));
    expectResults(MEASURE, r, { "Initial Population": false });
  });
});

describe("Initial population: a finished office visit during the year", () => {
  const cases = [
    ["a visit in May", visit("2026-05-10"), true],
    ["a visit still in progress", visit("2026-05-10", { status: "in-progress" }), false],
    ["a visit of another type", visit("2026-05-10", { code: "50849002" }), false],
    ["a visit on the evening of 31 December", visit("2026-12-31T20:00:00+06:00", { end: "2026-12-31T20:30:00+06:00" }), true],
    ["a visit just after midnight on 1 January 2027", visit("2027-01-01T00:10:00+06:00", { end: "2027-01-01T00:40:00+06:00" }), false],
    ["a visit in the previous year", visit("2025-11-03"), false],
    // Added after mutation testing (mutate.mjs). "During the year" is read as: the whole
    // visit falls in the year. That is a decision to agree with a clinician; this test records it.
    ["a visit from 23:30 on 31 December 2025 to 00:30 on 1 January 2026",
     visit("2025-12-31T23:30:00+06:00", { end: "2026-01-01T00:30:00+06:00" }), false],
  ];
  for (const [name, build, expected] of cases) {
    test(name, async () => {
      const r = await run(MEASURE, patient("1980-06-15", diabetes(), build));
      expectResults(MEASURE, r, { "Initial Population": expected });
    });
  }
});

describe("Numerator: most recent valid HbA1c above 9%, or none", () => {
  test("9.4%: poor control", async () => {
    const r = await run(MEASURE, typical(hba1c("2026-06-01", 9.4)));
    expectResults(MEASURE, r, { "Numerator": true });
  });
  test("a result in % whose unit text is not '%' still counts", async () => {
    const r = await run(MEASURE, typical(hba1c("2026-06-01", 9.4, { label: "% of total Hb" })));
    expectResults(MEASURE, r, { "Numerator": true });
  });
  test("exactly 9.0% is not above 9%", async () => {
    const r = await run(MEASURE, typical(hba1c("2026-06-01", 9.0)));
    expectResults(MEASURE, r, { "Numerator": false });
  });
  test("no HbA1c in the year counts as poor control", async () => {
    const r = await run(MEASURE, typical(hba1c("2025-12-20", 7.1)));
    expectResults(MEASURE, r, { "Numerator": true });
  });
  test("the most recent result decides, whatever order the data comes in", async () => {
    const r = await run(MEASURE, typical(hba1c("2026-11-02", 7.2), hba1c("2026-03-01", 10.5), hba1c("2026-07-15", 9.8)));
    expectResults(MEASURE, r, { "Numerator": false });
    const care = await run(CARE, typical(hba1c("2026-11-02", 7.2), hba1c("2026-03-01", 10.5), hba1c("2026-07-15", 9.8)));
    expectResults(CARE, care, {
      "Most Recent HbA1c Value": { value: 7.2, unit: "%", system: "http://unitsofmeasure.org", code: "%" },
      "Poor Control": false,
    });
  });
  test("an entered-in-error result is ignored", async () => {
    const r = await run(MEASURE, typical(hba1c("2026-06-01", 9.6), hba1c("2026-08-01", 6.5, { status: "entered-in-error" })));
    expectResults(MEASURE, r, { "Numerator": true });
  });
  test("a preliminary result is not valid", async () => {
    const r = await run(CARE, typical(hba1c("2026-06-01", 9.6, { status: "preliminary" })));
    expectResults(CARE, r, { "HbA1c Tests": [] });
  });
  test("a test with no result is not a valid HbA1c", async () => {
    // The lab could not report a value. No valid HbA1c in the year: poor control.
    const r = await run(MEASURE, typical(hba1c("2026-06-01", null)));
    expectResults(MEASURE, r, { "Numerator": true });
  });
  test("a result with no value after a valid one does not hide it", async () => {
    const r = await run(MEASURE, typical(hba1c("2026-04-01", 7.0), hba1c("2026-09-01", null)));
    expectResults(MEASURE, r, { "Numerator": false });
  });
});

describe("The measurement period", () => {
  test("a result late on 31 December, local time, is in the year", async () => {
    const r = await run(CARE, typical(hba1c("2026-12-31T23:30:00+06:00", 9.9)));
    expectResults(CARE, r, { "Poor Control": true });
  });
  test("a result at 20:00 UTC on 31 December is already 1 January in Dhaka", async () => {
    // The period's boundaries have no time zone, so they take the evaluation's: +06:00.
    const r = await run(CARE, typical(hba1c("2026-12-31T20:00:00Z", 9.9)));
    expectResults(CARE, r, { "HbA1c Tests": [] });
  });
  test("setting the parameter moves the whole measure, included library too", async () => {
    // A 2025 measure: the 2025 visit and the 2025 result count, and the age is at 1 January 2025.
    const bundle = patient("1980-06-15", diabetes(), visit("2025-05-10"), hba1c("2025-06-01", 9.9), hba1c("2026-06-01", 6.0));
    const parameters = { "Measurement Period": period("2025-01-01T00:00:00.0", "2026-01-01T00:00:00.0") };
    const r = await run(MEASURE, bundle, { parameters });
    expectResults(MEASURE, r, { "Initial Population": true, "Numerator": true });
  });
});

describe("Everything else in the libraries", () => {
  test("the other DiabetesCare definitions", async () => {
    const r = await run(CARE, patient("1980-06-15", diabetes(), hba1c("2026-03-01", 8.0), hba1c("2026-09-01", 9.0)));
    expectResults(CARE, r, {
      "Age at Start": 45, "Is Adult": true, "HbA1c Values": [8.0, 9.0], "Average HbA1c": 8.5,
    });
    assert.equal(r["Active Diabetes"].length, 1);
    expectResults(CARE, r, { "Active Diabetes": r["Active Diabetes"], "Most Recent HbA1c": r["Most Recent HbA1c"] });
    assert.equal(r["Most Recent HbA1c"].valueQuantity.value, 9.0);
  });
  test("the measure's qualifying visits", async () => {
    const r = await run(MEASURE, typical());
    assert.equal(r["Qualifying Visits"].length, 1);
    expectResults(MEASURE, r, { "Qualifying Visits": r["Qualifying Visits"] });
  });
  test("Part 12's functions, in their own library", async () => {
    const r = await run(REUSE, typical(hba1c("2026-03-01", 9.5), hba1c("2026-09-01", 9.2)));
    expectResults(REUSE, r, { "Above 9 Check": true });
    assert.equal(r["Latest HbA1c Via Fluent"].valueQuantity.value, 9.2);
    expectResults(REUSE, r, { "Latest HbA1c Via Fluent": r["Latest HbA1c Via Fluent"] });
  });
  test("Part 13's guard reports an HbA1c that is not in %, and passes the value through", async () => {
    const errors = mock.method(console, "error", () => {});
    try {
      const ok = await run(REUSE, typical(hba1c("2026-09-01", 9.2)));
      assert.equal(ok["Checked HbA1c Value"].value, 9.2);
      assert.equal(errors.mock.callCount(), 0);
      // The unit text is a label for people; the guard reads the coded unit (UCUM's %).
      const label = await run(REUSE, typical(hba1c("2026-09-01", 9.2, { label: "percent" })));
      assert.equal(label["Checked HbA1c Value"].unit, "percent");
      assert.equal(errors.mock.callCount(), 0);
      const mmol = await run(REUSE, typical(hba1c("2026-09-01", 75, { unit: "mmol/mol" })));
      assert.equal(mmol["Checked HbA1c Value"].unit, "mmol/mol");
      assert.equal(errors.mock.calls[0].arguments[0], "Error: [HBA1C-UNIT] The most recent HbA1c is not in %");
      expectResults(REUSE, mmol, { "Checked HbA1c Value": mmol["Checked HbA1c Value"] });
    } finally {
      errors.mock.restore();
    }
  });
});

describe("Denominator exclusion: palliative care during the year", () => {
  for (const [what, procedure, excluded] of [
    ["a completed procedure in the year", palliative("2026-08-20T10:00:00+06:00"), true],
    ["a completed procedure over a period that overlaps the year", palliative("2025-12-01", { end: "2026-02-01" }), true],
    ["a procedure that was not done", palliative("2026-08-20T10:00:00+06:00", { status: "not-done" }), false],
    ["a completed procedure the year before", palliative("2025-06-01T10:00:00+06:00"), false],
  ]) {
    test(what, async () => {
      const r = await run(MEASURE, typical(procedure));
      expectResults(MEASURE, r, { "Denominator Exclusion": excluded });
    });
  }
});

describe("Stratifier: age group at the start of the year", () => {
  for (const [birthDate, age, group] of [
    ["1990-06-15", "35", "18-44"], ["1981-01-02", "44 on 1 January", "18-44"], ["1981-01-01", "45 on 1 January", "45-64"],
    ["1970-06-15", "55", "45-64"], ["1955-06-15", "70", "65-75"],
  ]) {
    test(`born ${birthDate} (${age}): ${group}`, async () => {
      expectResults(MEASURE, await run(MEASURE, patient(birthDate, diabetes(), visit("2026-05-10"))), { "Age Group": group });
    });
  }
});

test("every definition in the three libraries is tested", () => {
  assert.deepEqual({ [MEASURE]: untested(MEASURE), [CARE]: untested(CARE), [REUSE]: untested(REUSE) },
    { [MEASURE]: [], [CARE]: [], [REUSE]: [] });
});

// A minimal Measure $evaluate-measure for a patient-based proportion measure, producing a
// summary MeasureReport. For learning; real systems use a measure engine (see Part 12).
//
// Usage: node indicator.mjs [MeasureId] [start] [end]
//   defaults: IMMZIND12 2025-01-01 2025-12-31
import { resource, byCanonical, extractCql, valueSets, testBundles } from "./who.mjs";

const stdoutWrite = process.stdout.write.bind(process.stdout);
process.stdout.write = (chunk, ...rest) => process.stderr.write(chunk, ...rest);
const { addLibraryDir, evaluate } = await import("../../cql/cql.mjs");
const cql = (await import("../../cql/node_modules/cql-execution/lib/cql.js")).default;

const key = (v) => (v && v.isCode ? `${v.system}|${v.code}` : String(v));
const coding = (v) => (v && v.isCode ? { coding: [{ system: v.system, code: v.code }] } : { text: String(v) });

export async function evaluateMeasure(measureId, bundles, start, end) {
  const measure = resource("Measure", measureId);
  const library = byCanonical(measure.library[0]);
  addLibraryDir(extractCql());
  const period = new cql.Interval(cql.Date.parse(start), cql.Date.parse(end), true, true);
  const { patients } = await evaluate(library.name, {
    bundles,
    valueSets: valueSets(),
    parameters: { "Measurement Period": period },
    now: `${end}T12:00:00.0+00:00`,
  });

  const group = measure.group[0];
  const pops = group.population.map((p) => ({ code: p.code, expr: p.criteria.expression, count: 0 }));
  const strat = (group.stratifier ?? []).map((s) => ({ code: s.code, expr: s.criteria.expression, strata: new Map() }));

  for (const values of Object.values(patients)) {
    const member = pops.map((p) => values[p.expr] === true);
    member.forEach((m, i) => { if (m) pops[i].count++; });
    if (!member[0]) continue; // only the initial population is stratified
    for (const s of strat) {
      const v = values[s.expr];
      if (v === null || v === undefined) continue;
      const k = key(v);
      if (!s.strata.has(k)) s.strata.set(k, { value: coding(v), counts: pops.map(() => 0) });
      member.forEach((m, i) => { if (m) s.strata.get(k).counts[i]++; });
    }
  }

  const count = (code) => pops.find((p) => p.code.coding[0].code === code)?.count ?? 0;
  const den = count("denominator");
  return {
    resourceType: "MeasureReport",
    status: "complete",
    type: "summary",
    measure: measure.url,
    period: { start, end },
    group: [{
      population: pops.map((p) => ({ code: p.code, count: p.count })),
      ...(den ? { measureScore: { value: Math.round((count("numerator") / den) * 10000) / 10000 } } : {}),
      stratifier: strat.map((s) => ({
        code: [s.code],
        stratum: [...s.strata.values()]
          .sort((a, b) => JSON.stringify(a.value).localeCompare(JSON.stringify(b.value)))
          .map((st) => ({
            value: st.value,
            population: pops.map((p, i) => ({ code: p.code, count: st.counts[i] })),
          })),
      })),
    }],
  };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [id = "IMMZIND12", start = "2025-01-01", end = "2025-12-31"] = process.argv.slice(2);
  const report = await evaluateMeasure(id, testBundles(), start, end);
  stdoutWrite(JSON.stringify(report, null, 2) + "\n");
}

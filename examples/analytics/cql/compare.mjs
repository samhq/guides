// Compute MCV1 coverage in CQL and compare it, child by child, with the SQL cohort.
// Usage (from examples/analytics, after run.py; the CQL packages come from ../cql):
//   node cql/compare.mjs [reference date]        default 2026-11-30
// Reads the generated FHIR records (data/synthea) and the SQL result (data/analytics.duckdb,
// through a small Python call, since DuckDB's Node package is not in the workbench).
import { readFileSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

// The CQL translator logs a start-up line to stdout; keep stdout for the results.
const stdoutWrite = process.stdout.write.bind(process.stdout);
process.stdout.write = (chunk, ...rest) => process.stderr.write(chunk, ...rest);
const { addLibraryDir, evaluate, cql } = await import("../../cql/cql.mjs");
const say = (s) => stdoutWrite(s + "\n");

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
addLibraryDir(here, true);
const refDate = process.argv[2] ?? "2026-11-30";

const ndjson = (f) => existsSync(f) ? readFileSync(f, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
// Only children who could be 12-23 months old on the reference date are worth evaluating:
// everyone else is outside the denominator whatever their records say.
const ref = new Date(refDate + "T00:00:00Z");
const earliest = new Date(ref); earliest.setUTCMonth(earliest.getUTCMonth() - 25);
const patients = new Map(), doses = new Map();
for (const pop of ["children", "adults"]) {
  for (const p of ndjson(join(root, "data/synthea", pop, "fhir/Patient.ndjson"))) {
    const born = new Date(p.birthDate + "T00:00:00Z");
    if (born >= earliest && born <= ref) patients.set(p.id, p);
  }
  for (const i of ndjson(join(root, "data/synthea", pop, "fhir/Immunization.ndjson"))) {
    const id = i.patient.reference.split("/")[1];
    if (!doses.has(id)) doses.set(id, []);
    doses.get(id).push(i);
  }
}
const bundles = [...patients.values()].map((p) => ({
  resourceType: "Bundle", type: "collection",
  entry: [p, ...(doses.get(p.id) ?? [])].map((resource) => ({ resource })),
}));

const { patients: results } = await evaluate("MCV1Coverage", {
  bundles, parameters: { "Reference Date": cql.Date.parse(refDate) },
});
const cqlDen = new Set(), cqlNum = new Set();
for (const [id, r] of Object.entries(results)) {
  if (r.Denominator) cqlDen.add(id);
  if (r.Numerator) cqlNum.add(id);
}

// The SQL cohort for the same month.
const period = refDate.slice(0, 7);
const sqlRows = JSON.parse(execFileSync("python3", ["-c", `
import duckdb, json
con = duckdb.connect("data/analytics.duckdb", read_only=True)
rows = con.execute("SELECT patient_id, has_mcv1 FROM cohort_mcv1 WHERE period = ?", ["${period}"]).fetchall()
print(json.dumps(rows))`], { cwd: root, encoding: "utf8" }));
const sqlDen = new Set(sqlRows.map(([id]) => id));
const sqlNum = new Set(sqlRows.filter(([, has]) => has).map(([id]) => id));

const diff = (a, b) => [...a].filter((x) => !b.has(x));
const pct = (n, d) => (100 * n / d).toFixed(1);
say(`reference date ${refDate}, ${bundles.length} children evaluated in CQL`);
say(`CQL: ${cqlNum.size} of ${cqlDen.size} (${pct(cqlNum.size, cqlDen.size)}%)`);
say(`SQL: ${sqlNum.size} of ${sqlDen.size} (${pct(sqlNum.size, sqlDen.size)}%)`);
const problems = [
  ["in the CQL denominator only", diff(cqlDen, sqlDen)], ["in the SQL denominator only", diff(sqlDen, cqlDen)],
  ["in the CQL numerator only", diff(cqlNum, sqlNum)], ["in the SQL numerator only", diff(sqlNum, cqlNum)],
];
let bad = 0;
for (const [label, ids] of problems) {
  if (ids.length) { bad += ids.length; say(`  ${ids.length} ${label}: ${ids.slice(0, 5).join(", ")}${ids.length > 5 ? ", ..." : ""}`); }
}
say(bad ? "the two definitions disagree" : "every child agrees: same denominator, same numerator");
process.exit(bad ? 1 : 0);

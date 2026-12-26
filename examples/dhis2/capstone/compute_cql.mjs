// Runs MeaslesDosesDHIS2.cql over the FHIR records and prints one row per counted dose.
// Usage (from this folder, after `npm ci` in ../../cql):
//   node compute_cql.mjs [start] [end]       dates as YYYY-MM-DD, end exclusive
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

// The CQL translator logs a start-up line to stdout; keep stdout for the JSON result.
const stdoutWrite = process.stdout.write.bind(process.stdout);
process.stdout.write = (chunk, ...rest) => process.stderr.write(chunk, ...rest);
const { addLibraryDir, evaluate, plain, cql } = await import("../../cql/cql.mjs");

const here = dirname(fileURLToPath(import.meta.url));
addLibraryDir(here);

const [start = "2026-11-01", end = "2026-12-01"] = process.argv.slice(2);
const period = new cql.Interval(cql.Date.parse(start), cql.Date.parse(end), true, false);

const bundles = JSON.parse(readFileSync(join(here, "fhir/records.json"), "utf8"));
const valueSets = JSON.parse(readFileSync(join(here, "valuesets.json"), "utf8"));
const { patients } = await evaluate("MeaslesDosesDHIS2", {
  bundles, valueSets, parameters: { "Measurement Period": period },
});

const rows = Object.values(patients).flatMap((r) => plain(r["Dose Rows"]) ?? []);
rows.sort((a, b) => a.immunization.localeCompare(b.immunization));
// One row per line, so the output reads like a table and is still JSON.
const line = (r) => "{ " + Object.entries(r).map(([k, v]) => `${JSON.stringify(k)}: ${JSON.stringify(v)}`).join(", ") + " }";
stdoutWrite("[\n" + rows.map((r) => "  " + line(r)).join(",\n") + "\n]\n");

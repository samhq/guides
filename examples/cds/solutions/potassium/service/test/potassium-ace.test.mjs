// The four cases of the CDS Hooks guide's Part 12 exercise, and the service in discovery.
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as potassiumAce from "../services/potassium-ace.mjs";
import { NOW, daysAgo, order, patient, request } from "./builders.mjs";

/** A potassium result, in mmol/L, a number of days before NOW. */
const potassium = (days, value) => ({
  resourceType: "Observation", id: `k-${days}-${value}`, status: "final", subject: { reference: "Patient/p1" },
  code: { coding: [{ system: "http://loinc.org", code: "2823-3" }] }, effectiveDateTime: daysAgo(days),
  valueQuantity: { value, unit: "mmol/L", system: "http://unitsofmeasure.org", code: "mmol/L" },
});

const signCards = async (draftOrders, ...resources) => {
  const req = request("order-sign", { draftOrders });
  const all = [patient(), ...resources, ...potassiumAce.contextResources(req)];
  return (await potassiumAce.handle(req, { resources: all, now: NOW })).cards;
};
const lisinopril = () => ({ ...order("lisinopril", { status: "draft" }), id: "draft-1" });

test("potassium-ace: potassium 5.6 with lisinopril being signed gives a warning", async () => {
  const cards = await signCards([lisinopril()], potassium(10, 5.6));
  assert.equal(cards.length, 1);
  assert.equal(cards[0].indicator, "warning");
  assert.equal(cards[0].summary, "Caution with lisinopril 10 MG Oral Tablet: latest potassium is 5.6 mmol/L, above 5.5");
  assert.deepEqual(cards[0].suggestions[0].actions.map((a) => a.resourceId), ["MedicationRequest/draft-1"]);
});

test("potassium-ace: 5.5 is not above 5.5", async () => {
  assert.equal((await signCards([lisinopril()], potassium(10, 5.5))).length, 0);
});

test("potassium-ace: a result older than three months does not count", async () => {
  assert.equal((await signCards([lisinopril()], potassium(100, 6.2))).length, 0);
});

test("potassium-ace: no lisinopril among the drafts, no card", async () => {
  assert.equal((await signCards([{ ...order("amlodipine", { status: "draft" }), id: "draft-1" }], potassium(10, 6.2))).length, 0);
});

test("potassium-ace: discovery lists the new service", async (t) => {
  const port = 3392;
  const server = spawn(process.execPath, [join(dirname(fileURLToPath(import.meta.url)), "..", "server.mjs")],
    { env: { ...process.env, PORT: String(port), REQUIRE_AUTH: "false" }, stdio: "ignore" });
  t.after(() => server.kill());
  let discovery;
  for (let i = 0; i < 150 && !discovery; i++) {
    try { discovery = await (await fetch(`http://localhost:${port}/cds-services`)).json(); } catch { await new Promise((r) => setTimeout(r, 100)); }
  }
  assert.deepEqual(discovery.services.map((s) => s.id), ["bp-follow-up", "nsaid-kidney", "potassium-ace"]);
});

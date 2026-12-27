// Medicines named by reference, and draft orders without ids: the rule must see every
// medicine it is given, or the service must say that it could not check one. Never silence.
import { after, test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as bpFollowUp from "../services/bp-follow-up.mjs";
import * as nsaidKidney from "../services/nsaid-kidney.mjs";
import { gather } from "../data.mjs";
import { run } from "../logic.mjs";
import { MEDICINES, NOW, bp, bundle, egfr, order, patient, request } from "./builders.mjs";

const RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm";
const APP = "http://localhost:8000/launch";
const TOKEN = { access_token: "abc", token_type: "Bearer", expires_in: 300, scope: "patient/*.read", subject: "cds" };

/** A draft order that names its medicine only by a reference to a Medication. */
function draftByReference(name, reference, { id } = {}) {
  const { medicationCodeableConcept, id: madeUp, ...rest } = order(name, { status: "draft" });
  return { ...rest, id: id ?? madeUp, medicationReference: { reference } };
}

const medicationResource = (name, mid) =>
  ({ resourceType: "Medication", id: mid, code: { coding: [{ system: RXNORM, code: MEDICINES[name][0], display: MEDICINES[name][1] }] } });

/** A FHIR server on a free port. medications: id -> Medication, or a status code to answer with. */
async function fhirServer(medications = {}) {
  const seen = [];
  const server = createServer((req, res) => {
    seen.push({ url: req.url, auth: req.headers.authorization });
    res.setHeader("Content-Type", "application/fhir+json");
    const m = /^\/fhir\/Medication\/([^/?]+)$/.exec(req.url);
    const answer = m && medications[m[1]];
    if (typeof answer === "number") { res.statusCode = answer; return res.end("{}"); }
    if (answer) return res.end(JSON.stringify(answer));
    res.statusCode = 404; res.end("{}");
  });
  await new Promise((resolve) => server.listen(0, resolve));
  return { url: `http://localhost:${server.address().port}/fhir`, seen, close: () => server.close() };
}

const signRequest = (draftOrders, extra = {}) =>
  request("order-sign", { draftOrders, prefetch: { patient: patient(), egfr: bundle(egfr(30, 24)) }, ...extra });

async function sign(req) {
  const { resources } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  return nsaidKidney.handle(req, { resources, now: NOW });
}

test("a draft naming a Medication on the FHIR server: the service reads it, with the token, and the NSAID card appears", async (t) => {
  const fhir = await fhirServer({ "naproxen-500": medicationResource("naproxen", "naproxen-500") });
  t.after(fhir.close);
  const req = signRequest([draftByReference("naproxen", "Medication/naproxen-500")], { fhirServer: fhir.url, fhirAuthorization: TOKEN });
  const response = await sign(req);
  assert.equal(response.cards.length, 1);
  assert.equal(response.cards[0].indicator, "critical");
  assert.match(response.cards[0].summary, /naproxen 500 MG Oral Tablet/);
  assert.deepEqual(fhir.seen, [{ url: "/fhir/Medication/naproxen-500", auth: "Bearer abc" }]);
});

test("the same Medication as an absolute URL on the FHIR server is read too", async (t) => {
  const fhir = await fhirServer({ "naproxen-500": medicationResource("naproxen", "naproxen-500") });
  t.after(fhir.close);
  const req = signRequest([draftByReference("naproxen", `${fhir.url}/Medication/naproxen-500`)], { fhirServer: fhir.url, fhirAuthorization: TOKEN });
  assert.equal((await sign(req)).cards[0].indicator, "critical");
});

test("a reference to another server is not read, and the token is not sent there", async (t) => {
  const fhir = await fhirServer();
  const other = await fhirServer({ "naproxen-500": medicationResource("naproxen", "naproxen-500") });
  t.after(() => { fhir.close(); other.close(); });
  // localhost and 127.0.0.1 are different origins, as in the next-link test.
  const elsewhere = other.url.replace("localhost", "127.0.0.1");
  const req = signRequest([draftByReference("naproxen", `${elsewhere}/Medication/naproxen-500`)], { fhirServer: fhir.url, fhirAuthorization: TOKEN });
  const { unresolved } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  assert.deepEqual(other.seen, []);
  assert.deepEqual(fhir.seen, []);
  assert.equal(unresolved.length, 1);
  assert.match(unresolved[0].problem, /not on the FHIR server/);
});

test("references the service cannot follow are reported, never dropped", async (t) => {
  const fhir = await fhirServer({ "no-code": { resourceType: "Medication", id: "no-code" } });
  t.after(fhir.close);
  const drafts = [
    draftByReference("naproxen", "Medication/../Patient/p1"),     // not a plain read of one Medication
    draftByReference("naproxen", "#missing"),                     // no such contained Medication
    draftByReference("naproxen", "Medication/no-code"),           // a Medication with no code
  ];
  const req = signRequest(drafts, { fhirServer: fhir.url });
  const { unresolved } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  assert.deepEqual(unresolved.map((u) => u.reference), ["Medication/../Patient/p1", "#missing", "Medication/no-code"]);
  assert.deepEqual(fhir.seen.map((s) => s.url), ["/fhir/Medication/no-code"]);
  // With no FHIR server to ask, a reference cannot be read either.
  const offline = signRequest([draftByReference("naproxen", "Medication/naproxen-500")]);
  const result = await gather(nsaidKidney.definition.prefetch, offline, nsaidKidney.contextResources(offline));
  assert.match(result.unresolved[0].problem, /no FHIR server/);
});

test("Fay's shape: an included Medication is used and nothing is read; without it and with no FHIR server, it is reported", async (t) => {
  const fhir = await fhirServer();
  t.after(fhir.close);
  const lisinopril = { ...order("lisinopril"), medicationCodeableConcept: undefined, medicationReference: { reference: "Medication/lis-10" } };
  const readings = bundle(bp(50, 150, 95), bp(12, 144, 92));
  const withInclude = request("patient-view", { fhirServer: fhir.url, prefetch: {
    patient: patient(), bloodPressure: readings, medications: bundle(lisinopril, medicationResource("lisinopril", "lis-10")),
  } });
  const included = await gather(bpFollowUp.definition.prefetch, withInclude);
  assert.deepEqual([included.unresolved, fhir.seen], [[], []]);
  // The Medication's code is in the order now, and the Medication itself is not passed to the rules,
  // so the CQL engine has no reference to try to follow (and prints nothing about one).
  assert.ok(!included.resources.some((r) => r.resourceType === "Medication"));
  const errors = [];
  const consoleError = console.error;
  console.error = (...args) => errors.push(args.join(" "));
  try {
    assert.equal((await bpFollowUp.handle(withInclude, { resources: included.resources, now: NOW, appLaunchUrl: APP })).cards.length, 0);
  } finally {
    console.error = consoleError;
  }
  assert.deepEqual(errors, []);

  const without = request("patient-view", { prefetch: { patient: patient(), bloodPressure: readings, medications: bundle(lisinopril) } });
  const missing = await gather(bpFollowUp.definition.prefetch, without);
  assert.deepEqual(missing.unresolved.map((u) => u.reference), ["Medication/lis-10"]);
  // The rule wrongly sees no treatment; the server adds the info card beside its card.
  assert.equal((await bpFollowUp.handle(without, { resources: missing.resources, now: NOW, appLaunchUrl: APP })).cards.length, 1);
});

test("what the rule sees for a medicine by reference, on its own (translator 5.9.0) and after gather()", async () => {
  // Translator 5.9.0 writes [MedicationRequest: "Antihypertensives"] as a union: orders coded inline,
  // and orders whose reference, after its last "/", is the id of a Medication in the data whose code
  // is in the value set. These pin what that union does and does not match, and what gather() adds.
  const readings = [patient(), bp(50, 150, 95), bp(12, 144, 92)];
  const lisinopril = medicationResource("lisinopril", "lis-10");
  const byRef = (reference, extra = {}) =>
    ({ ...order("lisinopril"), id: "fay-order", medicationCodeableConcept: undefined, medicationReference: { reference }, ...extra });
  const seen = async (resources) =>
    (await run(bpFollowUp.LIBRARY, resources, { now: NOW }))["Active antihypertensive orders"].map((m) => m.id);
  const shapes = {
    relative: [byRef("Medication/lis-10"), lisinopril],
    contained: [byRef("#m1", { contained: [{ ...lisinopril, id: "m1" }] })],
    versioned: [byRef("Medication/lis-10/_history/1"), lisinopril],
    missing: [byRef("Medication/lis-10")],
    otherServer: [byRef("http://other.example/fhir/Medication/lis-10"), lisinopril],
  };
  // On its own: the union matches a reference to a Medication in the data by id, even a full URL on
  // another server (another server's medicine), and misses contained, versioned and missing ones.
  const alone = {};
  for (const [name, rs] of Object.entries(shapes)) alone[name] = await seen([...readings, ...rs]);
  assert.deepEqual(alone, { relative: ["fay-order"], contained: [], versioned: [], missing: [], otherServer: ["fay-order"] });
  // After gather() (no FHIR server to read from): a contained Medication is found and its code copied
  // in; the others the rule cannot see are reported, and the other server's medicine is not taken
  // for this one's.
  const gathered = {};
  for (const [name, rs] of Object.entries(shapes)) {
    const { resources, unresolved } = await gather(bpFollowUp.definition.prefetch, request("patient-view", {
      prefetch: { patient: patient(), bloodPressure: bundle(...readings.slice(1)), medications: bundle(...rs) },
    }));
    gathered[name] = { seen: await seen(resources), reported: unresolved.length };
  }
  assert.deepEqual(gathered, {
    relative: { seen: ["fay-order"], reported: 0 },
    contained: { seen: ["fay-order"], reported: 0 },
    versioned: { seen: [], reported: 1 },
    missing: { seen: [], reported: 1 },
    otherServer: { seen: [], reported: 1 },
  });
});

test("a full URL on another server is not matched with a Medication of the same id from this one", async (t) => {
  const fhir = await fhirServer();
  t.after(fhir.close);
  // The prefetch brings Medication/m1 from the client's server; the draft names m1 on another server.
  const draft = draftByReference("naproxen", "http://other.example/fhir/Medication/m1");
  const req = signRequest([draft], { fhirServer: fhir.url });
  req.prefetch.egfr = bundle(egfr(30, 24), medicationResource("naproxen", "m1"));
  const { unresolved } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  assert.deepEqual(unresolved.map((u) => u.reference), ["http://other.example/fhir/Medication/m1"]);
  assert.match(unresolved[0].problem, /not on the FHIR server/);
  // The same id as a full URL on the client's server is the one in the data: matched, not read.
  const local = signRequest([draftByReference("naproxen", `${fhir.url}/Medication/m1`)], { fhirServer: fhir.url });
  local.prefetch.egfr = bundle(egfr(30, 24), medicationResource("naproxen", "m1"));
  assert.equal((await sign(local)).cards[0].indicator, "critical");
  assert.deepEqual(fhir.seen, []);
});

test("at most 20 Medications are read for one call; the rest are reported, not read", async (t) => {
  const medications = Object.fromEntries(Array.from({ length: 25 }, (_, i) => [`m${i}`, medicationResource("amlodipine", `m${i}`)]));
  const fhir = await fhirServer(medications);
  t.after(fhir.close);
  const drafts = Object.keys(medications).map((mid) => draftByReference("amlodipine", `Medication/${mid}`));
  const req = signRequest(drafts, { fhirServer: fhir.url });
  const { unresolved } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  assert.equal(fhir.seen.length, 20);
  assert.equal(unresolved.length, 5);
  assert.match(unresolved[0].problem, /more than 20 Medications/);
});

test("a Medication whose code has text but no coding is reported, not taken as checked", async (t) => {
  const textOnly = { resourceType: "Medication", id: "text-only", code: { text: "naproxen 500 mg tablets" } };
  const fhir = await fhirServer({ "text-only": textOnly, empty: { resourceType: "Medication", id: "empty", code: {} } });
  t.after(fhir.close);
  const contained = { ...draftByReference("naproxen", "#m1"), contained: [{ ...textOnly, id: "m1" }] };
  const drafts = [draftByReference("naproxen", "Medication/text-only"), draftByReference("naproxen", "Medication/empty"), contained];
  const req = signRequest(drafts, { fhirServer: fhir.url });
  const { unresolved } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  assert.deepEqual(unresolved.map((u) => [u.reference, u.problem]), [
    ["Medication/text-only", "the Medication's code has no coding"],
    ["Medication/empty", "the Medication's code has no coding"],
    ["#m1", "the Medication's code has no coding"],
  ]);
});

test("two resources without ids are both kept: one never replaces the other", async () => {
  const naproxen = { ...order("naproxen", { status: "draft" }), id: undefined };
  const amlodipine = { ...order("amlodipine", { status: "draft" }), id: undefined };
  const req = signRequest([naproxen, amlodipine]);
  const { resources } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  assert.equal(resources.filter((r) => r.resourceType === "MedicationRequest").length, 2);
});

// The rest go through the real server, as a client would, to see the status, the cards and the log.
async function freePort() {
  const probe = createServer();
  await new Promise((resolve) => probe.listen(0, resolve));
  const { port } = probe.address();
  await new Promise((resolve) => probe.close(resolve));
  return port;
}

/** One service for the tests below, started now so that it loads while the tests above run. */
let child;
after(() => child?.kill());
const service = (async () => {
  const port = await freePort();
  const log = [];
  child = spawn(process.execPath, [join(dirname(fileURLToPath(import.meta.url)), "..", "server.mjs")], {
    env: { ...process.env, PORT: String(port), REQUIRE_AUTH: "false", FEEDBACK_LOG: "/dev/null" },
    stdio: ["ignore", "pipe", "inherit"],
  });
  child.stdout.on("data", (chunk) => log.push(...String(chunk).split("\n").filter(Boolean)));
  const base = `http://localhost:${port}`;
  for (let i = 0; i < 150; i++) {
    try { await fetch(`${base}/cds-services`); break; } catch { await new Promise((r) => setTimeout(r, 100)); }
  }
  const post = async (body) => {
    const response = await fetch(`${base}/cds-services/nsaid-kidney`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    return { status: response.status, body: await response.json() };
  };
  return { post, log };
})();

test("through the server: a Medication read that fails gives an info card and a log line, not silence", async (t) => {
  const fhir = await fhirServer({ "naproxen-500": 500 });
  t.after(fhir.close);
  const { post, log } = await service;
  const draft = draftByReference("naproxen", "Medication/naproxen-500", { id: "draft-1" });
  const { status, body } = await post(signRequest([draft], { fhirServer: fhir.url }));
  assert.equal(status, 200);
  assert.equal(body.cards.length, 1);
  assert.equal(body.cards[0].indicator, "info");
  assert.match(body.cards[0].summary, /could not check one medicine/);
  assert.match(body.cards[0].detail, /Medication\/naproxen-500/);
  await new Promise((r) => setTimeout(r, 100));   // let the log line arrive
  assert.ok(log.some((l) => /could not check "MedicationRequest\/draft-1" \("Medication\/naproxen-500"\): FHIR server answered 500/.test(l)), log.join("\n"));
});

test("through the server: a reference or id with line breaks cannot forge a log line", async (t) => {
  const fhir = await fhirServer();
  t.after(fhir.close);
  const { post, log } = await service;
  const forged = "nsaid-kidney hookInstance=FORGED cards=0 fetched=[] 1ms";
  const draft = draftByReference("naproxen", `Medication/x\n${forged}`, { id: `draft-9\r\n${forged}` });
  const { status, body } = await post(signRequest([draft], { fhirServer: fhir.url }));
  assert.equal(status, 200);
  assert.deepEqual(body.cards.map((c) => c.indicator), ["info"]);
  await new Promise((r) => setTimeout(r, 100));   // let the log line arrive
  assert.ok(!log.some((l) => l.startsWith("nsaid-kidney hookInstance=FORGED")), log.join("\n"));
  // Each value is written as a JSON string, its line breaks escaped, on the one line.
  assert.ok(log.some((l) => l.includes(`could not check "MedicationRequest/draft-9\\r\\n${forged}" ("Medication/x\\n${forged}")`)), log.join("\n"));
});

test("through the server: a reference to another server gives an info card, and that server is never called", async (t) => {
  const fhir = await fhirServer();
  const other = await fhirServer({ "naproxen-500": medicationResource("naproxen", "naproxen-500") });
  t.after(() => { fhir.close(); other.close(); });
  const { post } = await service;
  const elsewhere = other.url.replace("localhost", "127.0.0.1");
  const draft = draftByReference("naproxen", `${elsewhere}/Medication/naproxen-500`, { id: "draft-1" });
  const { status, body } = await post(signRequest([draft], { fhirServer: fhir.url, fhirAuthorization: TOKEN }));
  assert.equal(status, 200);
  assert.deepEqual(body.cards.map((c) => c.indicator), ["info"]);
  assert.deepEqual(other.seen, []);
});

test("through the server: draft orders without ids, or with the same id, are refused", async (t) => {
  const { post } = await service;
  const naproxen = { ...order("naproxen", { status: "draft" }), id: undefined };
  const amlodipine = { ...order("amlodipine", { status: "draft" }), id: undefined };
  const noIds = await post(signRequest([naproxen, amlodipine]));
  assert.equal(noIds.status, 400);
  assert.match(noIds.body.issue[0].diagnostics, /draftOrders entry 1 has no id/);
  const twice = await post(signRequest([{ ...naproxen, id: "draft-1" }, { ...amlodipine, id: "draft-1" }]));
  assert.equal(twice.status, 400);
  assert.match(twice.body.issue[0].diagnostics, /MedicationRequest\/draft-1 twice/);
});

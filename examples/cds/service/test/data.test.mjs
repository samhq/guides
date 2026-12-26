// Prefetch tokens, and filling gaps from the client's FHIR server.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { DataMissing, gather, onServer, render } from "../data.mjs";
import { bundle, bp, patient } from "./builders.mjs";

test("render fills context tokens and user tokens", () => {
  const context = { userId: "Practitioner/dr-1", patientId: "p 1", encounterId: "e1" };
  assert.equal(render("Patient/{{context.patientId}}", context), "Patient/p%201");
  assert.equal(render("Encounter/{{context.encounterId}}", context), "Encounter/e1");
  assert.equal(render("Practitioner/{{userPractitionerId}}", context), "Practitioner/dr-1");
});

test("render refuses tokens it cannot fill", () => {
  const context = { userId: "PractitionerRole/r1", patientId: "p1", draftOrders: { resourceType: "Bundle" } };
  assert.throws(() => render("Practitioner/{{userPractitionerId}}", context), DataMissing);
  assert.throws(() => render("{{context.draftOrders}}", context), DataMissing);   // not a simple value
  assert.throws(() => render("{{context.encounterId}}", context), DataMissing);   // not in this call
  assert.equal(render("PractitionerRole/{{userPractitionerRoleId}}", context), "PractitionerRole/r1");
});

const templates = { patient: "Patient/{{context.patientId}}", bp: "Observation?subject=Patient/{{context.patientId}}&code=http://loinc.org|85354-9&status=final" };
const context = { userId: "Practitioner/dr", patientId: "p1" };

test("gather uses the prefetch when the client sent it all", async () => {
  const reading = bp(10, 150, 95);
  const { resources, fetched } = await gather(templates, { context, prefetch: { patient: patient(), bp: bundle(reading) } });
  assert.deepEqual(fetched, []);
  assert.deepEqual(resources.map((r) => r.resourceType), ["Patient", "Observation"]);
});

test("gather fetches what is missing, with the client's token, and follows next links", async () => {
  const seen = [];
  const server = createServer((req, res) => {
    seen.push({ url: req.url, auth: req.headers.authorization });
    res.setHeader("Content-Type", "application/fhir+json");
    // safety-ok: the stand-in server matching a path, not a search
    if (req.url.startsWith("/fhir/Observation?")) {
      const next = { relation: "next", url: `http://localhost:${server.address().port}/fhir/page2` };
      return res.end(JSON.stringify({ ...bundle(bp(40, 150, 95)), link: [next] }));
    }
    if (req.url === "/fhir/page2") return res.end(JSON.stringify(bundle(bp(10, 150, 95))));
    res.statusCode = 404; res.end("{}");
  });
  await new Promise((resolve) => server.listen(0, resolve));
  try {
    const fhirServer = `http://localhost:${server.address().port}/fhir`;
    const { resources, fetched } = await gather(templates, {
      context, fhirServer,
      fhirAuthorization: { access_token: "abc", token_type: "Bearer", expires_in: 300, scope: "patient/*.read", subject: "cds" },
      prefetch: { patient: patient() },   // no bp key: the client did not fill it
    });
    assert.deepEqual(fetched, ["bp"]);
    assert.equal(resources.filter((r) => r.resourceType === "Observation").length, 2);
    assert.equal(seen[0].url, "/fhir/Observation?subject=Patient/p1&code=http://loinc.org%7C85354-9&status=final");
    assert.ok(seen.every((s) => s.auth === "Bearer abc"));
  } finally {
    server.close();
  }
});

test("a next link to another server is refused, and the token is not sent there", async () => {
  const elsewhere = [];
  const other = createServer((req, res) => { elsewhere.push(req.headers.authorization); res.end("{}"); });
  await new Promise((resolve) => other.listen(0, resolve));
  const server = createServer((req, res) => {
    res.setHeader("Content-Type", "application/fhir+json");
    const next = { relation: "next", url: `http://127.0.0.1:${other.address().port}/fhir/page2` };
    res.end(JSON.stringify({ ...bundle(bp(40, 150, 95)), link: [next] }));
  });
  await new Promise((resolve) => server.listen(0, resolve));
  try {
    const request = {
      context, fhirServer: `http://localhost:${server.address().port}/fhir`,
      fhirAuthorization: { access_token: "abc", token_type: "Bearer", expires_in: 300, scope: "patient/*.read", subject: "cds" },
      prefetch: { patient: patient() },
    };
    await assert.rejects(gather(templates, request), DataMissing);
    assert.deepEqual(elsewhere, []);   // the other server was never called
  } finally {
    server.close(); other.close();
  }
});

test("a redirect from the FHIR server is not followed: the other server is never called", async () => {
  const elsewhere = [];
  const other = createServer((req, res) => { elsewhere.push(req.url); res.end(JSON.stringify(bundle(bp(10, 150, 95)))); });
  await new Promise((resolve) => other.listen(0, resolve));
  const server = createServer((req, res) => {
    res.writeHead(302, { Location: `http://127.0.0.1:${other.address().port}${req.url}` });
    res.end();
  });
  await new Promise((resolve) => server.listen(0, resolve));
  try {
    const request = { context, fhirServer: `http://localhost:${server.address().port}/fhir`, prefetch: { patient: patient() } };
    await assert.rejects(gather(templates, request), (e) => e instanceof DataMissing && /redirect, not followed/.test(e.message));
    assert.deepEqual(elsewhere, []);
  } finally {
    server.close(); other.close();
  }
});

test("null entries in a prefetch Bundle are skipped, not a crash", async () => {
  const reading = bp(10, 150, 95);
  const sent = { resourceType: "Bundle", type: "searchset", entry: [null, { resource: null }, { resource: reading }] };
  const { resources } = await gather(templates, { context, prefetch: { patient: patient(), bp: sent } });
  assert.deepEqual(resources.map((r) => r.resourceType), ["Patient", "Observation"]);
});

test("onServer accepts only URLs under the FHIR server's base", () => {
  const base = "https://ehr.example/fhir";
  // safety-ok: URLs for the origin check, not searches
  assert.ok(onServer("https://ehr.example/fhir/Observation?page=2", base));
  assert.ok(onServer("https://ehr.example/fhir?_getpages=abc", base));
  assert.ok(!onServer("https://ehr.example/fhirx/Observation", base));       // a different path
  assert.ok(!onServer("http://ehr.example/fhir/Observation", base));         // a different scheme
  assert.ok(!onServer("https://ehr.example:8443/fhir/Observation", base));   // a different port
  assert.ok(!onServer("https://evil.example/fhir/Observation", base));       // a different host
  assert.ok(!onServer("not a url", base));
});

test("null means the client found no data: nothing is fetched", async () => {
  const { resources, fetched } = await gather(templates, { context, prefetch: { patient: patient(), bp: null } });
  assert.deepEqual(fetched, []);
  assert.deepEqual(resources.map((r) => r.resourceType), ["Patient"]);
});

test("an OperationOutcome means the client's query failed: the service fetches it", async () => {
  const failed = { resourceType: "OperationOutcome", issue: [{ severity: "error", code: "timeout" }] };
  await assert.rejects(gather(templates, { context, prefetch: { patient: patient(), bp: failed } }), /No prefetch for "bp"/);
});

test("OperationOutcomes inside a search Bundle are not treated as data", async () => {
  const warning = { resourceType: "OperationOutcome", issue: [{ severity: "warning", code: "processing" }] };
  const { resources } = await gather(templates, { context, prefetch: { patient: patient(), bp: bundle(bp(10, 150, 95), warning) } });
  assert.deepEqual(resources.map((r) => r.resourceType), ["Patient", "Observation"]);
});

test("gather fails with DataMissing when there is neither prefetch nor a FHIR server", async () => {
  await assert.rejects(gather(templates, { context, prefetch: { patient: patient() } }), DataMissing);
});

test("a resource that two templates return is kept once", async () => {
  const p = patient();
  const { resources } = await gather(templates, { context, prefetch: { patient: p, bp: bundle(p) } });
  assert.equal(resources.length, 1);
});

test("rules: a call with no Patient resource is reported as missing data, not a crash", async () => {
  const { run } = await import("../logic.mjs");
  const { DataMissing } = await import("../data.mjs");
  await assert.rejects(run("BloodPressureFollowUp", []), (e) => e instanceof DataMissing && /No Patient/.test(e.message));
});

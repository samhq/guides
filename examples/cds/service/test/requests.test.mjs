// Requests the service must refuse, or log safely: each through the real server, as a client sends them.
import { after, test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { connect } from "node:net";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { bp, bundle, egfr, order, patient, request } from "./builders.mjs";

async function freePort() {
  const probe = createServer();
  await new Promise((resolve) => probe.listen(0, resolve));
  const { port } = probe.address();
  await new Promise((resolve) => probe.close(resolve));
  return port;
}

/** One service for every test here. It accepts calls with no token, and checks any token it is sent. */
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
  const post = async (path, body, headers = {}) => {
    const response = await fetch(`${base}/cds-services/${path}`, {
      method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body),
    });
    return { status: response.status, body: await response.json() };
  };
  const settle = () => new Promise((r) => setTimeout(r, 100));   // let the log lines arrive
  /** Send a raw request line, as no fetch() would, and return the status line (or "" if closed). */
  const raw = (line) => new Promise((resolve) => {
    let answer = "";
    const socket = connect(port, "localhost", () => socket.write(`${line}\r\nHost: localhost\r\nConnection: close\r\n\r\n`));
    socket.on("data", (chunk) => { answer += chunk; });
    socket.on("close", () => resolve(answer.split("\r\n")[0]));
    socket.on("error", () => resolve(""));
  });
  return { post, log, settle, raw, base };
})();

const signRequest = (extra = {}) => request("order-sign", {
  draftOrders: [{ ...order("naproxen", { status: "draft" }), id: "draft-1" }],
  prefetch: { patient: patient(), egfr: bundle(egfr(30, 24)) }, ...extra,
});
const viewRequest = (extra = {}) => request("patient-view", {
  prefetch: { patient: patient(), bloodPressure: bundle(bp(40, 152, 94), bp(10, 148, 91)), medications: bundle() }, ...extra,
});
const b64 = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");

test("draftOrders that is not a Bundle is refused, never read as no drafts at all", async () => {
  const { post } = await service;
  for (const draftOrders of ["naproxen", null, [], { entry: [] }, { resourceType: "Bundle", entry: "naproxen" }]) {
    const req = signRequest();
    req.context.draftOrders = draftOrders;
    const { status, body } = await post("nsaid-kidney", req);
    assert.equal(status, 400, JSON.stringify(draftOrders));
    assert.match(body.issue[0].diagnostics, /draftOrders must be a Bundle/);
  }
});

test("a fhirServer that is not an http or https URL is refused with 400, not a crash", async () => {
  const { post } = await service;
  for (const fhirServer of [42, "not a url", "file:///etc/passwd", null]) {
    // The prefetch is complete, so the service would not need to read from it at all.
    const { status, body } = await post("nsaid-kidney", signRequest({ fhirServer }));
    assert.equal(status, 400, JSON.stringify(fhirServer));
    assert.match(body.issue[0].diagnostics, /fhirServer must be an http or https URL/);
  }
});

test("a hookInstance that is not a string is refused; one that is not a UUID cannot forge a log line", async () => {
  const { post, log, settle } = await service;
  assert.equal((await post("nsaid-kidney", signRequest({ hookInstance: 42 }))).status, 400);
  const forged = "nsaid-kidney hookInstance=FORGED cards=0 fetched=[] 1ms";
  const { status } = await post("nsaid-kidney", signRequest({ hookInstance: `x\n${forged}` }));
  assert.equal(status, 200);
  await settle();
  assert.ok(!log.some((l) => l.startsWith("nsaid-kidney hookInstance=FORGED")), log.join("\n"));
  assert.ok(log.some((l) => l.startsWith(`nsaid-kidney hookInstance="x\\n${forged}" cards=1`)), log.join("\n"));
  // A UUID, as the specification says it is, is logged as it is.
  await post("nsaid-kidney", signRequest());
  await settle();
  assert.ok(log.some((l) => l.startsWith("nsaid-kidney hookInstance=11111111-2222-3333-4444-555555555555 cards=1")), log.join("\n"));
});

test("a refused token gets a short 401; the reason is only in the log, on one line", async () => {
  const { post, log, settle } = await service;
  const bad = `Bearer ${b64({ alg: "XX\n401 /cds-services/bp-follow-up: FORGED", typ: "JWT", kid: "k" })}.${b64({ iss: "x" })}.c2ln`;
  const { status, body } = await post("bp-follow-up", viewRequest(), { Authorization: bad });
  assert.equal(status, 401);
  assert.equal(body.issue[0].diagnostics, "Missing or invalid token");
  await settle();
  assert.ok(!log.some((l) => l.includes(": FORGED") && !l.includes("\\u000a")), log.join("\n"));
  assert.ok(log.some((l) => l === "401 /cds-services/bp-follow-up: Algorithm XX\\u000a401 /cds-services/bp-follow-up: FORGED is not accepted"), log.join("\n"));
});

test("an override reason must be one of the card's: the same code, from the same code system", async () => {
  const { post } = await service;
  const { body } = await post("bp-follow-up", viewRequest());
  const [card] = body.cards;
  const offered = card.overrideReasons[0];
  const feedback = (reason) => post("bp-follow-up/feedback", { feedback: [{
    card: card.uuid, outcome: "overridden", outcomeTimestamp: "2026-12-18T09:00:00Z", overrideReason: { reason },
  }] });
  const wrongSystem = await feedback({ ...offered, system: "http://example.org/other-reasons" });
  assert.equal(wrongSystem.status, 400);
  assert.match(wrongSystem.body.issue[0].diagnostics, /Unknown override reason/);
  assert.equal((await feedback({ system: offered.system })).status, 400);   // no code at all
  assert.equal((await feedback(offered)).status, 200);
});

test("a request path no URL can be made from answers 400, and the service keeps running", async () => {
  const { raw, base } = await service;
  assert.equal(await raw("GET // HTTP/1.1"), "HTTP/1.1 400 Bad Request");
  assert.match(await raw("POST //cds-services/x HTTP/1.1"), /^HTTP\/1\.1 4\d\d /);   // read as host "cds-services": refused, not a crash
  assert.equal((await fetch(`${base}/cds-services`)).status, 200);
});

test("a body that is not a JSON object, or a feedback item that is not one, is refused with 400", async () => {
  const { post } = await service;
  for (const body of [null, [], "text", 42]) assert.equal((await post("bp-follow-up", body)).status, 400, JSON.stringify(body));
  assert.equal((await post("bp-follow-up/feedback", { feedback: [null] })).status, 400);
});

test("U+2028, U+2029, U+0085 and other C1 controls cannot start a log line either", async () => {
  const { post, log, settle } = await service;
  for (const sep of ["\u2028", "\u2029", "\u0085", "\u009b"]) {
    const forged = `nsaid-kidney hookInstance=FORGED${sep.charCodeAt(0)} cards=0 fetched=[] 1ms`;
    const { status } = await post("nsaid-kidney", signRequest({ hookInstance: `x${sep}${forged}` }));
    assert.equal(status, 200);
  }
  await settle();
  // Split the way Python's splitlines() and other Unicode-aware readers do.
  const lines = log.join("\n").split(/\r\n|[\n\r\v\f\u001c-\u001e\u0085\u2028\u2029]/);
  assert.ok(!lines.some((l) => l.startsWith("nsaid-kidney hookInstance=FORGED")), lines.join("\n"));
  assert.ok(log.some((l) => l.includes('hookInstance="x\\u2028nsaid-kidney hookInstance=FORGED8232')), log.join("\n"));
  assert.ok(log.some((l) => l.includes('hookInstance="x\\u0085nsaid-kidney hookInstance=FORGED133')), log.join("\n"));
});

test("outcomeTimestamp must be a date and time in UTC; anything else is refused, not stored", async () => {
  const { post } = await service;
  const { body } = await post("bp-follow-up", viewRequest());
  const [card] = body.cards;
  const feedback = (outcomeTimestamp) => post("bp-follow-up/feedback", { feedback: [{
    card: card.uuid, outcome: "overridden", outcomeTimestamp,
  }] });
  for (const bad of [{ patient: "Chen Wei, eGFR 24" }, "yesterday", "2026-12-18", "2026-12-18T09:00:00+06:00", "2026-13-45T09:00:00Z", 1798000000]) {
    assert.equal((await feedback(bad)).status, 400, JSON.stringify(bad));
  }
  assert.equal((await feedback("2026-12-18T09:00:00Z")).status, 200);
  assert.equal((await feedback("2026-12-18T09:00:00+00:00")).status, 200);
});

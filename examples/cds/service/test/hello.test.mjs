// Part 3's hello service answers discovery and one call, exactly as the page shows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const PORT = 3391;
const base = `http://localhost:${PORT}`;

test("hello: discovery and one card", async (t) => {
  const server = spawn(process.execPath, [join(dirname(fileURLToPath(import.meta.url)), "..", "hello.mjs")],
    { env: { ...process.env, PORT: String(PORT) }, stdio: "ignore" });
  t.after(() => server.kill());
  for (let i = 0; i < 50; i++) {
    try { await fetch(`${base}/cds-services`); break; } catch { await new Promise((r) => setTimeout(r, 100)); }
  }
  const discovery = await (await fetch(`${base}/cds-services`)).json();
  assert.deepEqual(discovery.services.map((s) => [s.hook, s.id]), [["patient-view", "hello"]]);

  const response = await fetch(`${base}/cds-services/hello`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ hook: "patient-view", hookInstance: "d1577c69-dfbe-44ad-ba6d-3e05e953b2ea",
      context: { userId: "Practitioner/example", patientId: "cds-amina" } }),
  });
  assert.equal(response.status, 200);
  const { cards } = await response.json();
  assert.equal(cards[0].summary, "Hello! You opened the chart of patient cds-amina.");
  assert.equal(cards[0].indicator, "info");
});

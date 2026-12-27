// Checks Lab D: starts app.mjs, plays the browser through standalone launches against the
// SMART launcher (which skips its login page in this mode), and checks what the app shows.
//   node run.mjs [launcher URL, default http://localhost:9000]
import { spawn } from "node:child_process";
import { setTimeout as sleep } from "node:timers/promises";

const LAUNCHER = (process.argv[2] || "http://localhost:9000").replace(/\/$/, "");
const APP = "http://localhost:8001";
let failures = 0;
const check = (name, ok, detail = "") => { failures += ok ? 0 : 1; console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

// The launcher's own encoding of a patient standalone launch that skips login and consent.
const sim = (patient) => Buffer.from(JSON.stringify([3, patient, "", "", 1, 1, 0, "", "", "", "", "", "", "", 0, 1, ""])).toString("base64url");

// A browser: follow redirects one at a time, keeping cookies per host.
async function browse(start) {
  const cookies = {};
  let url = start, response;
  for (let i = 0; i < 10; i++) {
    const host = new URL(url).host;
    response = await fetch(url, { redirect: "manual", headers: cookies[host] ? { cookie: cookies[host] } : {} });
    const set = response.headers.get("set-cookie");
    if (set) cookies[host] = set.split(";")[0];
    const location = response.headers.get("location");
    if (![301, 302, 303, 307].includes(response.status) || !location) break;
    url = new URL(location, url).href;
  }
  return { status: response.status, text: await response.text() };
}

const app = spawn(process.execPath, ["app.mjs"], { stdio: ["ignore", "inherit", "inherit"] });
try {
  for (let i = 0; i < 50; i++) { try { await fetch(APP); break; } catch { await sleep(100); } }
  for (const [patient, name, count] of [["smart-grace", "Grace Okafor", 3], ["smart-tomas", "Tomás Rivera", 2]]) {
    const iss = `${LAUNCHER}/v/r4/sim/${sim(patient)}/fhir`;
    const page = await browse(`${APP}/launch?iss=${encodeURIComponent(iss)}`);
    const rows = (page.text.match(/ mmHg<\/td>/g) || []).length;
    // The SMART App Launch part's run adds a reading for Grace each time, so there may be more than the seeded ones.
    check(`${name}: the app shows her or his own readings`, page.status === 200 && page.text.includes(name) && rows >= count,
      `${rows} readings`);
  }
  const evil = await browse(`${APP}/launch?iss=${encodeURIComponent("https://fhir.evil.example/r4")}`);
  check("an unknown iss is refused before any request", evil.status === 400);
  // A look-alike path on the trusted server: with TRUSTED_ISS ending in /v/r4/fhi, /v/r4/fhir is
  // not below it. A plain text-prefix test would let it through.
  const lookalike = spawn(process.execPath, ["app.mjs"], {
    stdio: ["ignore", "ignore", "ignore"], env: { ...process.env, APP_PORT: "8002", TRUSTED_ISS: `${LAUNCHER}/v/r4/fhi` } });
  try {
    for (let i = 0; i < 50; i++) { try { await fetch("http://localhost:8002"); break; } catch { await sleep(100); } }
    const iss = `${LAUNCHER}/v/r4/fhir`;
    const r = await fetch(`http://localhost:8002/launch?iss=${encodeURIComponent(iss)}`, { redirect: "manual" });
    check("a look-alike path on a trusted server is refused (/v/r4/fhir against /v/r4/fhi)", r.status === 400, `HTTP ${r.status}`);
  } finally {
    lookalike.kill();
  }
  const forged = await browse(`${APP}/callback?code=abc&state=made-up`);
  check("a callback the app did not start is refused", forged.status === 400, /<p>(.*?)<\/p>/.exec(forged.text)?.[1]);
} finally {
  app.kill();
}
console.log(`\n${failures ? `${failures} check(s) failed` : "All checks passed"}`);
process.exit(failures ? 1 : 0);

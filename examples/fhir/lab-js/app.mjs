// Lab D of the FHIR guide: the blood pressure app from the SMART App Launch part, written with
// the fhirclient library instead of by hand. Node.js, no framework.
//
//   node app.mjs      then open http://localhost:8001/launch?iss=<FHIR base of the launcher>
//
// fhirclient does part of what the SMART App Launch part wrote itself: discovery, the authorize
// redirect with state and PKCE, the code exchange, and requests with the token. It does not
// verify the ID token: this app never uses it to decide who the user is.
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { randomUUID } from "node:crypto";

const { smart } = createRequire(import.meta.url)("fhirclient/node");
const PORT = Number(process.env.APP_PORT || 8001);   // safety-ok: a port number, not a value from health data
const TRUSTED = (process.env.TRUSTED_ISS || "http://localhost:9000/").split(",");

// fhirclient keeps the launch state in a storage you give it. This one is in memory, one
// entry per browser, found by a cookie: enough for a lab, not for several servers.
const sessions = new Map();
function storageFor(req, res) {
  let id = /(?:^|;\s*)sid=([\w-]+)/.exec(req.headers.cookie || "")?.[1];
  if (!id || !sessions.has(id)) {
    id = randomUUID();
    sessions.set(id, new Map());
    res.setHeader("Set-Cookie", `sid=${id}; HttpOnly; SameSite=Lax; Path=/`);
  }
  const data = sessions.get(id);
  return {
    async get(key) { return data.get(key); },
    async set(key, value) { data.set(key, value); return value; },
    async unset(key) { return data.delete(key); },
  };
}

// The same origin exactly, and a path at or below the listed path, compared segment by segment:
// with a slash on the end of both, /fhir does not let /fhir-other through.
const withSlash = (path) => path.replace(/\/*$/, "/");
function trusted(iss) {
  try {
    const u = new URL(iss);
    return TRUSTED.some((t) => {
      const b = new URL(t);
      return u.origin === b.origin && withSlash(u.pathname).startsWith(withSlash(b.pathname));
    });
  } catch { return false; }
}

const page = (title, body) => `<!doctype html><title>${title}</title><h1>${title}</h1>${body}`;
const escape = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  const storage = storageFor(req, res);
  try {
    if (url.pathname === "/launch") {
      const iss = url.searchParams.get("iss") || "";
      if (!trusted(iss)) {
        res.writeHead(400, { "Content-Type": "text/html" });
        return res.end(page("Unknown FHIR server", `<p>Not launching against ${escape(iss)}.</p>`));
      }
      // Discovery, state, PKCE and the redirect to the authorize endpoint, in one call.
      return await smart(req, res, storage).authorize({
        iss,
        clientId: "htn-review-js",
        scope: "launch/patient openid fhirUser patient/Patient.r patient/Observation.rs",
        redirectUri: "/callback",
        pkceMode: "required",
      });
    }
    if (url.pathname === "/callback") {
      // Checks the state, exchanges the code for a token, and gives back a ready client.
      const client = await smart(req, res, storage).ready();
      const patient = await client.patient.read();
      // Encode search values yourself: fhirclient tidies "//" in the URL it is given, which
      // would turn http://loinc.org into http:/loinc.org and match nothing.
      const code = encodeURIComponent("http://loinc.org|85354-9");
      // Only readings that stand: never one entered in error.
      const readings = await client.request(
        `Observation?patient=${client.patient.id}&code=${code}&status=final,amended,corrected&_sort=-date`,
        { pageLimit: 0, flat: true });
      const rows = readings.map((o) => {
        const value = (code) => o.component?.find((c) => c.code.coding.some((x) => x.code === code))?.valueQuantity?.value;
        return `<tr><td>${escape(o.effectiveDateTime)}</td><td>${value("8480-6")}/${value("8462-4")} mmHg</td></tr>`;
      }).join("");
      const name = patient.name?.[0];
      res.writeHead(200, { "Content-Type": "text/html" });
      return res.end(page("Blood pressure", `<p>${escape(name?.given?.join(" "))} ${escape(name?.family)}</p><table>${rows}</table>`));
    }
    res.writeHead(404).end();
  } catch (error) {
    res.writeHead(400, { "Content-Type": "text/html" });
    res.end(page("Launch failed", `<p>${escape(error.message)}</p>`));
  }
}).listen(PORT, "127.0.0.1", () => console.error(`Lab D app on http://localhost:${PORT}`));

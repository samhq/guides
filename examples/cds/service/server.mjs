// A CDS Hooks 2.0 service, with Node's own http module and no web framework.
//
//   node server.mjs
//
// Settings (environment variables):
//   PORT              default 3300
//   CDS_BASE_URL      the URL clients use to reach this server, default http://localhost:$PORT.
//                     Tokens must name {CDS_BASE_URL}/cds-services/{id} as their audience.
//   TRUSTED_CLIENTS   JSON file listing the clients allowed to call, default trusted-clients.json
//   REQUIRE_AUTH      "false" to accept calls with no token (only for trying things out)
//   TRUST_SANDBOX     "on" to accept tokens from the CDS Hooks sandbox. Its signing key is
//                     published in its source code, so anyone can sign as it: local use only.
//   PLANDEFINITION    "on" to offer the bp-follow-up-plandefinition service too
//   KNOWLEDGE_SERVER  the FHIR server holding its PlanDefinition, default http://localhost:8080/fhir
//   APP_LAUNCH_URL    the SMART app a card links to, default http://localhost:8000/launch
//   FEEDBACK_LOG      file to append feedback to (one JSON object a line), default feedback.jsonl
import { createServer } from "node:http";
import { appendFileSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { AuthError, makeVerifier } from "./jwt.mjs";
import { DataMissing, gather } from "./data.mjs";
import { checkLibraries } from "./logic.mjs";
import { notChecked } from "./cards.mjs";
import * as bpFollowUp from "./services/bp-follow-up.mjs";
import * as nsaidKidney from "./services/nsaid-kidney.mjs";
import * as bpPlanDefinition from "./services/bp-follow-up-plandefinition.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT ?? 3300);  // safety-ok: a setting, not a value from health data
const BASE = (process.env.CDS_BASE_URL ?? `http://localhost:${PORT}`).replace(/\/$/, "");
const REQUIRE_AUTH = process.env.REQUIRE_AUTH !== "false";
const KNOWLEDGE_SERVER = process.env.KNOWLEDGE_SERVER ?? "http://localhost:8080/fhir";
const APP_LAUNCH_URL = process.env.APP_LAUNCH_URL ?? "http://localhost:8000/launch";
const FEEDBACK_LOG = resolve(here, process.env.FEEDBACK_LOG ?? "feedback.jsonl");
const trusted = JSON.parse(readFileSync(resolve(here, process.env.TRUSTED_CLIENTS ?? "trusted-clients.json"), "utf8"));
if (process.env.TRUST_SANDBOX === "on") {
  trusted.push({ iss: "https://sandbox.cds-hooks.org", jku: "https://sandbox.cds-hooks.org/.well-known/jwks.json", fhirServers: "*" });
}

const SERVICES = [bpFollowUp, nsaidKidney, ...(process.env.PLANDEFINITION === "on" ? [bpPlanDefinition] : [])];
checkLibraries(bpFollowUp.LIBRARY, nsaidKidney.LIBRARY);

// The context fields each hook requires (from the hook definitions in the CDS Hooks Library).
const REQUIRED_CONTEXT = {
  "patient-view": ["userId", "patientId"],
  "order-sign": ["userId", "patientId", "draftOrders"],
};

const verify = makeVerifier({ trusted });
const issued = new Map(); // card uuid -> { service, suggestions, reasons, iss, at }, for checking feedback
const FEEDBACK_WINDOW_MS = 24 * 3600 * 1000; // feedback is accepted for a day after the card

/** Forget cards older than the feedback window, so the map does not grow for ever. */
function forgetOldCards(now = Date.now()) {
  for (const [uuid, card] of issued) if (now - card.at > FEEDBACK_WINDOW_MS) issued.delete(uuid);
}

class BadRequest extends Error {}

/**
 * Every character that some program reads as the end of a line, or as a terminal control: the
 * C0 and C1 controls (U+0085 is a line break, U+009B starts a terminal command) and the Unicode
 * line and paragraph separators. Written as \uXXXX instead, so a value stays on its one line.
 */
const escapeControls = (text) => text.replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029]/g,
  (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, "0")}`);

/**
 * A value from the request, safe for one log line: a JSON string with every line break escaped,
 * so it cannot start a forged line, with any user:password@ in a URL hidden, cut to 200
 * characters. (The problem texts from gather() are built only from checked URLs and fixed words.)
 */
const logged = (value) => escapeControls(JSON.stringify(String(value).replace(/\/\/[^/@]*@/g, "//***@").slice(0, 200)));

/** hookInstance for the log: a UUID as it is (the specification says it is one), anything else as above. */
const instance = (value) => (/^[0-9A-Fa-f-]{1,64}$/.test(value) ? value : logged(value));

/** Text for one log line that may hold values from a token: control characters escaped, cut short. */
const oneLine = (text) => escapeControls(String(text)).slice(0, 300);

/** An http or https URL: the only kind of fhirServer the service will read from. */
function isHttpUrl(value) {
  if (typeof value !== "string") return false;
  try { return ["http:", "https:"].includes(new URL(value).protocol); } catch { return false; }
}

/** An error body as a FHIR OperationOutcome (what CDS Hooks 3.0 recommends). */
const outcome = (code, text) => ({ resourceType: "OperationOutcome", issue: [{ severity: "error", code, diagnostics: text }] });

function send(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json", ...cors() });
  res.end(body === undefined ? "" : JSON.stringify(body));
}

// Browser-based clients (such as the CDS Hooks sandbox) call from another origin.
function cors() {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Private-Network": "true",
  };
}

async function readJson(req) {
  let raw = "";
  for await (const chunk of req) {
    raw += chunk;
    if (raw.length > 5_000_000) throw new BadRequest("Request body is too large");
  }
  let body;
  try { body = JSON.parse(raw); } catch { throw new BadRequest("Request body is not JSON"); }
  if (!body || typeof body !== "object" || Array.isArray(body)) throw new BadRequest("Request body must be a JSON object");
  return body;
}

/** An instant in UTC, as CDS Hooks asks for outcomeTimestamp: 2026-12-18T09:00:00Z or ...+00:00. */
const isUtcInstant = (value) => typeof value === "string"
  && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,9})?(Z|\+00:00)$/.test(value) && !Number.isNaN(Date.parse(value));

async function authorize(req, audience) {
  if (!REQUIRE_AUTH && !req.headers.authorization) return { iss: null };
  return verify(req.headers.authorization, { audience });
}

function checkRequest(service, request) {
  const { hook } = service.definition;
  if (request.hook !== hook) throw new BadRequest(`This service answers ${hook}, not ${request.hook}`);
  if (typeof request.hookInstance !== "string" || !request.hookInstance) throw new BadRequest("hookInstance is required, as a string");
  if (!request.context || typeof request.context !== "object") throw new BadRequest("context is required");
  for (const field of REQUIRED_CONTEXT[hook]) {
    if (request.context[field] === undefined) throw new BadRequest(`context.${field} is required for ${hook}`);
  }
  if (request.fhirServer !== undefined && !isHttpUrl(request.fhirServer)) throw new BadRequest("fhirServer must be an http or https URL");
  if (request.fhirAuthorization && !request.fhirServer) throw new BadRequest("fhirServer is required with fhirAuthorization");
  const drafts = request.context.draftOrders;
  if (drafts !== undefined) {
    // Anything but a Bundle would be read as no drafts at all, and the rule would see nothing.
    if (drafts?.resourceType !== "Bundle" || (drafts.entry !== undefined && !Array.isArray(drafts.entry))) {
      throw new BadRequest("context.draftOrders must be a Bundle with an entry list");
    }
    // A suggestion names the draft it removes, and two drafts must never be taken for one:
    // every draft order needs an id of its own.
    const entries = drafts.entry ?? [];
    const seen = new Set();
    entries.forEach((entry, i) => {
      const r = entry?.resource;
      if (!r?.resourceType || !r.id) throw new BadRequest(`draftOrders entry ${i + 1} has no id (or no resourceType)`);
      const key = `${r.resourceType}/${r.id}`;
      if (seen.has(key)) throw new BadRequest(`draftOrders has ${key} twice`);
      seen.add(key);
    });
  }
}

async function callService(service, request, client) {
  checkRequest(service, request);
  // Read only from FHIR servers listed for this client. A client with no list is refused; the
  // sandbox entry says "*" (any server) on purpose. With REQUIRE_AUTH=false and no token there
  // is no client to look up, so there is no check either: that mode is for trying things out.
  const trustedClient = trusted.find((c) => c.iss === client.iss);
  if (request.fhirServer && client.iss !== null) {
    const allowed = trustedClient?.fhirServers;
    if (allowed !== "*" && !(Array.isArray(allowed) && allowed.includes(request.fhirServer))) {
      throw new BadRequest(`This service does not read from ${request.fhirServer}`);
    }
  }
  const extra = service.contextResources?.(request) ?? [];
  const { resources, fetched, unresolved } = await gather(service.definition.prefetch, request, extra);
  const now = new Date().toISOString();
  const response = await service.handle(request, { resources, now, appLaunchUrl: APP_LAUNCH_URL, knowledgeServer: KNOWLEDGE_SERVER });
  // A medicine the service could not find is one the rule did not see: say so, never stay silent.
  if (unresolved.length) {
    for (const u of unresolved) {
      console.log(`${service.definition.id} hookInstance=${instance(request.hookInstance)} could not check ${logged(u.resource)} (${logged(u.reference ?? "no reference")}): ${u.problem}`);
    }
    response.cards.push(notChecked(service.definition.title, unresolved));
  }
  for (const card of response.cards) {
    issued.set(card.uuid, {
      service: service.definition.id,
      iss: client.iss,
      suggestions: new Set((card.suggestions ?? []).map((s) => s.uuid)),
      reasons: card.overrideReasons ?? [],
      at: Date.now(),
    });
  }
  forgetOldCards();
  return { response, fetched };
}

function recordFeedback(service, body, client) {
  if (!Array.isArray(body.feedback)) throw new BadRequest("feedback must be an array");
  for (const item of body.feedback) {
    if (!item || typeof item !== "object") throw new BadRequest("Each feedback item must be an object");
    const card = issued.get(item.card);
    // Only the client the card was sent to may report on it.
    if (!card || card.service !== service.definition.id || card.iss !== client.iss) throw new BadRequest(`Unknown card ${item.card}`);
    // Checked, not stored as sent: the log must hold a time here, never whatever the client put in.
    if (!isUtcInstant(item.outcomeTimestamp)) throw new BadRequest("outcomeTimestamp is required, as a date and time in UTC");
    if (item.outcome === "accepted") {
      if (!item.acceptedSuggestions?.length) throw new BadRequest("acceptedSuggestions is required when accepted");
      for (const s of item.acceptedSuggestions) if (!card.suggestions.has(s.id)) throw new BadRequest(`Unknown suggestion ${s.id}`);
    } else if (item.outcome === "overridden") {
      // A reason is one of the card's own: the same code from the same code system.
      const reason = item.overrideReason?.reason;
      if (reason && !card.reasons.some((r) => r.code === reason.code && r.system === reason.system)) {
        throw new BadRequest(`Unknown override reason ${reason.system}|${reason.code}`);
      }
    } else {
      throw new BadRequest(`outcome must be accepted or overridden, not ${item.outcome}`);
    }
  }
  for (const item of body.feedback) {
    // Ids and codes only: feedback is for measuring the service, not a copy of the record.
    appendFileSync(FEEDBACK_LOG, JSON.stringify({
      service: service.definition.id, client: client.iss, card: item.card, outcome: item.outcome,
      acceptedSuggestions: item.acceptedSuggestions?.map((s) => s.id) ?? [],
      overrideReason: item.overrideReason?.reason?.code ?? null,
      comment: Boolean(item.overrideReason?.userComment),
      at: item.outcomeTimestamp,
    }) + "\n");
  }
}

const server = createServer(async (req, res) => {
  const started = Date.now();
  let path = "?";
  try {
    // A request line such as "GET //" is not a path a URL can be made from: answer 400, never crash.
    let url;
    try { url = new URL(req.url, BASE); } catch { throw new BadRequest("Bad request path"); }
    path = url.pathname.replace(/\/$/, "");
    if (req.method === "OPTIONS") return send(res, 204);

    if (req.method === "GET" && path === "/cds-services") {
      return send(res, 200, { services: SERVICES.map((s) => s.definition) });
    }

    const match = /^\/cds-services\/([^/]+)(\/feedback)?$/.exec(path);
    const service = match && SERVICES.find((s) => s.definition.id === match[1]);
    if (!service) return send(res, 404, outcome("not-found", `No service at ${path}`));
    if (req.method !== "POST") return send(res, 405, outcome("not-supported", "Use POST"));

    const audience = `${BASE}${path}`;
    const client = await authorize(req, audience);
    const body = await readJson(req);

    if (match[2]) {
      recordFeedback(service, body, client);
      console.log(`feedback ${service.definition.id} items=${body.feedback.length} ${Date.now() - started}ms`);
      return send(res, 200, {});
    }

    const { response, fetched } = await callService(service, body, client);
    // Log ids and counts, never the token or the patient's data.
    console.log(`${service.definition.id} hookInstance=${instance(body.hookInstance)} cards=${response.cards.length}`
      + ` fetched=[${fetched.join(",")}] ${Date.now() - started}ms`);
    return send(res, 200, response);
  } catch (error) {
    // The log says why a token was refused; the caller learns only that it was.
    if (error instanceof AuthError) { console.log(`401 ${path}: ${oneLine(error.message)}`); return send(res, 401, outcome("login", "Missing or invalid token")); }
    if (error instanceof BadRequest) return send(res, 400, outcome("invalid", error.message));
    if (error instanceof DataMissing) return send(res, 412, outcome("incomplete", error.message));
    console.error(error);
    return send(res, 500, outcome("exception", "The service failed; see its log"));
  }
});

server.listen(PORT, () => console.log(`CDS service at ${BASE}/cds-services (auth ${REQUIRE_AUTH ? "required" : "optional"})`));

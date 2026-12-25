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
const PORT = Number(process.env.PORT ?? 3300);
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
 * A value from the request, safe for one log line: a JSON string, so a line break cannot start a
 * forged line, with any user:password@ in a URL hidden, cut to 200 characters. (The problem
 * texts from gather() are built only from checked URLs and fixed words.)
 */
const logged = (value) => JSON.stringify(String(value).replace(/\/\/[^/@]*@/g, "//***@").slice(0, 200));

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
  try { return JSON.parse(raw); } catch { throw new BadRequest("Request body is not JSON"); }
}

async function authorize(req, audience) {
  if (!REQUIRE_AUTH && !req.headers.authorization) return { iss: null };
  return verify(req.headers.authorization, { audience });
}

function checkRequest(service, request) {
  const { hook } = service.definition;
  if (request.hook !== hook) throw new BadRequest(`This service answers ${hook}, not ${request.hook}`);
  if (!request.hookInstance) throw new BadRequest("hookInstance is required");
  if (!request.context || typeof request.context !== "object") throw new BadRequest("context is required");
  for (const field of REQUIRED_CONTEXT[hook]) {
    if (request.context[field] === undefined) throw new BadRequest(`context.${field} is required for ${hook}`);
  }
  if (request.fhirAuthorization && !request.fhirServer) throw new BadRequest("fhirServer is required with fhirAuthorization");
  if (request.context.draftOrders !== undefined) {
    // A suggestion names the draft it removes, and two drafts must never be taken for one:
    // every draft order needs an id of its own.
    const entries = request.context.draftOrders?.entry ?? [];
    if (!Array.isArray(entries)) throw new BadRequest("context.draftOrders must be a Bundle with an entry list");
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
      console.log(`${service.definition.id} hookInstance=${request.hookInstance} could not check ${logged(u.resource)} (${logged(u.reference ?? "no reference")}): ${u.problem}`);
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
    const card = issued.get(item.card);
    // Only the client the card was sent to may report on it.
    if (!card || card.service !== service.definition.id || card.iss !== client.iss) throw new BadRequest(`Unknown card ${item.card}`);
    if (!item.outcomeTimestamp) throw new BadRequest("outcomeTimestamp is required");
    if (item.outcome === "accepted") {
      if (!item.acceptedSuggestions?.length) throw new BadRequest("acceptedSuggestions is required when accepted");
      for (const s of item.acceptedSuggestions) if (!card.suggestions.has(s.id)) throw new BadRequest(`Unknown suggestion ${s.id}`);
    } else if (item.outcome === "overridden") {
      const code = item.overrideReason?.reason?.code;
      if (code && !card.reasons.some((r) => r.code === code)) throw new BadRequest(`Unknown override reason ${code}`);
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
  const url = new URL(req.url, BASE);
  const path = url.pathname.replace(/\/$/, "");
  try {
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
    console.log(`${service.definition.id} hookInstance=${body.hookInstance} cards=${response.cards.length}`
      + ` fetched=[${fetched.join(",")}] ${Date.now() - started}ms`);
    return send(res, 200, response);
  } catch (error) {
    if (error instanceof AuthError) { console.log(`401 ${path}: ${error.message}`); return send(res, 401, outcome("login", error.message)); }
    if (error instanceof BadRequest) return send(res, 400, outcome("invalid", error.message));
    if (error instanceof DataMissing) return send(res, 412, outcome("incomplete", error.message));
    console.error(error);
    return send(res, 500, outcome("exception", "The service failed; see its log"));
  }
});

server.listen(PORT, () => console.log(`CDS service at ${BASE}/cds-services (auth ${REQUIRE_AUTH ? "required" : "optional"})`));

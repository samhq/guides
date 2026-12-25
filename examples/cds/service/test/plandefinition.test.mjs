// The PlanDefinition service turns $apply's result into cards, and refuses a result with errors.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { conditionsTrue, handle } from "../services/bp-follow-up-plandefinition.mjs";
import { patient, request } from "./builders.mjs";

const RESULT = "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-action-condition-result";
const action = (result) => ({
  title: "Blood pressure at or above 140/90 at the last two readings, with no treatment",
  description: "The last two readings were at or above 140/90.",
  priority: "urgent",
  documentation: [{ type: "documentation", display: "NICE NG136", url: "https://www.nice.org.uk/guidance/ng136" }],
  condition: [{ kind: "applicability", expression: { language: "text/cql-identifier", expression: "Needs follow-up" },
                extension: [{ url: RESULT, ...result }] }],
});
const carePlan = (actions, issues = []) => ({
  resourceType: "CarePlan",
  contained: [
    { resourceType: "RequestGroup", id: "rg", status: "active", intent: "proposal", action: actions },
    ...(issues.length ? [{ resourceType: "OperationOutcome", id: "oo", issue: issues }] : []),
  ],
});

/** Run handle() against a stand-in knowledge server that answers with this CarePlan. */
async function applyWith(answer) {
  let received;
  const server = createServer(async (req, res) => {
    let raw = ""; for await (const chunk of req) raw += chunk;
    received = { url: req.url, body: JSON.parse(raw) };
    res.setHeader("Content-Type", "application/fhir+json");
    res.end(JSON.stringify(answer));
  });
  await new Promise((resolve) => server.listen(0, resolve));
  try {
    const knowledgeServer = `http://localhost:${server.address().port}/fhir`;
    const response = await handle(request("patient-view"), { resources: [patient()], knowledgeServer });
    return { response, received };
  } finally {
    server.close();
  }
}

test("plandefinition: sends the data, asks the server not to use its own, and maps the action", async () => {
  const { response, received } = await applyWith(carePlan([action({ valueBoolean: true })]));
  assert.equal(received.url, "/fhir/PlanDefinition/bp-follow-up/$apply");
  const params = Object.fromEntries(received.body.parameter.map((p) => [p.name, p]));
  assert.equal(params.subject.valueString, "Patient/p1");
  assert.equal(params.useServerData.valueBoolean, false);
  assert.equal(params.data.resource.entry[0].resource.resourceType, "Patient");
  const [card] = response.cards;
  assert.equal(card.indicator, "warning");
  assert.match(card.summary, /^Blood pressure at or above/);
  assert.deepEqual(card.links, [{ label: "NICE NG136", url: "https://www.nice.org.uk/guidance/ng136", type: "absolute" }]);
});

test("plandefinition: an action whose condition could not be worked out gives no card", async () => {
  const unknown = { extension: [{ url: "http://hl7.org/fhir/StructureDefinition/data-absent-reason", valueCode: "asked-unknown" }] };
  assert.equal(conditionsTrue(action(unknown)), false);
  assert.equal(conditionsTrue(action({ valueBoolean: true })), true);
  // No result at all is no answer either: the action is dropped (fails closed).
  const bare = { ...action({}), condition: [{ kind: "applicability", expression: { language: "text/cql-identifier", expression: "Needs follow-up" } }] };
  assert.equal(conditionsTrue(bare), false);
  assert.equal((await applyWith(carePlan([action(unknown)]))).response.cards.length, 0);
});

test("plandefinition: errors reported by $apply fail the call instead of showing cards", async () => {
  const unknown = { extension: [{ url: "http://hl7.org/fhir/StructureDefinition/data-absent-reason", valueCode: "asked-unknown" }] };
  const answer = carePlan([action(unknown)], [{ severity: "error", code: "exception", diagnostics: "Condition expression 'Needs follow-up' encountered exception" }]);
  await assert.rejects(applyWith(answer), /\$apply reported: Condition expression/);
});

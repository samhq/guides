// What each service answers, for patients chosen to sit on either side of each rule.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as bpFollowUp from "../services/bp-follow-up.mjs";
import * as nsaidKidney from "../services/nsaid-kidney.mjs";
import { gather } from "../data.mjs";
import { MEDICINES, NOW, bp, bundle, egfr, order, patient, request } from "./builders.mjs";

const RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm";
/** A medicine as its own Medication resource, and an order that points at it instead of coding it inline. */
const medicationResource = (name, mid = `med-${name}`) =>
  ({ resourceType: "Medication", id: mid, code: { coding: [{ system: RXNORM, code: MEDICINES[name][0], display: MEDICINES[name][1] }] } });
const byReference = (name, options = {}) => {
  const { medicationCodeableConcept, ...rest } = order(name, options);
  return { ...rest, medicationReference: { reference: `Medication/med-${name}` } };
};

const APP = "http://localhost:8000/launch";
const viewCards = async (...resources) =>
  (await bpFollowUp.handle(request("patient-view"), { resources: [patient(), ...resources], now: NOW, appLaunchUrl: APP })).cards;

const signResponse = async (draftOrders, ...resources) => {
  const req = request("order-sign", { draftOrders });
  return nsaidKidney.handle(req, { resources: [patient(), ...resources, ...nsaidKidney.contextResources(req)], now: NOW });
};

test("bp-follow-up: two raised readings and no treatment give one warning card", async () => {
  const cards = await viewCards(bp(40, 152, 94), bp(10, 148, 91));
  assert.equal(cards.length, 1);
  const [card] = cards;
  assert.equal(card.indicator, "warning");
  assert.ok(card.summary.length < 140);
  assert.match(card.detail, /\*\*148\/91\*\* on 2026-12-08 and \*\*152\/94\*\* on 2026-11-08/);
  assert.equal(card.selectionBehavior, "at-most-one");
  assert.deepEqual(card.suggestions.map((s) => s.isRecommended ?? false), [true, false]);
  assert.equal(card.suggestions[0].actions[0].resource.resourceType, "ServiceRequest");
  assert.equal(card.suggestions[0].actions[0].resource.status, "draft");   // a draft to sign, not a placed order
  assert.equal(card.suggestions[0].actions[0].resource.occurrenceDateTime, "2027-01-01");
  assert.equal(card.suggestions[1].actions[0].resource.status, "draft");
  assert.deepEqual(card.links.map((l) => l.type), ["absolute", "smart"]);
  assert.equal(card.links[1].url, APP);
  assert.equal(card.overrideReasons.length, 3);
});

test("bp-follow-up: the limits are inclusive, on either number", async () => {
  assert.equal((await viewCards(bp(40, 140, 80), bp(10, 140, 80))).length, 1);
  assert.equal((await viewCards(bp(40, 120, 90), bp(10, 120, 90))).length, 1);
  assert.equal((await viewCards(bp(40, 139, 89), bp(10, 139, 89))).length, 0);
});

test("bp-follow-up: only the last two readings count", async () => {
  assert.equal((await viewCards(bp(90, 160, 100), bp(40, 150, 95), bp(10, 128, 80))).length, 0);
  assert.equal((await viewCards(bp(90, 128, 80), bp(40, 150, 95), bp(10, 150, 95))).length, 1);
});

test("bp-follow-up: one reading is not enough", async () => {
  assert.equal((await viewCards(bp(10, 170, 105))).length, 0);
});

test("bp-follow-up: readings older than a year are ignored", async () => {
  assert.equal((await viewCards(bp(400, 150, 95), bp(10, 150, 95))).length, 0);
});

test("bp-follow-up: readings entered in error are ignored", async () => {
  assert.equal((await viewCards(bp(40, 150, 95), bp(20, 150, 95, { status: "entered-in-error" }))).length, 0);
});

test("bp-follow-up: an active order for either blood pressure medicine stops the card", async () => {
  for (const medicine of ["amlodipine", "lisinopril"]) {
    assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order(medicine))).length, 0, medicine);
  }
});

test("bp-follow-up: a stopped or proposed order does not count as treatment", async () => {
  assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order("amlodipine", { status: "stopped" }))).length, 1);
  assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order("amlodipine", { intent: "proposal" }))).length, 1);
});

test("nsaid-kidney: eGFR below 30 gives a critical card, with a system action", async () => {
  const draft = order("naproxen", { status: "draft" });
  const response = await signResponse([draft], egfr(30, 24));
  const [card] = response.cards;
  assert.equal(card.indicator, "critical");
  assert.match(card.summary, /latest eGFR is 24, below 30/);
  const [replace, removeOnly] = card.suggestions;
  assert.equal(replace.isRecommended, true);
  assert.deepEqual(replace.actions.map((a) => a.type), ["delete", "create"]);
  assert.equal(replace.actions[0].resourceId, `MedicationRequest/${draft.id}`);
  assert.equal(replace.actions[1].resource.medicationCodeableConcept.coding[0].code, "198440");
  assert.deepEqual(removeOnly.actions.map((a) => a.type), ["delete"]);
  assert.equal(response.systemActions.length, 1);
  assert.equal(response.systemActions[0].resource.resourceType, "DetectedIssue");
  assert.match(response.systemActions[0].resource.implicated[0].reference, /^Observation\/egfr-/);
  assert.doesNotMatch(replace.actions[1].resource.dosageInstruction[0].text, /\d+ ?(g|mg)\b/);  // no pre-filled dose
});

test("nsaid-kidney: with two NSAID drafts, each delete names its own medicine", async () => {
  const first = order("naproxen", { status: "draft" });
  const second = order("naproxen", { status: "draft" });
  second.medicationCodeableConcept = { coding: [{ ...second.medicationCodeableConcept.coding[0], display: "Naprosyn 500 MG Oral Tablet" }] };
  const response = await signResponse([first, second], egfr(30, 24));
  assert.deepEqual(response.cards[0].suggestions[1].actions.map((x) => x.description),
    ["Remove the draft order for naproxen 500 MG Oral Tablet", "Remove the draft order for Naprosyn 500 MG Oral Tablet"]);
});

test("nsaid-kidney: eGFR from 30 to under 60 gives a warning, with no system action", async () => {
  for (const value of [30, 59.9]) {
    const response = await signResponse([order("naproxen", { status: "draft" })], egfr(30, value));
    assert.equal(response.cards[0].indicator, "warning", String(value));
    assert.equal(response.cards[0].suggestions.length, 1);
    assert.equal(response.systemActions, undefined);
  }
});

test("nsaid-kidney: eGFR of 60 or more, or none, gives no card", async () => {
  assert.equal((await signResponse([order("naproxen", { status: "draft" })], egfr(30, 60))).cards.length, 0);
  assert.equal((await signResponse([order("naproxen", { status: "draft" })])).cards.length, 0);
});

test("nsaid-kidney: the newest eGFR in the past year decides", async () => {
  const draft = () => order("naproxen", { status: "draft" });
  assert.equal((await signResponse([draft()], egfr(200, 20), egfr(20, 75))).cards.length, 0);
  assert.equal((await signResponse([draft()], egfr(200, 75), egfr(20, 20))).cards[0].indicator, "critical");
  assert.equal((await signResponse([draft()], egfr(400, 20))).cards.length, 0);
  assert.equal((await signResponse([draft()], egfr(20, 20, { code: "62238-1" }))).cards[0].indicator, "critical");
});

test("nsaid-kidney: only NSAID orders being signed count", async () => {
  assert.equal((await signResponse([order("paracetamol", { status: "draft" })], egfr(30, 20))).cards.length, 0);
  // An NSAID the patient already takes is not part of this signing.
  assert.equal((await signResponse([order("paracetamol", { status: "draft" })], order("naproxen"), egfr(30, 20))).cards.length, 0);
});

test("bp-follow-up: an order recorded as a plan, as some EHRs record reported medicines, counts as treatment", async () => {
  assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order("amlodipine", { intent: "plan" }))).length, 0);
  assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order("amlodipine", { intent: "proposal" }))).length, 1);
});

test("bp-follow-up: a medicine named by reference to a Medication counts once the service resolves it", async () => {
  const readings = [bp(40, 150, 95), bp(10, 150, 95)];
  // Straight to the rule, unresolved, the reference has no code: the rule wrongly sees no treatment.
  assert.equal((await viewCards(...readings, byReference("amlodipine"))).length, 1);
  // Through gather(), as the server does, the included Medication supplies the code.
  const req = request("patient-view", { prefetch: {
    patient: patient(), bloodPressure: bundle(...readings),
    medications: bundle(byReference("amlodipine"), medicationResource("amlodipine")),
  } });
  const { resources } = await gather(bpFollowUp.definition.prefetch, req);
  const { cards } = await bpFollowUp.handle(req, { resources, now: NOW, appLaunchUrl: APP });
  assert.equal(cards.length, 0);
});

test("nsaid-kidney: a draft that names its NSAID in a contained Medication still gives the card", async () => {
  const { medicationCodeableConcept, ...draft } = order("naproxen", { status: "draft" });
  const contained = { ...draft, contained: [{ ...medicationResource("naproxen"), id: "m1" }], medicationReference: { reference: "#m1" } };
  const req = request("order-sign", { draftOrders: [contained], prefetch: { patient: patient(), egfr: bundle(egfr(30, 24)) } });
  const { resources } = await gather(nsaidKidney.definition.prefetch, req, nsaidKidney.contextResources(req));
  const response = await nsaidKidney.handle(req, { resources, now: NOW });
  assert.equal(response.cards[0].indicator, "critical");
});

test("doNotPerform: an order not to give a medicine is neither treatment nor an NSAID being signed", async () => {
  const readings = [bp(40, 150, 95), bp(10, 150, 95)];
  assert.equal((await viewCards(...readings, { ...order("amlodipine"), doNotPerform: true })).length, 1);
  assert.equal((await viewCards(...readings, { ...order("amlodipine"), doNotPerform: false })).length, 0);
  assert.equal((await signResponse([{ ...order("naproxen", { status: "draft" }), doNotPerform: true }], egfr(30, 24))).cards.length, 0);
});

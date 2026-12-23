---
title: "Testing a CDS service"
description: "Three layers of tests for a CDS service: the rules, with patients built to sit on each edge; the protocol pieces, such as token checks and prefetch; and the whole exchange, end to end against a FHIR server. All run on every change."
sidebar:
  order: 14
  label: "14. Testing a service"
---

A CDS service fails in three different ways, and needs a kind of test for each:

| What can be wrong | Example | Tested by |
|---|---|---|
| the rule | it fires at 139/89, or misses a reading entered in error | **rule tests**: one patient per edge, no servers |
| a protocol piece | it accepts an expired token, or ignores a `null` prefetch | **unit tests** of each piece, no servers |
| the exchange | the client and service disagree about a field, or a fetch fails against a real server | **an end-to-end check**: client, service and FHIR server together |

The guide's examples have all three, and CI runs them on every change.

```bash
cd examples/cds/service
npm test                 # rule and unit tests: 37 tests, a few seconds, no servers

cd ../client
python3 run.py           # end to end, against the FHIR server: 37 checks
```

## Rule tests

The rule tests are in `service/test/services.test.mjs`. They call each service's `handle` directly, with data built for the case and a fixed date, and check the cards. The tests come from the rule **as written in words**, before looking at the CQL: tests written by reading the code test what the code does, and pass ([CQL Part 16](../../cql/testing-your-cql/) shows the difference).

The blood pressure rule says: "the last two readings in the past year are both at or above 140/90, and there is no active order for a blood pressure medicine". Every phrase is an edge:

| Phrase | Tests |
|---|---|
| "at or above 140/90" | 140/80 fires, 120/90 fires, 139/89 does not |
| "the last two" | an old high reading followed by a normal one does not fire |
| "readings" | one reading does not fire; a reading entered in error does not count |
| "in the past year" | a reading 400 days old does not count |
| "active order" | a stopped order, or a proposal, does not count as treatment |
| "a blood pressure medicine" | amlodipine stops the card, and so does lisinopril |

Builders, in `test/builders.mjs`, make each test say only what matters to it:

```js
export const NOW = "2026-12-18T09:00:00Z";
export const daysAgo = (n) => new Date(Date.parse(NOW) - n * 86400000).toISOString();

export function bp(days, systolic, diastolic, { status = "final", pid = "p1" } = {}) { /* an Observation */ }
export function egfr(days, value, { status = "final", code = "98979-8", pid = "p1" } = {}) { /* ... */ }
export function order(name, { status = "active", intent = "order", pid = "p1" } = {}) { /* a MedicationRequest */ }
```

So a test reads as its case:

```js
test("bp-follow-up: the limits are inclusive, on either number", async () => {
  assert.equal((await viewCards(bp(40, 140, 80), bp(10, 140, 80))).length, 1);
  assert.equal((await viewCards(bp(40, 120, 90), bp(10, 120, 90))).length, 1);
  assert.equal((await viewCards(bp(40, 139, 89), bp(10, 139, 89))).length, 0);
});

test("bp-follow-up: a stopped or proposed order does not count as treatment", async () => {
  assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order("amlodipine", { status: "stopped" }))).length, 1);
  assert.equal((await viewCards(bp(40, 150, 95), bp(10, 150, 95), order("amlodipine", { intent: "proposal" }))).length, 1);
});
```

**Fix the date.** Rules that say "the past year" give different answers on different days. Every rule test passes `now: NOW`, and the builders date everything relative to it. `seed.py` does the same for the end-to-end check, relative to today.

**Test the card, not just whether there is one.** The first test checks the card in detail: the indicator, the summary's length, the detail's text, that suggestions are `at-most-one` with the first recommended, the date of the suggested review, the link types, the number of override reasons. A change to any of them should be a decision, not an accident.

The NSAID rule's tests do the same for its edges: an eGFR below 30 is critical, 30 and 59.9 are warnings, 60 gives no card; an old eGFR or none at all gives no card; the newest result in the past year decides; both eGFR codes count; and only NSAIDs **being signed** count, not one the patient already takes.

## Unit tests of the protocol pieces

`test/jwt.test.mjs` makes real ES384 and RS384 key pairs with Node's `crypto`, signs tokens, and checks one good token and every way a token can be wrong: `none` and HMAC algorithms, an unknown issuer, a `jku` that is not the issuer's, the wrong key, an unknown `kid` (which must fetch the key set again), the wrong audience, expired, issued in the future, living too long, no `jti`, and sent twice. Instead of a web server, it gives the checker a function that returns the key set and counts how often it is called.

`test/data.test.mjs` checks prefetch: tokens filled and refused, `null` meaning "no data", a missing key or an `OperationOutcome` meaning "fetch it", warnings in a search Bundle dropped, and duplicates kept once. One test starts a tiny FHIR server on a random port, to check that the service follows `next` links, encodes `|`, and sends the client's access token on every request.

`test/plandefinition.test.mjs` checks [Part 15](../plandefinition-and-apply/)'s bridge against a stand-in knowledge server: what it sends to `$apply`, how it maps an action to a card, and that it refuses a result with errors or with conditions that could not be worked out.

`test/hello.test.mjs` starts Part 3's hello service and checks that it answers as the page shows.

## The end-to-end check

`client/run.py` puts everything together. It loads the example data into the FHIR server, starts the service itself (on port 3300, with its own trusted-clients file and feedback log), publishes the client's key, and runs 37 checks:

```text
Discovery
  ok    three services are listed
  ok    each has hook, id, description and prefetch
  ok    hooks are as expected

patient-view
  ok    Amina gets one warning card
  ...
Prefetch and fetching
  ok    with no prefetch, the service fetches and gives the same card
  ok    with part of the prefetch, the service fetches the rest
  ok    with no prefetch and no FHIR server, the service answers 412
  ok    the service sends the client's token to the FHIR server

order-sign
  ok    Chen (eGFR 24) gets a critical card
  ok    one system action, recording a DetectedIssue
  ok    the recommended suggestion removes the draft and drafts paracetamol
  ok    accepting it changes the drafts
  ok    signing again gives no card
  ok    the signed order is on the FHIR server
  ok    feedback for the accepted suggestion is taken
  ...
Requests the service refuses
  ok    no token: 401
  ok    a token for another service: 401
  ok    the same token twice: 401
  ok    an issuer the service does not trust: 401
  ok    the wrong hook: 400
  ...

37 passed, 0 failed
```

Some checks are worth a closer look:

- **"Signing again gives no card"**: after accepting "Replace with paracetamol", the client signs again with the new drafts, and the service must now say nothing. A suggestion that leads to another card is a loop the clinician cannot escape.
- **"The service sends the client's token to the FHIR server"**: the check points the service at a small proxy in front of HAPI, which records the `Authorization` header of every request it passes on.
- **"The feedback log has both outcomes, and no patient data"**: it reads the log and checks that no patient id appears in it.

CI runs `run.py` twice in a row against the same FHIR server. The second run proves the example can be run again: `seed.py` removes the orders and records that earlier runs created, and resets the dates.

Stop your own service before running it: it starts its own on port 3300, and stops with an error if the port is taken.

## What else to test

The guide's tests cover what the guide teaches. A production service also needs:

- **Real data.** Run the rules over a copy of real, de-identified data, and have a clinician review a sample of the patients it flags and a sample it does not.
- **Load.** Hundreds of calls a second, at the times clinics open. Watch the response time against the 500 millisecond target.
- **Each client.** EHRs differ in what they send: some fill prefetch, some do not; some send `null`, some leave keys out. Test against each one you support.
- **Mutation testing.** Change the rule on purpose (`>=` to `>`, 140 to 141) and check that a test fails. [CQL Part 16](../../cql/testing-your-cql/#test-the-tests) shows how, and the same approach works for these libraries.

## Try it

1. In `cql/BloodPressureFollowUp.cql`, change `>=` to `>` in `"Is raised"` and run `npm test`. Which test fails?
2. Add a test that the blood pressure rule ignores a reading with status `preliminary`. Does it pass? Should it?
3. Add a check to `run.py` that calls the NSAID service with `prefetch` containing `"egfr": null`. What should the service answer for Chen, and why?

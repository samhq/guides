---
title: "Testing a CDS service"
description: "Three layers of tests for a CDS service: the rules, with patients on each edge; the protocol pieces, such as token checks and prefetch; and the whole exchange, end to end against a FHIR server."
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

The guide's examples have all three, and CI runs them on every change. The counts below are for the example as it ships; if you kept a change from an exercise, such as [Part 12](../building-the-service/#add-a-service-of-your-own)'s fourth service, put it back first. From the root of the repository:

```bash
cd examples/cds/service
npm test                 # rule and unit tests: 74 tests, no servers

cd ../client
python3 run.py           # end to end, against the FHIR server: 49 checks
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
| "active order" | a stopped order, a proposal, or an order not to give the medicine (`doNotPerform`), does not count as treatment |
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

`test/jwt.test.mjs` makes real ES384 and RS384 key pairs with Node's `crypto`, signs tokens, and checks one good token and every way a token can be wrong: `none` and HMAC algorithms, an unknown issuer, a `jku` that is not the issuer's, the wrong key, an unknown `kid` (which must fetch the key set again, but no more than once a minute, even for twenty calls at once), header or claims that are not JSON objects, a `jti` that is not a string, the wrong audience, expired, issued in the future, living too long, no `jti`, and sent twice. Instead of a web server, it gives the checker a function that returns the key set and counts how often it is called, and a clock it can move forward.

`test/data.test.mjs` checks prefetch: tokens filled and refused, `null` meaning "no data", a missing key or an `OperationOutcome` meaning "fetch it", warnings in a search Bundle dropped, and duplicates kept once. One test starts a tiny FHIR server on a random port, to check that the service follows `next` links, encodes `|`, and sends the client's access token on every request; another checks that it does not follow a redirect to another server; another that `null` entries in a prefetch `Bundle` are skipped.

`test/medicines.test.mjs` checks medicines named by reference: which ones the blood pressure rule sees on its own and after `gather()` ([Part 6](../prefetch/#medicines-in-real-records)); a draft order that points at a `Medication` on the FHIR server gets the NSAID card, read with the client's token; a reference to another server is not read and the token is not sent there; a read that fails, or a `Medication` whose code has only text, gives an `info` card and a log line, not silence; a line break in a reference cannot forge a log line; a full URL on another server is never matched with a `Medication` of the same id from this one; no more than 20 are read for one call; and resources without ids are kept apart, while draft orders without ids, or with the same id, are refused. It starts the real service and a tiny FHIR server, each on a random port.

`test/requests.test.mjs` sends the real service requests it must refuse or log safely: `draftOrders` that is not a `Bundle`, a `fhirServer` that is not an `http` or `https` URL, a `hookInstance` that is not a string or tries to forge a log line, a refused token (the answer must say only `Missing or invalid token`), an override reason with the right code from another code system, a request path such as `//` that no URL can be made from (the service must answer 400 and keep running), a body that is not a JSON object, an `outcomeTimestamp` that is not a date and time in UTC, and line breaks such as U+2028 and U+0085 in a logged value.

`test/plandefinition.test.mjs` checks [Part 15](../plandefinition-and-apply/)'s bridge against a stand-in knowledge server: what it sends to `$apply`, how it maps an action to a card, and that it refuses a result with errors or with conditions that could not be worked out.

`test/hello.test.mjs` starts Part 3's hello service and checks that it answers as the page shows.

## The end-to-end check

`client/run.py` puts everything together. It loads the example data into the FHIR server, starts the service itself (on port 3300, with its own trusted-clients file and feedback log), publishes the client's key, and runs 49 checks. From `examples/cds/client`:

<!-- check-output dir=examples/cds/client run="python3 run.py" -->
```text
...
Discovery
  ok    three services are listed
  ok    each has hook, id, description and prefetch
  ok    hooks are as expected

patient-view
  ok    Asha gets one warning card
...
  ok    both patient-view services saw the same hookInstance
  ok    Ben (treated) gets no card
  ok    Fay (treated, her medicine by reference) gets no card from either service
  ok    accepting the review drafts a ServiceRequest, held for signing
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
Actions the client refuses
  ok    an active order in a suggestion is held as a draft, and nothing is written
  ok    a delete or update of a record that is not a draft is refused
  ok    a system action may only create a DetectedIssue
  ok    a suggestion with one refused action changes nothing
  ok    a resourceType that is not a FHIR resource type is refused, so it never reaches a URL

Requests the service refuses
  ok    no token: 401
  ok    a token for another service: 401
  ok    the same token twice: 401
  ok    an issuer the service does not trust: 401
  ok    the wrong hook: 400
...

49 passed, 0 failed
```

Some checks are worth a closer look:

- **"Fay ... gets no card from either service"**: her medicine is recorded by reference to a `Medication` ([Part 6](../prefetch/#medicines-in-real-records)). A rule that missed the order would call her untreated and give her a card.
- **"Signing again gives no card"**: after accepting "Replace with paracetamol", the client signs again with the new drafts, and the service must now say nothing. A suggestion that leads to another card is a loop the clinician cannot escape.
- **"The service sends the client's token to the FHIR server"**: the check points the service at a small proxy in front of HAPI, which records the `Authorization` header of every request it passes on.
- **"The feedback log has both outcomes, and no patient data"**: it reads the log and checks that no patient id appears in it.
- **"Actions the client refuses"**: a suggestion that tries to place an active order, change or delete a saved record, remove a draft and then change it, or name a `resourceType` that is not FHIR's; or a system action that does anything but record a `DetectedIssue`. The client holds the order as a draft and refuses the rest, leaving the drafts as they were, and the check reads the FHIR server to see that nothing was written.

CI runs `run.py` twice in a row against the same FHIR server. The second run proves the example can be run again: `seed.py` removes the orders and records that earlier runs created, and resets the dates.

CI also runs the pages' own commands. `examples/cds/pages/check.py` goes through the capstone's clinic morning with `ehr.py`, the `curl` calls of [Parts 5](../hooks-and-context/) to [10](../security/) and the token of [Part 10](../security/#see-the-checks-work), and checks the key lines: card counts and indicators, `fetched=[...]` in the service's log, the 401 and 412 answers. Then `scripts/check-outputs.py` runs the command behind each printed output in the guide that CI can produce, this page's included, and compares the two.

Stop your own service before running it: it starts its own on port 3300, and stops with an error if the port is taken.

## What else to test

The guide's tests cover what the guide teaches. A production service also needs:

- **Real data.** Run the rules over a copy of real, de-identified data, and have a clinician review a sample of the patients it flags and a sample it does not.
- **Load.** Hundreds of calls a second, at the times clinics open. Watch the response time against the 500 millisecond target.
- **Each client.** EHRs differ in what they send: some fill prefetch, some do not; some send `null`, some leave keys out. Test against each one you support.
- **Mutation testing.** Change the rule on purpose (`>=` to `>`, 140 to 141) and check that a test fails. [CQL Part 16](../../cql/testing-your-cql/#test-the-tests) shows how, and the same approach works for these libraries.

## Things to try

1. In `cql/BloodPressureFollowUp.cql`, change `>=` to `>` in `"Is raised"` and run `npm test`. Afterwards, still in `examples/cds/service`, undo the change with `git checkout cql/BloodPressureFollowUp.cql`.

   <details><summary>What you should see</summary>

   One test fails: "bp-follow-up: the limits are inclusive, on either number". Its patients sit exactly on 140 or 90, which is why the rule's tests include the boundary.

   </details>

2. Add a test that the blood pressure rule ignores a reading with status `preliminary`. Does it pass? Should it?

   <details><summary>What you should see</summary>

   It passes: with one final and one preliminary raised reading, there is no card, because the rule keeps only `final`, `amended` and `corrected` readings. It should: a preliminary result may still change. Keep the test; it documents the decision.

   </details>

3. Run `python3 run.py` twice in a row. Why does the second run give the same result?

   <details><summary>What you should see</summary>

   `run.py` calls `seed.py` first, which resets the patients, removes the orders and issues earlier runs created, and sets every date relative to today; it also starts its own service with its own feedback log. Checks that depend on leftovers from earlier runs would pass or fail by accident.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

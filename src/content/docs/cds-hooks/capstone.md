---
title: "Capstone: Riverside Clinic, end to end"
description: "Run the whole system from scratch: FHIR server, patients, CDS service and EHR. Work through a clinic morning, check everything, then extend it. With an optional section on the CDS Hooks sandbox."
sidebar:
  order: 16
  label: "16. Capstone"
---

This part runs the whole Riverside Clinic system from scratch, the way a new team member would on their first day, and then asks you to extend it. CI runs the morning below on every change (`examples/cds/pages/check.py`) and compares the printed outputs with a fresh run; the optional sandbox section is the exception.

## Start everything

You need three terminals, all at the top of the repository.

**Terminal 1: the FHIR server.**

```bash
docker compose -f examples/cds/docker-compose.yml up -d
until curl -sf http://localhost:8080/fhir/metadata > /dev/null; do sleep 5; done; echo ready
```

:::note[In the workbench]
Start the workbench with `docker compose --profile cds up -d` in the `workbench` folder, which starts the FHIR server; skip the first command. Open each terminal with `docker compose exec tools bash`.
:::

**Terminal 2: the data and the service.**

```bash
cd examples/cds/client && python3 seed.py
cd ../service && PLANDEFINITION=on node server.mjs
```

<!-- check-output dir=. run='cd examples/cds/client && python3 seed.py && cd ../service && . ../pages/service.sh PLANDEFINITION=on && cat "$CDS_LOG"' mask="Loaded 28 resources into http://localhost:8080/fhir(; removed \d+ left by earlier runs)?" -->
```text
Loaded 28 resources into http://localhost:8080/fhir
...
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
CDS service at http://localhost:3300/cds-services (auth required)
```

If you have run the examples before, `seed.py` says how many orders and records it removed, and, if the service's feedback log has entries, that it emptied it, so at the end of the morning the log holds only what happened during it.

**Terminal 3: the EHR.**

```bash
cd examples/cds/client
```

## A morning at the clinic

Dr Lee sees five of the six example patients; the sixth, Fay, whose medicine is recorded by reference, is the subject of [Part 6](../prefetch/#medicines-in-real-records) and of a check in [Part 14](../testing-a-service/). Run each step in terminal 3, and watch the service's log in terminal 2.

**1. Asha** comes in for a check-up. Dr Lee opens her chart.

```bash
python3 ehr.py view cds-asha
```

Two cards, one from each blood pressure service ([Part 15](../plandefinition-and-apply/)): her last two readings were high and she has no treatment. Dr Lee books a review, and signs the order:

```bash
python3 ehr.py view cds-asha --accept 1 --sign
```

The end of what it prints (the cards come first, and the draft's id changes from run to run):

<!-- check-output dir=examples/cds/client run='. ../pages/service.sh PLANDEFINITION=on; python3 ehr.py view cds-asha --accept 1 --sign' mask="draft-[0-9a-f]{8}" -->
```text
...
  Accepted: Book a blood pressure review in two weeks
    drafted ServiceRequest/draft-1c61315f
  Feedback sent: 200

Signing 1 draft order(s) ...

  No cards.

  Signed: ServiceRequest
```

The review is a draft order, like a medicine, so it waited for her signature. Signing fired `order-sign`, which had nothing to say about a review.

**2. Ben**'s readings are high too, but he takes amlodipine.

```bash
python3 ehr.py view cds-ben
```

No cards. The rule is about untreated patients; Ben is being looked after.

**3. Chen** has back pain, and Dr Lee starts to prescribe naproxen.

```bash
python3 ehr.py order cds-chen naproxen
```

A critical card: her eGFR is 24. The service also records a `DetectedIssue` with a system action. Dr Lee takes the recommended suggestion and signs:

```bash
python3 ehr.py order cds-chen naproxen --accept 1 --sign
```

The naproxen draft is removed, a paracetamol draft added, and only the paracetamol is signed. Running the order twice, once to look and once to accept, applied the system action twice: Chen now has two `DetectedIssue` records for one problem. System actions run on every call and nobody reviews them, so a service that sends one must make it safe to repeat, or the client must ([Part 8](../suggestions-actions-and-links/#system-actions)).

**4. Dara** also needs pain relief. His eGFR is 45.

```bash
python3 ehr.py order cds-dara naproxen --dismiss short-course --sign
```

A warning, not a critical card. Dr Lee judges that three days of naproxen is reasonable, dismisses the card with a reason, and signs.

**5. Eli** had one high reading two weeks ago.

```bash
python3 ehr.py view cds-eli
python3 ehr.py order cds-eli naproxen --sign
```

No cards either time: one reading is not enough for the blood pressure rule, and his kidneys are fine.

At the end of the morning, look at what the service learned:

```bash
cat ../service/feedback.jsonl
```

Three lines, one for each card Dr Lee acted on: two accepted suggestions (Asha's review and Chen's paracetamol) and one override (Dara, `short-course`), each with ids and codes, and no patient data ([Part 9](../feedback-and-override-reasons/#keep-ids-not-patients)). Cards she only looked at, such as Chen's on the first try, send no feedback. To start the morning again, run `python3 seed.py`.

## Check everything

Stop the service in terminal 2 (Ctrl-C), go back to the root of the repository (`cd ../../..`), then run the service's tests and the end-to-end check:

```bash
cd examples/cds/service && npm test
cd ../client && python3 run.py
```

The first runs 74 tests of the rules and the protocol pieces, with no servers. The second starts its own service and runs 49 checks of the whole exchange ([Part 14](../testing-a-service/)). Both should end with no failures.

## Projects

Each of these builds on a part of the guide, and is a few hours' work, not a quick exercise; the rough size is in brackets. There is no answer to copy: each says what done looks like. Write the tests first.

1. **Stop repeating the blood pressure card** (two hours). Once a review is booked, the card should not appear again until the review date has passed. You need another prefetch template, for the patient's `ServiceRequest`s, and a change to the CQL. Done when a test with an active review order dated in the future gives no card, one dated in the past gives the card, and `ehr.py view cds-asha` shows no card after `--accept 1 --sign`. ([Parts 6](../prefetch/) and [12](../building-the-service/).)
2. **Add the potassium rule** (two to three hours) from [Part 12](../building-the-service/#add-a-service-of-your-own), with its tests. Done as that part's last exercise describes. Put the example back afterwards, as its step 6 says, or `run.py` and the counts above no longer match.
3. **Use `order-select` as well** (half a day). Add a service for `order-select` that runs the NSAID rule only on the newly selected orders (`context.selections`), and change `ehr.py` to fire it when a medicine is drafted. Does the clinician now see the card twice? How would you prevent that? Done when drafting naproxen for Chen shows the card once, and signing it does not show it again. ([Part 5](../hooks-and-context/#order-sign).)
4. **Report on feedback** (an hour). Write a script that reads `feedback.jsonl` and prints, for each service, how many cards were accepted and overridden, and the most common override reason. After the morning above it prints one accepted card for each service and one override, `short-course`. ([Part 9](../feedback-and-override-reasons/#what-to-measure).)
5. **Protect the FHIR server** (half a day). Put a proxy in front of HAPI that requires a bearer token, give the client a token to pass in `fhirAuthorization`, and check that the service still fetches what prefetch leaves out, and that a call without the token gets no card. `run.py`'s `fhir_proxy` is a starting point. ([Part 10](../security/#the-fhir-access-token).)
6. **Open the SMART app** (half a day; needs the FHIR guide's servers). Stop the `cds` profile, start the workbench's `fhir` profile, which runs the SMART launcher and app, and start the app from [FHIR Part 22](../../fhir/smart-app-launch/). Make `ehr.py` print, for the card's `smart` link, the URL a real EHR would open: the link's `url` with the `iss` and `launch` parameters shown in that part's launch diagram. Done when `ehr.py view cds-asha` prints that URL beside the link, a test checks it for a fixed `iss` and launch id, and you have listed what else a real EHR must do before the app can read Asha's record.

## Optional: the CDS Hooks sandbox

The **CDS Hooks sandbox** is a web app from the CDS Hooks project that plays the part of an EHR: it shows a mock patient chart and an order screen, calls the CDS services you add, and shows their cards. It is a good way to see your service's cards rendered as an EHR might, and to try your service against the sandbox's own patients. It is not part of the guide's CI: it runs in a browser, and is updated separately.

It is available at [sandbox.cds-hooks.org](https://sandbox.cds-hooks.org), and its source is on GitHub under the Apache 2.0 licence. To use it with your local service:

1. **Let the service trust the sandbox.** The sandbox signs its calls with ES384, as `https://sandbox.cds-hooks.org`, with its key set at `https://sandbox.cds-hooks.org/.well-known/jwks.json`. Its private key is published in its source code, because it runs in the browser: so anyone can sign as the sandbox. Trust it only on your own computer, never on a service with real data:

   ```bash
   cd examples/cds/service
   TRUST_SANDBOX=on node server.mjs
   ```

   The service's list of FHIR servers does not apply to the sandbox, which uses its own.

2. **Point the sandbox at a FHIR server.** By default it uses a public test server with its own patients. To see the guide's patients, open its settings (the gear icon) and change the FHIR server to `http://localhost:8080/fhir`. The sandbox works only with FHIR servers that need no authorisation.

3. **Add the service.** Use *Add CDS Services* and enter `http://localhost:3300/cds-services`. The sandbox reads discovery and lists the services.

4. **Choose a patient and a hook.** Change the patient to `cds-asha` to see the blood pressure card on the patient view. On the order screen, the sandbox drafts orders from its own medicine list, which may not include the guide's naproxen code.

The sandbox page is served over HTTPS and calls your service on `localhost` from your browser. Chrome (version 142 and later) asks you first whether the site may connect to devices on your local network, and `localhost` counts ([Part 10](../security/#cors)): allow it, or the calls are blocked. If you dismissed the prompt, or your browser still blocks the calls, change the site's permission in the browser's site settings, or run the sandbox yourself: clone its repository, run `npm install` and `npm run dev`, and open `http://localhost:8080`. That is the port the FHIR server uses too, so stop the FHIR server, or start the sandbox on another port with `npm run dev -- --port 8085`.

Watch the service's log while you use the sandbox: each call shows which prefetch keys the sandbox filled and which the service had to fetch, and a refused token shows why.

## Cleaning up

When you have finished with the guide, everything the labs made can go. In the repository, `examples/cds/client/.keys/` (the client's private key, made the first time `ehr.py` runs), the `__pycache__` folders and `examples/cds/service/feedback.jsonl` are gitignored and safe to delete. `/tmp/cds` holds only the files you saved there. A patient you loaded yourself, such as `lc-kay` from [Part 12](../building-the-service/#add-a-service-of-your-own), stays on the FHIR server, because `seed.py` resets only the six example patients. To delete the FHIR server and all its data, run `docker compose -f examples/cds/docker-compose.yml down -v` from the root of the repository, or, in the workbench, `docker compose --profile cds down -v` in the `workbench` folder.

## Things to try

1. After the morning, count Chen's detected issues: `curl -s -H "Cache-Control: no-cache" "http://localhost:8080/fhir/DetectedIssue?patient=Patient/cds-chen&_summary=count"`.

   <details><summary>What you should see</summary>

   `"total": 2`: one from each time the order was tried. The system action ran on both calls.

   </details>

2. Count the morning's feedback by service and outcome, with a few lines of Python over `../service/feedback.jsonl`.

   <details><summary>What you should see</summary>

   `bp-follow-up accepted 1`, `nsaid-kidney accepted 1`, `nsaid-kidney overridden 1` (Dara, `short-course`). If you see more, you ran steps twice or skipped `seed.py`.

   </details>

3. Stop the FHIR server while the service is running, and open Asha's chart. Without the workbench, from the root of the repository: `docker compose -f examples/cds/docker-compose.yml stop`, and afterwards `docker compose -f examples/cds/docker-compose.yml up -d`. In the workbench, these run on your own computer, in the `workbench` folder (there is no Docker inside the tools container): `docker compose stop smart-fhir`, and afterwards `docker compose --profile cds up -d`. Wait for the FHIR server, then run `seed.py`: it may come back empty.

   <details><summary>What you should see</summary>

   `No cards.`, after a line from each service saying it did not answer: `412`, with `Could not read http://localhost:8080: fetch failed`. The client could not fill the prefetch, and the service could not fetch the data either, so it says the data is missing. The EHR carries on without them, as it should: a decision support outage must never stop the clinician working.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

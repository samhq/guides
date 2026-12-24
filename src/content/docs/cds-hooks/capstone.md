---
title: "Capstone: Riverside Clinic, end to end"
description: "Run the whole system from scratch: FHIR server, patients, CDS service and EHR. Work through a clinic morning with five patients, check everything with one command, then extend it. With an optional section on the CDS Hooks sandbox."
sidebar:
  order: 16
  label: "16. Capstone"
---

This part runs the whole Riverside Clinic system from scratch, the way a new team member would on their first day, and then asks you to extend it. Everything here is checked in CI on every change.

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

```text
Loaded 23 resources into http://localhost:8080/fhir
CDS service at http://localhost:3300/cds-services (auth required)
```

**Terminal 3: the EHR.**

```bash
cd examples/cds/client
```

## A morning at the clinic

Dr Lee sees five patients. Run each step in terminal 3, and watch the service's log in terminal 2.

**1. Amina** comes in for a check-up. Dr Lee opens her chart.

```bash
python3 ehr.py view cds-amina
```

Two cards, one from each blood pressure service ([Part 15](../plandefinition-and-apply/)): her last two readings were high and she has no treatment. Dr Lee books a review:

```bash
python3 ehr.py view cds-amina --accept 1
```

```text
  Accepted: Book a blood pressure review in two weeks
    created ServiceRequest/1024
  Feedback sent: 200
```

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

The naproxen draft is removed, a paracetamol draft added, and only the paracetamol is signed.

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

Two outcomes: one accepted suggestion, one override, each with ids and codes, and no patient data ([Part 9](../feedback-and-override-reasons/#keep-ids-not-patients)). To start the morning again, run `python3 seed.py`.

## Check everything

Stop the service in terminal 2 (Ctrl-C), then run the service's tests and the end-to-end check:

```bash
cd examples/cds/service && npm test
cd ../client && python3 run.py
```

The first runs 37 tests of the rules and the protocol pieces in a few seconds. The second starts its own service and runs 37 checks of the whole exchange ([Part 14](../testing-a-service/)). Both should end with no failures.

## Extend it

Each of these builds on a part of the guide. Write the tests first.

1. **Stop repeating the blood pressure card.** Once a review is booked, the card should not appear again until the review date has passed. You need another prefetch template, for the patient's `ServiceRequest`s, and a change to the CQL. ([Parts 6](../prefetch/) and [12](../building-the-service/).)
2. **Add the potassium rule** from [Part 12](../building-the-service/#add-a-service-of-your-own), with its tests.
3. **Use `order-select` as well.** Add a service for `order-select` that runs the NSAID rule only on the newly selected orders (`context.selections`), and change `ehr.py` to fire it when a medicine is drafted. Does the clinician now see the card twice? How would you prevent that? ([Part 5](../hooks-and-context/#order-sign).)
4. **Report on feedback.** Write a script that reads `feedback.jsonl` and prints, for each service, how many cards were accepted and overridden, and the most common override reason. ([Part 9](../feedback-and-override-reasons/#what-to-measure).)
5. **Protect the FHIR server.** Put a proxy in front of HAPI that requires a bearer token, give the client a token to pass in `fhirAuthorization`, and check that the service still fetches what prefetch leaves out. `run.py`'s `fhir_proxy` is a starting point. ([Part 10](../security/#the-fhir-access-token).)
6. **Open the SMART app.** Start the app from [FHIR Part 22](../../fhir/smart-app-launch/) and make `ehr.py` print the launch URL a real EHR would open for the card's `smart` link, with a launch id and `iss`. What else would the EHR need to do?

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

4. **Choose a patient and a hook.** Change the patient to `cds-amina` to see the blood pressure card on the patient view. On the order screen, the sandbox drafts orders from its own medicine list, which may not include the guide's naproxen code.

The sandbox page is served over HTTPS and calls your service on `localhost` from your browser. Browsers allow calls to `localhost` from a secure page, but some ask the service first, which is why the service sends `Access-Control-Allow-Private-Network`. If your browser still blocks the calls, run the sandbox yourself: clone its repository, run `npm install` and `npm run dev`, and open `http://localhost:8080`. That is the port the FHIR server uses too, so stop the FHIR server, or start the sandbox on another port with `npm run dev -- --port 8085`.

Watch the service's log while you use the sandbox: each call shows which prefetch keys the sandbox filled and which the service had to fetch, and a refused token shows why.

---
title: "Your first service"
description: "Run a 40-line CDS service, ask it what it offers, call it with curl, and read its card. Then see everything a real service adds."
sidebar:
  order: 3
  label: "3. Your first service"
---

The smallest useful CDS service answers two requests: **discovery**, which says what it offers, and **one service call**, which answers with cards. This part runs one, in about 40 lines of Node.js with no libraries, and calls it with `curl`.

## Run it

The file is `examples/cds/service/hello.mjs`. Start it, from the root of the repository:

```bash
cd examples/cds/service
node hello.mjs
```

<!-- check-output dir=examples/cds/service run='timeout 2 node hello.mjs' exit=124 -->
```text
http://localhost:3300/cds-services
```

:::note[In the workbench]
Run it inside the tools container (`docker compose exec tools bash`). Port 3300 is published, so `curl` on your own computer reaches it too.
:::

Leave it running, and open a second terminal. The `curl` commands work from any folder.

## Ask what it offers

```bash
curl -s http://localhost:3300/cds-services | python3 -m json.tool
```

<!-- check-output dir=examples/cds/service run='node hello.mjs > /dev/null & until curl -s -o /dev/null http://localhost:3300/cds-services; do sleep 0.1; done; curl -s http://localhost:3300/cds-services | python3 -m json.tool; kill $!' -->
```json
{
    "services": [
        {
            "hook": "patient-view",
            "id": "hello",
            "title": "Hello",
            "description": "Says hello to whoever opens a chart."
        }
    ]
}
```

That is a **discovery** response. The service offers one service, with the id `hello`, for the hook `patient-view`. An EHR that reads this knows to call `POST /cds-services/hello` whenever a chart is opened.

## Call it

The EHR's call is a POST with a JSON body:

```bash
curl -s -X POST http://localhost:3300/cds-services/hello \
  -H "Content-Type: application/json" \
  -d '{
    "hook": "patient-view",
    "hookInstance": "d1577c69-dfbe-44ad-ba6d-3e05e953b2ea",
    "context": { "userId": "Practitioner/example", "patientId": "cds-asha" }
  }' | python3 -m json.tool
```

<!-- check-output dir=examples/cds/service run='node hello.mjs > /dev/null & until curl -s -o /dev/null http://localhost:3300/cds-services; do sleep 0.1; done; curl -s -X POST http://localhost:3300/cds-services/hello -H "Content-Type: application/json" -d "{\"hook\": \"patient-view\", \"hookInstance\": \"d1577c69-dfbe-44ad-ba6d-3e05e953b2ea\", \"context\": { \"userId\": \"Practitioner/example\", \"patientId\": \"cds-asha\" }}" | python3 -m json.tool; kill $!' -->
```json
{
    "cards": [
        {
            "summary": "Hello! You opened the chart of patient cds-asha.",
            "indicator": "info",
            "source": {
                "label": "Hello service"
            }
        }
    ]
}
```

The request has three parts:

- `hook`: which moment this is. It must match the hook the service is registered for.
- `hookInstance`: a UUID that identifies this call of the hook. The specification says no more than that. Some EHRs, and the guide's client, give every service called for one chart opening the same value, which lets logs be matched up; but a service must not rely on it.
- `context`: what the hook is about. For `patient-view`, that is the user and the patient.

The card has the three fields every card must have:

- `summary`: one sentence, under 140 characters, that the clinician can take in at a glance.
- `indicator`: how urgent: `info`, `warning` or `critical`.
- `source`: who is speaking, with at least a `label`.

## The code

Here is the whole service:

```js
import { createServer } from "node:http";

const PORT = Number(process.env.PORT ?? 3300);  // safety-ok: a setting, not a value from health data

const discovery = {
  services: [{
    hook: "patient-view",
    id: "hello",
    title: "Hello",
    description: "Says hello to whoever opens a chart.",
  }],
};

createServer(async (req, res) => {
  const reply = (status, body) => {
    res.writeHead(status, { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" });
    res.end(JSON.stringify(body));
  };
  if (req.method === "GET" && req.url === "/cds-services") return reply(200, discovery);
  if (req.method === "POST" && req.url === "/cds-services/hello") {
    let raw = "";
    for await (const chunk of req) raw += chunk;
    const request = JSON.parse(raw);
    return reply(200, {
      cards: [{
        summary: `Hello! You opened the chart of patient ${request.context.patientId}.`,
        indicator: "info",
        source: { label: "Hello service" },
      }],
    });
  }
  reply(404, { error: "not found" });
}).listen(PORT, () => console.log(`http://localhost:${PORT}/cds-services`));
```

The `Access-Control-Allow-Origin` header lets browser-based clients, such as the CDS Hooks sandbox, call it from another web address. Stop the service with Ctrl-C.

## What it leaves out

This service works, and it is also unsafe and useless. Everything it leaves out is a later part of this guide:

| It does not | So | Part |
|---|---|---|
| look at any patient data | it cannot decide anything | [Part 6](../prefetch/): prefetch and fetching |
| say anything worth reading | its card wastes the clinician's attention | [Parts 7](../cards/) and [11](../designing-safe-cards/) |
| offer anything to do | the clinician has to act elsewhere | [Part 8](../suggestions-actions-and-links/): suggestions and links |
| learn whether it helps | nobody knows if it is ignored | [Part 9](../feedback-and-override-reasons/): feedback |
| check who is calling | anyone can call it, and see whatever it says | [Part 10](../security/): signed tokens |
| check the request | a bad request crashes it | [Part 12](../building-the-service/) |
| have tests | it may be wrong | [Part 14](../testing-a-service/) |
| use TLS | everything travels in the clear | [Part 10](../security/) |

The rest of the guide uses the real service, `examples/cds/service/server.mjs`, which does all of these. Parts 4 to 9 call it with `curl` while they explain each piece of the protocol.

## Start the real service

The real service needs the FHIR server and the example patients. Stop the hello service (Ctrl-C), and go back to the root of the repository (`cd ../../..`). From there, start the FHIR server, if it is not running:

```bash
docker compose -f examples/cds/docker-compose.yml up -d
```

:::note[In the workbench]
The `cds` profile already runs this FHIR server; skip this command.
:::

Wait until `curl -s http://localhost:8080/fhir/metadata` answers (HAPI takes a minute or two to start), then load the patients and start the service. Until [Part 10](../security/), let it accept calls without a token, so you can use `curl`. From the root of the repository:

```bash
cd examples/cds/client && python3 seed.py
cd ../service && REQUIRE_AUTH=false node server.mjs
```

<!-- check-output dir=. run='cd examples/cds/client && python3 seed.py && cd ../service && . ../pages/service.sh REQUIRE_AUTH=false && cat "$CDS_LOG"' mask="Loaded 28 resources into http://localhost:8080/fhir(; removed \d+ left by earlier runs)?" -->
```text
Loaded 28 resources into http://localhost:8080/fhir
...
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
CDS service at http://localhost:3300/cds-services (auth optional)
```

On a rerun, the first line also counts the resources it removed, and `seed.py` says it emptied the service's feedback log. The service takes a few seconds to start, because it compiles its CQL first; the `kotlin-logging` line comes from the CQL translator. Wait for the "CDS service at" line before you call it. Leave it running, and open a second terminal for the commands that follow. In the workbench, a second terminal is another `docker compose exec tools bash` from the repository's `workbench` folder ([Run the examples](../../run-the-examples/)).

`seed.py` loads six patients, a clinician, a medicine, three value sets and the PlanDefinition from [Part 15](../plandefinition-and-apply/). It sets every date relative to today, so the rules always see the same picture; your dates will differ from the ones printed in this guide. Running it again resets the patients and empties the service's feedback log ([Part 9](../feedback-and-override-reasons/)).

`REQUIRE_AUTH=false` is for learning only. With it, the service still checks a token if one is sent, but accepts calls without one.

## Things to try

The first three use the hello service, on the same port as the real one. Stop the real service (Ctrl-C), and start `node hello.mjs` in its place, in `examples/cds/service`.

1. With the hello service running, `POST` to `/cds-services/nope`. What comes back?

   <details><summary>What you should see</summary>

   `{"error":"not found"}`, with status 404: the last line of the handler answers anything it does not recognise.

   </details>

2. Now send the hello service an empty JSON body: `curl -s -X POST http://localhost:3300/cds-services/hello -d '{}'`. What happens to the service?

   <details><summary>What you should see</summary>

   `curl` gets no answer, and the service stops, printing `TypeError: Cannot read properties of undefined (reading 'patientId')`. It reads `request.context.patientId` without checking that `context` exists, and an error in Node's request handler ends the process. One bad request takes the service down for everyone: that is the "check the request" row of the table, and [Part 12](../building-the-service/#how-a-request-flows) shows the real service's checks. Start the hello service again before you go on.

   </details>

3. Change the hello card's `indicator` to `critical`, restart, and call it. Is that a good idea?

   <details><summary>What you should see</summary>

   The card comes back with `"indicator": "critical"`; nothing stops a service doing this. It is a bad idea: `critical` should be rare and mean harm is likely without action, or clinicians learn to ignore it ([Part 11](../designing-safe-cards/#how-loud)). Undo the change with `git checkout hello.mjs` (you are in `examples/cds/service`), then stop the hello service and start the real one again, as in [Start the real service](#start-the-real-service): Part 4 calls the real one.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- The guide's own runs of `examples/cds` (service, client and `run.py`), between 21 and 26 December 2026; [Sources](../sources/) lists the versions.

---
title: "Lab D: JavaScript, with fhirclient"
description: "Write the SMART app from Part 22 again with fhirclient, the library most JavaScript SMART apps use: authorize, ready and request, in about 90 lines of Node.js, tested against the lab's launcher."
sidebar:
  order: 24
  label: "24. Lab D: JavaScript"
---

[Part 22](../smart-app-launch/) wrote a SMART app by hand, so that every step of the launch was visible: discovery, state, PKCE, the code exchange, the token. Real apps rarely do that. Most SMART apps run in a browser or on Node.js, and most of those use **fhirclient** (also called SMART on FHIR JavaScript Library, from SMART Health IT, Apache 2.0). This lab writes the same blood pressure app with it.

## Run it

You need the `fhir` profile of the workbench running, with [Part 22](../smart-app-launch/)'s patients loaded (run its `python3 run.py` once, in `smart-launch`). From `examples/fhir/lab-js`:

```bash
npm ci
node run.mjs
```

<!-- check-output dir=examples/fhir/lab-js run="node run.mjs" -->
```text
Lab D app on http://localhost:8001
ok   Grace Okafor: the app shows her or his own readings: 3 readings
ok   Tomás Rivera: the app shows her or his own readings: 2 readings
ok   an unknown iss is refused before any request
ok   a look-alike path on a trusted server is refused (/v/r4/fhir against /v/r4/fhi): HTTP 400
ok   a callback the app did not start is refused: No state found! Please (re)launch the app.

All checks passed
```

`run.mjs` starts the app, then plays the browser through a standalone launch for each patient, with the launcher set to skip its login page, as [Part 22](../smart-app-launch/)'s script does. [Part 22](../smart-app-launch/)'s script adds a reading for Grace each time it runs, but then marks it `entered-in-error`, so the app, which leaves those out, still shows three. The look-alike check starts a second copy of the app that trusts `/v/r4/fhi` only, and launches it with `/v/r4/fhir`. To launch it yourself in a browser, start `node app.mjs`, open the SMART launcher at <http://localhost:9000>, choose *Patient Standalone Launch*, copy the FHIR server URL it shows, and open `http://localhost:8001/launch?iss=` followed by that URL.

## Write it

`app.mjs` is the whole app, in plain Node.js with no web framework. Write it yourself from these pieces, then compare. First, load the library. fhirclient's Node.js entry is a CommonJS module, so an ES module loads it with `createRequire`:

```javascript
import { createRequire } from "node:module";
const { smart } = createRequire(import.meta.url)("fhirclient/node");
```

fhirclient keeps the launch's state, the PKCE verifier and later the token in a storage you give it: any object with `get`, `set` and `unset`, each returning a promise. This one keeps a map in memory for each browser, found by a cookie:

```javascript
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
```

Then three calls do the SMART work:

```javascript
// GET /launch?iss=...: discovery, state, PKCE and the redirect to the authorize endpoint
return await smart(req, res, storage).authorize({
  iss,
  clientId: "htn-review-js",
  scope: "launch/patient openid fhirUser patient/Patient.r patient/Observation.rs",
  redirectUri: "/callback",
  pkceMode: "required",
});
```

```javascript
// GET /callback: checks the state, exchanges the code, and gives back a ready client
const client = await smart(req, res, storage).ready();
const patient = await client.patient.read();
const code = encodeURIComponent("http://loinc.org|85354-9");
const readings = await client.request(
  `Observation?patient=${client.patient.id}&code=${code}&status=final,amended,corrected&_sort=-date`,
  { pageLimit: 0, flat: true });
```

`client.patient.id` comes from the token's launch context. `client.request` sends the token with each request, follows `next` links (`pageLimit: 0` means all pages), and with `flat: true` returns the resources instead of the Bundles. `status=final,amended,corrected` keeps out readings entered in error ([Part 3](../anatomy-of-a-resource/#modifier-elements-the-ones-you-must-not-ignore)). Every request handler starts with `const storage = storageFor(req, res);`. On a later request from the same browser, such as a `/record` route, `await smart(req, res, storage).ready()` gives the client again: with no `code` in the URL, fhirclient finds the state it stored, with the token, and does not authorize again.

Discovery, state, PKCE and the code exchange, which [Part 22](../smart-app-launch/) wrote by hand, happen inside `authorize()` and `ready()`. **The ID token does not get the same care.** [Part 22](../smart-app-launch/#5-the-id-token)'s app checks the ID token's signature, issuer, audience, expiry and nonce before it believes who the user is. fhirclient 3.0.2 does none of that: `client.getIdToken()` only decodes the token's payload, `client.getFhirUser()` reads the user from that payload, and `authorize()` sends no nonce. An app that relies on who the user is must verify the ID token itself, with a JWT library and the server's published keys, as [Part 22](../smart-app-launch/#5-the-id-token) does, or get the user's identity from the server. `app.mjs` does not use the ID token at all.

Two pieces are yours to supply, and they matter:

- **Storage.** The function above. A map in memory is enough for one process; several servers behind a load balancer need a shared store.
- **The `iss` check.** fhirclient follows the `iss` it is given. `app.mjs` checks it first against its list: the same origin exactly, and a path at or below the listed one, compared with a slash on the end of both, so that a listed `/fhir` does not let `/fhir-other` through. These are the reasons [Part 22](../smart-app-launch/#2-the-ehr-opens-the-app) gave. The library does not do this for you.

And one thing to know about the library: **encode search values yourself**. Written plainly, `code=http://loinc.org|85354-9` reaches the server as `code=http%3A%2Floinc.org%7C85354-9`, with one slash missing, because fhirclient tidies repeated slashes in the URL it is given; the search then matches nothing, without an error. `encodeURIComponent` on the value avoids it.

## In a browser

The same library runs in the browser, which is where most SMART apps live. Load it (the npm package's `fhirclient/browser` entry, or its prebuilt bundle) and the two calls become:

```javascript
FHIR.oauth2.authorize({ clientId: "htn-review-js", scope: "launch/patient patient/Observation.rs", redirectUri: "index.html" });
const client = await FHIR.oauth2.ready();      // on the page the redirect comes back to
```

In the browser, fhirclient keeps its state in `sessionStorage`, and that state includes the token response, so that a page reload does not need a new launch. [Part 22](../smart-app-launch/#from-here-to-production) advises keeping tokens in memory in a browser app; `sessionStorage` is the library's trade-off between that advice and convenience: it survives a reload, but any script that runs on the page can read it, so a cross-site scripting bug exposes the token. The app is a **public client**: it has no secret, so PKCE and the registered redirect URI protect it ([Part 14](../security/#public-and-confidential-clients)). The browser version is not tested by this guide's CI, which runs the Node.js app above.

## Things to try

Undo changes to `app.mjs` afterwards with `git checkout app.mjs`.

1. Remove `encodeURIComponent` and put the code straight into the URL. Run `node run.mjs`.

   <details><summary>What you should see</summary>

   `FAIL` for both patients, with `0 readings`: the server receives `http:/loinc.org` and finds no Observations with that system. No error anywhere, which is why the lab checks the number of rows and not just that a page appeared.

   </details>

2. Ask for `patient/Observation.crs` as well, and add a `/record` route that creates a reading with `client.create(resource)`. What must the reading's `subject` be?

   <details><summary>What you should see</summary>

   `Patient/` followed by `client.patient.id`, the patient in the token's context. On the lab's launcher any subject would be stored, because it checks no scopes; a server that checks the patient compartment ([Part 23](../securing-a-server/)) refuses a reading for anyone else.

   </details>

3. Why does `app.mjs` set its cookie with `HttpOnly` and `SameSite=Lax`?

   <details><summary>What you should see</summary>

   The cookie finds the session that holds the launch state, and later the token. `HttpOnly` keeps page scripts from reading it, and `SameSite=Lax` keeps other sites from sending it with their requests, while still sending it on the redirect back from the authorization server, which is a top-level navigation. With `SameSite=Strict` the callback would arrive without the cookie and the launch would fail.

   </details>

## Sources

- SMART Health IT, *fhirclient* 3.0.2, Apache 2.0: the Node and browser APIs, `authorize`, `ready` and `request`, and its storage interface ([docs.smarthealthit.org/client-js](https://docs.smarthealthit.org/client-js/), [npmjs.com/package/fhirclient](https://www.npmjs.com/package/fhirclient)), checked 24 December 2026.
- HL7, *SMART App Launch* 2.2.0 ([hl7.org/fhir/smart-app-launch](https://hl7.org/fhir/smart-app-launch/)).
- Run with Node.js 22 against the SMART launcher and HAPI FHIR 9.0.0, with `lab-js/run.mjs`, December 2026.

---
title: "Security: trusting the client, and its token"
description: "TLS, the signed JWT a client sends with every call, how a service checks it step by step, how keys are published and rotated, and how to handle the FHIR access token a client passes on. With the code for both sides."
sidebar:
  order: 10
  label: "10. Security"
---

A CDS service receives patient data and can read more from the client's FHIR server. A client acts on what the service says. Each must be sure of the other. CDS Hooks handles this in three layers:

1. **TLS** protects everything on the wire.
2. A **signed JWT** in every request proves which client is calling.
3. An optional **FHIR access token** lets the service read the client's FHIR server, with only the rights the client chooses to give.

Until now you have run the service with `REQUIRE_AUTH=false`. Stop it, and start it properly:

```bash
cd examples/cds/service
node server.mjs
```

```text
CDS service at http://localhost:3300/cds-services (auth required)
```

## TLS

The specification requires HTTPS for every call: discovery, service calls and feedback. The guide's examples use plain HTTP on `localhost`, because they never leave your computer. A real service runs behind TLS, usually terminated by a load balancer or reverse proxy in front of it, and a real client refuses to call a service over plain HTTP.

Mutual TLS, where the client also presents a certificate, is allowed alongside the JWT, but not required.

## The JWT

Every request a client sends to a service carries a **JSON Web Token** in the `Authorization` header:

```text
Authorization: Bearer eyJhbGciOiJFUzM4NCIsInR5cCI6IkpXVCIsImtpZCI6Ii...
```

A JWT has three parts, separated by dots: a header and a set of claims, each Base64url-encoded JSON, and a signature over both. Decoded, the client's token looks like this:

```json
{ "alg": "ES384", "typ": "JWT", "kid": "8OjoYYGAr6pqCwHFlp-0KKbOGDZF0DZtitbl_kXJ2ts", "jku": "http://localhost:8093/.well-known/jwks.json" }
```

```json
{
  "iss": "http://localhost:8093",
  "aud": "http://localhost:3300/cds-services/bp-follow-up",
  "iat": 1798139642,
  "exp": 1798139942,
  "jti": "fc4097d3-b05b-49c7-afd5-542aa32fb51f"
}
```

(`iat` 1798139642 is 24 December 2026 at 19:14 UTC; `exp` is five minutes later. Your `kid` will differ: it is the thumbprint of a key your copy of the client made.)

| Part | Field | Required | What it is |
|---|---|---|---|
| header | `alg` | yes | The signing algorithm. |
| header | `typ` | yes | Always `JWT`. |
| header | `kid` | yes | Which of the client's keys signed it. |
| header | `jku` | no | The URL of the client's public keys (its JWK Set). |
| claims | `iss` | yes | Who issued the token: the client's identifier, a URI. |
| claims | `aud` | yes | Who the token is for: the exact URL being called. |
| claims | `exp` | yes | When it expires, in seconds since 1970. |
| claims | `iat` | yes | When it was issued. |
| claims | `jti` | yes | A unique id for this token, to stop it being used twice. |
| claims | `tenant` | no | Which organisation, when one client serves several, such as a hosted EHR. |

**The audience is the endpoint.** For discovery it is `{baseUrl}/cds-services`; for a service call, `{baseUrl}/cds-services/{id}`; for feedback, the feedback URL. A token stolen from a call to one service cannot be replayed to another.

**Algorithms.** The token must be signed with the client's private key, using an asymmetric algorithm. `none` and shared-secret algorithms such as HS256 are forbidden: with a shared secret, anyone who can check a token can also forge one. The specification recommends **ES384** (ECDSA with the P-384 curve) and **RS384** (RSA), and asks both sides to keep up with current advice. It does not forbid other asymmetric algorithms, so a service that accepted only those two would refuse a compliant client that signs with ES256 or RS256. The guide's client signs with ES384; the guide's service accepts ES384, RS384, ES256 and RS256, and checks that the key is of the right type for the algorithm. A real service should accept the asymmetric algorithms its clients actually use, and nothing weaker.

## Publishing keys

The client publishes its public keys as a **JWK Set**, a JSON document of keys, each with its `kid`:

```json
{
  "keys": [
    { "kty": "EC", "crv": "P-384", "x": "b3H...", "y": "Zk9...", "kid": "q3d2jF1Rk...", "alg": "ES384", "use": "sig" }
  ]
}
```

The service gets it one of two ways: from the `jku` URL, or out of band, when the two parties set up their connection. Either way, **the service decides which keys it trusts, not the token**. A service that fetched keys from whatever `jku` a token named would trust anyone who can host a file: the attacker signs with their own key and points `jku` at their own key set. The guide's service keeps a list of trusted clients, each with its issuer and its key set's URL, in `trusted-clients.json`:

```json
[
  {
    "iss": "http://localhost:8093",
    "jku": "http://localhost:8093/.well-known/jwks.json",
    "fhirServers": ["http://localhost:8080/fhir"]
  }
]
```

The specification asks services to keep exactly such an allowlist of issuers and key set URLs.

**Rotating keys.** A client should change its keys from time to time. It publishes the new key beside the old one, starts signing with the new one, and removes the old one later. A service that caches key sets should, on meeting an unknown `kid`, fetch the key set again once before refusing. CDS Hooks 3.0 recommends that clients publish a key set URL and rotate keys.

## How the service checks a token

`examples/cds/service/jwt.mjs` checks every token in this order. It uses only Node's own `crypto` module, so every step is in front of you:

```js
const algorithm = ALGORITHMS[header.alg];                       // 1. an asymmetric algorithm
if (!algorithm) throw new AuthError(`Algorithm ${header.alg} is not accepted`);
if (header.typ !== "JWT") throw new AuthError("typ must be JWT");
if (!header.kid) throw new AuthError("kid is required");

const client = trusted.find((c) => c.iss === claims.iss);       // 2. a client we trust
if (!client) throw new AuthError(`Unknown issuer ${claims.iss}`);
if (header.jku && header.jku !== client.jku) throw new AuthError("jku does not match this issuer");

let key = (await keysFor(client.jku)).find((k) => k.kid === header.kid);   // 3. its key, by kid
if (!key) key = (await keysFor(client.jku, { refresh: true })).find((k) => k.kid === header.kid);
if (!key) throw new AuthError(`No key ${header.kid} for ${claims.iss}`);
if (key.kty !== algorithm.kty) throw new AuthError(...);         //    of the right type

const publicKey = createPublicKey({ key, format: "jwk" });     // 4. the signature
if (!verifySignature(algorithm.hash, signed, { key: publicKey, ...algorithm.options }, signature)) {
  throw new AuthError("Bad signature");
}

if (!audiences.includes(audience)) throw new AuthError(...);   // 5. for this endpoint
if (claims.exp < now - clockSkew) throw new AuthError("Token has expired");      // 6. in date
if (claims.iat > now + clockSkew) throw new AuthError("Token is issued in the future");
if (claims.exp - claims.iat > maxLifetime) throw new AuthError("Token lives too long");
if (seen.has(claims.jti)) throw new AuthError("Token was already used");          // 7. once only
```

A few details matter:

- **The issuer is looked up before any key is fetched**, so an unknown issuer costs nothing and can make the service fetch nothing.
- **ES384 signatures in a JWT are the raw `r` and `s` values side by side**, 96 bytes, not the DER encoding most crypto libraries produce by default. In Node that is `dsaEncoding: "ieee-p1363"`; the Python client converts with `decode_dss_signature`. Getting this wrong is the most common reason a correct token fails to verify.
- **A small clock skew**, 60 seconds here, allows for clocks that disagree slightly.
- **A maximum lifetime.** The specification sets none; the service refuses tokens that live longer than five minutes, so a stolen token is soon useless.
- **The `jti` list** keeps each token id until the token expires. In a service with several instances, it must be shared, for example in Redis, or a token could be replayed to another instance.

Any failure answers 401. The service logs why; the client gets only a short message.

## See the checks work

With the service running (it still accepts calls without a token, but checks any token it is sent), send Amina's request with no token, and the service answers as before. Restart it without `REQUIRE_AUTH=false` (`node server.mjs`), and the same `curl` gets 401:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:3300/cds-services/bp-follow-up \
  -H "Content-Type: application/json" -d @/tmp/cds/amina.json
```

```text
401
```

Now hold a real token. `ehr.py token` makes one for a service, prints it, decodes its header and claims (the output above came from it), and keeps publishing the client's public key so the service can check the signature:

```bash
cd examples/cds/client
python3 ehr.py token bp-follow-up
```

Leave it running, and in another terminal send the token three times: to the service it was made for, to the same service again, and to the other service. Put the printed token (the first line, a long string with two dots) in a variable first:

```bash
T=eyJhbGciOiJFUzM4NCIs...     # paste the whole token
for s in bp-follow-up bp-follow-up nsaid-kidney; do
  curl -s -o /dev/null -w "$s %{http_code}\n" -X POST http://localhost:3300/cds-services/$s \
    -H "Content-Type: application/json" -H "Authorization: Bearer $T" -d @/tmp/cds/amina.json
done
```

```text
bp-follow-up 200
bp-follow-up 401
nsaid-kidney 401
```

The service's log says why:

```text
bp-follow-up hookInstance=d1577c69-dfbe-44ad-ba6d-3e05e953b2ea cards=1 fetched=[patient,bloodPressure,medications] 188ms
401 /cds-services/bp-follow-up: Token was already used
401 /cds-services/nsaid-kidney: Token is for http://localhost:3300/cds-services/bp-follow-up, not http://localhost:3300/cds-services/nsaid-kidney
```

The guide's client signs a fresh token for every call, so `python3 ehr.py view cds-amina` still works. The end-to-end check in [Part 14](../testing-a-service/) tries these cases and an issuer the service does not trust; the service's unit tests try every other way a token can be wrong.

## How the client signs

The client side is in `examples/cds/client/cds_client.py`. It makes an ES384 key pair once and keeps it, uses the key's thumbprint as its `kid`, and publishes its JWK Set at `http://localhost:8093/.well-known/jwks.json` while it runs. Each request gets a fresh token:

```python
def token(self, audience: str, *, lifetime: int = 300, **overrides) -> str:
    now = int(time.time())
    header = {"alg": "ES384", "typ": "JWT", "kid": self.key.kid, "jku": f"{self.iss}/.well-known/jwks.json"}
    claims = {"iss": self.iss, "aud": audience, "iat": now, "exp": now + lifetime, "jti": str(uuid.uuid4())}
    ...
    return self.key.sign(header, claims)
```

```python
def sign(self, header: dict, claims: dict) -> str:
    signing_input = f"{b64url(json.dumps(header).encode())}.{b64url(json.dumps(claims).encode())}"
    der = self.private_key.sign(signing_input.encode(), ec.ECDSA(hashes.SHA384()))
    r, s = decode_dss_signature(der)   # JWS wants r and s side by side, 48 bytes each for P-384
    return f"{signing_input}.{b64url(r.to_bytes(48, 'big') + s.to_bytes(48, 'big'))}"
```

In production, the private key belongs in a key store or hardware security module, not a file, and signing happens on a server: never in a browser, where the key could be read. (The public CDS Hooks sandbox signs in the browser with a key published in its source code. That is fine for a testing tool, and the reason no real service should trust it; see [Part 16](../capstone/#optional-the-cds-hooks-sandbox).)

## The FHIR access token

When the service needs more data than the prefetch, it reads the client's FHIR server. If that server needs authorisation, as real ones do, the client passes a token in the request:

```json
"fhirServer": "https://ehr.example.org/fhir",
"fhirAuthorization": {
  "access_token": "eyJ...",
  "token_type": "Bearer",
  "expires_in": 300,
  "scope": "patient/Patient.read patient/Observation.read patient/MedicationRequest.read",
  "subject": "cds-service-riverside",
  "patient": "cds-amina"
}
```

| Field | Required | What it is |
|---|---|---|
| `access_token` | yes | The token, sent as `Authorization: Bearer ...` to the FHIR server. |
| `token_type` | yes | `Bearer`. |
| `expires_in` | yes | Seconds until it expires. |
| `scope` | yes | What it allows, in SMART scopes. The example uses SMART 1 syntax (`patient/Observation.read`), as CDS Hooks 2.0 does; an EHR already on SMART App Launch 2 may send the newer form (`patient/Observation.rs`), which the [FHIR guide](../../fhir/smart-app-launch/) teaches. Accept both. |
| `subject` | yes | The OAuth client the token was issued to: the service, not the user. |
| `patient` | if limited to one patient | The patient it is limited to. |

The client gets this token from its own authorisation server, issued **to the service**, for **this patient**, with **only the scopes the service needs**, and for **a few minutes**. The scopes are SMART App Launch scopes, explained in the [FHIR guide's security part](../../fhir/security/). CDS Hooks 3.0 moves to SMART App Launch 2's scope syntax.

The service's side of the bargain:

- **Use the token only with `fhirServer`.** Never send it anywhere else, and never to a URL found inside the data. Paging links (`next`), `fullUrl`s and references are all URLs inside the data: before following one with the token, check that it is on `fhirServer`, under its base path. `onServer()` in `data.mjs` does this, and a test checks that a `next` link to another server is refused and that the other server never sees the token.
- **Never log it, store it or reuse it** after the call.
- **Check `fhirServer`.** A service that fetches from whatever URL a request names can be made to call internal systems on an attacker's behalf (server-side request forgery). The guide's service reads only from FHIR servers listed for that client in `trusted-clients.json`, and refuses others with 400. A trusted client with no list is refused too: the check fails closed. Two exceptions are deliberate. The sandbox's entry says `"fhirServers": "*"`, because it can point at any test server; and with `REQUIRE_AUTH=false`, a call with no token has no client to look up, so nothing is checked. Neither belongs in production.

The guide's service forwards the token on every fetch, in `data.mjs`:

```js
if (authorization) headers.Authorization = `${authorization.token_type ?? "Bearer"} ${authorization.access_token}`;
```

The local HAPI server needs no token, so the examples send none. The end-to-end check sends one through a small proxy that records the header, and checks that it reached the FHIR server.

**One client, many organisations.** A hosted EHR often uses one `iss` for many hospitals, and says which one with the `tenant` claim. A service that serves several of them should key its configuration on `iss` and `tenant` together: which FHIR servers each tenant may name, which services it may call, and any site settings. The guide's service has one tenant and ignores the claim.

Another way to read a FHIR server is for the service to have its own credentials, with **SMART Backend Services** (a signed JWT exchanged for a token). That suits a service owned by the same organisation as the FHIR server. `fhirAuthorization` suits everyone else, because the client stays in charge of what the service can see on each call.

## CORS

Browser-based clients, such as the sandbox or an EHR built as a web app, call services from a web page. The browser then asks the service, with an `OPTIONS` request, whether it accepts calls from that page's origin. The guide's service says yes to every origin, which is safe only because it also requires a signed token on every call; the token, not the browser, is what proves the caller.

A public web page that calls a service on your own computer, as the online sandbox does with `localhost`, meets one more browser rule. Chrome's **Local Network Access**, which replaced the earlier Private Network Access preflights, asks the user for permission first: since Chrome 142, a prompt asks whether the site may look for and connect to devices on your local network, and `localhost` counts. Allow it for the sandbox, or its calls are blocked whatever the service answers. The service still sends the older `Access-Control-Allow-Private-Network` header, which does no harm and grants nothing in current Chrome.

## A checklist

- TLS on every endpoint.
- Tokens required for service calls and feedback, and for discovery if the service list is sensitive.
- An allowlist of issuers and key set URLs; never a key set URL taken from the token alone.
- Asymmetric algorithms only (ES384 and RS384 recommended), with the key type checked; never `none` or HMAC.
- `aud` checked against the exact URL called.
- `exp`, `iat` and a maximum lifetime checked.
- `jti` refused if seen before, with the list shared between instances.
- Keys fetched again once on an unknown `kid`, so key rotation works.
- `fhirServer` checked against the client's list, refusing clients with no list.
- `fhirAuthorization` used only with `fhirServer`, and never logged.
- Logs that carry ids and counts, not tokens or patient data.

## Things to try

1. Do the three `curl` calls [above](#see-the-checks-work) with a token from `ehr.py token bp-follow-up`. What does each answer, and which check stopped the second and third?

   <details><summary>What you should see</summary>

   200, then 401, then 401. The second is stopped by the `jti` check (`Token was already used`), the third by the audience check (`Token is for .../bp-follow-up, not .../nsaid-kidney`).

   </details>

2. Wait more than six minutes (the token's five, plus the minute of clock skew the service allows), then send the token once more to `bp-follow-up`.

   <details><summary>What you should see</summary>

   401, `Token has expired`: the token's `exp` is five minutes after its `iat`. (The service checks expiry before the `jti` list, so it says expired rather than already used.)

   </details>

3. Add a second client to a copy of `trusted-clients.json`, with an `iss` and a `jku` but no `fhirServers`, and start the service with `TRUSTED_CLIENTS` pointing at the copy. What can that client do?

   <details><summary>What you should see</summary>

   Call the services, if it publishes its keys at its `jku`; but any request that names a `fhirServer` is refused with 400, because a client with no list may not make the service read anywhere. The end-to-end check tries exactly this.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- IETF: [RFC 7515](https://www.rfc-editor.org/rfc/rfc7515), [RFC 7517](https://www.rfc-editor.org/rfc/rfc7517), [RFC 7518](https://www.rfc-editor.org/rfc/rfc7518), [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519), [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638), [RFC 2818](https://www.rfc-editor.org/rfc/rfc2818).
- HL7, [SMART App Launch](https://hl7.org/fhir/smart-app-launch/), for scopes.
- Chrome for Developers, [Local Network Access](https://developer.chrome.com/blog/local-network-access), updated 29 September 2025: the permission prompt from Chrome 142, and LNA replacing Private Network Access.
- [CDS Hooks sandbox](https://github.com/cds-hooks/sandbox), Apache 2.0, for its token format.
- The guide's own runs of `examples/cds` (service, client and `run.py`), 24 December 2026; [Sources](../sources/) lists the versions.

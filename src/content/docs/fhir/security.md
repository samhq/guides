---
title: "Security: OAuth, SMART on FHIR and audit"
description: "FHIR does not invent its own security. It uses standard web security: HTTPS for transport, OAuth 2.0 for authorisation and OpenID Connect for identity."
sidebar:
  order: 14
  label: "14. Security"
---

FHIR does not invent its own security. It uses standard web security: **HTTPS** for transport, **OAuth 2.0** for authorisation and **OpenID Connect** for identity. **SMART on FHIR** is the profile of OAuth that the FHIR world agreed on, and it is what you should implement.

## The basics, whatever else you do

- **Always use HTTPS.** Health data must never travel unencrypted.
- **Never put patient data in URLs** if you can avoid it. URLs end up in logs, browser history and proxies. Use `POST _search` for sensitive queries.
- **Least privilege.** Give each app access to only the data it needs.
- **Log access.** Record who saw and changed what. FHIR has resources for this, covered below.

## SMART App Launch

The [SMART App Launch](https://hl7.org/fhir/smart-app-launch/) IG defines how an app gets an access token for a FHIR server. Version 2 is current, and new work should use it. It covers:

- **Discovery.** The server describes its authorisation endpoints at `[base]/.well-known/smart-configuration`.
- **Scopes.** Strings that say what the app may do, such as `patient/Observation.rs`.
- **Launch context.** Which patient, encounter or user the app is working with.
- **Two launch styles.** **EHR launch**, where the app opens from inside an EHR (an electronic health record system: the software a hospital or clinic keeps its records in) that already knows the patient. **Standalone launch**, where the user opens the app directly and picks a patient or logs in as one.

## SMART scopes

Scopes follow a pattern: `context/ResourceType.permissions`.

| Part | Values | Meaning |
| --- | --- | --- |
| context | `patient`, `user`, `system` | Data for the current patient; data the user may see; data for a backend system |
| ResourceType | `Observation`, `Patient`, `*` | Which resource types |
| permissions (v2) | `c` `r` `u` `d` `s` | create, read, update, delete, search |

Examples:

- `patient/Observation.rs`: read and search Observations for the patient in context.
- `user/Patient.cruds`: full access to Patients the user may see.
- `system/*.rs`: read and search everything, for a backend service.
- `patient/Observation.rs?category=http://terminology.hl7.org/CodeSystem/observation-category|laboratory`: only lab Observations (v2 allows search-style filters).

Other common scopes: `openid fhirUser` (who the user is), `launch` and `launch/patient` (ask for launch context), and `offline_access` (a refresh token for long-lived access).

Version 1 scopes used `.read` and `.write` instead of letters, as in `patient/Observation.read`. You will still see them in older systems. In version 2 letters, `.read` is `rs` (read and search) and `.write` is `cud` (create, update, delete).

## A standalone launch, step by step

```mermaid
sequenceDiagram
  participant U as Browser
  participant App as SMART app
  participant Auth as Auth server
  participant F as FHIR server
  App->>F: GET /.well-known/smart-configuration
  F-->>App: authorization_endpoint, token_endpoint
  App->>U: Redirect to authorize<br/>(client_id, scope, state, aud, PKCE)
  U->>Auth: Log in and approve access
  Auth->>U: Redirect to app with ?code=...&state=...
  U->>App: code
  App->>Auth: POST token (code, PKCE verifier)
  Auth-->>App: access_token, patient=1234<br/>(+ id_token, refresh_token)
  App->>F: GET /Observation?patient=1234<br/>Authorization: Bearer token
  F-->>App: Bundle of Observations
```

1. The app fetches `[base]/.well-known/smart-configuration` to find the `authorization_endpoint` and `token_endpoint`.
2. The app redirects the user’s browser to the authorisation endpoint with its `client_id` (the name the app was registered under), `redirect_uri` (the registered address the browser must come back to), `scope`, a random `state` (which must come back unchanged, so the app knows the answer belongs to a login it started), an `aud` (the FHIR base URL) and a **PKCE** code challenge. **PKCE** (Proof Key for Code Exchange) works like this: the app makes a random secret, the *verifier*, and sends only its hash, the *challenge*; to exchange the code later it must show the verifier, so a code stolen on the way back is useless to anyone else.
3. The user logs in and approves the requested access.
4. The server redirects back to the app’s `redirect_uri` with a short-lived `code`.
5. The app exchanges the code at the token endpoint, sending the PKCE verifier and, for confidential clients, its credentials.
6. The server returns an access token, plus context such as `"patient": "1234"` and possibly an **ID token** (a signed statement, from **OpenID Connect**, the identity layer on top of OAuth, saying who logged in) and a **refresh token** (which gets a new access token later without a new login).
7. The app calls the FHIR API with `Authorization: Bearer <token>`.

In an EHR launch, the EHR opens the app with `iss` (the FHIR base) and an opaque `launch` parameter. The app passes `launch` back in step 2, so the server knows which patient and user are in context.

You rarely write this flow by hand. Use a SMART client library: `fhirclient` (JavaScript or Python), or a standard OAuth library for your platform. To see every step once, [Part 22](../smart-app-launch/) writes the flow out by hand and runs it against a local authorization server.

## Backend services

Server-to-server integrations, such as a nightly data export, have no user to log in. SMART’s **Backend Services** profile handles this with the OAuth **client credentials** flow, in which the service proves who it is with credentials of its own instead of a user's login:

```mermaid
sequenceDiagram
  participant Svc as Your backend service
  participant Auth as Token endpoint
  participant F as FHIR server
  Note over Svc,Auth: Once, ahead of time: register the service's public key
  Svc->>Svc: Sign a short-lived JWT with the private key
  Svc->>Auth: POST client_credentials + signed JWT
  Auth-->>Svc: access_token (system/... scopes)
  Svc->>F: API calls or $export with Bearer token
```

1. You register your service and its **public key** with the server ahead of time.
2. Your service signs a short-lived JWT with its **private key** (RS384 or ES384). A **JWT** (JSON Web Token) is a small set of claims, such as who is asking and until when, with a signature; anyone with the public key can check that it came from the key's owner and was not changed.
3. It sends the JWT to the token endpoint and receives an access token with `system/...` scopes.

No shared secrets travel over the wire. This is the standard way to authorise Bulk Data exports.

## The server's side

Everything above is what an app does. The FHIR server must do its part on every request: check the token, check that its scopes cover the request, and keep a `patient/` token inside its patient's record. The HAPI server in this guide's labs does none of this; it has no security at all, which is why the workbench only listens on your own computer. [Part 23](../securing-a-server/) explains what a server must check, where the checks live, and the tools that do it.

## Public and confidential clients

- A **confidential client** can keep a secret, such as a server-side web app. It authenticates to the token endpoint.
- A **public client** cannot, such as a single-page app or a mobile app. Anything in the app can be extracted. It relies on PKCE and on its registered redirect URI instead.

## Audit, provenance and consent in FHIR

FHIR also has resources that support security and trust:

- **AuditEvent** records security-relevant events: who accessed or changed what, when and from where.
- **Provenance** records where data came from and who created or changed it. For example: “this Observation was imported from Lab X by integration job 7.”
- **Consent** records a patient’s choices about data sharing or treatment.
- **Security labels** in `meta.security`, such as confidentiality codes, mark sensitive data so servers can filter it.

[Part 30](../consent-and-provenance/) explains Consent, AuditEvent and Provenance. The HIE guide enforces consent at an exchange, with signed user tokens for emergency access ([HIE Part 16](../../hie/consent/)), and keeps audit at the exchange's front door ([HIE Part 15](../../hie/security/#audit)). Services that the EHR calls, rather than apps that call the EHR, authenticate differently: the [CDS Hooks guide](../../cds-hooks/security/) has the EHR sign each call with a JWT and publish its keys.

FHIR provides the *data structures*. Your server and policies decide how they are enforced. Ask your FHIR server vendor exactly which parts of access control they implement, because this varies more than any other area. For the principles behind them (purpose, consent, minimisation and governance) and for de-identifying data before it is shared, see the [analytics and privacy guide](../../analytics/privacy-principles/).

## Things to try

1. An app asks for `patient/*.read`. What does that allow, and what is the SMART v2 way to write it?

   <details><summary>What you should see</summary>

   Reading and searching every resource type, for the patient in context. In SMART v2 it is `patient/*.rs`. Ask for the narrowest scopes the app needs (`patient/Observation.rs patient/Patient.r`, say); users and reviewers trust a short list.

   </details>

2. A single-page app keeps its client secret in its JavaScript. What is wrong?

   <details><summary>What you should see</summary>

   Anyone can read the page's JavaScript, so the secret is not secret. A browser app is a **public client**: it has no secret and relies on PKCE and its registered redirect URI ([Part 24](../labs-javascript/) builds one with fhirclient).

   </details>

## Sources

- HL7, *SMART App Launch* 2.2.0: launch, scopes (v1 and v2), backend services and the SMART configuration ([hl7.org/fhir/smart-app-launch](https://hl7.org/fhir/smart-app-launch/)).
- HL7 FHIR R4, *Security*, *AuditEvent*, *Provenance*, *Consent* and *Security Labels* ([hl7.org/fhir/R4/security.html](https://hl7.org/fhir/R4/security.html)); IETF RFC 6749 (OAuth 2.0) and RFC 7636 (PKCE).

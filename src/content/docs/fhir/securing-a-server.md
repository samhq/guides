---
title: "Securing a server"
description: "What a FHIR server must check on every request: the token, its scopes and the patient compartment. Where those checks live (in the server, in a gateway, in a managed service), the tools to use for them, and what to watch for."
sidebar:
  order: 23
  label: "23. Securing a server"
---

[Part 14](../security/) and [Part 22](../smart-app-launch/) secured the **app**: it gets a token with SMART App Launch and sends it with every request. That is half the job. The other half belongs to the **resource server**, the FHIR server that receives the request: it must check the token and refuse anything the token does not allow. [Part 22](../smart-app-launch/#what-this-launcher-does-not-check) ended with what the lab's launcher does not check: a request with no token is answered, and Tomás's token reads Grace's readings. This part explains how a real deployment closes that gap, and which tools do it.

## The lab server is open

Every lab in this guide talks to the HAPI FHIR starter server, and that server has **no security at all**: no login, no token check, no access rules. Anyone who can reach port 8080 can read and change everything. That is fine on your own computer, which is why the workbench publishes its ports on `127.0.0.1` only, so nothing else on your network can reach them. It is never fine anywhere else. The same is true of most FHIR servers out of the box: security is something you configure, or put in front.

## What a resource server must check

On every request, before it touches any data:

1. **There is a token, and it is real.** Either check its signature against the authorization server's published keys (for JWT tokens), or ask the authorization server with **token introspection** (RFC 7662), which works for any kind of token. Refuse with `401` and a `WWW-Authenticate` header if not.
2. **It is still valid, and meant for this server**: not expired, not revoked, and with this server as its audience.
3. **Its scopes cover the request.** `patient/Observation.rs` allows reading and searching Observations, nothing else. A create needs `c`, an update `u`, a delete `d` ([Part 14](../security/#smart-scopes)).
4. **The data is the token's patient's.** A `patient/` scope comes with a patient in context, and every resource read, found or written must belong to that patient: their **compartment** ([Part 5](../references/)). This is the check most often missing.
5. **Features that reach further are handled.** `_include`, `_revinclude`, chained searches, `_has`, batches, transactions and operations such as `$everything` can each pull in other patients' data. Allow them only where you have checked what they return.
6. **Every decision is recorded**: who asked, for what, and the answer, in an audit log someone reads ([Part 30](../consent-and-provenance/#break-the-glass) records one as an AuditEvent).

`user/` and `system/` scopes need the same checks, against the user's own permissions or the client's agreement instead of a patient compartment.

## Where the checks live

| Where | How | Good for |
| --- | --- | --- |
| **In the server** | HAPI FHIR's `AuthorizationInterceptor`, with rules built from the token; most commercial servers have a SMART module | Rules that need the server's own knowledge, such as compartments and search parameters |
| **In a gateway in front of it** | A reverse proxy or API gateway that checks tokens and rewrites or refuses requests, so the server is reachable only through it; for example the Open Health Stack's FHIR Info Gateway | Servers you cannot change; one policy for several servers |
| **In a managed service** | Cloud FHIR services (Google, Microsoft, AWS) and products such as Smile CDR check SMART tokens themselves | Teams that would rather configure than write security code |

In HAPI, the in-server version is a class that turns the token into rules, for example:

```java
public class PatientCompartmentRules extends AuthorizationInterceptor {
  @Override
  public List<IAuthRule> buildRuleList(RequestDetails request) {
    IdType patient = patientFromToken(request);   // your code: check the token, read its patient
    if (patient == null) {
      throw new AuthenticationException("Missing or invalid token");   // HAPI answers 401
    }
    return new RuleBuilder()
        .allow().read().allResources().inCompartment("Patient", patient).andThen()
        .allow().write().resourcesOfType("Observation").inCompartment("Patient", patient).andThen()
        .denyAll()
        .build();
  }
}
```

A request that no rule allows ends at `denyAll()`, which HAPI answers with `403 Forbidden`. A missing or invalid token is a different case, which item 1 answers with `401`: HAPI sends that for an `AuthenticationException`, thrown before any rule is built.

HAPI checks reads after running them, and refuses the answer if it holds data the rules do not allow; writes are checked before they reach the database. Its documentation also warns that it is impossible to foresee every way a server will be used: "Use with caution, and do lots of testing!" For filtering search results or hiding parts of a resource, rather than refusing the whole request, HAPI has a separate **consent interceptor** ([Part 30](../consent-and-provenance/#enforcing-it)).

The **FHIR Info Gateway**, from Google's Open Health Stack (now with the Linux Foundation), is a ready-made gateway of the second kind: a reverse proxy that sits between apps and a FHIR server, works with an OpenID Connect authorization server (it supports Keycloak today), checks each request with pluggable "access checkers", and can block kinds of queries outright. It has been tested with HAPI FHIR and Google's Cloud Healthcare API.

Whichever you choose, the scopes are not the whole policy. SMART App Launch says so itself: what a token's scopes allow is limited further by the user's own permissions and by the server's policy, so a server may refuse a request the scopes seem to allow, leave entries out of a search, or redact what it returns.

## What to watch for

The checks are short to list and easy to get wrong. These are the mistakes that turn up again and again, in home-made code and in configuration:

- **The compartment check is missing.** A token for `patient/Observation.rs` is checked for its scopes but not for its patient, so it reads anyone's Observations. This is the hole [Part 22](../smart-app-launch/#what-this-launcher-does-not-check) found in the lab's launcher.
- **Searches reach further than they look.** `_include`, `_revinclude`, chains, `_has` and operations such as `$everything` add resources the search did not match. Allow only the search parameters you have checked (an allow-list), not everything except a list of known dangers.
- **Writes are checked too loosely.** A write must belong to the patient in every place the server will read it from: the subject, but also performers, asserters and other references, written in any form the server accepts. A server ignores elements a type does not have, so a check that reads one element and passes the body on unchanged can be fooled.
- **Errors tell too much.** Answer "not found" (`404`), not "forbidden" (`403`), for another patient's resource: "forbidden" confirms that it exists.
- **Paging links are forgotten.** A search's next link carries a page id; a gateway that rewrites links must make sure each page goes back only to the client and patient that started the search.
- **The audience is not checked.** A token issued for another server, by the same authorization server, is accepted because it is otherwise valid.
- **The server can be reached around the gateway.** A gateway protects only a server that cannot be reached any other way: a private network, a firewall, or a server that listens only to the gateway.
- **Nothing tests the refusals.** Keep a set of requests that must be refused (another patient's resource, a search with `_include`, a write for someone else) and run them on every change; security code without them stops working quietly.

The [HIE guide](../../hie/security/) applies the same ideas to a whole exchange, and the [CDS Hooks guide](../../cds-hooks/security/) to services that an EHR calls.

## Things to try

1. Tomás's token has `patient/Observation.rs`, and the server checks its scopes but not its patient. Which request would show the gap, and what should a correct server answer?

   <details><summary>What you should see</summary>

   A read of one of Grace's Observations by its id, or a search such as `Observation?patient=smart-grace`. A correct server answers the read with `404` (not `403`, which would confirm the reading exists), and either refuses the search or limits it to Tomás's own data.

   </details>

2. Why refuse `_include` and `_revinclude`, when a search is already limited to the patient?

   <details><summary>What you should see</summary>

   The limit applies to the resources the search *matches*. `_include` and `_revinclude` add other resources to the same Bundle: `Observation?patient=X&_include=Observation:performer` adds the practitioners, and `_revinclude` can add resources that point at a match from anyone. A server that allows them must check every included resource too.

   </details>

## Sources

- HL7, *SMART App Launch* 2.2.0, *Scopes and Launch Context*: scope syntax, and that scopes are limited further by user permissions and server policy ([hl7.org/fhir/smart-app-launch](https://hl7.org/fhir/smart-app-launch/scopes-and-launch-context.html)).
- IETF, RFC 7662 *OAuth 2.0 Token Introspection* and RFC 6750 *Bearer Token Usage*, including the `WWW-Authenticate` response ([rfc-editor.org](https://www.rfc-editor.org/rfc/rfc7662)).
- HAPI FHIR, *AuthorizationInterceptor* ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/security/authorization_interceptor.html)) and *Consent Interceptor* ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/security/consent_interceptor.html)), read December 2026.
- Open Health Stack, *FHIR Info Gateway* ([developers.google.com](https://developers.google.com/open-health-stack/fhir-info-gateway)), read December 2026.
- HL7 FHIR R4, *Security* and *Compartments* ([hl7.org/fhir/R4/security.html](https://hl7.org/fhir/R4/security.html)).

---
title: "Securing a server"
description: "What a FHIR server must check on every request: the token, its scopes and the patient compartment. Put a small gateway in front of an open HAPI server, and test it with requests that must work and requests that must be refused."
sidebar:
  order: 23
  label: "23. Securing a server"
---

[Part 14](../security/) and [Part 22](../smart-app-launch/) secured the **app**: it gets a token with SMART App Launch and sends it with every request. That is half the job. The other half belongs to the **resource server**, the FHIR server that receives the request: it must check the token and refuse anything the token does not allow. Part 21 ended with what the lab's launcher does not check: a request with no token is answered, and Tomás's token reads Grace's readings. This part closes that gap, with a small gateway in front of the lab's server.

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
| **In a gateway in front of it** | A reverse proxy or API gateway that checks tokens and rewrites or refuses requests, so the server is reachable only through it | Servers you cannot change; one policy for several servers |
| **In a managed service** | Cloud FHIR services (Google, Microsoft, AWS) and products such as Smile CDR check SMART tokens themselves | Teams that would rather configure than write security code |

In HAPI, the in-server version is a class that turns the token into rules, for example:

```java
public class PatientCompartmentRules extends AuthorizationInterceptor {
  @Override
  public List<IAuthRule> buildRuleList(RequestDetails request) {
    IdType patient = patientFromToken(request);   // your code: check the token, read its patient
    if (patient == null) {
      return new RuleBuilder().denyAll("no valid token").build();
    }
    return new RuleBuilder()
        .allow().read().allResources().inCompartment("Patient", patient).andThen()
        .allow().write().resourcesOfType("Observation").inCompartment("Patient", patient).andThen()
        .denyAll()
        .build();
  }
}
```

The rest of this part builds the gateway version, because it works in front of any server and every line can be read.

## Run it

`gateway/gateway.py` is a small gateway, about 200 lines of Python, in front of the lab's HAPI server. The lab's SMART launcher from [Part 22](../smart-app-launch/) is the authorization server: it issues the tokens, and answers the gateway's introspection calls. Start the `fhir` profile of the workbench, then, from `examples/fhir`:

```bash
python3 gateway/run.py
```

It loads [Part 22](../smart-app-launch/)'s patients, starts the gateway on `localhost:8070`, gets tokens for Tomás and Grace from the launcher with standalone launches, and sends requests that must work and requests that must be refused. To run the gateway on its own instead, `python3 gateway/gateway.py`; it prints its audit log as it goes.

## How it decides

Every request goes through the same steps. First the token, by introspection:

```python
def introspect(token):
    r = requests.post(INTROSPECT, data={"token": token}, headers={"Authorization": f"Bearer {token}"}, timeout=30)
    info = r.json() if r.status_code == 200 else {}
    if not info.get("active") or info.get("exp", 0) < time.time():
        raise Refused(401, "the token is not active")
    return info
```

The launcher answers with the token's scopes, client and patient, or with `"active": false`. (It wants a bearer token on the introspection call itself and accepts the token being checked; a real authorization server gives the gateway credentials of its own for this.)

```text
== Who may come in
2026-12-24T11:58:22 GET /fhir/metadata by no valid token: 200 capability statement, open to all
ok   the CapabilityStatement is open to all
2026-12-24T11:58:22 GET /fhir/Patient/smart-tomas by no valid token: 401 a bearer token is required
ok   no token: 401, with a WWW-Authenticate header: a bearer token is required
2026-12-24T11:58:22 GET /fhir/Patient/smart-tomas by no valid token: 401 the token is not active
ok   a tampered token: 401: the token is not active
```

The lines with a time are the gateway's audit log; the `ok` lines are the checks. Then the scopes, SMART v2 and v1:

```python
def scope_allows(scopes, resource_type, letter):
    for scope in scopes:
        m = re.fullmatch(r"patient/(\*|[A-Za-z]+)\.(\*|read|write|[cruds]+)", scope)
        if not m or m.group(1) not in ("*", resource_type):
            continue
        granted = {"*": "cruds", "read": "rs", "write": "cud"}.get(m.group(2), m.group(2))
        if letter in granted:
            return True
    return False
```

Then the compartment. A read fetches the resource and checks that it belongs to the token's patient; a search is rewritten so the server itself filters to that patient, after refusing parameters that could reach others:

```python
own = "_id" if rtype == "Patient" else "patient"
for name, value in params:
    names_patient = name in ("subject", "patient") or (rtype == "Patient" and name == "_id")
    if names_patient and value.split("/")[-1] != patient:
        raise Refused(403, f"{name}={value} is not your patient")
params = [(k, v) for k, v in params if k not in ("subject", "patient") and not (k == "_id" and rtype == "Patient")]
params.append((own, patient))
```

The results, for a token Tomás got with `patient/Patient.rs patient/Observation.rs`:

```text
== Tomás's token: his own record only
ok   he can read his own Patient
ok   Grace's Patient is not found, not forbidden: the gateway does not confirm she exists: Patient/smart-grace is not known
ok   a search for readings returns only his: 2 readings
ok   asking for Grace's readings is refused: patient=smart-grace is not your patient
ok   reading one of Grace's Observations by its id: not found: Observation/smart-grace-bp1 is not known
ok   _revinclude is refused: search parameter _revinclude is not allowed through the gateway
ok   a chained search is refused: search parameter subject.name is not allowed through the gateway
ok   _has is refused: search parameter _has:Observation:subject:code is not allowed through the gateway
ok   an operation is refused: this request is not allowed through the gateway (batch, operation, history or type)
ok   a batch, which could read anyone, is refused: this request is not allowed through the gateway (batch, operation, history or type)

== Scopes decide what he may do
ok   his token has no c scope: he cannot record a reading: the token's scopes do not allow c on Observation
ok   nor search Conditions, which his scopes do not name: the token's scopes do not allow s on Condition
ok   with patient/Observation.crs he records a reading of his own: HTTP 201
ok   but not one for Grace: the resource must belong to Patient/smart-tomas
```

A request for someone else's resource gets **404, not 403**: "forbidden" would confirm that the resource exists, which is itself information about a patient.

Paging needs care too. HAPI's next links point at the server behind the gateway and carry a page id that any client could replay. The gateway rewrites the links to itself and remembers which patient each page belongs to:

```text
== Paging
ok   the next link points at the gateway, not at the server behind it: http://localhost:8070/fhir?_getpages=60283e7c-31fc-4d12-8f6a
ok   Tomás can follow it
ok   Grace's token cannot use Tomás's page: not a page of one of your searches
```

The page ids vary between runs.

## What a real deployment adds

The gateway shows the checks; it is not a product. Before anything like it holds real data:

- **Make the gateway the only way in.** The server behind it must not be reachable any other way: a private network, a firewall, or a server that only listens to the gateway.
- **TLS everywhere**, and the gateway's own credentials for introspection, or local signature checks with cached keys so that every request does not wait for the authorization server.
- **`user/` and `system/` scopes**, with the user's role and organisation; consent ([Part 30](../consent-and-provenance/)); and break-the-glass access, all decided by rules someone has written down.
- **Writes checked deeply**: every reference in a new resource, not only `subject`; and validation against your profiles ([Part 11](../validation-and-fhirpath/)).
- **Audit to something durable and reviewed**, such as AuditEvents in a separate store, following IHE's Basic Audit Log Patterns.
- **Rate limits and size limits**, so one client cannot slow the server for everyone.
- **Tests like `run.py`**: requests that must be refused, run on every change. Security code without them stops working quietly.

The [HIE guide](../../hie/security/) applies the same ideas at the level of a whole exchange, with OpenHIM checking every facility's requests, and the [CDS Hooks guide](../../cds-hooks/security/) for services that the EHR calls.

## Things to try

1. Get Tomás a token with `patient/Condition.rs` (add it to the scope in `token_for`) and search `Condition` through the gateway. What comes back, and why is that not an error?

   <details><summary>What you should see</summary>

   `200` with an empty Bundle: Tomás has no Conditions on the server. The scope allows the search; the compartment limits it to his data, of which there is none. An empty result is a correct answer, and the gateway must not turn it into a refusal.

   </details>

2. In `gateway.py`, make a read skip the compartment check (replace `not belongs(current.json(), patient)` with `False`) and run `gateway/run.py`. Which checks fail? Undo the change afterwards.

   <details><summary>What you should see</summary>

   Two `FAIL` lines: Grace's Patient and Grace's Observation can now be read with Tomás's token, which is the hole [Part 22](../smart-app-launch/) found in the launcher. The searches still pass, because they are rewritten separately. This is why each kind of request needs its own negative test.

   </details>

3. Why does the gateway refuse `_include` and `_revinclude`, when a search is already limited to the patient?

   <details><summary>What you should see</summary>

   The limit applies to the resources the search *matches*. `_include` and `_revinclude` add other resources to the same Bundle: `Observation?patient=X&_include=Observation:performer` adds the practitioners, and `_revinclude` can add resources that point at a match from anyone. A gateway that allows them must check every included resource too. Refusing them is the simple, safe choice; a real gateway might allow the ones it has checked.

   </details>

## Sources

- HL7, *SMART App Launch* 2.2.0: scopes and launch context, and the guidance on what resource servers must check ([hl7.org/fhir/smart-app-launch](https://hl7.org/fhir/smart-app-launch/)).
- IETF, RFC 7662 *OAuth 2.0 Token Introspection* and RFC 6750 *Bearer Token Usage*, including the `WWW-Authenticate` response ([rfc-editor.org](https://www.rfc-editor.org/rfc/rfc7662)).
- HAPI FHIR, *Server Security* and *AuthorizationInterceptor* ([hapifhir.io/hapi-fhir/docs/security](https://hapifhir.io/hapi-fhir/docs/security/authorization_interceptor.html)).
- HL7 FHIR R4, *Security* and *Compartments* ([hl7.org/fhir/R4/security.html](https://hl7.org/fhir/R4/security.html)); IHE, *Basic Audit Log Patterns*.
- The SMART launcher (`smartonfhir/smart-launcher-2`, pinned by digest in the workbench) and HAPI FHIR 9.0.0, with `gateway/run.py`, December 2026.

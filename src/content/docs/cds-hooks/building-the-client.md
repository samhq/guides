---
title: "Building the client in Python"
description: "What an EHR does to call CDS services, built as a small Python client: keys and signing, discovery, prefetch, calling each service, showing cards, applying suggestions to draft orders and the FHIR server, and sending feedback."
sidebar:
  order: 13
  label: "13. Building the client"
---

Most people who use CDS Hooks build services, and EHR companies build clients. But building a client teaches you what a service can rely on, and many projects need one: an app that is not a full EHR, a test harness, a system that runs checks in bulk. The guide's client, in `examples/cds/client`, is about 300 lines of Python with two libraries, `requests` and `cryptography`.

| File | What it does |
|---|---|
| `cds_client.py` | the client: keys, signing, discovery, prefetch, calls, feedback, and a `Chart` that applies actions |
| `ehr.py` | a make-believe EHR on the command line, built on it |
| `seed.py` | loads the example data into the FHIR server |
| `run.py` | the end-to-end check ([Part 14](../testing-a-service/)) |

## The EHR on the command line

```bash
cd examples/cds/client
python3 ehr.py view cds-amina                     # open a chart: patient-view
python3 ehr.py view cds-amina --accept 1          # and accept suggestion 1
python3 ehr.py view cds-amina --dismiss home-readings-normal
python3 ehr.py order cds-chen naproxen            # draft an order and sign it: order-sign
python3 ehr.py order cds-chen naproxen --accept 1 --sign
python3 ehr.py view cds-amina --no-prefetch       # make the service fetch the data itself
```

It reads three settings: `CDS_BASE` (default `http://localhost:3300`), `FHIR_BASE` (default `http://localhost:8080/fhir`) and `CLIENT_PORT` (default `8093`, where it publishes its public key).

## Keys

The client needs a key pair to sign its tokens. `ClientKey` makes an ES384 key the first time and keeps it in `client/.keys/client-key.pem`, readable only by you. Its `kid` is the key's **thumbprint** (RFC 7638): a hash of the public key's fields, so a new key always gets a new `kid`:

```python
canonical = json.dumps({k: self.public_jwk[k] for k in ("crv", "kty", "x", "y")}, separators=(",", ":"))
self.kid = b64url(hashlib.sha256(canonical.encode()).digest())
```

`serve_jwks` publishes the public half at `http://localhost:8093/.well-known/jwks.json` in a background thread, for as long as the client runs. That is the URL the service has in `trusted-clients.json`. A real EHR publishes its key set from a permanent web server, and the service's owners register its URL when the two connect.

## Discovery

```python
def discover(self) -> list[dict]:
    r = requests.get(f"{self.cds_base}/cds-services", timeout=10)
    r.raise_for_status()
    self.services = r.json()["services"]
    return self.services
```

The client then calls every service registered for a hook. A real EHR calls only the services an administrator has switched on ([Part 4](../discovery/#how-ehrs-use-discovery)).

## Context

A `Chart` holds what the EHR knows about the patient in front of the clinician, including the orders still being drafted, and builds each hook's context from it:

```python
def context(self, hook: str) -> dict:
    context = {"userId": self.user_id, "patientId": self.patient_id}
    if hook == "order-sign":
        context["draftOrders"] = {"resourceType": "Bundle", "type": "collection",
                                  "entry": [{"resource": r} for r in self.drafts.values()]}
    return context
```

## Prefetch

For each template, the client fills the tokens, runs the query on its FHIR server, and sends the result under the template's name. It follows the rules from [Part 6](../prefetch/#what-the-client-may-do): `null` for a read that found nothing, and no key at all for a template it could not fill or whose query failed.

```python
def prefetch(self, service: dict, context: dict) -> dict:
    out = {}
    for key, template in (service.get("prefetch") or {}).items():
        try:
            out[key] = self.fhir_get(self.render(template, context))
        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code == 404:
                out[key] = None
        except (KeyError, requests.RequestException):
            pass
    return out
```

A real EHR would also check that the user is allowed to see what it sends, and would reuse data it already has on screen instead of querying again.

## Calling

Each call has a `hookInstance` and a fresh token whose audience is the exact URL called. `fire` makes one `hookInstance` for the event and gives it to every service it calls, so their log lines can be matched; the specification does not require this, and other EHRs may not do it:

```python
def request_body(self, service, context, *, prefetch=True, send_fhir_server=True, hook_instance=None):
    body = {"hookInstance": hook_instance or str(uuid.uuid4()), "hook": service["hook"], "context": context}
    if send_fhir_server:
        body["fhirServer"] = self.fhir_server
        if self.fhir_authorization:
            body["fhirAuthorization"] = self.fhir_authorization
    if prefetch:
        body["prefetch"] = self.prefetch(service, context)
    return body

def post(self, path, body, *, token=None):
    url = f"{self.cds_base}{path}"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token or self.token(url)}"}
    return requests.post(url, data=json.dumps(body), headers=headers, timeout=10)
```

`fire` calls every service for a hook, and carries on if one fails:

```python
def fire(self, hook, context, **options):
    instance = str(uuid.uuid4())
    results = []
    for service in self.services_for(hook):
        try:
            results.append((service, self.call(service, context, hook_instance=instance, **options)))
        except Exception as error:  # an EHR carries on without a service that fails
            print(f"  ({service['id']} did not answer: {error})")
    return results
```

A real EHR calls the services in parallel, with a short timeout (a second or two), and shows whatever arrives in time. This client waits up to 10 seconds, because the first call after the service or the FHIR server starts can take several ([Part 17](../in-production/#hosting-and-speed)).

## Showing cards

`show` prints each card: its indicator, summary, source, detail, numbered suggestions, links and override reasons. Its job is the EHR's: deciding how a card looks. It prints the Markdown detail with the asterisks removed, which is what an EHR that cannot render Markdown might do.

Everything in a card comes from a third party, so showing it is where a client is most exposed. The `detail` is Markdown, and Markdown can carry raw HTML; a link's `url` can be `javascript:` or a look-alike address; a `source.icon` is an image from anywhere. A client that renders cards in a browser must:

- render `detail` through a Markdown library with raw HTML switched off, then through an HTML sanitiser, so no script or event handler survives;
- show only `https` links, and spell out the destination host next to the label, so "Hypertension guideline" cannot hide `evil.example`;
- load `source.icon` only from hosts it has agreed for that service, or not at all.

The specification's security section points to the OWASP guidance on exactly this. `show` does the link part: it prints a link only if it is `https` (or `http` to this computer, for the local examples), with its host in brackets, and prints `(link not shown: not https)` otherwise.

## Applying actions

When the clinician accepts a suggestion, `Chart.accept` applies each of its actions in turn ([Part 8](../suggestions-actions-and-links/#how-the-guides-client-applies-them)). A `create` with status `draft` joins the draft orders; any other `create` is saved to the FHIR server. A `delete` of a draft takes it off the list. Signing then saves each draft to the FHIR server as an active order:

```python
def sign(self) -> list[str]:
    done = []
    for resource in list(self.drafts.values()):
        body = {k: v for k, v in resource.items() if k != "id"}
        body["status"] = "active"
        r = requests.post(f"{self.client.fhir_server}/{resource['resourceType']}", json=body, ...)
        r.raise_for_status()
        done.append(resource["resourceType"])
    self.drafts.clear()
    return done
```

`ehr.py` applies system actions as soon as the response arrives, before the clinician sees the cards. A real EHR would apply them only for services it has agreed may do so.

Note what a `create` with status `draft` means for the blood pressure card's review order: it joins the drafts like a medicine, and nothing reaches the FHIR server until the clinician signs (`python3 ehr.py view cds-amina --accept 1 --sign`). Signing an order is itself an `order-sign`, so `ehr.py` fires that hook before it signs.

Two things this client does not do, and a real one must:

- **Apply a suggestion's actions together.** If the second action fails, the first should be undone. Here, a failure part-way leaves things half done.
- **Check the actions before applying them.** A client should refuse actions on resources outside this patient's record, or types of change it has not agreed to.

## Feedback

After an accept or a dismiss, the client sends feedback ([Part 9](../feedback-and-override-reasons/)):

```python
def feedback(self, service, card, *, accepted=None, override=None, comment=None):
    item = {"card": card["uuid"], "outcomeTimestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if accepted:
        item["outcome"] = "accepted"
        item["acceptedSuggestions"] = [{"id": s["uuid"]} for s in accepted]
    else:
        item["outcome"] = "overridden"
        if override or comment:
            item["overrideReason"] = {**({"reason": override} if override else {}),
                                      **({"userComment": comment} if comment else {})}
    return self.post(f"/cds-services/{service['id']}/feedback", {"feedback": [item]})
```

## Things to try

1. Run `python3 ehr.py view cds-amina` twice and read `request_body` and `token` in `cds_client.py`. Which parts of the request change each time?

   <details><summary>What you should see</summary>

   In the body, only `hookInstance`; the context and prefetch are the same. In the token, `iat`, `exp` and `jti` change, and so does the signature. The service's log shows only the `hookInstance` and the time taken, because it logs ids, not tokens.

   </details>

2. Give `ehr.py` an option `--parallel` that calls the services for a hook at the same time, with a 2-second timeout (`concurrent.futures.ThreadPoolExecutor` is enough). What do you see the first time after starting the FHIR server?

   <details><summary>What you should see</summary>

   With `PLANDEFINITION=on`, the two `patient-view` services answer at once and the total time is the slower one's, not the sum. The first `$apply` after the FHIR server starts can take about 3 seconds, longer than the timeout, so the PlanDefinition card may be missing on that first call while the other arrives: exactly what an EHR should do with a slow service.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- OWASP, [Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html), referred to by the specification's security section.
- The guide's own runs of `examples/cds` (service, client and `run.py`), 24 December 2026; [Sources](../sources/) lists the versions.

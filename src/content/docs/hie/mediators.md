---
title: "Mediators"
description: "Write an OpenHIM mediator in Python: registration, heartbeats and settings, OpenHIM's response format with orchestrations, and a first job: checking and tidying patient registrations before they reach the client registry."
sidebar:
  order: 5
  label: "5. Mediators"
---

OpenHIM routes requests, but it does not understand them. It cannot tell that a laboratory result names its patient by the hospital's number, or that the shared record needs that patient's enterprise ID instead. That work belongs to a **mediator**: a service of your own, registered with OpenHIM, that receives requests from a channel, does whatever the request needs (calls other systems, transforms, checks rules), and answers in a format that tells OpenHIM what it did along the way.

The Northbrook exchange has one mediator, in `examples/hie/mediator/`. It is plain Python with the `requests` library and the standard library's web server, so every line can be read. This part builds its skeleton and its first job.

:::tip[The FHIR in this part]
From here on, requests and records are FHIR: a **resource** such as `Patient`, an **identifier** written `system|value` (the system says whose numbering it is, the value is the number), a **conditional update** (`PUT /Patient?identifier=...`, which updates the match or creates one), and **Bundles** and `$operations` from [Part 9](../the-client-registry/) on. If any of those is new, read the site's [FHIR primer](../../fhir-primer/) first; it takes about fifteen minutes, and the [FHIR guide](../../fhir/) has the rest.
:::

## The parts

| File | What it does | Part |
|---|---|---|
| `server.py` | registers with OpenHIM, sends heartbeats, receives requests and routes them | here |
| `exchange.py` | what the mediator knows about one request, the calls it makes, and OpenHIM's response format | here |
| `feed.py` | patient registrations: check, tidy, send to the client registry | here |
| `identity.py` | resolve any patient reference to the person; PIXm and PDQm | [9](../the-client-registry/) |
| `policy.py` | what a facility may write, and which reads are refused | [16](../consent/) |
| `records.py` | the shared health record: rewrite patient references, write, read | [11](../the-shared-health-record/) |
| `consent.py` | what each facility may see | [16](../consent/) |

## Registering with OpenHIM

When it starts, the mediator tells OpenHIM who it is with `POST /mediators`:

```python
CONFIG = {
    "urn": "urn:mediator:northbrook-hie",
    "version": "1.0.0",
    "name": "Northbrook HIE mediator",
    "description": "Resolves patients through the client registry and keeps the shared health record by person.",
    "endpoints": [{"name": "Northbrook HIE mediator", "host": CALLBACK_HOST, "port": "8500", "path": "/", "type": "http"}],
}
```

The **URN** is the mediator's permanent name. **Endpoints** say where OpenHIM can reach it; channels then route to that host and port. A mediator can also declare settings, with **`configDefs`** and starting values in **`config`**; OpenHIM's console then shows a form for them, so an administrator can change the mediator's behaviour without touching its code or restarting it. This mediator declares none: anything that changes what a facility may see belongs in the code, with a test, not in a form that anyone with the console's password can change. A mediator can also offer **default channels** for OpenHIM to install; here `setup.py` makes the channels instead, so you can see them all in one place.

Registering again (each time the mediator starts) updates the record. The console's **Mediators** page lists it, with its endpoints.

## Heartbeats and settings

Every ten seconds the mediator sends a heartbeat:

```python
r = session.post(f"{HIM_API}/mediators/{URN}/heartbeat", json={"uptime": time.time() - STARTED, "config": first},
                 timeout=10)
if not r.ok:
    print(f"heartbeat failed: HTTP {r.status_code} {r.text[:200]}", flush=True)
else:
    first = False
    changed = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {}
    if isinstance(changed, dict) and changed and changed != SETTINGS:
        SETTINGS.update(changed)
        print(f"settings from OpenHIM: {SETTINGS}", flush=True)
```

OpenHIM records the time, so the console can show a mediator that has gone quiet. When someone changes a mediator's settings in the console, OpenHIM answers the next heartbeat with the new settings, as JSON. On the first heartbeat, `"config": true` asks for them anyway. A mediator with no settings, like this one, gets no JSON back: OpenHIM 8.5.0 answers `200` with the text `OK` to `"config": true`, and with an empty body after that. So the code reads the answer as settings only when it is JSON. `run.py` checks both sides: OpenHIM's record of the mediator must show a heartbeat in the last 30 seconds, and the mediator's log must not show the failures a broken heartbeat repeats every ten seconds (one or two can come from `security.py` restarting OpenHIM in Part 15).

## Answering OpenHIM

A mediator answers OpenHIM with JSON of type `application/json+openhim`. OpenHIM unwraps it, sends the `response` part to the client, and keeps the rest in the transaction log:

```python
def reply(self, status: int, body, headers: dict | None = None) -> dict:
    return {
        "x-mediator-urn": URN,
        "status": "Successful" if status < 400 else "Completed" if status < 500 else "Failed",
        "response": {"status": status, "headers": {"Content-Type": FHIR_JSON, **(headers or {})},
                     "body": body if isinstance(body, str) else json.dumps(body), "timestamp": now()},
        "orchestrations": self.orchestrations,
        "properties": self.properties,
    }
```

- **`orchestrations`** are the calls the mediator made for this request: to the client registry, to the shared record. Each has its own request and response. In the log they appear under the transaction, so when a request fails you can see which inner call failed and what it said.
- **`properties`** are facts worth keeping, as name and value: which patient was registered, which enterprise ID was found, whether consent withheld anything.

Every call to another system goes through one function that records it:

```python
def call(self, name: str, method: str, url: str, **kwargs) -> requests.Response:
    started = now()
    headers = {"Accept": FHIR_JSON, "Cache-Control": "no-cache", **kwargs.pop("headers", {})}
    r = SESSION.request(method, url, headers=headers, timeout=60, **kwargs)
    self.orchestrations.append({"name": name, "request": {...}, "response": {...}})
    return r
```

`Cache-Control: no-cache` is there for a reason you will meet in [Part 16](../consent/): HAPI FHIR reuses a search's results for up to a minute, and a mediator deciding about identity or consent needs today's answer, not one from a minute ago.

## Routing inside the mediator

OpenHIM sends the mediator every request from its channels. The mediator routes them itself, by path and method:

| Request | Handled by |
|---|---|
| `PUT /fhir/Patient?identifier=<system>\|<number>` (or `POST /fhir/Patient`) | `feed.register`: a registration |
| `GET /fhir/Patient/$ihe-pix` | `identity.pix`: PIXm |
| `GET /fhir/Patient?...` | `identity.pdq`: PDQm |
| `POST /fhir/Patient/$match` | `identity.match`: PDQm's scored match |
| `GET /fhir/Patient/<EUID>` | `identity.read`: the person |
| `GET /fhir/Organization`, `/fhir/Location` and the other registry types | `records.registry_read`: the facility registry, only searches that stay inside it ([Part 16](../consent/#trying-to-get-around-it)) |
| anything else under `/fhir` | `records.read` or `records.write`: the shared health record, for clients with a facility code |

It also reads two headers that OpenHIM adds: **`X-OpenHIM-ClientID`**, the client that sent the request, and **`X-OpenHIM-TransactionID`**, the log entry it belongs to. The client ID is the mediator's only source for "who is asking". It never believes what a request body says about who sent it. A third header, `X-User-Token`, can name the person at the facility; [Part 16](../consent/) adds it.

Because the mediator believes `X-OpenHIM-ClientID`, only OpenHIM may reach it. In the workbench it listens on `127.0.0.1` only, where OpenHIM shares the address. Without the workbench, OpenHIM runs in Docker and must reach your computer from outside, so the mediator listens on every interface and your computer's firewall has to keep everyone else away from port 8500 ([Part 15](../security/#what-the-workbench-leaves-open)).

## A first job: patient registrations

A facility registers a patient with IHE PIXm's **Patient Identity Feed** (ITI-104): a conditional update, `PUT /fhir/Patient?identifier=<its system>|<its number>`, with the Patient in the body. The exchange also accepts a plain `POST /fhir/Patient` from systems that cannot send a conditional update, and treats it the same way; only the `PUT` is ITI-104. The record goes to the client registry through `feed.py`. Before it gets there, the mediator checks it and adds to it:

1. **The facility's own number must be there**, exactly once, and a `PUT` must name that same number. A registration from `riverside-clinic` needs an identifier in Riverside's system, `https://healthdataguides.com/ig/clinic/sid/clinic-number`. Besides it, the record may carry only the national ID: another facility's number on it could make that facility's patient look like this one. A facility can only register patients under its own numbers. (The mediator also looks a facility's number up only among that facility's own registrations, so the rule does not rest on this check alone.)
2. **The name is kept as the facility sent it, and a second copy is added for matching.** "Md." and "Mohammad" come before many men's names in Bangladesh, and "Mst." before many women's. They are part of the person's name, often on their national identity card, so the record keeps them. But the client registry's matching rules compare given names ([Part 9](../the-client-registry/)), and to them every "Md." would look like every other "Md.". So the mediator adds a copy of the name with these **name prefixes** moved to `name.prefix`, marked with an extension, and the matching rules read only that copy. A man whose only given name is Mohammad keeps it in the copy too: the mediator never leaves a name with no given name.
3. **Phone numbers are written one way**, in international form: `01711-223344` becomes `+8801711223344`. The matching rules compare phone numbers exactly.
4. **The record says which facility sent it**, in `managingOrganization`, taken from OpenHIM's client ID.

Then it sends the record on with a **conditional update** of its own, `PUT /Patient?identifier=<system>|<number>`, to the client registry. If the client registry has no record with that number, it creates one; if it has, it updates it. Sending the same registration twice changes nothing, which matters when a network drops and a facility's system retries.

ITI-104 can do two more things this exchange does not: merge two records (the facility sends the old one with a `link` of type `replaced-by` pointing to the one that survives) and delete one (a conditional delete). [Part 9](../the-client-registry/#pmir-and-what-this-registry-leaves-out) comes back to merges.

The client registry links records to people in the background, usually within a second or two. The mediator waits for the link, then answers with the person, `Patient/<EUID>`, so the facility learns the patient's enterprise ID straight away. A facility loading thousands of records at once sends `Prefer: return=minimal`, and the mediator answers as soon as each record is stored.

If the registry is not sure whether the patient is someone it already knows, there is no person yet: the mediator answers `202 Accepted` with a warning, and a data steward decides ([Part 9](../the-client-registry/)).

## Run it

```bash
python3 register.py
```

```text
Riverside registers Nasrin Akter, CN-000512: HTTP 201, http://localhost:5001/fhir/Patient/41acc47c-b034-4ec2-bafb-cc0624195e39
Riverside registers Md. Kamal Hossain, CN-000777: HTTP 201
  the client registry keeps: name as sent {"family": "Hossain", "given": ["Md.", "Kamal"]},
    for matching {"family": "Hossain", "given": ["Kamal"], "prefix": ["Md."]},
    phone +8801711223344, managed by Riverside Clinic
the same registration again: HTTP 200, still version 1
Riverside registers under the hospital's numbers: HTTP 422: A registration from riverside-clinic needs exactly one identifier in https://healthdataguides.com/ig/clinic/sid/clinic-number.

OpenHIM's record of Kamal's registration: Successful, mediator properties {'registered': 'https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000777', 'link checks': '1', 'euid': '069bf9d6-7ab0-479f-8861-507c417bf5c4'}
  200  Client registry: create or update the facility's record    PUT  <client registry>/Patient
  200  Client registry: MDM links                                 GET  <client registry>/$mdm-query-links
  200  Client registry: read the golden record                    GET  <client registry>/Patient/1004
  200  Client registry: MDM links                                 GET  <client registry>/$mdm-query-links
  200  Client registry: read the linked records                   GET  <client registry>/Patient
  200  Northbrook HIE mediator                                    PUT  /fhir/Patient?identifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000777
```

Look at what each line shows:

- Nasrin's registration, read from the file `data/generate.py` wrote in Part 3, comes back as `Patient/<EUID>`: the person, not the clinic's record. The **EUID** (enterprise ID) is the identifier the client registry gives each person; its **MDM** module (master data management) links facilities' records to a **golden record** for each person, and the steps in OpenHIM's log below are the mediator asking for those links. [Part 9](../the-client-registry/) explains all three.
- Kamal's name is kept as Riverside sent it, "Md." included, and the copy for matching has "Md." in `prefix`; the phone number gained its country code, and the record names Riverside Clinic as its source, although Riverside's request did not say so.
- The second registration of Kamal Hossain created nothing: still version 1.
- Riverside cannot register a patient under the hospital's numbers.
- OpenHIM's log holds the mediator's story of the request: its properties, and each call it made to the client registry, with the status each returned. The last entry is OpenHIM's own record of the call to the mediator: the ITI-104 `PUT`. EUIDs and resource ids differ on your run.

Open the console's **Transaction Log**, click the latest `PUT /fhir/Patient`, and you will see the same orchestrations, with their request and response bodies.

## Good habits for mediators

- **Stateless.** Keep nothing between requests that you cannot lose. Then you can run two copies behind OpenHIM, and restart one at any time.
- **Idempotent.** Use conditional creates and updates, so that a retried request does not create a second record.
- **Timeouts on every call.** A client registry that hangs should make one request fail, not the whole mediator.
- **Never trust the sender's claims about itself.** Use OpenHIM's client ID, as `feed.py` does for `managingOrganization`.
- **Mind what the log keeps.** Orchestrations include bodies, and bodies contain patient data. Keep them short where they are not needed.

OpenHIM publishes helper libraries for writing mediators in Node.js and Java. None is needed: a mediator is any web service that registers itself, sends heartbeats and answers in this format, in any language.

[Part 6](../patient-identity/) turns to the hardest job the mediator depends on: knowing who a patient is.

## Things to try

1. Register, as Riverside, a man whose only given name is Mohammad: `{"resourceType": "Patient", "identifier": [{"system": "https://healthdataguides.com/ig/clinic/sid/clinic-number", "value": "CN-000901"}], "name": [{"given": ["Mohammad"], "family": "Hossain"}], "gender": "male", "birthDate": "1977-03-02"}`, with `PUT /fhir/Patient?identifier=<system>|CN-000901`. Then read the client registry's copy (`GET localhost:8084/fhir/Patient?identifier=<system>|CN-000901`) and look at its names. In Python, as `register.py` does it: `client("riverside-clinic").put(f"{HIM}/fhir/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000901"}, json=patient, headers={"Content-Type": "application/fhir+json"})`, with `client`, `HIM` and `CLINIC_NUMBER` from `common.py`; `requests` encodes the `|`.

   <details><summary>What you should see</summary>

   `201`, and two names that look the same: `{"family": "Hossain", "given": ["Mohammad"]}` as sent, and the matching copy (with the extension) with `given` still `["Mohammad"]`. The mediator moves name prefixes out of the matching copy only when other given names are left; a name with no given name would match nobody's. A rule that removed "Mohammad" wherever it appeared would store him with no given name at all, so check what a tidying rule leaves when it removes everything it was written to remove.

   </details>

2. Send the same registration as a `POST /fhir/Patient`, and then as a `PUT` whose `identifier` parameter names CN-000902. What does each answer, and why?

   <details><summary>What you should see</summary>

   The `POST` answers `200`: the mediator turns it into the same conditional update, the record already exists, so it is updated (unchanged). The `PUT` with the other number answers `422`, "The PUT names ...CN-000902, but the record's own identifier is ...CN-000901": the URL and the body must agree, or a facility could overwrite one patient's record with another's details.

   </details>

3. Write a rule in `feed.tidy` that refuses a registration whose birth date is in the future, with `422` and a clear message (about five lines; `date.today().isoformat()` compares with `birthDate` as text). Restart the mediator and register a patient born `2099-06-15`. Undo the change with `git checkout mediator/feed.py` (from `examples/hie`, where you are) and restart the mediator again.

   <details><summary>What you should see</summary>

   For example, before `clean = copy.deepcopy(patient)`:

   ```python
   if patient.get("birthDate", "") > date.today().isoformat():
       raise Problem(422, f"The birth date {patient['birthDate']} is in the future.", code="invalid")
   ```

   with `from datetime import date` at the top. The registration answers `422`, "The birth date 2099-06-15 is in the future." Comparing ISO dates as text works because they sort the same way as dates. The district's data has three such registrations ([Part 6](../patient-identity/#things-to-try)), all young children whose birth year was mistyped; a rule at the door stops new ones.

   </details>

## Sources

- OpenHIM, [mediator documentation](https://openhim.org/docs/configuration/mediators) (registration, heartbeats, the `application/json+openhim` response format), checked 24 December 2026.
- IHE ITI, [PIXm ITI-104](https://profiles.ihe.net/ITI/PIXm/ITI-104.html), checked 24 December 2026.
- The guide's own runs of `examples/hie/register.py` and the mediator, 25 December 2026.

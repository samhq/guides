---
title: "The interoperability layer"
description: "OpenHIM as the exchange's front door: clients and roles, channels and routes, how a request is matched, authenticated and routed, the transaction log, and what to keep in it."
sidebar:
  order: 4
  label: "4. The interoperability layer"
---

Every request in the Northbrook exchange enters through one door: OpenHIM, on port 5001. This part shows what happens there, using the configuration `setup.py` made in [Part 3](../your-exchange/).

**OpenHIM** (the Open Health Information Mediator) is an open-source interoperability layer written in Node.js, with MongoDB for storage. Jembi Health Systems, a South African non-profit, started it, and it is used in several national exchanges. It does four things for every request: it finds out **who** is calling, decides **where** the request should go, **sends** it there, and **records** what happened.

## Clients and roles

A **client** is a system that calls the exchange: Riverside Clinic's software, the laboratory's, the shared health record when it sends notifications. Each client has an ID, a way to prove who it is, and one or more **roles**. Channels allow roles, not clients, so adding a fourth hospital means creating one client with the role `facility`, and nothing else changes.

The Northbrook clients:

| Client | Role | Who it is |
|---|---|---|
| `riverside-clinic`, `northbrook-dh`, `southfield-gh` | `facility` | the three facilities' systems |
| `northbrook-lab` | `lab` | the district laboratory's system |
| `shr-notifier` | `notifier` | the shared health record, when it delivers notifications ([Part 13](../notifications/)) |
| `data-steward` | `steward` | the people and tools that look after the registries ([Part 9](../the-client-registry/)) |

A client proves who it is in one of two ways here. With **basic authentication**, it sends its ID and password with every request; OpenHIM keeps only a salted hash of the password. With **mutual TLS**, it presents a certificate during the TLS handshake and OpenHIM looks up the client by the certificate's fingerprint; [Part 15](../security/) sets that up for the laboratory. OpenHIM also supports tokens and JSON Web Tokens, switched off here.

This is how `setup.py` creates a client. The password never leaves your computer; OpenHIM receives the salt and the hash:

```python
salt = secrets.token_hex(16)
digest = hashlib.sha512((password + salt).encode()).hexdigest()
doc = {"clientID": "riverside-clinic", "name": "Riverside Clinic", "roles": ["facility"],
       "passwordAlgorithm": "sha512", "passwordHash": digest, "passwordSalt": salt}
requests.post(f"{HIM_API}/clients", json=doc, auth=(ROOT_USER, root_password))
```

One round of salted SHA-512 is enough for these passwords because they are long and random (18 random bytes each): nobody can guess them from the hash. It would be a poor way to store passwords that people choose, which need a deliberately slow hash such as bcrypt or Argon2. If your exchange's clients are run by people who pick their own passwords, check what your OpenHIM version accepts before relying on it, or use certificates ([Part 15](../security/)).

## Channels and routes

A **channel** says which requests it handles, who may send them, and where they go:

```python
{"name": "Facility registry: read", "priority": 2,
 "urlPattern": r"^/fhir/(Organization|Location|HealthcareService|Practitioner|PractitionerRole|Endpoint|OrganizationAffiliation)(/.*)?$",
 "methods": ["GET"], "allow": ["facility", "lab", "steward"],
 "routes": [{"name": "Northbrook HIE mediator", "host": "localhost", "port": 8500, "type": "http", "primary": True}]}
```

- **`urlPattern`** is a regular expression matched against the request's path (not its query string).
- **`methods`** limits the HTTP methods. A request with another method does not match this channel.
- **`allow`** lists the roles (or client IDs) that may use it.
- **`priority`**: when several channels match, the lowest number wins.
- **`routes`** are where the request goes. A channel can have several; the **primary** route's answer goes back to the client, and the others receive a copy. A route can rewrite the path with **`pathTransform`**, a `sed`-style substitution: the steward channel turns `/registry/...` into `/fhir/...` on the way to the client registry.

When a request arrives, OpenHIM authenticates the client, finds the matching channel with the lowest priority number, checks the client's roles against `allow`, and forwards the request to the routes. It removes the client's credentials and adds headers of its own: `X-OpenHIM-ClientID` (who sent it) and `X-OpenHIM-TransactionID` (the log entry). Services behind OpenHIM trust these headers, which is why nothing behind OpenHIM may be reachable from outside it.

## The Northbrook channels

Run the lab:

```bash
python3 iol.py
```

```text
channels, in the order OpenHIM tries them:
  1  Client registry: data steward      ^/registry/.*$                               GET,POST        roles steward                  -> localhost:8084
  1  Client registry: patients          ^/fhir/Patient(/[^/]+)?$                     GET,POST,PUT    roles facility,lab,steward     -> localhost:8500
  1  Notifications: northbrook-dh       ^/notify/northbrook-dh(/.*)?$                POST,PUT        roles notifier                 -> localhost:8602
  1  Notifications: northbrook-lab      ^/notify/northbrook-lab(/.*)?$               POST,PUT        roles notifier                 -> localhost:8604
  1  Notifications: riverside-clinic    ^/notify/riverside-clinic(/.*)?$             POST,PUT        roles notifier                 -> localhost:8601
  1  Notifications: southfield-gh       ^/notify/southfield-gh(/.*)?$                POST,PUT        roles notifier                 -> localhost:8603
  2  Facility registry: changes         ^/fhir/(Organization|Location|HealthcareServ POST,PUT,DELETE roles steward                  -> localhost:8080
  2  Facility registry: read            ^/fhir/(Organization|Location|HealthcareServ GET             roles facility,lab,steward     -> localhost:8500
  3  Shared health record               ^/fhir(/.*)?$                                GET,POST,PUT,DELETE roles facility,lab             -> localhost:8500
```

Read it from the bottom up. Everything under `/fhir` goes to the mediator on port 8500, which resolves patients before anything reaches the shared record ([Part 5](../mediators/)). Two kinds of path are carved out with higher priority:

- **Patients** (`/fhir/Patient` and `/fhir/Patient/<id>`) go to the mediator too, but on their own channel, so the log separates identity traffic from clinical traffic, and so a different set of roles could be allowed. `/fhir/Patient/<id>/$summary` has three segments and falls through to the shared record channel, where it belongs.
- **The facility registry** has two channels: reading it and changing it, with different roles, so the exchange itself enforces that only the steward edits the registry. The FHIR server never has to know about roles. Reads go to the mediator, although there is no patient to resolve, because the registry shares a server with the shared record and FHIR searches can follow references. `GET /fhir/Organization?_revinclude=Task:owner` asks for the organisations and every Task that names one as its owner; sent straight to the server, it would hand any facility the orders of patients whose consent denies it everything. The mediator passes only searches that stay inside the registry ([Part 16](../consent/#trying-to-get-around-it)). Changes go straight to the server, but only to a resource type or one resource (`/fhir/Organization` or `/fhir/Organization/<id>`): HAPI also answers searches sent as `POST /fhir/Organization/_search`, which must not get round the mediator either. A facility could also try a transaction Bundle, sent to the shared record's channel, that writes an Organization. The mediator refuses registry resources in any write, so that fails too.

The steward's channel reaches the client registry's FHIR operations directly, and each facility's notifications have a channel that only the shared record's notifier may use.

The rest of the lab's output:

```text
Riverside reads the facility registry: HTTP 200, found nothing yet (run facilities.py)
  wrong password                     HTTP 401
  no password                        HTTP 401
  a facility changes the registry    HTTP 401
  a path no channel matches          HTTP 404

OpenHIM's record of Riverside's request (transaction 6b2e6474ae90b5b9bf7de481):
  request   GET /fhir/Organization?identifier=https%3A%2F%2Fhealthdataguides.com%2Fig%2Fclinic%2Fsid%2Forganization%7CNORTHBROOK-DH
  response  200, 378 characters, 68 ms; status Successful
```

The transaction ID and the timing differ on every run. Notice that OpenHIM answers 401 both to a bad password and to a good client on a channel it may not use. It does not tell a caller which channels exist for other roles.

## The transaction log

Every request that passes authentication becomes a **transaction** in OpenHIM's log: the client, the channel, the request and response (with their bodies, if the channel says so), the timing, the status, and anything a mediator added. The statuses you will see:

| Status | Meaning |
|---|---|
| Successful | the primary route answered with a 2xx |
| Completed | the route answered, but not with a 2xx (a 404 or a 422, for example) |
| Completed with error(s) | the primary route answered, but a secondary route failed |
| Failed | the route could not be reached, or answered with a 5xx |
| Processing | still in progress |

The log is the exchange's memory. When a clinic says "we sent that result yesterday", the log shows whether it arrived, what the shared record answered, and how long it took. From the console you can open any transaction and re-run it: useful after fixing a service that was down.

The log is also a copy of every clinical record that crossed the exchange, if the channels keep bodies (all the Northbrook channels do, so you can see them while learning). A copy is as sensitive as the record itself; the analytics guide's [privacy principles](../../analytics/privacy-principles/) apply to it as much as to any dataset. A real exchange decides deliberately: keep bodies on channels where they help support staff, drop or shorten them where they do not, and delete them after a set time. OpenHIM truncates very large bodies, and can remove old bodies on a schedule while keeping the rest of each transaction. Who may read the log is part of the same decision: the console's users can see everything in it.

## Reading the log from code

The examples read the log through OpenHIM's API, as root:

```python
log = admin().get(f"{HIM_API}/transactions", params={
    "filterRepresentation": "full", "filterLimit": 20,
    "filters": json.dumps({"request.path": "/fhir/Organization", "response.status": 200})}).json()
```

`filters` is a MongoDB query on the transaction's fields, and `filterRepresentation=full` includes the bodies and the mediator's details. OpenHIM 8.5.0 does not honour every MongoDB operator: `$ne` works, but a `$regex` is dropped without an error, so `{"request.path": {"$regex": "^/nonexistent"}}` matches every transaction, as many as `filterLimit` allows. Filter by exact values, or by the channel's `_id` (`channelID`), or filter in Python. The console's **Transaction Log** page shows the same, with filters for channel, client, status and time.

## What else OpenHIM can do

Not used in this guide, but worth knowing:

- **Other channel types.** Besides HTTP, OpenHIM can listen on raw TCP or TLS ports, for systems that send HL7 version 2 messages over MLLP (FHIR [Part 28](../../fhir/hl7-v2/) explains MLLP), and can poll a service on a schedule.
- **Alerts.** It can email or text a group of users when a channel's transactions fail or return particular status codes.
- **Reports and metrics.** Daily and weekly summaries, and per-channel counts and response times in the console.
- **Re-running.** Any logged transaction can be sent again, from the console or through the API (`POST /tasks` with the transaction IDs); OpenHIM records the re-run as a new transaction that points at the original. That is OpenHIM's answer to a service that was down. It does not queue requests by itself: if the mediator is down, the facility gets an error and the transaction is marked Failed until someone re-runs it. Exchanges that must accept work while a service is down put a queue between them (a message broker such as Kafka or RabbitMQ), so the sender's request is stored and delivered later; [Part 18](../in-production/#facilities-that-go-offline) comes back to this.

[Part 5](../mediators/) builds the piece OpenHIM leaves to you: the logic that makes a request mean the same thing everywhere.

## Things to try

1. Write a short script that asks OpenHIM's log for every transaction Southfield General Hospital sent that did not succeed, and prints each one's method, path, response status and channel. Use `admin()` and the `filters` parameter above. Two things to know: a transaction's `clientID` and `channelID` are OpenHIM's internal `_id`s, not names (get them from `/clients` and `/channels`), and `filters` accepts MongoDB operators such as `{"$ne": "Successful"}`.

   <details><summary>What you should see</summary>

   For example:

```python
import json
from common import HIM_API, admin

s = admin()
client_id = {c["clientID"]: c["_id"] for c in s.get(f"{HIM_API}/clients").json()}["southfield-gh"]
channel = {c["_id"]: c["name"] for c in s.get(f"{HIM_API}/channels").json()}
log = s.get(f"{HIM_API}/transactions", params={"filterLimit": 1000, "filters": json.dumps(
    {"clientID": client_id, "status": {"$ne": "Successful"}})}).json()
for t in log:
    print(t["status"], t["request"]["method"], t["request"]["path"], t["response"]["status"], channel[t["channelID"]])
```

At this point in the guide, nothing: Southfield has not sent anything yet. After [Part 16](../consent/) there are 60, all `Completed` with `400`, `401`, `403` or `422`: Southfield's attempts to get around consent, each one logged. Each further run of the labs adds as many again. `filterLimit` caps the answer, without saying that more exist: with a limit of 100, a third run would show 100, not 180. Asking with the client's name instead of its `_id` fails with a 500 and a "Cast to ObjectId failed" message.

   </details>

2. Re-run a failed transaction. Stop the mediator, send `curl -s -u "riverside-clinic:$PASS" "localhost:5001/fhir/Patient?given=Nasrin&family=Akter" -o /dev/null -w "%{http_code}\n"`, start the mediator again, then re-run the failed transaction with `admin().post(f"{HIM_API}/tasks", json={"tids": [<its _id>], "batchSize": 1, "paused": False})`.

   <details><summary>What you should see</summary>

   The request while the mediator is down gets `500`, and its transaction is **Failed**. `POST /tasks` answers `201` ("created task with id ..."). A few seconds later the log has a new transaction for the same request, **Successful**, whose `parentID` is the failed one; the failed transaction stays Failed, with the new one in its `childIDs`. Nothing reaches Riverside: the answer to a re-run goes into the log, not back to whoever sent the original, so re-running suits writes that must arrive, and Riverside's system would have retried a read itself.

   </details>

3. A fourth hospital joins the district. Without running anything, list what you would add or change in OpenHIM, and what you would not.

   <details><summary>What you should see</summary>

   One client, with the role `facility` and its own password or certificate, and, if it wants notifications, one notification channel and an inbox address ([Part 13](../notifications/)). No other channel changes, because channels allow roles, not clients. Outside OpenHIM, the mediator needs to know the hospital's patient number system and its facility code (`common.py` and `mediator/consent.py`), as the capstone's first extension shows.

   </details>

## Sources

- OpenHIM, [documentation](https://openhim.org/docs/introduction/about): clients, channels, the transaction log and tasks, checked 24 December 2026.
- The guide's own runs of `examples/hie/iol.py`, 25 December 2026.

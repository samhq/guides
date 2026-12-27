---
title: "Subscriptions and Bulk Data, hands-on"
description: "Be told when data changes, with an R4 rest-hook Subscription and a receiver of your own; then export a population with Bulk Data's kick-off, poll and download, on the lab's server."
sidebar:
  order: 20
  label: "20. Subscriptions and Bulk Data"
---

[Part 15](../beyond-basic-rest/) described two features for jobs that plain requests do badly: **Subscriptions**, so a system is told when data changes instead of asking again and again, and **Bulk Data**, which exports a whole population at once. This part runs both against the lab's HAPI server: a receiver that is notified of new blood pressure readings, and an export of what the run created.

## Run it

The workbench's `fhir` profile turns both features on (`hapi.fhir.subscription.resthook_enabled` and `hapi.fhir.bulk_export_enabled`; with the plain `docker run` line from [Part 19](../your-own-server/), add them with `-e`). From `examples/fhir`:

```bash
python3 subscriptions/run.py
```

The export step waits for the server's background job, so the whole run takes about two minutes.

## A Subscription

An R4 Subscription says *what* to watch, as a search, and *where* to send a notification. The script subscribes its receiver to one patient's blood pressure readings:

```json
{
  "resourceType": "Subscription",
  "status": "requested",
  "reason": "Notify the clinic app of Amina's new blood pressure readings",
  "criteria": "Observation?subject=Patient/2709&code=http://loinc.org|85354-9",
  "channel": {
    "type": "rest-hook",
    "endpoint": "http://localhost:8075/notify",
    "payload": "application/fhir+json",
    "header": ["Authorization: Bearer receiver-secret-1"]
  }
}
```

| Element | Here | Means |
| --- | --- | --- |
| `criteria` | a search | any created or updated resource that this search would find triggers a notification |
| `channel.type` | `rest-hook` | the server makes an HTTP request to your endpoint (others: `websocket`, `email`, `message`) |
| `channel.payload` | `application/fhir+json` | send the resource itself; leave it out and the server sends an empty notification, and you fetch what changed |
| `channel.header` | an `Authorization` header | sent with every notification, so the receiver can tell the server from anyone else |
| `status` | `requested` | the server checks the Subscription and makes it `active`, or `error` if it cannot |

The receiver is a small web server in the script. It refuses notifications without the agreed header and stores the rest:

```python
class Receiver(BaseHTTPRequestHandler):
    def do_PUT(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.headers.get("Authorization") != SECRET:
            self.send_response(401)
        else:
            received.append((self.command, self.path, json.loads(body) if body else None))
            self.send_response(200)
        self.end_headers()
```

Then the script records a blood pressure and a weight for the patient:

<!-- check-output dir=examples/fhir run="python3 subscriptions/run.py" mask="(Subscription|Observation)/\d+" mask="_jobId=\S+" mask="after \d+ polls?, \d+ s" mask="Observation \d+, Patient \d+" -->
```text
== Subscriptions: tell me when Amina has a new reading
ok   the server turns the Subscription from requested to active: Subscription/2710
ok   one notification: the blood pressure, not the weight: PUT /notify/Observation/2711
ok   it carries the whole resource, as the payload asked
...
```

HAPI delivers a rest-hook with a payload as a `PUT` to the endpoint, followed by the resource's type and id. The ids vary between runs.

Three things every receiver must assume:

- **Notifications can be missed.** The receiver may be down, or the server may give up after retries. Reconcile now and then with a search on `_lastUpdated` since the last time you were sure ([Part 25](../building-apps-and-libraries/#offline-first-and-mobile-apps) uses the same idea for offline apps).
- **Notifications can repeat and arrive out of order.** Process them so that the same one twice does no harm, and compare versions or times before overwriting.
- **Whoever can create Subscriptions can watch data.** A Subscription is a standing search that pushes results out; creating one needs the same authorisation as reading the data, and the endpoint must be one you trust. The lab's server lets anyone create one, like everything else on it ([Part 23](../securing-a-server/)).

R5 redesigned Subscriptions around published topics, and the **Subscriptions R5 Backport** IG brings that design to R4 servers that support it ([Part 15](../beyond-basic-rest/#subscriptions-getting-notified-of-changes)). The receiver's job is the same. The [HIE guide's notifications](../../hie/notifications/) build an exchange's notifications on R4 Subscriptions like this one.

## A Bulk Data export

Bulk Data exports many resources at once, as files, in three steps: kick off, poll, download. The script exports the Patients and Observations created since it started:

```bash
curl -s -i "http://localhost:8080/fhir/\$export?_type=Patient,Observation&_since=2026-12-24T12:10:00%2B00:00" \
  -H 'Accept: application/fhir+json' -H 'Prefer: respond-async'
```

The `+` of the time zone is written `%2B`: in a URL's query, a plain `+` means a space, and the server would refuse the time with `400`. (Python's `requests`, which the script uses, encodes it for you.) Use a time a little before you ran the script.

<!-- check-output dir=examples/fhir run="python3 subscriptions/run.py" mask="(Subscription|Observation)/\d+" mask="_jobId=\S+" mask="after \d+ polls?, \d+ s" mask="Observation \d+, Patient \d+" -->
```text
...
== Bulk Data: export what this run created
ok   kick-off: 202 Accepted, with a status URL in Content-Location: http://localhost:8080/fhir/$export-poll-status?_jobId=a1939301-b8cd-4d...
ok   poll: 202 while it runs, then 200 with a manifest: after 2 polls, 120 s
ok   download: one NDJSON line per resource: Observation 2, Patient 1
...
```

The export asks for what changed since two seconds before the script started, so the counts are 2 Observations and 1 Patient when nothing else ran just before it; another lab's resources from those seconds, such as [Part 19](../your-own-server/)'s patients, are counted too. The job id and the timing vary.

- **Kick off.** `Prefer: respond-async` is required: the server answers `202 Accepted` at once, with a status URL in `Content-Location`. `_type` limits the resource types and `_since` the time; there are other kick-off parameters, such as `_typeFilter`, which sends a search per type.
- **Poll.** The status URL answers `202` while the job runs, with a `Retry-After` header saying when to ask again (HAPI says two minutes; the script obeys it), then `200` with a **manifest**: the time the export reflects (`transactionTime`), and a list of output files, one or more per resource type.
- **Download.** Each file is **NDJSON**: one resource per line, ready to load into a database or an analytics tool line by line. HAPI serves them as Binary resources.

The manifest says `"requiresAccessToken": true`: on a secured server the files need the same token as the export. Exports are usually run by a backend service with `system/` scopes ([Part 14](../security/#backend-services)), and a full export of a large server takes hours, which is why it is a background job. The [analytics guide](../../analytics/from-records-to-tables/) loads exports like this into tables, incrementally, with `_since`.

## Things to try

These change `subscriptions/run.py`; undo each change afterwards with `git checkout subscriptions/run.py`.

1. Change the Subscription's criteria to `Observation?subject=Patient/{pid}` (any code) and run the script again. How many notifications arrive now?

   <details><summary>What you should see</summary>

   Two: the blood pressure and the weight, so the check that expects one prints `FAIL`, as it should. The criteria are a search, and every new or changed resource it would find triggers one. Narrow criteria keep receivers from drowning; a criteria with no patient at all (`Observation?code=…`) would notify you of every patient's readings, which is also why creating Subscriptions must need authorisation.

   </details>

2. Leave out `channel.payload` and run it again. What does the receiver get?

   <details><summary>What you should see</summary>

   An empty `POST` to the endpoint itself (`/notify`), with no resource and no id: the receiver learns *that* something matching its criteria changed, and must search for it, with its own credentials. The script's last check expects a payload, so it prints `FAIL` here, which is expected. That is the safer choice when the channel is less protected than the server, because no clinical data travels in the notification itself.

   </details>

3. Kick off an export with `_type=Patient` only, and look at the manifest's `output`.

   <details><summary>What you should see</summary>

   One entry, of type `Patient`, with as many lines as the server has patients created or changed since `_since`. Ask only for the types you need: exports are big, and every extra type is more data to protect.

   </details>

## Sources

- HL7 FHIR R4, *Subscription* and its rest-hook channel ([hl7.org/fhir/R4/subscription.html](https://hl7.org/fhir/R4/subscription.html)); HL7, *Subscriptions R5 Backport* 1.1.0 ([hl7.org/fhir/uv/subscriptions-backport](https://hl7.org/fhir/uv/subscriptions-backport/)).
- HL7, *Bulk Data Access* 4.0.0: kick-off, status, manifest and NDJSON output ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/)).
- HAPI FHIR 9.0.0 and the starter's settings `hapi.fhir.subscription.resthook_enabled` and `hapi.fhir.bulk_export_enabled`, run with `subscriptions/run.py`, December 2026.

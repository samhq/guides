---
title: "Notifications"
description: "Tell facilities when something happens: a FHIR rest-hook subscription in the shared record, created through the exchange, with the mediator deciding where notifications go, delivered through OpenHIM to a facility's inbox, and logged."
sidebar:
  order: 13
  label: "13. Notifications"
---

So far facilities have asked: "what results does Nasrin have?" But Riverside Clinic does not know when to ask. It would have to ask about every patient, every few minutes, forever. Better for the shared record to say so when something happens. That is a **subscription**: "tell me when a resource like this appears".

## FHIR subscriptions

A FHIR **Subscription** resource holds three things:

- **`criteria`**: a search, such as `DiagnosticReport?patient=Patient/<EUID>&status=final`. When a resource is created or updated and matches the search, the server notifies.
- **`channel`**: how to notify. Here `rest-hook`: the server sends an HTTP request to an `endpoint`, with any `header` lines given (for example credentials), and with the resource itself if `payload` is set.
- **`status`**: `requested` when created; the server sets it to `active` once it has checked the subscription, or to `error` if notifications keep failing.

This is the FHIR R4 way, and the one HAPI 9.0.0 supports out of the box. FHIR R5 redesigned subscriptions around named **topics** (SubscriptionTopic), and the Subscriptions R5 Backport implementation guide brings topics to R4 servers. The idea is the same; the topics make it easier to say exactly what a subscriber may subscribe to.

## Where notifications go

A subscription is also a way to make the SHR send data somewhere. If a facility could write any endpoint it liked, it could point the SHR at a server of its own, with a criteria that matches every patient. So in this exchange the mediator does not trust the request: when a facility creates a Subscription, `records.py` replaces the channel.

```python
channel["type"] = "rest-hook"
resource_type, _, query = sub.get("criteria", "").partition("?")
if query:
    params = search_params(ex, dict(parse_qsl(query)))
    sub["criteria"] = f"{resource_type}?{urlencode(params, safe='/|:')}"
channel["endpoint"] = f"{HIM}/notify/{ex.client_id}"
channel["header"] = [f"Authorization: Basic {shr_notifier_credentials}"]
```

- The **criteria** get the same patient resolution as any search: Riverside can subscribe by its own patient number.
- The **endpoint** is the exchange's own notification channel for the facility that asked, `/notify/riverside-clinic`. The facility's name comes from OpenHIM, not from the request.
- The **header** carries the credentials of the `shr-notifier` client, so that the SHR can pass OpenHIM's front door. The mediator removes the header from every Subscription it returns: the SHR must not hand out its own password.

From there the path is ordinary: the SHR calls OpenHIM, OpenHIM checks the `shr-notifier` client is allowed on that facility's channel ([Part 4](../the-interoperability-layer/)), forwards the notification to the facility's inbox, and logs it. If the facility's system is down, the transaction fails in the log, where support staff can see it and re-run it once the system is back.

## The inbox

`receiver.py` stands in for Riverside's system: a few lines of web server that write every notification to `out/notifications/riverside-clinic.jsonl`. A real clinic system would add the result to the patient's chart and to a clinician's list of things to look at.

## Run it

```bash
python3 notifications.py
```

```text
Riverside subscribes: HTTP 201
  criteria  DiagnosticReport?patient=Patient/35bf944c-d04f-4249-bc65-576ffd7ad3a9&status=final
  endpoint  http://localhost:5001/notify/riverside-clinic  (set by the exchange, not by Riverside)
  status    active; header shown to Riverside: False

Northbrook DH reports an HbA1c for DH-80431: HTTP 201
Riverside's inbox: PUT /notify/riverside-clinic/DiagnosticReport/2752
  Hemoglobin A1c/Hemoglobin.total in Blood: HbA1c 6.1%: in the prediabetes range.
OpenHIM logged the delivery: PUT /notify/riverside-clinic/DiagnosticReport/2752 -> 200 (Successful)
```

Follow the notification:

1. Riverside asked to be told about final DiagnosticReports for CN-000512, and to have them sent to an address of its own choosing. The SHR received criteria by EUID and the exchange's endpoint instead.
2. The SHR checked the subscription and made it `active`. The copy Riverside reads back has no `header`.
3. The hospital reported an HbA1c, naming the patient by DH-80431.
4. The SHR matched the report against the subscription and sent it with `PUT /notify/riverside-clinic/DiagnosticReport/<id>`. HAPI adds the resource's type and id to the endpoint, which is why the channel's pattern accepts anything after `/notify/riverside-clinic`.
5. OpenHIM logged the delivery as a transaction of the `shr-notifier` client.

The script starts the inbox if it is not running. Leave it running: [Part 14](../orders-and-referrals/) sends Riverside another notification.

## Notification design

- **Send the resource, or only say "something changed"?** Sending the resource (`payload` set) saves a round trip, but puts clinical data on the wire to the subscriber. With no payload, the notification is empty and the subscriber reads the resource through the exchange, with all the usual checks, consent included. For data under consent rules, the second is safer: this exchange's consent checks happen on reads ([Part 16](../consent/)), and a notification with a payload skips them.
- **Who may subscribe to what?** Here any facility may subscribe to anything it could search for. A real exchange would limit subscriptions to patients the facility has a care relationship with, and to the resource types it needs.
- **Missed notifications.** A rest-hook notification is sent once. If the subscriber missed some, it needs a way to catch up: a search with `_lastUpdated=gt<last time it heard>`. The R5-style topic subscriptions add event numbers so that a subscriber can detect gaps.

[Part 14](../orders-and-referrals/) uses the same machinery for work that crosses facilities: a laboratory order and a referral.

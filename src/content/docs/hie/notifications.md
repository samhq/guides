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

This is the FHIR R4 way. FHIR R5 redesigned subscriptions around named **topics** (SubscriptionTopic), and the Subscriptions R5 Backport implementation guide brings topics to R4 servers. The idea is the same; the topics make it easier to say exactly what a subscriber may subscribe to, and add event numbers so a subscriber can notice what it missed. The FHIR guide's [beyond basic REST](../../fhir/beyond-basic-rest/) suggests new R4 work prefer the backport where the server supports it. HAPI 9.0.0 does so only in part: its documentation says that in the R4 backport the SubscriptionTopic resource is not supported, and an R4 server sends topic notifications only when its own code raises them. Criteria subscriptions are what HAPI's R4 server evaluates by itself, so this exchange uses them. The FHIR guide's [Part 20](../../fhir/subscriptions-and-bulk-data/) builds one against a plain FHIR server.

## Where notifications go

A subscription is also a way to make the SHR send data somewhere. If a facility could write any endpoint it liked, it could point the SHR at a server of its own, with a criteria that matches every patient. And a notification goes from the SHR to the facility without passing the mediator, so the consent checks of [Part 16](../consent/), which run on reads, never see it. So in this exchange the mediator does not trust the request. Before it stores a Subscription, `policy.py` checks the criteria: one clinical resource type, one patient, and, if the type has one, a `status`; nothing else ([Part 16](../consent/#what-the-exchange-forwards)). Then `records.py` replaces the channel:

```python
resource_type, _, query = sub.get("criteria", "").partition("?")
params = search_params(ex, dict(parse_qsl(query)))
sub["criteria"] = f"{resource_type}?{urlencode(params, safe='/|:,')}"
sub["channel"] = {"type": "rest-hook", "endpoint": f"{HIM}/notify/{ex.client_id}",
                  "header": [f"Authorization: Basic {shr_notifier_credentials}"]}
```

- The **criteria** get the same patient resolution as any search: Riverside can subscribe by its own patient number. A subscription with no patient in it, to a type that is not a clinical record (Consent, AuditEvent, Subscription), or with any other parameter, such as a `code`, is refused with `403`. A code would turn even an empty notification into news: "a depression diagnosis was just stored for her".
- The **endpoint** is the exchange's own notification channel for the facility that asked, `/notify/riverside-clinic`. The facility's name comes from OpenHIM, not from the request.
- There is **no payload**: the new channel has none, whatever the request asked for. The SHR sends an empty notification, and the facility reads what changed through the exchange, where consent applies.
- The **header** carries the credentials of the `shr-notifier` client, so that the SHR can pass OpenHIM's front door. The mediator removes the header from every Subscription it returns: the SHR must not hand out its own password.

From there the path is ordinary: the SHR calls OpenHIM, OpenHIM checks the `shr-notifier` client is allowed on that facility's channel ([Part 4](../the-interoperability-layer/)), forwards the notification to the facility's inbox, and logs it. If the facility's system is down, the transaction fails in the log, where support staff can see it. An empty notification cannot be re-run (exercise 2 shows why), so the facility catches up with a search once it is back.

## The inbox

`receiver.py` stands in for Riverside's system: a few lines of web server that write every notification to `out/notifications/riverside-clinic.jsonl`. A real clinic system would add the result to the patient's chart and to a clinician's list of things to look at.

## Run it

```bash
python3 notifications.py
```

<!-- check-output dir=examples/hie run="python3 notifications.py" mask="Patient/[0-9a-f-]{36}" mask="for DH-80431: HTTP 20[01]" -->
```text
Riverside subscribes: HTTP 201
  Riverside asked for criteria DiagnosticReport?patient.identifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|CN-000512&status=final
                    endpoint https://wherever-i-like.example/, payload application/fhir+json
  the exchange stored:
  criteria  DiagnosticReport?patient=Patient/d56371e3-a6d6-4232-8363-c8816d235176&status=final
  endpoint  http://localhost:5001/notify/riverside-clinic  (set by the exchange, not by Riverside)
  status    active; payload: none; header shown to Riverside: False

Northbrook DH reports an HbA1c for DH-80431: HTTP 201
Riverside's inbox: POST /notify/riverside-clinic, carrying no resource
Riverside reads what is new through the exchange: 1 report
  Hemoglobin A1c/Hemoglobin.total in Blood: HbA1c 6.1%: in the prediabetes range.
OpenHIM logged the delivery: POST /notify/riverside-clinic -> 200 (Successful)
```

The EUID differs on your run, and run again, the hospital's report is updated (`HTTP 200`) rather than created. Follow the notification:

1. Riverside asked to be told about final DiagnosticReports for CN-000512, sent with the resource itself to an address of its own choosing (the first two lines). The SHR received criteria by EUID, the exchange's endpoint, and no payload.
2. The SHR checked the subscription and made it `active`. The copy Riverside reads back has no payload and no `header`.
3. The hospital reported an **HbA1c**, naming the patient by DH-80431. HbA1c is a blood test of the average blood sugar over the past two to three months; 6.1% is in the prediabetes range, 5.7% to 6.4%.
4. The SHR matched the report against the subscription and notified Riverside with an empty `POST /notify/riverside-clinic`: it says only "something matching your subscription changed". (With a payload, HAPI 9.0.0 sends a `PUT` to the endpoint with the resource's type and id added, which is why the channel's pattern accepts anything after `/notify/riverside-clinic` and allows both methods. FHIR only says a rest-hook makes an HTTP request to the endpoint; servers differ in the details.)
5. Riverside asked the exchange, with its own credentials, for final reports about Nasrin stored since just before the hospital wrote: the catch-up search of exercise 3. That read passed the consent checks.
6. OpenHIM logged the delivery as a transaction of the `shr-notifier` client. The script finds it by the channel's `_id`: OpenHIM 8.5.0 ignores a MongoDB `$regex` in its log filters ([Part 4](../the-interoperability-layer/#reading-the-log-from-code)).

The script starts the inbox if it is not running. Leave it running: [Part 14](../orders-and-referrals/) sends Riverside another notification.

## Notification design

- **Send the resource, or only say "something changed"?** Sending the resource (`payload` set) saves a round trip, but puts clinical data on the wire to the subscriber, past the exchange's consent checks, which happen on reads ([Part 16](../consent/)). With no payload, the notification is empty and the subscriber reads the resource through the exchange, with all the usual checks. This exchange allows only the second. An empty notification still says that something matching the criteria happened, which is why the criteria may name only one patient's records of one type, and their status.
- **Who may subscribe to what?** Here a facility may subscribe to one patient's clinical records of one type, by status; it does not have to treat that patient. A real exchange would also limit subscriptions to patients the facility has a care relationship with, and to the resource types it needs.
- **Missed notifications.** A rest-hook notification is sent once. If the subscriber missed some, it needs a way to catch up: a search with `_lastUpdated=gt<last time it heard>`. The R5-style topic subscriptions add event numbers so that a subscriber can detect gaps.
- **After a merge.** A subscription's criteria name the person's EUIDs as they were when it was made. If the steward later merges that person into another, new records go under the surviving EUID, which the criteria do not name, so the subscription stops matching them, with no error. Subscribe again after a merge ([Part 9](../the-client-registry/#after-a-merge)).

[Part 14](../orders-and-referrals/) uses the same machinery for work that crosses facilities: a laboratory order and a referral.

## Things to try

1. Try to subscribe, as Riverside, to every final DiagnosticReport in the district (criteria `DiagnosticReport?status=final`), and then to Nasrin's Consents (`Consent?patient.identifier=<clinic number system>|CN-000512`). What does the exchange answer, and why?

   <details><summary>What you should see</summary>

   `403` both times, before anything reaches the shared record. The first: "A subscription's criteria must name one patient (patient, subject, patient.identifier or subject.identifier): a facility may not be told about everyone's records." The second: "A facility may subscribe only to clinical records, not to Consent." Even an empty notification says that something matching happened, so a subscription to everyone's reports would tell Riverside about patients it may know nothing of, and one on Consents would tell it when a patient changes her mind at another facility.

   </details>

2. Stop Riverside's inbox (`pkill -f "receiver.py riverside-clinic"`), have the hospital send another result, and look at OpenHIM's log. Then start the inbox again (`python3 receiver.py riverside-clinic > out/receiver.log 2>&1 &`) and re-run the failed transaction as in [Part 4](../the-interoperability-layer/).

   <details><summary>What you should see</summary>

   The hospital's write still succeeds (`201`): the shared record stores the report whatever happens to notifications. In OpenHIM's log, the delivery from `shr-notifier` is **Failed**, with status `500`. In our run HAPI did not try again, and the inbox received nothing when it came back. Re-running does not help either: the notification has no body, so OpenHIM marks the transaction `canRerun: false`, and `POST /tasks` answers `201` but sends nothing. The subscription stays `active`, and the next result is delivered as usual. So a missed notification is simply gone, and the catch-up search of exercise 3 is how Riverside learns what it missed. Since a notification carries no data, receiving one twice does no harm: it only starts another catch-up search.

   </details>

3. Write the catch-up search Riverside would run after its inbox was down for an hour: final DiagnosticReports for Nasrin, updated since a given time. Run it through the exchange.

   <details><summary>What you should see</summary>

   For example, with `since` the time the inbox went down, in ISO form:

```python
r = client("riverside-clinic").get(f"{HIM}/fhir/DiagnosticReport", params={
    "patient.identifier": f"{CLINIC_NUMBER}|CN-000512", "status": "final", "_lastUpdated": f"gt{since}"})
```

It returns the reports for Nasrin updated after that time, from any facility, through the exchange, so consent applies. Give `since` to the millisecond, as `notifications.py` does: in a FHIR search a time is a range, so `gt` with a time in whole seconds means after the end of that second. `_lastUpdated` is the shared record's own time of storage, not the report's `issued` time, which is what a catch-up needs: a report issued yesterday but sent today is still news.

   </details>

## Sources

- HL7, [FHIR R4 Subscription](https://hl7.org/fhir/R4/subscription.html) and [Subscriptions R5 Backport](https://hl7.org/fhir/uv/subscriptions-backport/), checked 24 December 2026.
- HAPI FHIR, [SubscriptionTopicDispatcher](https://hapifhir.io/hapi-fhir/apidocs/hapi-fhir-jpaserver-subscription/ca/uhn/fhir/jpa/topic/SubscriptionTopicDispatcher.html) (on R4 topic support), checked 25 December 2026.
- MedlinePlus (US National Library of Medicine), [Hemoglobin A1C (HbA1c) test](https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/), for what HbA1c measures and its ranges, checked 25 December 2026.
- The guide's own runs of `examples/hie/notifications.py`, 25 December 2026.

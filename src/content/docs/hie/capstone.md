---
title: "Capstone: the Northbrook exchange, end to end"
description: "Run the whole exchange from nothing: OpenHIM, the mediator, the client registry, the facility registry, the shared record, documents, notifications, orders, security and consent. Follow Nasrin from clinic to hospital and back, check everything with one command, then extend it."
sidebar:
  order: 17
  label: "17. Capstone"
---

This part runs the whole Northbrook exchange from empty servers, the way a new team member would on their first day, then asks you to extend it. Every step is checked in CI on every change to the guide.

## Start everything

In the workbench folder:

```bash
docker compose --profile hie down -v && rm -f ../examples/hie/.secrets.json
docker compose --profile hie up -d
docker compose exec tools bash
cd examples/hie
until curl -sf localhost:8080/fhir/metadata >/dev/null && curl -sf localhost:8084/fhir/metadata >/dev/null; do sleep 5; done
python3 setup.py && python3 data/generate.py
mkdir -p out
python3 mediator/server.py > out/mediator.log 2>&1 &
```

The mediator writes its log to `out/mediator.log`; `mkdir -p out` makes the folder on a fresh copy, where it does not exist yet.

Without the workbench, use `docker compose -f examples/hie/docker-compose.yml` instead, and set `HIE_CALLBACK_HOST=host.docker.internal` before running the scripts ([Part 3](../your-exchange/)).

## Nasrin, from clinic to hospital and back

**1. The clinic registers her.** Riverside Clinic has known Nasrin Akter for two years. Its system registers her with the exchange; the mediator tidies the record, the client registry gives her an enterprise ID, and Riverside learns it in the answer ([Part 5](../mediators/)).

```bash
python3 register.py
```

**2. The district's records arrive.** Every facility sends its registrations; the client registry links them, cautiously; the steward's helper settles the clear cases and leaves the rest for review ([Part 9](../the-client-registry/)).

```bash
python3 registry/load.py
python3 registry/steward.py --apply && python3 registry/steward.py --apply
python3 registry/measure.py
```

**3. The facilities are listed.** The ministry's steward loads the facility registry: where everything is, who works there, what each offers, where the laboratory takes orders ([Part 10](../the-facility-registry/)).

```bash
python3 facilities.py
```

**4. She is admitted to the hospital.** A clerk registers "Nasreen Akhter". The client registry recognises her; PIXm and PDQm find her from anywhere ([Part 9](../the-client-registry/)).

```bash
python3 registry/pix_pdq.py
```

**5. Both facilities write about her.** The clinic's visit and the hospital's admission meet in the shared record under one patient, and her summary has both ([Part 11](../the-shared-health-record/)).

```bash
python3 shared_record.py
```

**6. The hospital sends its letter.** The discharge letter is shared as a document; the clinic finds it by its own patient number and checks that it arrived intact ([Part 12](../documents/)).

```bash
python3 documents.py
```

**7. The clinic hears about her results.** Riverside subscribes; the hospital's HbA1c reaches Riverside's inbox through the exchange, without Riverside asking ([Part 13](../notifications/)).

```bash
python3 notifications.py
```

**8. Follow-up crosses facilities.** Riverside orders a creatinine test from the district laboratory, and refers her back to the hospital when her blood pressure climbs again; both are tracked to completion ([Part 14](../orders-and-referrals/)).

```bash
python3 orders.py
```

**9. The doors are locked.** The exchange gets its own certificate, and the laboratory signs in with one ([Part 15](../security/)).

```bash
python3 security.py
```

**10. Her choices are respected.** Her mental-health record is shared only where she allows; an emergency department can still see everything, and that access is recorded ([Part 16](../consent/)).

```bash
python3 privacy.py
```

Open the console at <http://localhost:9010> and read the transaction log from the top: every step above is there, with every call the mediator made.

## Check everything

```bash
python3 run.py
```

`run.py` does all of the above from wherever the servers are (generating the records, running both linkage labs, configuring OpenHIM, starting the mediator and the inbox if they are not running), and checks what each step printed:

```text

data/generate.py
  ok    2,000 people and 3177 registrations

linkage/by_hand.py
  ok    blocking keeps over 95% of true pairs
  ok    hand-built linkage: precision 0.979 and recall 0.968 both above 0.93
  ok    Nasrin's two records score above 30 bits

linkage/with_splink.py
  ok    Splink: precision 0.961 and recall 0.968 both above 0.93
  ok    Splink with the vetoes: precision 0.98 above 0.97

setup.py
  ok    setup.py makes 6 clients and 9 channels
  ok    mediator/server.py is listening on port 8500
  ok    receiver.py riverside-clinic is listening on port 8601

iol.py
  ok    9 channels listed
  ok    wrong password, no password and a facility changing the registry are refused with 401
  ok    an unknown path gets 404

register.py
  ok    Nasrin's registration answers with Patient/<EUID>
  ok    the mediator moves 'Md.' to the prefix and writes the phone as +880...
  ok    registering again creates nothing new
  ok    a facility cannot register under another's numbers
  ok    the transaction log has the mediator's orchestrations

registry/load.py
  ok    the district's registrations are accepted (all but DH-80431)

registry/measure.py
  ok    MDM's automatic matches are precise (precision 0.994 >= 0.98)

registry/steward.py --apply

registry/steward.py --apply
  ok    the steward helper leaves cases for review

registry/measure.py
  ok    after the steward: precision 0.994 >= 0.98 and recall 0.902 >= 0.75

registry/pix_pdq.py
  ok    the hospital's record joins Nasrin's person
  ok    PIXm returns her hospital number
  ok    PDQm by name finds more than one Nasrin Akter
  ok    PDQm with her birth date finds one person

facilities.py
  ok    facilities in Riverside Upazila
  ok    laboratory services and who provides them
  ok    the nearest emergency department
  ok    the laboratory's order endpoint
  ok    a facility cannot add to the registry

shared_record.py
  ok    both facilities' transactions succeed
  ok    Riverside sees the hospital's creatinine by its own number
  ok    the SHR keeps her under her EUID with both numbers
  ok    an International Patient Summary with her problems
  ok    a result for an unregistered patient is refused (422)
  ok    a result for a patient under review is refused (409)

documents.py
  ok    the discharge letter is in the SHR
  ok    Riverside finds it and its hash matches

notifications.py
  ok    the exchange sets the notification endpoint
  ok    the subscription is active and its secret hidden
  ok    Riverside's inbox receives the hospital's result
  ok    OpenHIM logged the delivery

orders.py
  ok    the laboratory finds and completes the order
  ok    the referral is completed with the discharge letter

security.py
  ok    the HTTPS port shows the exchange's own certificate
  ok    the laboratory signs in with its certificate
  ok    no certificate and no password: refused
  ok    Riverside still signs in with its password over HTTPS

privacy.py
  ok    default policy: Riverside does not see the PSY diagnosis
  ok    with consent, Riverside sees it
  ok    with consent, Southfield sees nothing
  ok    Southfield's summary has its sections withheld
  ok    breaking the glass shows everything and writes an AuditEvent
  ok    the mediator follows its setting from OpenHIM

54 passed, 0 failed
```

Run it again: it passes again. Registrations are conditional updates, clinical records are created conditionally on their own identifiers, and the steward's decisions stick. CI runs it twice on every change, against the same servers.

## Extend it

Each of these is a change of a few dozen lines, and each teaches something the guide only described:

1. **A fourth facility.** Add Kalibari Community Clinic as a client of the exchange: a client in `common.py` and `setup.py`, its patient-number system in `common.py` and `mediator/feed.py`, a notification channel. It is already in the facility registry. Register a patient there who is also at Riverside, and check that the client registry links them.
2. **Tune the matching rules.** Add `"given,family,phone,village,gender": "MATCH"` to `registry/mdm-rules.json`, restart the client registry with an empty database, reload, and measure. Recall rises; which false matches appear, and who are they? (Part 6's hard cases will tell you.)
3. **Notifications without data.** Change `records.subscription` to drop the payload, and make `receiver.py` fetch the resource through the exchange when notified. Then repeat Part 16 with a subscription from Southfield, and check that consent now applies.
4. **Validate at the door.** Before `records.write` stores anything, call the shared record's `$validate` and refuse resources with errors, with the OperationOutcome as the answer. Try a blood pressure with no unit.
5. **Provenance for every write.** Have `records.write` add a Provenance to each transaction, naming the facility from OpenHIM's client ID and the OpenHIM transaction ID ([FHIR Part 30](../../fhir/consent-and-provenance/)).
6. **Tell facilities about merges.** When `steward.py` merges two golden records, every facility with a record linked to the losing one should hear about it. Send each a notification through its notification channel, as PMIR's subscriptions would.
7. **Version 2 at the edge.** Write a channel and mediator route that accept an HL7 version 2 ORU result over HTTP, turn it into FHIR with [FHIR Part 28](../../fhir/hl7-v2/)'s code, and store it like any other result.
8. **Splink as the steward's model.** Replace the Fellegi-Sunter model in `steward.py` with the trained Splink model from Part 8 (`out/linkage/splink_model.json`), scoring the registry's records with `linker.inference.score_pairs`. Compare the decisions.

[Part 18](../in-production/) covers what changes when the district is a country.

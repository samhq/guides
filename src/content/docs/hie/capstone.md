---
title: "Capstone: the Northbrook exchange, end to end"
description: "Run the whole exchange from nothing: OpenHIM, the mediator, the client registry, the facility registry, the shared record, documents, notifications, orders, security and consent. Follow Nasrin from clinic to hospital and back, check everything with one command, then extend it."
sidebar:
  order: 17
  label: "17. Capstone"
---

This part runs the whole Northbrook exchange from empty servers, the way a new team member would on their first day, then asks you to extend it. On every change to the guide, CI runs every step below twice, through `run.py`, on fresh servers, then compares the outputs marked on the pages with a new run, including the answers to "Things to try" that have code and an output (`exercises.py` runs them as the pages show them). The start block below is not run in CI as written: the CI job starts the servers itself, and `run.py` does the rest.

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

**1. The clinic registers her.** Riverside Clinic has known Nasrin Akter for two years. Its system registers her with the exchange (an ITI-104 feed); the mediator checks the record and adds a copy of the name for matching, the client registry gives her an enterprise ID, and Riverside learns it in the answer ([Part 5](../mediators/)).

```bash
python3 register.py
```

**2. The district's records arrive.** Every facility sends its registrations; the client registry links them, cautiously; the steward's helper settles the clear cases and leaves the rest for review ([Part 9](../the-client-registry/)).

```bash
python3 registry/load.py
python3 registry/steward.py --apply && python3 registry/steward.py --apply
python3 registry/measure.py
python3 registry/merged.py
```

Loading takes about ten minutes in all: two or three to send the registrations, and the rest while the client registry links them.

**3. The facilities are listed.** The ministry's steward loads the facility registry: where everything is, who works there, what each offers, where the laboratory takes orders ([Part 10](../the-facility-registry/)).

```bash
python3 facilities.py
```

**4. She is admitted to the hospital.** A clerk registers "Nasreen Akhter". The client registry recognises her; PIXm and PDQm find her from anywhere, and a registration desk can ask "who might this be?" before creating a record ([Part 9](../the-client-registry/)).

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

**7. The clinic hears about her results.** Riverside subscribes; when the hospital stores her HbA1c, Riverside's inbox is told, through the exchange, without Riverside asking, and Riverside reads the result through the exchange ([Part 13](../notifications/)).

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

**10. Her choices are respected.** Her mental-health record is shared only where she allows; a doctor in an emergency department can still see everything, with a signed user token, and that access is recorded. Then Southfield tries every way around the rules it can, and fails ([Part 16](../consent/)).

```bash
python3 privacy.py
python3 enforcement.py
```

Open the console at <http://localhost:9010> and read the transaction log from the top: every step above is there, with every call the mediator made.

## Check everything

```bash
python3 run.py
```

`run.py` does all of the above from wherever the servers are (generating the records, running both linkage labs, configuring OpenHIM, starting the mediator and the inbox if they are not running), and checks what each step printed. From empty servers it took 9 minutes in our run, once the servers had started; run again on the same servers, about 2 minutes:

<!-- check-output dir=examples/hie run="python3 run.py" timeout=1800 mask="\d+\.\d+" -->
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
  ok    the mediator keeps the name as sent, adds a matching copy with 'Md.' as a prefix, and writes the phone as +880...
  ok    registering again creates nothing new
  ok    a facility cannot register under another's numbers
  ok    the transaction log has the mediator's orchestrations

registry/load.py
  ok    the district's registrations are accepted (all but DH-80431)

registry/measure.py
  ok    MDM's automatic matches are precise (precision 1.0 >= 0.98)

registry/steward.py --apply

registry/steward.py --apply
  ok    the steward helper leaves cases for review

registry/measure.py
  ok    after the steward: precision 0.994 >= 0.98 and recall 0.886 >= 0.75

registry/pix_pdq.py
  ok    the hospital's record joins Nasrin's person
  ok    PIXm returns her hospital number
  ok    PDQm by name finds more than one Nasrin Akter
  ok    PDQm with her birth date finds one person
  ok    PIXm: an unknown number gives 404 and an unknown system 403
  ok    PDQm match finds Nasrin's person, certain, with both her records
  ok    PDQm match finds nobody for a stranger

registry/merged.py
  ok    an EUID from before a merge finds the surviving person, and is kept as old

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
  ok    the subscription is active, without the payload asked for, and its secret hidden
  ok    Riverside's inbox is notified, with no data, and Riverside reads the result through the exchange
  ok    OpenHIM logged the delivery on Riverside's notification channel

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
  ok    breaking the glass with a header alone is refused
  ok    a doctor's signed token breaks the glass, and the AuditEvent names the doctor

enforcement.py
  ok    78 attempts to get around enforcement all fail
  ok    the facility registry's channel refuses _revinclude and _has
  ok    a Consent recorded before a merge still applies after it

consent_tests.py
  ok    the consent evaluator's 35 cases pass

the mediator's heartbeats
  ok    the mediator's heartbeats reach OpenHIM, and the mediator reads OpenHIM's answers

63 passed, 0 failed
```

Run it again: it passes again. Registrations are conditional updates, clinical records are created conditionally on their own identifiers, and the steward's decisions stick. CI runs it twice on every change, against the same servers.

## Extend it

Each of these is a change of a few dozen lines, and each teaches something the guide only described:

Work on a branch (`git switch -c my-extension`) so that `git checkout .` or switching back undoes everything. Each extension ends with a check you can run: that is how you know it is done.

1. **A fourth facility.** Add Kalibari Community Clinic (facility code `KALIBARI-CC`, already in the facility registry) as a client of the exchange. You need: a client in `CLIENTS` and its patient-number system in `LOCAL_SYSTEM`, both in `common.py`; its code and name in `FACILITY` in `mediator/feed.py`; its code in `ORG_OF_CLIENT` in `mediator/consent.py`; and, for notifications, an inbox port in `RECEIVERS` in `setup.py`. Run `setup.py` again (it gives the new client a password in `.secrets.json`) and restart the mediator.
   **Done when** a patient you register at Kalibari with the same name, birth date, sex and phone as a Riverside patient answers with the Riverside patient's EUID, and PIXm for the Riverside number lists the Kalibari number.
2. **Tune the matching rules.** Add `"given,family,phone,village,gender": "MATCH"` to `registry/mdm-rules.json`, then give the client registry an empty database with the new rules: in the workbench folder, `docker compose --profile hie up -d --force-recreate --no-deps client-registry` (its data is inside the container, so a new container starts empty). Then run `registry/load.py` and `registry/measure.py`.
   **Done when** `measure.py` shows the new recall and precision, and you can name the false matches it added, using `truth.csv` and [Part 6](../patient-identity/)'s hard cases (look for the fathers and sons). The shared record still names the old EUIDs, so run the capstone from the start afterwards.
3. **Validate at the door.** Before `records.write` stores a resource, send it to the shared record's `$validate` and refuse it, with the OperationOutcome as the answer, if any issue is an error. A plain `$validate` checks only the base resource: a blood pressure Observation whose components have a value but no unit passes with warnings. Validate against the profile the resource claims in `meta.profile`, or a profile the exchange requires, with `Observation/$validate?profile=http://hl7.org/fhir/StructureDefinition/bp`.
   **Done when** a blood pressure with `meta.profile` set to the FHIR blood pressure profile and no units is refused with an error that mentions the unit, and the same Observation with units (`mm[Hg]`) is stored.
4. **Provenance for every write.** Have `records.write` add a Provenance to each transaction, naming the facility from OpenHIM's client ID and the OpenHIM transaction ID ([FHIR Part 30](../../fhir/consent-and-provenance/)).
   **Done when** `Provenance?target=<a new Observation>` through the exchange returns one Provenance whose `agent.who` is the sending facility and whose `entity` or `signature` carries the OpenHIM transaction ID.
5. **Tell facilities about merges.** When `steward.py` merges two golden records, every facility with a record linked to the losing one should hear about it. Send each a notification through its notification channel, as PMIR's subscriptions would.
   **Done when** after `steward.py --apply`, Riverside's inbox file has a line for each merge that involved one of its patients, naming the old and the surviving EUID (compare with `registry/merged.py`).
6. **Version 2 at the edge.** Write a channel and mediator route that accept an HL7 version 2 ORU result over HTTP, turn it into FHIR with [FHIR Part 28](../../fhir/hl7-v2/)'s code, and store it like any other result.
   **Done when** an ORU message with Nasrin's hospital number in PID-3 and a creatinine in OBX produces an Observation that Riverside finds by CN-000512, tagged with the sending facility.
7. **Splink as the steward's model.** Replace the Fellegi-Sunter model in `steward.py` with the trained Splink model from Part 8 (`out/linkage/splink_model.json`), scoring the registry's records with `linker.inference.score_pairs` (it exists in Splink 5.0.0).
   **Done when** `steward.py` (without `--apply`) prints its accepted, rejected and review counts from the Splink model, and you can say which decisions differ from the hand-built model's and why.

## Cleaning up

`out/`, `data/out/` and `.secrets.json` in `examples/hie` are all made by the scripts, and Git ignores them; delete them to start again, but delete `.secrets.json` only together with OpenHIM's data. To stop the mediator and the inbox, `pkill -f mediator/server.py; pkill -f receiver.py`. To remove the servers and all their data, in the workbench folder:

```bash
docker compose --profile hie down -v
```

[Part 18](../in-production/) covers what changes when the district is a country.

## Sources

- The guide's own runs of `examples/hie/run.py`, twice, from empty servers, 25 December 2026; [Sources](../sources/) lists the versions and every specification the labs follow.

---
title: "Cheat sheet"
description: "Cheat sheet for the HIE guide: the exchange's addresses, clients and channels, OpenHIM's API and mediator format, identifier systems, MDM links, rules and operations, record-linkage formulas, the IHE transactions as HTTP, subscriptions, tasks, consent labels, and the example's commands."
sidebar:
  order: 19
  label: "Cheat sheet"
---

Checked against the versions on the [sources](../sources/) page, in December 2026.

## Addresses

| What | Address |
|---|---|
| The exchange's front door (OpenHIM router) | `http://localhost:5001`, `https://localhost:5443` |
| OpenHIM's API | `https://localhost:8085` (a certificate your browser does not trust; accept it once) |
| OpenHIM's console | `http://localhost:9010` (log in as `root@openhim.org`, password in `.secrets.json`) |
| Shared health record and facility registry (HAPI FHIR) | `http://localhost:8080/fhir` |
| Client registry (HAPI FHIR with MDM) | `http://localhost:8084/fhir` |
| The mediator | port 8500 (OpenHIM routes to it) |
| Facilities' notification inboxes | ports 8601 to 8604 |

## Clients and channels

| Client | Role |
|---|---|
| `riverside-clinic`, `northbrook-dh`, `southfield-gh` | `facility` |
| `northbrook-lab` | `lab` |
| `shr-notifier` | `notifier` |
| `data-steward` | `steward` |

| Priority | Channel | Path | Methods | Roles | Goes to |
|---|---|---|---|---|---|
| 1 | Client registry: patients | `^/fhir/Patient(/[^/]+)?$` | GET, POST, PUT | facility, lab, steward | mediator |
| 1 | Client registry: data steward | `^/registry/.*$` | GET, POST | steward | client registry (`/registry` → `/fhir`) |
| 1 | Notifications: *facility* | `^/notify/<facility>(/.*)?$` | POST, PUT | notifier | the facility's inbox |
| 2 | Facility registry: read | `^/fhir/(Organization\|Location\|...)(/.*)?$` | GET | facility, lab, steward | mediator (searches that stay inside the registry) |
| 2 | Facility registry: changes | `^/fhir/(Organization\|Location\|...)(/<id>)?$` | POST, PUT, DELETE | steward | facility registry |
| 3 | Shared health record | `^/fhir(/.*)?$` | GET, POST, PUT, DELETE | facility, lab | mediator |

OpenHIM answers 401 to a bad password and to a client on a channel it may not use, and 404 to a path no channel matches.

## OpenHIM's API

```python
s = requests.Session(); s.auth = ("root@openhim.org", root_password)      # basic authentication, over HTTPS
s.get(f"{API}/channels"); s.post(f"{API}/channels", json=channel); s.put(f"{API}/channels/{id}", json=channel)
s.get(f"{API}/clients");  s.post(f"{API}/clients", json=client)           # passwordAlgorithm, passwordHash, passwordSalt
s.get(f"{API}/transactions", params={"filterLimit": 20, "filterRepresentation": "full",
      "filters": json.dumps({"request.path": "/fhir/Patient", "response.status": 201})})
s.put(f"{API}/users/root@openhim.org", json={"password": new})            # change a user's password
s.post(f"{API}/keystore/key", json={"key": pem}); s.post(f"{API}/keystore/cert", json={"cert": pem})
s.post(f"{API}/keystore/ca/cert", json={"cert": pem}); s.post(f"{API}/restart")
s.post(f"{API}/tasks", json={"tids": [transaction_id], "batchSize": 1, "paused": False})   # re-run
```

In transaction filters, `clientID` and `channelID` are OpenHIM's internal `_id`s; MongoDB operators such as `{"$ne": "Successful"}` work, but OpenHIM 8.5.0 ignores `$regex` without an error (the filter is dropped, and every transaction matches): filter by `channelID` or exact values instead. A re-run is a new transaction whose `parentID` is the original; transactions with no request body have `canRerun: false`.

Client password hash: `sha512(password + salt)` as hex. Mutual TLS: the client's `certFingerprint`, SHA-1, upper case with colons; its CA in `keystore/ca`. Server keys must be RSA.

## A mediator

| Step | Call |
|---|---|
| Register | `POST /mediators` with `urn`, `version`, `name`, `endpoints` (and `configDefs`, `config` for settings, which this mediator does not declare) |
| Heartbeat | `POST /mediators/<urn>/heartbeat` with `{"uptime": seconds, "config": true}`; the answer has the settings when they change |
| Know the caller | headers `X-OpenHIM-ClientID`, `X-OpenHIM-TransactionID` |
| Answer | `Content-Type: application/json+openhim` |

```json
{"x-mediator-urn": "urn:mediator:northbrook-hie", "status": "Successful",
 "response": {"status": 200, "headers": {"Content-Type": "application/fhir+json"}, "body": "...", "timestamp": "..."},
 "orchestrations": [{"name": "...", "request": {...}, "response": {...}}],
 "properties": {"euid": "..."}}
```

## Identifier systems

| System | What |
|---|---|
| `https://healthdataguides.com/ig/clinic/sid/clinic-number` | Riverside Clinic's patient numbers, `CN-000512` |
| `https://northbrook-dh.example/sid/mrn` | Northbrook District Hospital's, `DH-80431` |
| `https://southfield-gh.example/sid/mrn` | Southfield General Hospital's, `SG-...` |
| `https://nid.example/sid/national-id` | the (imaginary) national ID |
| `http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id` | the enterprise ID (EUID) on golden records |
| `https://healthdataguides.com/ig/clinic/sid/organization` | organisation codes: `RIVERSIDE`, `NORTHBROOK-DH`, `SOUTHFIELD-GH`, `NORTHBROOK-LAB` |
| `https://facilities.example/sid/facility-code` | facility and service codes in the facility registry |
| `https://healthdataguides.com/hie/sid/source-facility` | the tag the mediator puts on every record it stores |

## HAPI MDM

| Link result | Meaning |
|---|---|
| `MATCH` | source record is this golden record's person |
| `POSSIBLE_MATCH` | may be; needs a person |
| `NO_MATCH` | is not (manual) |
| `POSSIBLE_DUPLICATE` | two golden records may be one person |
| `REDIRECT` | golden record merged into another |

Link source: `AUTO` or `MANUAL`; manual links are never changed by MDM.

| Operation | Parameters |
|---|---|
| `GET $mdm-query-links` | `goldenResourceId`, `resourceId`, `matchResult`, `linkSource`, `_count` (at most 100), `_offset` |
| `POST $mdm-update-link` | `goldenResourceId`, `resourceId`, `matchResult` (`MATCH` or `NO_MATCH`) |
| `POST $mdm-create-link` | `goldenResourceId`, `resourceId`, `matchResult` |
| `POST $mdm-merge-golden-resources` | `fromGoldenResourceId`, `toGoldenResourceId` |
| `POST $mdm-not-duplicate` | `goldenResourceId`, `resourceId` (two golden records) |
| `GET $mdm-link-history` | `goldenResourceId` and/or `resourceId`: every change to those links |
| `GET $mdm-duplicate-golden-resources` | golden records MDM suspects are one person |
| `POST $mdm-match` | `resource` (a Patient), `resourceType`: candidates with `search.score` (share of fields that agreed) and a match grade |

No unmerge operation: set the wrong links to `NO_MATCH` instead. After a merge, the survivor holds the merged record's EUID as a second EUID; the merged record is tagged `REDIRECTED`.

Rules file keys: `mdmTypes`, `candidateSearchParams` (blocking, as FHIR searches), `candidateFilterSearchParams`, `matchFields` (`resourcePath` or `fhirPath`; `matcher` for exact or phonetic, `similarity` with `matchThreshold`), `matchResultMap` (agreeing fields → `MATCH` or `POSSIBLE_MATCH`). Matchers include `STRING`, `DATE`, `IDENTIFIER`, `SOUNDEX`, `METAPHONE`, `DOUBLE_METAPHONE`, `NYSIIS`, `COLOGNE`, `NICKNAME`, `NAME_ANY_ORDER`; similarities `JARO_WINKLER`, `COSINE`, `JACCARD`, `LEVENSCHTEIN` (sic). Golden records: `Patient?_tag=http://hapifhir.io/fhir/NamingSystem/mdm-record-status|GOLDEN_RECORD`; source records: `_tag:not=` the same.

## Record linkage

| Quantity | Formula |
|---|---|
| weight of a level | log₂(m / u) bits |
| score of a pair | sum of its fields' weights (a missing value adds 0) |
| prior, in bits | log₂(λ / (1 − λ)), λ = matching pairs ÷ all pairs |
| match probability | 1 / (1 + 2^−(score + prior bits)) |
| precision | correct pairs joined ÷ pairs joined |
| recall | correct pairs joined ÷ true pairs |

u: from random pairs. m: from anchors (Part 7) or expectation maximisation (Splink, Part 8). Vetoes: birth dates more than 2 years apart, different sexes, different national IDs. Two thresholds: join above, reject below, review between.

Splink 5: `db = DuckDBAPI(connection=con)`, `Linker(db.register("table"), settings)`, `linker.training.estimate_probability_two_random_records_match(rules, recall=...)`, `.estimate_u_using_random_sampling(max_pairs=...)`, `.estimate_parameters_using_expectation_maximisation(block_on(...))`, `linker.inference.predict(threshold_match_probability=...)`, `linker.clustering.cluster_pairwise_predictions_at_threshold(pairs, threshold_match_probability=...)`.

## IHE transactions, as HTTP

| Transaction | Request |
|---|---|
| PIXm Patient Identity Feed (ITI-104) | `PUT /fhir/Patient?identifier=<system>\|<value>` with the Patient |
| PIXm Query (ITI-83) | `GET /fhir/Patient/$ihe-pix?sourceIdentifier=<system>\|<value>&targetSystem=<system>` → Parameters with `targetIdentifier`, `targetId`; unknown number `404`, unknown source system `400`, unknown target system `403` |
| PDQm Query (ITI-78) | `GET /fhir/Patient?family=..&given=..&birthdate=..&gender=..&identifier=..`: an identifier, a given and a family name, or one name with the birth date or the phone; whole names, matched exactly; `_count` up to 20 |
| PDQm Match (ITI-119) | `POST /fhir/Patient/$match` with Parameters `resource` (a Patient: one name with up to two given names, birth date, sex, one city, up to two phones and identifiers), `count` (1 to 10), `onlyCertainMatches` → Bundle with `search.score` and the `match-grade` extension |
| mCSD Find Matching Care Services (ITI-90) | `GET /fhir/Location?partof=..&type=..`, `HealthcareService?service-type=..&_include=HealthcareService:organization`, `Location?near=lat\|long\|10\|km` |
| mCSD Request Care Services Updates (ITI-91) | `GET /fhir/Location/_history?_since=<instant>`, such as `2026-12-25T09:00:00Z` |
| MHD Provide Document Bundle (ITI-65) | `POST /fhir` transaction: List (`submissionset`), DocumentReference, Binary |
| MHD Find Document References (ITI-67) | `GET /fhir/DocumentReference?patient.identifier=..&status=current` |
| MHD Retrieve Document (ITI-68) | `GET` the attachment's `url` (here a FHIR Binary in JSON, not the raw document) |
| mCSD Care Services Feed (ITI-130) | conditional `PUT` of each Organization, Location, HealthcareService... by the registry's source (`facilities.py`) |
| IPS | `GET /fhir/Patient/<EUID>/$summary` |

## Subscriptions, tasks, consent

```json
{"resourceType": "Subscription", "status": "requested",
 "criteria": "DiagnosticReport?patient.identifier=<clinic-number>|CN-000512&status=final",
 "channel": {"type": "rest-hook"}}
```

The exchange sets the channel itself: its own endpoint, no payload (an empty `POST` to the facility's inbox, then a catch-up read with `_lastUpdated=gt<time, to the millisecond>`). Criteria name one patient (`patient`, `subject`, `patient.identifier` or `subject.identifier`) and one clinical type.

Task status: `requested` → `accepted` → `in-progress` → `completed` (or `rejected`, `cancelled`, `failed`); `businessStatus` for details; `focus` → the ServiceRequest; `owner` → the performer's Organization; `output` → the result.

Security labels (`meta.security`, system `http://terminology.hl7.org/CodeSystem/v3-ActCode`): `PSY`, `HIV`, `ETH`, `SUD`.

User tokens: `issue(user, name, client_id, role, purpose="TREAT")` from `userauth.py`, sent as `X-User-Token`. The mediator checks `iss`, `aud`, `exp`, the signature (ES256) and that `client_id` is the calling facility; claims in `extensions.ihe_iua`: `subject_name`, `subject_organization_id`, `subject_role`, `purpose_of_use`. Break the glass: a token with role `doctor` and purpose `ETREAT`, one patient's records only, plus `X-Purpose-Reason: <why>`; the mediator writes an AuditEvent naming the user. A purpose header without a token is refused.

## Commands

```bash
docker compose --profile hie up -d                 # in workbench/
python3 setup.py                                   # in examples/hie/
python3 data/generate.py
mkdir -p out && python3 mediator/server.py > out/mediator.log 2>&1 &
python3 iol.py                                     # Part 4
python3 register.py                                # Part 5
python3 data/explore.py                            # Part 6
python3 linkage/by_hand.py                         # Part 7
python3 linkage/with_splink.py                     # Part 8
python3 registry/load.py && python3 registry/measure.py
python3 registry/steward.py --apply && python3 registry/steward.py --apply      # Part 9: twice
python3 registry/measure.py && python3 registry/merged.py && python3 registry/pix_pdq.py
python3 facilities.py                              # Part 10
python3 shared_record.py                           # Part 11
python3 documents.py                               # Part 12
python3 notifications.py                           # Part 13
python3 orders.py                                  # Part 14
python3 security.py                                # Part 15
python3 privacy.py && python3 enforcement.py       # Part 16
python3 consent_tests.py                           # Part 16, no servers needed
python3 run.py                                     # Part 17: everything, checked
docker compose --profile hie down -v && rm -f ../examples/hie/.secrets.json    # start again
```

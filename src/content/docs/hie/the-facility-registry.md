---
title: "The facility registry"
description: "Facilities, services, health workers and endpoints in IHE mCSD form: jurisdictions, facility Location and Organization pairs, HealthcareService, PractitionerRole and Endpoint. Load them as the steward; query them as a clinic, by area, service, distance and organisation."
sidebar:
  order: 10
  label: "10. The facility registry"
---

Every exchange needs an agreed list of facilities. Orders must name the laboratory that will do the test; referrals must name the hospital; reports must say where care happened; consent must say who may see what. If each facility keeps its own list, "Northbrook DH", "Northbrook District Hospital" and "NDH" become three places. A **facility registry**, often called a master facility list, is the one list everyone uses, with the services each facility offers. A **health worker registry** does the same for the people.

In the Northbrook exchange both live on the shared record's FHIR server, reached through two channels: anyone may read, only the data steward may change ([Part 4](../the-interoperability-layer/)).

## mCSD

IHE's **mCSD** profile (Mobile Care Services Discovery, version 4.0.0) says how to keep facilities, organisations, services and health workers in FHIR, and how to query them. Its main resources:

| Resource | mCSD profile | Holds |
|---|---|---|
| **Organization** | Facility Organization, Jurisdiction Organization | who runs a facility; an administrative body such as a district health office |
| **Location** | Facility Location, Jurisdiction Location | where a facility is, and the areas facilities sit in |
| **HealthcareService** | HealthcareService | a service offered at a location: a laboratory, an emergency department |
| **Practitioner** and **PractitionerRole** | Practitioner, PractitionerRole | a health worker, and their role at an organisation and location |
| **Endpoint** | Endpoint | a technical address: where to send orders, documents, messages |

A **facility** in mCSD is a pair: a Location (the place, with its position) and an Organization (the body that runs it), both typed `facility` from mCSD's own code system, with the Location's `managingOrganization` pointing at the Organization. A **jurisdiction** (a district, a sub-district) is a pair typed `jurisdiction`, and facilities point at it with `partOf`. That gives the registry a hierarchy: facilities within sub-districts within the district.

## The Northbrook registry

`facilities.py` loads it as the data steward, then queries it as Riverside Clinic:

| Kind | What |
|---|---|
| Jurisdictions | Northbrook District; Riverside and Southfield sub-districts (upazilas) |
| Facilities | Riverside Clinic, Northbrook District Hospital, Southfield General Hospital, the district laboratory, two community clinics, each with a position |
| Services | laboratories, two emergency departments, psychiatry outpatients, primary care |
| Health workers | four, with their roles and workplaces; no qualifications, licences or registration numbers, which a real health worker registry would hold and check against the professional councils' records |
| Endpoint | where the laboratory takes orders |

Each resource carries an identifier, and the script loads it with a conditional update on that identifier, so running it again changes nothing. A source sending facilities to a registry this way is what mCSD 4.0.0 calls the **Care Services Feed** (ITI-130): the steward's script is the feed's source, and the registry its receiver. The Organization identifiers are the same codes the rest of the exchange uses (`RIVERSIDE`, `NORTHBROOK-DH`, `NORTHBROOK-LAB`): the mediator stamps them on records it stores, and consent rules name them ([Part 16](../consent/)). The registry is where those codes are defined.

A facility, as the script writes it:

```python
{"resourceType": "Location",
 "meta": {"profile": ["https://profiles.ihe.net/ITI/mCSD/StructureDefinition/IHE.mCSD.FacilityLocation"]},
 "identifier": [{"system": "https://facilities.example/sid/facility-code", "value": "NORTHBROOK-DH"}],
 "status": "active", "name": "Northbrook District Hospital",
 "type": [{"coding": [{"system": "https://profiles.ihe.net/ITI/mCSD/CodeSystem/IHE.mCSD.Organization.Location.Types", "code": "facility"}]},
          {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-RoleCode", "code": "HOSP"}]}],
 "physicalType": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/location-physical-type", "code": "bu"}]},
 "position": {"latitude": 24.150, "longitude": 89.990},
 "managingOrganization": {"reference": "Organization/<the hospital's Organization>"},
 "partOf": {"reference": "Location/<Northbrook District>"}}
```

Read it from the top:

- `meta.profile` claims the mCSD facility Location profile, so a validator knows which rules to check.
- `identifier` is the facility's code in the ministry's list, the code every other system uses for it.
- `type` has two codings: the first, from mCSD's own code system, says "this Location is a facility" (rather than a jurisdiction or a ward); the second says what kind.
- `physicalType` `bu` means a building, from HL7's location physical type codes.
- `position` is where it is; `managingOrganization` points to the Organization that runs it, and `partOf` to the jurisdiction it sits in.

The second `type` comes from HL7's RoleCode system (`HOSP` hospital, `PC` primary care clinic, `COMM` community location, `MBL` medical laboratory). Services are coded with HL7's service-type code system: `159` is "Pathology - General", `117` is "Emergency Medical". The positions are imaginary.

## Run it

```bash
python3 facilities.py
```

```text
loaded 3 jurisdictions, 6 facilities, 8 services, 4 health workers and 1 endpoint

facilities in Riverside Upazila: Kalibari Community Clinic, Riverside Clinic
laboratory services: Clinical chemistry and haematology, Hospital laboratory; provided by Northbrook District Hospital, Northbrook District Laboratory
emergency departments: Northbrook District Hospital, Southfield General Hospital; within 10 km of Kalibari: Northbrook District Hospital
health workers at Northbrook District Hospital: Tahmina Rahman
the laboratory takes orders at http://localhost:5001/fhir (FHIR Task with a ServiceRequest)

Riverside Clinic tries to add a facility: HTTP 401 (OpenHIM refuses: only the data steward may change the registry)
```

Each line is one of mCSD's **Find Matching Care Services** queries (ITI-90), and each is an ordinary FHIR search:

| Question | Search |
|---|---|
| facilities in Riverside Upazila | `Location?partof=Location/<upazila>&type=<mCSD>\|facility` |
| who offers laboratory tests | `HealthcareService?service-type=<service-type>\|159&_include=HealthcareService:organization` |
| emergency departments near Kalibari | `HealthcareService?service-type=...\|117&_include=HealthcareService:location`, then `Location?near=24.121\|89.938\|10\|km` |
| health workers at the district hospital | `PractitionerRole?organization=Organization/<hospital>&_include=PractitionerRole:practitioner` |
| where the laboratory takes orders | `Organization?identifier=...\|NORTHBROOK-LAB&_include=Organization:endpoint` |

`_include` brings the referenced resources back in the same answer, so one request answers "which services, and run by whom". `near` searches by distance from a point, using each Location's `position`; HAPI supports it, and mCSD makes it an option (the Location Distance Option) because not every server does.

The last line is the access rule at work: Riverside reads the registry freely, and cannot change it. OpenHIM refuses before the FHIR server sees the request.

## Keeping a registry true

Loading a list is easy; keeping it true is the real work, and it is mostly not technical:

- **One owner.** Someone in the ministry decides what a facility is, assigns codes, and approves changes. Without an owner, the registry fills with duplicates and closed facilities.
- **Codes never reused.** When a facility closes, its record becomes `inactive`; its code is never given to another facility. Old records still point at it.
- **Changes flow out.** Facilities' systems keep local copies of the registry, and need to hear about changes. mCSD's **Request Care Services Updates** (ITI-91) is a `_history` query: "everything that changed since last Tuesday". A system runs it on a schedule and applies the changes.
- **Other lists feed in.** The health worker registry may come from a professional council's records, and facility data from a census of facilities. Synchronising them is a job of its own.

The [DHIS2 guide](../../dhis2/org-units/) has the same problem in another form: DHIS2's organisation units are a facility hierarchy too, and a country usually wants the two lists to agree. Each mCSD facility can carry its DHIS2 organisation unit ID as an extra identifier; the DHIS2 guide's [org units and mCSD locations](../../dhis2/dhis2-and-fhir/#org-units-and-mcsd-locations) shows one, and which way the trust should run.

[Part 11](../the-shared-health-record/) puts the registries to work: clinical records from several facilities, kept by person.

## Things to try

1. Ask the registry what changed since you loaded it, as a facility's system would on a schedule (ITI-91): `GET /fhir/Location/_history?_since=<a time before you ran facilities.py>`, as Riverside, through the exchange. Give the time as a full instant with a time zone, such as `2026-12-25T09:00:00Z`: HAPI refuses a date alone for `_since`, and so does the exchange.

   <details><summary>What you should see</summary>

   A Bundle of type `history` with 9 entries: the three jurisdictions and six facilities, each with `request.method` `POST`, because each was created in that window. Run `facilities.py` again and ask again: still 9, because a conditional update that changes nothing makes no new version. Change one facility (as the steward) and only that one appears with a new version. A facility's system that runs this query every night, with `_since` set to its last run, keeps its copy of the registry current without downloading the whole list. The query reaches the registry through the facility registry's read channel, like any other read.

   </details>

2. Write the search, and run it, that answers "which facilities in Southfield Upazila offer primary care?" Use the searches in the table above as a pattern.

   <details><summary>What you should see</summary>

   One search does it, with a **chained** parameter (`location.partof` follows each service's `location` reference and searches on that Location's `partOf`):

```http
GET /fhir/HealthcareService?service-type=http://terminology.hl7.org/CodeSystem/service-type|124&location.partof=Location/<Southfield Upazila>&_include=HealthcareService:location
```

It returns one service, "Primary care and antenatal visits", and its Location, **Shibpur Community Clinic**. Southfield General Hospital is in the same upazila but offers no service coded `124` "General Practice". Find the upazila's id first with `Location?name=Southfield Upazila`.

   </details>

3. Why does mCSD make a facility two resources, a Location and an Organization, rather than one?

   <details><summary>What you should see</summary>

   Because they answer different questions and change separately. The Location is the place: its position, its building, what is physically there, and it is what distance searches and "where did care happen" use. The Organization is who runs it: who is accountable, who signs contracts, which endpoint takes its orders, and which code consent rules name. A hospital can move to a new building (new Location, same Organization), or one organisation can run several sites.

   </details>

## Sources

- IHE ITI, [mCSD 4.0.0](https://profiles.ihe.net/ITI/mCSD/) (21 May 2025): ITI-90, ITI-91 and ITI-130, and the facility Location and Organization profiles, checked 24 December 2026.
- HL7 Terminology, [service type](https://terminology.hl7.org/7.0.0/CodeSystem-service-type.html), [RoleCode](https://terminology.hl7.org/CodeSystem-v3-RoleCode.html) and [location physical type](https://terminology.hl7.org/CodeSystem-location-physical-type.html), checked 24 December 2026.
- The guide's own runs of `examples/hie/facilities.py`, 25 December 2026.

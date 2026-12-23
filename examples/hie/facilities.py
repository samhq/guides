"""The facility registry: Northbrook's facilities, services and health workers, in IHE mCSD form.

    python3 facilities.py

As the data-steward client, loads the district's jurisdictions, facilities, services, health
workers and the laboratory's order endpoint (conditional updates: safe to run again). Then, as
Riverside Clinic, asks the questions a facility asks (mCSD's Find Matching Care Services, ITI-90),
and shows that a facility cannot change the registry.
"""
from __future__ import annotations

import sys

from common import FACILITY_CODE, HIM, ORG_SYSTEM, client

MCSD = "https://profiles.ihe.net/ITI/mCSD"
KIND = f"{MCSD}/CodeSystem/IHE.mCSD.Organization.Location.Types"
SERVICE = "http://terminology.hl7.org/CodeSystem/service-type"
ROLE = "http://terminology.hl7.org/CodeSystem/v3-RoleCode"
PRACTITIONER = "https://healthdataguides.com/hie/sid/practitioner"

# code, name, kind of place (v3 RoleCode), parent jurisdiction, latitude, longitude
FACILITIES = [
    ("RIVERSIDE", "Riverside Clinic", "PC", "RIVERSIDE-UPZ", 24.112, 89.951),
    ("NORTHBROOK-DH", "Northbrook District Hospital", "HOSP", "NORTHBROOK-DIST", 24.150, 89.990),
    ("SOUTHFIELD-GH", "Southfield General Hospital", "HOSP", "SOUTHFIELD-UPZ", 24.051, 90.042),
    ("NORTHBROOK-LAB", "Northbrook District Laboratory", "MBL", "NORTHBROOK-DIST", 24.148, 89.992),
    ("KALIBARI-CC", "Kalibari Community Clinic", "COMM", "RIVERSIDE-UPZ", 24.121, 89.938),
    ("SHIBPUR-CC", "Shibpur Community Clinic", "COMM", "SOUTHFIELD-UPZ", 24.060, 90.021),
]
JURISDICTIONS = [("NORTHBROOK-DIST", "Northbrook District", None),
                 ("RIVERSIDE-UPZ", "Riverside Upazila", "NORTHBROOK-DIST"),
                 ("SOUTHFIELD-UPZ", "Southfield Upazila", "NORTHBROOK-DIST")]
# facility, service-type code and display, name
SERVICES = [
    ("NORTHBROOK-LAB", "159", "Pathology - General", "Clinical chemistry and haematology"),
    ("NORTHBROOK-DH", "159", "Pathology - General", "Hospital laboratory"),
    ("NORTHBROOK-DH", "117", "Emergency Medical", "Emergency department"),
    ("SOUTHFIELD-GH", "117", "Emergency Medical", "Emergency department"),
    ("NORTHBROOK-DH", "141", "Psychiatry (Requires Referral)", "Psychiatry outpatients"),
    ("RIVERSIDE", "124", "General Practice", "Hypertension and diabetes clinic"),
    ("KALIBARI-CC", "124", "General Practice", "Primary care and antenatal visits"),
    ("SHIBPUR-CC", "124", "General Practice", "Primary care and antenatal visits"),
]
# identifier, given, family, facility, role code, role display
WORKERS = [
    ("NB-P-1001", "Moni", "Das", "RIVERSIDE", "NURSEPRAC", "Nurse practitioner"),
    ("NB-P-1002", "Tahmina", "Rahman", "NORTHBROOK-DH", "PHYS", "Physician"),
    ("NB-P-1003", "Arif", "Hasan", "NORTHBROOK-LAB", "LABTECH", "Laboratory technician"),
    ("NB-P-1004", "Shila", "Ghosh", "SOUTHFIELD-GH", "PHYS", "Physician"),
]


def put(s, resource_type: str, identifier: tuple[str, str], resource: dict) -> dict:
    """Create or update by identifier, so loading twice changes nothing."""
    r = s.put(f"{HIM}/fhir/{resource_type}", params={"identifier": f"{identifier[0]}|{identifier[1]}"}, json=resource,
              headers={"Content-Type": "application/fhir+json"})
    if r.status_code >= 400:
        sys.exit(f"{resource_type} {identifier[1]}: {r.status_code} {r.text[:400]}")
    return r.json()


def load(steward) -> dict[str, str]:
    ids: dict[str, str] = {}
    for code, name, parent in JURISDICTIONS:
        org = {"resourceType": "Organization", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.JurisdictionOrganization"]},
               "identifier": [{"system": ORG_SYSTEM, "value": code}], "active": True, "name": f"{name} health office",
               "type": [{"coding": [{"system": KIND, "code": "jurisdiction"}]}]}
        if parent:
            org["partOf"] = {"reference": f"Organization/{ids['org:' + parent]}"}
        ids["org:" + code] = put(steward, "Organization", (ORG_SYSTEM, code), org)["id"]
        loc = {"resourceType": "Location", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.JurisdictionLocation"]},
               "identifier": [{"system": FACILITY_CODE, "value": code}], "status": "active", "name": name,
               "type": [{"coding": [{"system": KIND, "code": "jurisdiction"}]}],
               "physicalType": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/location-physical-type", "code": "jdn"}]},
               "managingOrganization": {"reference": f"Organization/{ids['org:' + code]}"}}
        if parent:
            loc["partOf"] = {"reference": f"Location/{ids['loc:' + parent]}"}
        ids["loc:" + code] = put(steward, "Location", (FACILITY_CODE, code), loc)["id"]

    for code, name, kind, parent, lat, lon in FACILITIES:
        org = {"resourceType": "Organization", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.FacilityOrganization"]},
               "identifier": [{"system": ORG_SYSTEM, "value": code}], "active": True, "name": name,
               "type": [{"coding": [{"system": KIND, "code": "facility"}]}],
               "partOf": {"reference": f"Organization/{ids['org:' + parent]}"}}
        ids["org:" + code] = put(steward, "Organization", (ORG_SYSTEM, code), org)["id"]
        loc = {"resourceType": "Location", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.FacilityLocation"]},
               "identifier": [{"system": FACILITY_CODE, "value": code}], "status": "active", "name": name,
               "type": [{"coding": [{"system": KIND, "code": "facility"}]},
                        {"coding": [{"system": ROLE, "code": kind}]}],
               "physicalType": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/location-physical-type", "code": "bu"}]},
               "position": {"latitude": lat, "longitude": lon},
               "managingOrganization": {"reference": f"Organization/{ids['org:' + code]}"},
               "partOf": {"reference": f"Location/{ids['loc:' + parent]}"}}
        ids["loc:" + code] = put(steward, "Location", (FACILITY_CODE, code), loc)["id"]

    for code, service, display, name in SERVICES:
        key = f"{code}-{service}"
        put(steward, "HealthcareService", (FACILITY_CODE, key), {
            "resourceType": "HealthcareService", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.HealthcareService"]},
            "identifier": [{"system": FACILITY_CODE, "value": key}], "active": True, "name": name,
            "providedBy": {"reference": f"Organization/{ids['org:' + code]}"},
            "type": [{"coding": [{"system": SERVICE, "code": service, "display": display}]}],
            "location": [{"reference": f"Location/{ids['loc:' + code]}"}]})

    for ident, given, family, code, role, role_display in WORKERS:
        practitioner = put(steward, "Practitioner", (PRACTITIONER, ident), {
            "resourceType": "Practitioner", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.Practitioner"]},
            "identifier": [{"system": PRACTITIONER, "value": ident}], "active": True,
            "name": [{"given": [given], "family": family}]})
        put(steward, "PractitionerRole", (PRACTITIONER, f"{ident}-{code}"), {
            "resourceType": "PractitionerRole", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.PractitionerRole"]},
            "identifier": [{"system": PRACTITIONER, "value": f"{ident}-{code}"}], "active": True,
            "practitioner": {"reference": f"Practitioner/{practitioner['id']}"},
            "organization": {"reference": f"Organization/{ids['org:' + code]}"},
            "location": [{"reference": f"Location/{ids['loc:' + code]}"}],
            "code": [{"coding": [{"system": ROLE, "code": role, "display": role_display}]}]})

    # Where to send laboratory orders: through the exchange, as FHIR Tasks (Part 14).
    endpoint = put(steward, "Endpoint", (FACILITY_CODE, "NORTHBROOK-LAB-ORDERS"), {
        "resourceType": "Endpoint", "meta": {"profile": [f"{MCSD}/StructureDefinition/IHE.mCSD.Endpoint"]},
        "identifier": [{"system": FACILITY_CODE, "value": "NORTHBROOK-LAB-ORDERS"}], "status": "active",
        "name": "Northbrook District Laboratory: orders",
        "connectionType": {"system": "http://terminology.hl7.org/CodeSystem/endpoint-connection-type", "code": "hl7-fhir-rest"},
        "payloadType": [{"text": "FHIR Task with a ServiceRequest"}],
        "address": f"{HIM}/fhir",
        "managingOrganization": {"reference": f"Organization/{ids['org:NORTHBROOK-LAB']}"}})
    org = steward.get(f"{HIM}/fhir/Organization/{ids['org:NORTHBROOK-LAB']}").json()
    org["endpoint"] = [{"reference": f"Endpoint/{endpoint['id']}"}]
    put(steward, "Organization", (ORG_SYSTEM, "NORTHBROOK-LAB"), org)
    return ids


def names(bundle: dict, resource_type: str) -> list[str]:
    return [e["resource"]["name"] for e in bundle.get("entry", []) if e["resource"]["resourceType"] == resource_type]


def main() -> None:
    ids = load(client("data-steward"))
    print(f"loaded {len(JURISDICTIONS)} jurisdictions, {len(FACILITIES)} facilities, {len(SERVICES)} services, "
          f"{len(WORKERS)} health workers and 1 endpoint")
    clinic = client("riverside-clinic")

    r = clinic.get(f"{HIM}/fhir/Location", params={"partof": f"Location/{ids['loc:RIVERSIDE-UPZ']}", "type": f"{KIND}|facility"})
    print(f"\nfacilities in Riverside Upazila: {', '.join(sorted(names(r.json(), 'Location')))}")

    r = clinic.get(f"{HIM}/fhir/HealthcareService", params={"service-type": f"{SERVICE}|159",
                   "_include": "HealthcareService:organization"})
    print(f"laboratory services: {', '.join(sorted(names(r.json(), 'HealthcareService')))}; "
          f"provided by {', '.join(sorted(names(r.json(), 'Organization')))}")

    kalibari = (24.121, 89.938)
    r = clinic.get(f"{HIM}/fhir/HealthcareService", params={"service-type": f"{SERVICE}|117", "_include": "HealthcareService:location"})
    places = [e["resource"] for e in r.json().get("entry", []) if e["resource"]["resourceType"] == "Location"]
    r = clinic.get(f"{HIM}/fhir/Location", params={"near": f"{kalibari[0]}|{kalibari[1]}|10|km", "type": f"{KIND}|facility"})
    near = set(names(r.json(), "Location"))
    print(f"emergency departments: {', '.join(sorted(p['name'] for p in places))}; within 10 km of Kalibari: "
          f"{', '.join(sorted(p['name'] for p in places if p['name'] in near)) or 'none'}")

    r = clinic.get(f"{HIM}/fhir/PractitionerRole", params={"organization": f"Organization/{ids['org:NORTHBROOK-DH']}",
                   "_include": "PractitionerRole:practitioner"})
    people = [" ".join(e["resource"]["name"][0]["given"] + [e["resource"]["name"][0]["family"]])
              for e in r.json().get("entry", []) if e["resource"]["resourceType"] == "Practitioner"]
    print(f"health workers at Northbrook District Hospital: {', '.join(people)}")

    r = clinic.get(f"{HIM}/fhir/Organization", params={"identifier": f"{ORG_SYSTEM}|NORTHBROOK-LAB", "_include": "Organization:endpoint"})
    endpoint = next(e["resource"] for e in r.json()["entry"] if e["resource"]["resourceType"] == "Endpoint")
    print(f"the laboratory takes orders at {endpoint['address']} ({endpoint['payloadType'][0]['text']})")

    r = clinic.post(f"{HIM}/fhir/Location", json={"resourceType": "Location", "name": "A clinic of my own"},
                    headers={"Content-Type": "application/fhir+json"})
    print(f"\nRiverside Clinic tries to add a facility: HTTP {r.status_code} (OpenHIM refuses: only the data steward may change the registry)")


if __name__ == "__main__":
    main()

"""Nasrin Akter arrives at the district hospital: register her there, then ask the exchange who she is.

    python3 registry/pix_pdq.py

1. Northbrook District Hospital registers "Nasreen Akhter", DH-80431, with her national ID.
2. The client registry links the record to the person Riverside Clinic registered as "Nasrin
   Akter", CN-000512: the answer carries her enterprise ID (EUID).
3. PIXm (ITI-83): Riverside asks for her identifiers in other systems, and two questions the
   exchange cannot answer: a number nobody registered (404), and a system it does not know (403).
4. PDQm (ITI-78): a search by name finds two women called Nasrin Akter; the birth date tells them apart.
5. PDQm Match (ITI-119): Southfield's registration desk asks "who might this be?" before creating a
   record, with the details Nasrin gives; and with the details of someone the district has never seen.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import CLINIC_NUMBER, DH_MRN, HIM, NATIONAL_ID, client  # noqa: E402

PATIENTS = Path(__file__).resolve().parent.parent / "data" / "out" / "patients"


def main() -> None:
    hospital = client("northbrook-dh")
    record = json.loads((PATIENTS / "DH-80431.json").read_text())
    r = hospital.put(f"{HIM}/fhir/Patient", params={"identifier": f"{DH_MRN}|DH-80431"}, json=record,
                     headers={"Content-Type": "application/fhir+json"})       # ITI-104
    person = r.json()
    print(f"Northbrook DH registers {' '.join(record['name'][0]['given'])} {record['name'][0]['family']}: "
          f"HTTP {r.status_code}, {r.headers.get('Location')}")
    for ident in person.get("identifier", []):
        print(f"  {ident['system']:62} {ident['value']}")

    clinic = client("riverside-clinic")
    r = clinic.get(f"{HIM}/fhir/Patient/$ihe-pix", params={"sourceIdentifier": f"{CLINIC_NUMBER}|CN-000512"})
    print("\nPIXm: CN-000512 at Riverside Clinic is also")
    for p in r.json()["parameter"]:
        value = p.get("valueIdentifier") or p.get("valueReference")
        print(f"  {p['name']:17} {value.get('system', '')} {value.get('value', value.get('reference', ''))}".rstrip())
    r = clinic.get(f"{HIM}/fhir/Patient/$ihe-pix", params={"sourceIdentifier": f"{CLINIC_NUMBER}|CN-000512",
                                                           "targetSystem": DH_MRN})
    only = [p["valueIdentifier"]["value"] for p in r.json()["parameter"] if p["name"] == "targetIdentifier"]
    print(f"  with targetSystem={DH_MRN}: {', '.join(only)}")
    r = clinic.get(f"{HIM}/fhir/Patient/$ihe-pix", params={"sourceIdentifier": f"{CLINIC_NUMBER}|CN-999999"})
    print(f"  a number nobody registered: HTTP {r.status_code}, {r.json()['issue'][0]['diagnostics']}")
    r = clinic.get(f"{HIM}/fhir/Patient/$ihe-pix", params={"sourceIdentifier": f"{CLINIC_NUMBER}|CN-000512",
                                                           "targetSystem": "https://elsewhere.example/sid/mrn"})
    print(f"  a target system the exchange does not know: HTTP {r.status_code}, {r.json()['issue'][0]['diagnostics']}")

    r = clinic.get(f"{HIM}/fhir/Patient", params={"given": "Nasrin", "family": "Akter"})
    found = r.json()
    print(f"\nPDQm: given=Nasrin&family=Akter finds {found['total']} people")
    for entry in found["entry"]:
        p = entry["resource"]
        ids = [i["value"] for i in p["identifier"] if i["system"] not in (NATIONAL_ID,)][1:]
        print(f"  born {p['birthDate']}  {p['address'][0]['city']:12} records {', '.join(ids)}")
    r = clinic.get(f"{HIM}/fhir/Patient", params={"given": "Nasreen", "birthdate": "1994-03-12"})
    print(f"PDQm: given=Nasreen&birthdate=1994-03-12 finds {r.json()['total']} person: "
          f"Patient/{r.json()['entry'][0]['resource']['id']}")


    def match(details: dict) -> list[dict]:
        body = {"resourceType": "Parameters", "parameter": [{"name": "resource", "resource": details},
                                                            {"name": "count", "valueInteger": 3}]}
        r = client("southfield-gh").post(f"{HIM}/fhir/Patient/$match", json=body, headers={"Content-Type": "application/fhir+json"})
        r.raise_for_status()
        return r.json().get("entry", [])

    print("\nPDQm match at Southfield's registration desk, before creating a record:")
    nasreen = {"resourceType": "Patient", "name": [{"given": ["Nasreen"], "family": "Akhter"}], "gender": "female",
               "birthDate": "1994-03-12"}
    for e in match(nasreen):
        grade = e["search"]["extension"][0]["valueCode"]
        ids = [i["value"] for i in e["resource"]["identifier"] if i["system"] in (CLINIC_NUMBER, DH_MRN)]
        print(f"  Nasreen Akhter, born 1994-03-12: Patient/{e['resource']['id']}, {grade}, score {e['search']['score']:.2f}, "
              f"records {', '.join(sorted(ids))}")
    stranger = {"resourceType": "Patient", "name": [{"given": ["Rumana"], "family": "Chowdhury"}], "gender": "female",
                "birthDate": "1971-08-30"}
    print(f"  Rumana Chowdhury, born 1971-08-30: {len(match(stranger))} matches, so the desk registers her as new")


if __name__ == "__main__":
    main()

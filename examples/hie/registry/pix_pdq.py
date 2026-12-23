"""Nasrin Akter arrives at the district hospital: register her there, then ask the exchange who she is.

    python3 registry/pix_pdq.py

1. Northbrook District Hospital registers "Nasreen Akhter", DH-80431, with her national ID.
2. The client registry links the record to the person Riverside Clinic registered as "Nasrin
   Akter", CN-000512: the answer carries her enterprise ID (EUID).
3. PIXm (ITI-83): Riverside asks for her identifiers in other systems.
4. PDQm (ITI-78): a search by name finds two women called Nasrin Akter; the birth date tells them apart.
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
    r = hospital.post(f"{HIM}/fhir/Patient", json=record, headers={"Content-Type": "application/fhir+json"})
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


if __name__ == "__main__":
    main()

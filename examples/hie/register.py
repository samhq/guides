"""A mediator at work: Riverside Clinic registers patients, and the mediator tidies each record.

    python3 register.py

1. Riverside registers Nasrin Akter, CN-000512. The answer is the person, Patient/<EUID>.
2. Riverside registers "Md. Kamal Hossain" with a phone number written its own way: the client
   registry receives "Kamal" as the given name, "Md." as a prefix, and +880... as the phone number.
3. The same registration again: a conditional update, so nothing new is created.
4. Riverside tries to register a patient under the hospital's numbers: refused.
5. OpenHIM's log of step 2, with the calls the mediator made on the way (its orchestrations).
"""
from __future__ import annotations

import json

from common import CLINIC_NUMBER, CR, DH_MRN, HERE, HIM, HIM_API, admin, client

import requests

JSON = {"Content-Type": "application/fhir+json"}
KAMAL = {
    "resourceType": "Patient",
    "identifier": [{"system": CLINIC_NUMBER, "value": "CN-000777"}],
    "name": [{"given": ["Md.", "Kamal"], "family": "Hossain"}],
    "gender": "male", "birthDate": "1981-06-15",
    "telecom": [{"system": "phone", "value": "01711-223344"}],
    "address": [{"city": "Shantinagar", "district": "Northbrook"}],
}


def main() -> None:
    clinic = client("riverside-clinic")
    nasrin = json.loads((HERE / "data" / "out" / "patients" / "CN-000512.json").read_text())
    r = clinic.post(f"{HIM}/fhir/Patient", json=nasrin, headers=JSON)
    print(f"Riverside registers Nasrin Akter, CN-000512: HTTP {r.status_code}, {r.headers.get('Location')}")

    r = clinic.post(f"{HIM}/fhir/Patient", json=KAMAL, headers=JSON)
    print(f"Riverside registers Md. Kamal Hossain, CN-000777: HTTP {r.status_code}")
    stored = requests.get(f"{CR}/Patient", params={"identifier": f"{CLINIC_NUMBER}|CN-000777"}).json()["entry"][0]["resource"]
    print(f"  the client registry keeps: name {json.dumps(stored['name'][0])}, phone {stored['telecom'][0]['value']}, "
          f"managed by {stored['managingOrganization']['display']}")

    r = clinic.post(f"{HIM}/fhir/Patient", json=KAMAL, headers=JSON)
    print(f"the same registration again: HTTP {r.status_code}, still version {requests.get(f'{CR}/Patient/{stored['id']}').json()['meta']['versionId']}")

    wrong = {**KAMAL, "identifier": [{"system": DH_MRN, "value": "DH-99999"}]}
    r = clinic.post(f"{HIM}/fhir/Patient", json=wrong, headers=JSON)
    print(f"Riverside registers under the hospital's numbers: HTTP {r.status_code}: {r.json()['issue'][0]['diagnostics']}")

    log = admin().get(f"{HIM_API}/transactions", params={"filterRepresentation": "full", "filterLimit": 5, "filters": json.dumps(
        {"request.path": "/fhir/Patient", "request.method": "POST", "properties.registered": f"{CLINIC_NUMBER}|CN-000777"})}).json()
    t = log[0]
    print(f"\nOpenHIM's record of Kamal's registration: {t['status']}, mediator properties {t.get('properties')}")
    for o in t.get("orchestrations", []):
        print(f"  {o['response']['status']}  {o['name']:58} {o['request']['method']:4} {o['request']['path'].replace(CR, '<client registry>')}")


if __name__ == "__main__":
    main()

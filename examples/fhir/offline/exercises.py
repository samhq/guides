"""Answers to the offline-first part's 'Things to try', checked against the lab's HAPI server.

    python3 offline/exercises.py [FHIR base URL]
"""
import sys

import requests

from device import Device
from run import BASE, H, seed

ids = seed()

# 1. The answer to an update is lost, and the device sends the update again.
phone = Device(BASE)
phone.first_sync("riverside-north")
phone.edit_patient(ids["Hasina"], telecom=[{"system": "phone", "value": "+8801900000999"}])
row = phone.local("Patient", ids["Hasina"])
before = requests.get(f"{BASE}/Patient/{ids['Hasina']}", headers=H).json()["meta"]["versionId"]
requests.put(f"{BASE}/Patient/{ids['Hasina']}", json=row,
             headers={**H, "If-Match": f'W/"{before}"'}).raise_for_status()     # arrived; answer lost
print(f"1. resend after a lost answer: {phone.push()}")
after = requests.get(f"{BASE}/Patient/{ids['Hasina']}", headers=H).json()
print(f"   new versions on the server: {int(after['meta']['versionId']) - int(before)}; "
      f"phone {after['telecom'][0]['value']}")

# 2. The device edits a record that the clinic deletes before the edit is sent.
phone = Device(BASE)
phone.first_sync("riverside-north")
phone.edit_patient(ids["Rafiq"], telecom=[{"system": "phone", "value": "+8801900000103"}])
requests.delete(f"{BASE}/Patient/{ids['Rafiq']}", headers=H).raise_for_status()
print(f"2. edit to a deleted record: {phone.push()}; for a person: {phone.open_conflicts()[0][1]}; "
      f"still on the device: {phone.local('Patient', ids['Rafiq']) is not None}")

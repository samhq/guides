"""The FHIR guide's offline-first part: a health worker's device that works without a connection.

    python3 offline/run.py [FHIR base URL, default http://localhost:8080/fhir]

Run from examples/fhir. Parvin Sultana, a community health worker for Riverside Clinic, syncs her
patients, goes out of coverage, registers a new patient and edits two others, while Elora Gomes,
a nurse at the clinic, edits the same records on the server. Then the device comes back. Prints
each step and exits non-zero if a check fails. Ids and times differ between runs; counts do not.
"""
import sys
import time

import requests

from device import CATCHMENT, DEVICE_RECORD, Device

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
H = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"}
CLINIC = "https://healthdataguides.com/fhir/riverside-patient-number"
failures = 0

PATIENTS = {   # Riverside patient number: (family, given, birth date, phone)
    "RV-C101": ("Khatun", "Hasina", "1979-03-02", "+8801700000101"),
    "RV-C102": ("Barua", "Mitu", "1991-07-19", "+8801700000102"),
    "RV-C103": ("Uddin", "Rafiq", "1966-11-30", "+8801700000103"),
}


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def seed() -> dict:
    """Put the three catchment patients on the server, as the clinic registered them."""
    ids = {}
    for number, (family, given, birth, phone) in PATIENTS.items():
        res = {"resourceType": "Patient",
               "meta": {"tag": [{"system": CATCHMENT, "code": "riverside-north"}]},
               "identifier": [{"system": CLINIC, "value": number}],
               "name": [{"family": family, "given": [given]}], "birthDate": birth,
               "telecom": [{"system": "phone", "value": phone}]}
        r = requests.put(f"{BASE}/Patient", params={"identifier": f"{CLINIC}|{number}"}, json=res, headers=H)
        r.raise_for_status()
        ids[given] = r.json()["id"]
    return ids


def nurse_edits(pid: str, **changes) -> None:
    """Elora Gomes, at the clinic, changes a record on the server (read, then update with If-Match)."""
    r = requests.get(f"{BASE}/Patient/{pid}", headers=H)
    res = r.json()
    res.update(changes)
    requests.put(f"{BASE}/Patient/{pid}", json=res,
                 headers={**H, "If-Match": r.headers["ETag"]}).raise_for_status()


def on_server(rtype: str, identifier: str) -> int:
    r = requests.get(f"{BASE}/{rtype}", params={"identifier": f"{DEVICE_RECORD}|{identifier}", "_summary": "count"},
                     headers=H)
    return r.json()["total"]


def main() -> None:
    ids = seed()

    print("1. First sync, at the clinic")
    phone = Device(BASE)
    n = phone.first_sync("riverside-north")
    print(f"  downloaded {n} patients; sync marker taken from the server's clock")
    check("the device holds the three catchment patients", phone.count("Patient") == 3)

    print("\n2. Out of coverage")
    sabina = phone.register_visit("Ferdous", "Sabina", "1988-05-14", 152, 96, "2026-12-20T10:30:00+06:00")
    phone.edit_patient(ids["Hasina"], telecom=[{"system": "phone", "value": "+8801900000101"}])
    phone.edit_patient(ids["Mitu"], telecom=[{"system": "phone", "value": "+8801900000102"}])
    print(f"  registered Sabina Ferdous with a reading of 152/96; changed Hasina's and Mitu's phone numbers")
    print(f"  outbox: {phone.outbox_size()} changes waiting")
    nurse_edits(ids["Hasina"], address=[{"line": ["House 12, North Road"], "city": "Northbrook"}])
    nurse_edits(ids["Mitu"], telecom=[{"system": "phone", "value": "+8801500000102"}])
    print("  meanwhile, at the clinic: Elora Gomes adds Hasina's address and changes Mitu's phone number")

    print("\n3. Back in coverage: the upload's answer is lost, and the device sends it again")
    phone.push(lose_answer=True)
    print(f"  first upload reached the server, but the answer did not reach the device; outbox: {phone.outbox_size()}")
    result = phone.push()
    print(f"  second upload: {result['sent']} visit, {result['updated']} updated, {result['merged']} merged, "
          f"{result['conflicts']} left for a person")
    check("Sabina is on the server once", on_server("Patient", sabina) == 1, f"{on_server('Patient', sabina)}")
    check("the outbox is empty", phone.outbox_size() == 0)

    print("\n   The same, without conditional creates:")
    naive = Device(BASE)
    naive.first_sync("riverside-north")
    hanif = naive.register_visit("Molla", "Hanif", "1975-02-08", 138, 88, "2026-12-20T11:00:00+06:00",
                                 conditional=False)
    naive.push(lose_answer=True)
    naive.push()
    print(f"  Hanif Molla is on the server {on_server('Patient', hanif)} times")
    check("without ifNoneExist, the retry duplicates the patient", on_server("Patient", hanif) == 2)

    print("\n4. Two people changed the same records")
    hasina = requests.get(f"{BASE}/Patient/{ids['Hasina']}", headers=H).json()
    check("Hasina: different elements, merged: the device's phone and the clinic's address",
          hasina["telecom"][0]["value"] == "+8801900000101" and hasina["address"][0]["city"] == "Northbrook")
    (rid, elements, mine, theirs), = phone.open_conflicts()
    print(f"  Mitu: both changed {', '.join(elements)}; device {mine['telecom'][0]['value']}, "
          f"clinic {theirs['telecom'][0]['value']}; kept for a person to decide")
    check("Mitu: same element, not merged", rid == ids["Mitu"] and elements == ["telecom"])

    print("\n5. Changes since the last sync")
    phone.changes_by_history()
    time.sleep(1.1)
    nurse_edits(ids["Hasina"], birthDate="1979-03-12")
    requests.delete(f"{BASE}/Patient/{ids['Rafiq']}", headers=H).raise_for_status()
    print("  at the clinic: Hasina's birth date corrected; Rafiq Uddin's record deleted (registered in error)")
    marker = phone.marker()
    changed, deleted = phone.changes_by_search("riverside-north")
    print(f"  search with _lastUpdated: {len(changed)} changed, {len(deleted)} deleted; "
          f"Rafiq still on the device: {phone.local('Patient', ids['Rafiq']) is not None}")
    phone._set_marker(marker)
    changed, deleted = phone.changes_by_history()
    print(f"  _history with _since:     {len(changed)} changed, {len(deleted)} deleted; "
          f"Rafiq still on the device: {phone.local('Patient', ids['Rafiq']) is not None}")
    check("only history reports the delete", deleted == [ids["Rafiq"]])

    print("\n6. Whose clock?")
    fast = Device(BASE, clock_skew_seconds=600)
    fast.first_sync("riverside-north")
    fast.device_now_marker()
    right = Device(BASE)
    right.first_sync("riverside-north")
    time.sleep(1.1)
    nurse_edits(ids["Mitu"], birthDate="1991-07-29")
    missed = fast.changes_by_search("riverside-north")[0]
    found = right.changes_by_search("riverside-north")[0]
    print(f"  marker from a device clock 10 minutes fast: {len(missed)} changes found")
    print(f"  marker from the server's clock:             {len(found)} change found")
    check("the device clock misses the change; the server clock does not", len(missed) == 0 and len(found) == 1)

    print(f"\n{'all checks passed' if not failures else f'{failures} checks failed'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

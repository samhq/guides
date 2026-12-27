"""Lab B3 from the FHIR guide ("Hands-on labs: Python"): a client library, fhirpy.

    python3 labs/lab_b3.py [base URL, default http://localhost:8080/fhir]

Requires: pip install fhirpy
"""
import sys

from fhirpy import SyncFHIRClient

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir"
# HAPI reuses the results of an identical search for a minute; no-cache asks for fresh ones,
# so a patient you have just saved is always in the results.
client = SyncFHIRClient(BASE, extra_headers={"Cache-Control": "no-cache"})

patient = client.resource(
    "Patient",
    name=[{"family": "Rahman", "given": ["Amina"]}],
    gender="female",
)
patient.save()  # POST, then the id is filled in
print(patient.id)
assert patient.id

results = (
    client.resources("Patient")
    .search(family="Rahman", gender="female")
    .sort("-_lastUpdated")
    .limit(20)
    .fetch()  # one page; fetch_all() follows every page
)
for p in results:
    print(p.id, p.get_by_path(["name", 0, "given", 0]))
assert results[0].id == patient.id   # newest first
print("Lab B3 ok")

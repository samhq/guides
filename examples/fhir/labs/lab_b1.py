"""Lab B1 from the FHIR guide ("Hands-on labs: Python"): plain HTTP with requests.

    python3 labs/lab_b1.py [base URL, default http://localhost:8080/fhir]

Run it on your own server ("Running your own server"). Requires: pip install requests
"""
import sys
from decimal import Decimal
import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir"
HEADERS = {
    "Accept": "application/fhir+json",
    "Content-Type": "application/fhir+json",
    "Prefer": "return=representation",
    "Cache-Control": "no-cache",   # HAPI reuses an identical search for a minute; ask for fresh results
}
ID_SYSTEM = "http://example.org/yourname/id"

session = requests.Session()
session.headers.update(HEADERS)


def fhir_json(response):
    """Raise on HTTP errors, showing the OperationOutcome, and parse decimals exactly."""
    if not response.ok:
        raise RuntimeError(f"{response.status_code}: {response.text[:1000]}")
    return response.json(parse_float=Decimal)


def search_all(url, params=None):
    """Yield every resource in a search, following 'next' links exactly as given."""
    while url:
        bundle = fhir_json(session.get(url, params=params, timeout=30))
        for entry in bundle.get("entry", []):
            yield entry["resource"]
        url = next((l["url"] for l in bundle.get("link", []) if l["relation"] == "next"), None)
        params = None  # the next URL already contains the parameters


# Create a patient, unless one with this identifier already exists
patient = {
    "resourceType": "Patient",
    "identifier": [{"system": ID_SYSTEM, "value": "P-0002"}],
    "name": [{"family": "Rahman", "given": ["Amina"]}],
    "gender": "female",
    "birthDate": "1988-04-12",
}
r = session.post(
    f"{BASE}/Patient",
    json=patient,
    headers={"If-None-Exist": f"identifier={ID_SYSTEM}|P-0002"},
    timeout=30,
)
if not r.ok:
    raise RuntimeError(f"{r.status_code}: {r.text[:1000]}")
# 201 means created, 200 means it already existed. HAPI answers 200 with an empty body,
# so take the id from the Location header, which both answers carry.
pid = r.headers["Location"].split("/Patient/")[1].split("/")[0]
print("Patient id:", pid, "status:", r.status_code)

# Add an observation
obs = {
    "resourceType": "Observation",
    "status": "final",
    "code": {"coding": [{"system": "http://loinc.org", "code": "4548-4"}]},
    "subject": {"reference": f"Patient/{pid}"},
    "effectiveDateTime": "2026-11-03T09:30:00+06:00",
    "valueQuantity": {"value": 7.2, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
}
fhir_json(session.post(f"{BASE}/Observation", json=obs, timeout=30))

# Search, following all pages
for o in search_all(f"{BASE}/Observation", {"subject": f"Patient/{pid}", "status": "final,amended,corrected", "_sort": "-date"}):
    q = o.get("valueQuantity", {})
    print(o["id"], o.get("effectiveDateTime"), q.get("value"), q.get("unit"))

# Checks, so this lab can run in CI
assert r.status_code in (200, 201)
assert [o["valueQuantity"]["value"] for o in search_all(f"{BASE}/Observation", {"subject": f"Patient/{pid}", "status": "final,amended,corrected"})][0] == Decimal("7.2")
print("Lab B1 ok")

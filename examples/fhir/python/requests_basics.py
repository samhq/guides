"""Lab B1 from the FHIR guide: plain HTTP with requests.

Run against the public HAPI test server (public data, wiped from time to time)
or your own server: set BASE below. Requires: pip install requests
"""
from decimal import Decimal
import requests

BASE = "https://hapi.fhir.org/baseR4"
HEADERS = {
    "Accept": "application/fhir+json",
    "Content-Type": "application/fhir+json",
    "Prefer": "return=representation",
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
created = fhir_json(r)
pid = created["id"]
print("Patient id:", pid, "status:", r.status_code)  # 201 new, 200 existing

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
for o in search_all(f"{BASE}/Observation", {"subject": f"Patient/{pid}", "_sort": "-date"}):
    q = o.get("valueQuantity", {})
    print(o["id"], o.get("effectiveDateTime"), q.get("value"), q.get("unit"))

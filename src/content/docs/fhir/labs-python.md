---
title: "Hands-on labs: Python"
description: "Lab B: FHIR from Python, three ways: plain HTTP with requests, typed models with fhir.resources, and the fhirpy client library."
sidebar:
  order: 17
  label: "17. Labs: Python"
---

Part of the hands-on labs. Lab A, with curl, is on the previous page; it uses the same local server and identifiers. Each lab here is also a script with checks in `examples/fhir/labs/` (`lab_b1.py`, `lab_b2.py`, `lab_b3.py`), run in CI against a fresh server; this page was tested with `requests` 2.34, `fhir.resources` 8.4.0 and `fhirpy` 2.3.3.


There are three common approaches in Python. Start with plain HTTP, because it shows you exactly what goes over the wire.

**B1. Plain HTTP with `requests`.**

```bash
pip install requests
```

```python
from decimal import Decimal
import requests

BASE = "http://localhost:8080/fhir"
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
```

Things to notice: `parse_float=Decimal` keeps `7.20` as `Decimal('7.20')`, not a float. The search asks only for results with `status` `final`, `amended` or `corrected`, so one entered in error is never listed ([Part 3](../anatomy-of-a-resource/#modifier-elements-the-ones-you-must-not-ignore)). Paging follows `next` links. Errors print the server’s OperationOutcome text. `Cache-Control: no-cache` matters when you run the script twice within a minute: without it, HAPI answers the second search from its cache, and the list misses the Observation you just added (B3 says more).

One catch with `Decimal`: the standard `json` module cannot serialise it. `session.put(..., json=resource)` on a resource you parsed this way fails with a `TypeError`, unless `simplejson` happens to be installed, in which case `requests` quietly uses it instead (the workbench has it, so there it works). Do not depend on which library is installed: serialise the resource yourself with a Decimal-aware encoder, such as `simplejson.dumps(resource, use_decimal=True)`, and pass the result as `data=`.

**B2. Typed models with `fhir.resources`.**

```bash
pip install fhir.resources
```

This library gives you Pydantic classes for every resource. One important detail: **its default package is R5.** For R4-era servers, use the `R4B` sub-package. R4B is very close to R4 for clinical resources such as Patient and Observation, but not identical everywhere. There is no separate R4 package in current versions.

```python
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.observation import Observation

p = Patient.model_validate({
    "resourceType": "Patient",
    "name": [{"family": "Rahman", "given": ["Amina"]}],
    "birthDate": "1988",
})
print(p.name[0].family)                   # Rahman
print(p.model_dump_json(exclude_none=True))  # back to JSON; the partial date stays "1988"

obs = Observation.model_validate(next(search_all(f"{BASE}/Observation", {"subject": f"Patient/{pid}", "status": "final,amended,corrected"})))  # uses B1's helpers
if obs.valueQuantity:
    print(obs.valueQuantity.value)          # a Decimal
```

It rejects unknown element names, such as `birthdate` in lower case, and wrong data types. It does **not** check terminology bindings or profiles. In a quick test it accepted `"gender": "femalex"`. Use the HL7 validator or a server’s `$validate` for full checks.

**B3. A client library: `fhirpy`.**

```bash
pip install fhirpy
```

```python
from fhirpy import SyncFHIRClient

# HAPI reuses the results of an identical search for a minute; no-cache asks for fresh ones,
# so a patient you have just saved is always in the results.
client = SyncFHIRClient("http://localhost:8080/fhir", extra_headers={"Cache-Control": "no-cache"})

patient = client.resource(
    "Patient",
    name=[{"family": "Rahman", "given": ["Amina"]}],
    gender="female",
)
patient.save()  # POST, then the id is filled in
print(patient.id)

results = (
    client.resources("Patient")
    .search(family="Rahman", gender="female")
    .sort("-_lastUpdated")
    .limit(20)
    .fetch()  # one page; fetch_all() follows every page
)
for p in results:
    print(p.id, p.get_by_path(["name", 0, "given", 0]))
```

`fhirpy` also has an async client (`AsyncFHIRClient`) that suits web services. For SMART authorisation in Python, look at the `fhirclient` package from the SMART team.

## Things to try

1. Change B1 to parse the response without `parse_float=Decimal` and print the HbA1c value. What is its type?

   <details><summary>What you should see</summary>

   `float`, printed as `7.2`. With `Decimal` it is `Decimal('7.2')`, and a value sent as `7.20` would stay `7.20`. Floats look fine until you send the value on.

   </details>

2. In B2, create an Observation with `fhir.resources` but leave out `status`. What happens, and when?

   <details><summary>What you should see</summary>

   The model refuses it when you build it, before anything is sent: `status` is required (1..1) in Observation, and `fhir.resources` checks cardinality and types. It does not check profiles or terminology; [Part 11](../validation-and-fhirpath/) does.

   </details>

## Sources

- requests 2.34.2, fhir.resources 8.4.0, fhirpy 2.3.3 and simplejson 4.3.0, from PyPI ([pypi.org](https://pypi.org/)), checked 24 December 2026.
- Run against HAPI FHIR 9.0.0 with `labs/lab_b1.py`, `lab_b2.py` and `lab_b3.py`, December 2026.

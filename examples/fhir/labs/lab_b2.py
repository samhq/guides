"""Lab B2 from the FHIR guide ("Hands-on labs: Python"): typed models with fhir.resources.

    python3 labs/lab_b2.py [base URL, default http://localhost:8080/fhir]

Run lab_b1.py first: this reads the observation it created.
Requires: pip install requests fhir.resources
"""
import sys

import requests
from fhir.resources.R4B.observation import Observation
from fhir.resources.R4B.patient import Patient
from pydantic import ValidationError

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir"

p = Patient.model_validate({
    "resourceType": "Patient",
    "name": [{"family": "Rahman", "given": ["Amina"]}],
    "birthDate": "1988",
})
print(p.name[0].family)                       # Rahman
print(p.model_dump_json(exclude_none=True))   # back to JSON; the partial date stays "1988"
assert '"birthDate":"1988"' in p.model_dump_json(exclude_none=True)

# A resource from the server, as a typed object
bundle = requests.get(f"{BASE}/Observation", params={"code": "http://loinc.org|4548-4", "status": "final,amended,corrected"},
                      headers={"Accept": "application/fhir+json", "Cache-Control": "no-cache"},
                      timeout=30).json()
obs = Observation.model_validate(bundle["entry"][0]["resource"])
if obs.valueQuantity:
    print(obs.valueQuantity.value)            # a Decimal
    assert str(obs.valueQuantity.value) == "7.2"

# It rejects unknown element names and wrong types...
try:
    Patient.model_validate({"resourceType": "Patient", "birthdate": "1988-04-12"})
    raise SystemExit("an unknown element was accepted")
except ValidationError:
    print("rejected: birthdate (lower case) is not an element")

# ...but it does not check terminology bindings or profiles
odd = Patient.model_validate({"resourceType": "Patient", "gender": "femalex"})
print("accepted gender:", odd.gender)
print("Lab B2 ok")

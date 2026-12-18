"""Wrap a .cql file in a FHIR Library resource (CQL guide, Part 15).

Usage: python3 make_library.py DiabetesCare 1.0.0 libraries/DiabetesCare.cql http://example.org/fhir > Library-DiabetesCare.json
"""
import base64, json, sys

name, version, path, base = sys.argv[1:5]  # e.g. DiabetesCare 1.0.0 DiabetesCare.cql http://example.org/fhir
with open(path, "rb") as f:
    data = base64.b64encode(f.read()).decode("ascii")

library = {
    "resourceType": "Library",
    "id": name,
    "url": f"{base}/Library/{name}",
    "version": version,
    "name": name,
    "status": "draft",
    "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/library-type", "code": "logic-library"}]},
    "content": [{"contentType": "text/cql", "data": data}],
}
print(json.dumps(library, indent=2))

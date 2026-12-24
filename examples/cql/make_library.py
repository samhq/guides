"""Wrap a .cql file in a FHIR Library resource (CQL guide, Part 15).

Usage: python3 make_library.py DiabetesCare 1.0.0 libraries/DiabetesCare.cql http://example.org/fhir [elm.json] > Library-DiabetesCare.json

With a fifth argument, the compiled ELM (from tooling/translate.mjs) goes in too, as
application/elm+json, so engines that cannot translate CQL can still run the library.
"""
import base64, json, sys

name, version, path, base = sys.argv[1:5]  # e.g. DiabetesCare 1.0.0 DiabetesCare.cql http://example.org/fhir
elm = sys.argv[5] if len(sys.argv) > 5 else None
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
if elm:
    with open(elm, "rb") as f:
        library["content"].append({"contentType": "application/elm+json", "data": base64.b64encode(f.read()).decode("ascii")})
print(json.dumps(library, indent=2))

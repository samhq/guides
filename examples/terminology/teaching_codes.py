"""Build the guide's invented teaching code system and load it into a local FHIR server.

    python3 teaching_codes.py           # build it from teaching-codes.tsv and load it into HAPI FHIR
    python3 teaching_codes.py --print   # only print the CodeSystem it builds (no server needed)

The teaching codes (T-1000 and so on) are INVENTED, with made-up names such as "Example disorder A".
They are not SNOMED CT and make no clinical claim: they show the structure of a clinical hierarchy,
so that the guide's labs can teach hierarchy, subsumption, attributes and grouping on a server you run. The server is http://localhost:8080/fhir (the workbench's HAPI FHIR), or
the FHIR base URL in the TEACHING_FHIR environment variable. It is never a public server.

The CodeSystem nests each concept under its first parent, and also lists every parent and child as
`parent` and `child` properties: HAPI FHIR 9.0.0 returns a concept's parents and children from
`$lookup` only when they are written as properties, and refuses a flat list with only `parent`
properties. HAPI needs its search index (Hibernate Search) switched on for `$subsumes` and filtered
`$expand`; the workbench's `terminology-fhir` service does that. Standard library only.
"""
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE / "teaching-codes.tsv"
URL = "https://healthdataguides.com/terminology/CodeSystem/teaching-codes"
ID = "teaching-codes"
SERVER = os.environ.get("TEACHING_FHIR", "http://localhost:8080/fhir").rstrip("/")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
ATTRIBUTES = {
    "exampleMeasurement": "Example attribute: the measurement a finding is about",
    "exampleValue": "Example attribute: the value that measurement has",
    "exampleSubject": "Example attribute: the finding a situation is about",
}


def read_source():
    """The concepts in file order: {code: {"display", "parents", "attributes"}}."""
    concepts = {}
    lines = [line for line in SOURCE.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    for line in lines[1:]:  # the first is the header
        cells = line.split("\t") + ["", ""]
        code, display, parents, attributes = cells[0], cells[1], cells[2].split(), cells[3].split()
        if code in concepts:
            sys.exit(f"{SOURCE.name}: {code} appears twice")
        attrs = [tuple(a.split("=", 1)) for a in attributes]
        if any(len(a) != 2 or a[0] not in ATTRIBUTES for a in attrs):
            sys.exit(f"{SOURCE.name}: {code} has an attribute this script does not know: {attributes}")
        concepts[code] = {"display": display, "parents": parents, "attributes": attrs}
    for code, c in concepts.items():
        for other in c["parents"] + [v for _, v in c["attributes"]]:
            if other not in concepts:
                sys.exit(f"{SOURCE.name}: {code} refers to {other}, which is not in the file")
    return concepts


def build():
    concepts = read_source()
    children = {code: [] for code in concepts}
    for code, c in concepts.items():
        for parent in c["parents"]:
            children[parent].append(code)

    def node(code):
        c = concepts[code]
        props = ([{"code": "parent", "valueCode": p} for p in c["parents"]]
                 + [{"code": "child", "valueCode": k} for k in children[code]]
                 + [{"code": name, "valueCode": value} for name, value in c["attributes"]])
        out = {"code": code, "display": c["display"]}
        if props:
            out["property"] = props
        nested = [k for k in children[code] if concepts[k]["parents"][0] == code]
        if nested:
            out["concept"] = [node(k) for k in nested]
        return out

    return {
        "resourceType": "CodeSystem",
        "id": ID,
        "url": URL,
        "version": "1.0.0",
        "name": "HealthDataGuidesTeachingCodes",
        "title": "Health Data Guides teaching codes (invented, not SNOMED CT)",
        "status": "draft",
        "experimental": True,
        "publisher": "Health Data Guides",
        "description": "Invented codes with made-up names that show the structure of a clinical hierarchy, for the "
                       "labs of the clinical terminologies guide. They are not SNOMED CT, make no clinical claim, "
                       "and must not be used for patient data.",
        "caseSensitive": True,
        "hierarchyMeaning": "is-a",
        "content": "complete",
        "count": len(concepts),
        "property": [
            {"code": "parent", "uri": "http://hl7.org/fhir/concept-properties#parent", "type": "code",
             "description": "A concept this one is a kind of"},
            {"code": "child", "uri": "http://hl7.org/fhir/concept-properties#child", "type": "code",
             "description": "A concept that is a kind of this one"},
        ] + [{"code": name, "description": text, "type": "code"} for name, text in ATTRIBUTES.items()],
        "concept": [node(code) for code, c in concepts.items() if not c["parents"]],
    }


def call(method, path, params=None, body=None):
    url = f"{SERVER}/{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Accept": "application/fhir+json", "Content-Type": "application/fhir+json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def ready():
    """True once the server's search index has the hierarchy: $subsumes and an is-a expansion answer."""
    sub = call("GET", "CodeSystem/$subsumes", {"system": URL, "codeA": "T-1211", "codeB": "T-1214"})
    outcome = next((p.get("valueCode") for p in sub.get("parameter", []) if p["name"] == "outcome"), None)
    vs = {"resourceType": "ValueSet", "compose": {"include": [
        {"system": URL, "filter": [{"property": "concept", "op": "is-a", "value": "T-1211"}]}]}}
    exp = call("POST", "ValueSet/$expand", body={"resourceType": "Parameters", "parameter": [
        {"name": "valueSet", "resource": vs}]})
    return outcome == "subsumes" and exp.get("expansion", {}).get("total") == 4


def load():
    host = urllib.parse.urlparse(SERVER).hostname
    if host not in LOCAL_HOSTS and "TEACHING_FHIR" not in os.environ:
        sys.exit(f"refusing to load into {SERVER}: set TEACHING_FHIR to a server you run")
    cs = build()
    result = call("PUT", f"CodeSystem/{ID}", body=cs)
    if result.get("resourceType") != "CodeSystem":
        sys.exit(f"the server did not accept the code system: {json.dumps(result)[:300]}")
    print(f"loaded {cs['count']} invented teaching codes ({URL}|{cs['version']}) into {SERVER}")
    print("waiting until the server's search index has them (up to three minutes) ...")
    for _ in range(36):
        if ready():
            print("ready: $subsumes and is-a filters answer for the teaching codes")
            return
        time.sleep(5)
    sys.exit("not ready after three minutes: is the server's search index on? (see the guide, Part 11)")


if __name__ == "__main__":
    if "--print" in sys.argv:
        print(json.dumps(build(), indent=2, ensure_ascii=False))
    else:
        load()

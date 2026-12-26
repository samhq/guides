"""A very small FHIR terminology client, using only the Python standard library.

    import tx
    tx.lookup("http://loinc.org", "8480-6")
    tx.validate_code(valueset, "http://snomed.info/sct", "14189004")
    tx.expand(valueset)

The server is https://tx.fhir.org/r4 unless the TX environment variable says otherwise;
expand() also takes a server for one call (rollup.py uses the local server's teaching codes).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

TX = os.environ.get("TX", "https://tx.fhir.org/r4").rstrip("/")
HEADERS = {"Accept": "application/fhir+json", "User-Agent": "healthdataguides-terminology-examples"}


class TerminologyError(Exception):
    pass


def _send(method, path, params=None, body=None, server=None):
    url = f"{(server or TX).rstrip('/')}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = None
    headers = dict(HEADERS)
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/fhir+json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            outcome = json.load(e)
        except ValueError:
            raise TerminologyError(f"{method} {path}: HTTP {e.code}") from None
        # Operations such as $validate-code report "not valid" in a normal Parameters result;
        # an HTTP error with an OperationOutcome means the request itself failed.
        if outcome.get("resourceType") == "Parameters":
            return outcome
        texts = [i.get("details", {}).get("text") or i.get("diagnostics") for i in outcome.get("issue", [])]
        raise TerminologyError(f"{method} {path}: HTTP {e.code}: {'; '.join(t for t in texts if t)}") from None


def parameters(result):
    """Turn a FHIR Parameters resource into a dict of name -> list of values."""
    out = {}
    for p in result.get("parameter", []):
        if "part" in p:
            value = parameters({"parameter": p["part"]})
        elif "resource" in p:
            value = p["resource"]
        else:
            value = next((v for k, v in p.items() if k.startswith("value")), None)
        out.setdefault(p["name"], []).append(value)
    return out


def lookup(system, code, version=None):
    params = {"system": system, "code": code}
    if version:
        params["version"] = version
    return parameters(_send("GET", "CodeSystem/$lookup", params))


def validate_code(valueset, system, code, display=None):
    """Check a code against a ValueSet resource (sent in the request, so it need not be on the server)."""
    p = [{"name": "valueSet", "resource": valueset},
         {"name": "system", "valueUri": system},
         {"name": "code", "valueCode": code}]
    if display:
        p.append({"name": "display", "valueString": display})
    return parameters(_send("POST", "ValueSet/$validate-code", body={"resourceType": "Parameters", "parameter": p}))


def expand(valueset, server=None, **options):
    """Expand a ValueSet resource. Options are expansion parameters, such as excludeNested=True."""
    p = [{"name": "valueSet", "resource": valueset}]
    for name, value in options.items():
        if name == "system-version":
            key = "valueCanonical"  # FHIR defines system-version as canonical, such as http://loinc.org|2.77
        else:
            key = "valueBoolean" if isinstance(value, bool) else "valueInteger" if isinstance(value, int) else "valueString"
        p.append({"name": name, key: value})
    result = _send("POST", "ValueSet/$expand", body={"resourceType": "Parameters", "parameter": p}, server=server)
    if result.get("resourceType") != "ValueSet":
        raise TerminologyError(f"$expand returned {result.get('resourceType')}")
    return result

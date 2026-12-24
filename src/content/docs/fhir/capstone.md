---
title: "Capstone: a clinic app"
description: "Build the client side of the Part 13 IG and run it against a real FHIR server: check the server, register patients without duplicates, validate before sending, check codes against a value set, record visits in transactions, correct readings safely, page through results and handle errors."
sidebar:
  order: 20
  label: "20. Capstone: a clinic app"
---

[Part 13](../designing-an-ig/) designed an IG for hypertension follow-up, and tested its use cases with a few requests. This capstone builds the other half: the **clinic app**, a small FHIR client that does what a real one must. It uses most of the guide: resources and references (Parts 3–5), terminology (Part 6), the REST API and search (Parts 7–8), transactions (Part 9), profiles and validation (Parts 10–11), and the IG from Parts 12 and 13.

The code is in `examples/fhir/capstone/`: `clinic_client.py`, about 250 lines of Python that use only the `requests` library, and `run.py`, a day at the clinic that calls it, with a check at every step. Every push runs it against a fresh HAPI FHIR server.

## What the app must do

The use cases come from the IG's Requirements page. Around them, a real client needs more:

| The app must | Why | How |
|---|---|---|
| Check the server first | A server that lacks a feature fails later, in a confusing way | Compare its CapabilityStatement with the IG's |
| Register patients without duplicates (UC1) | Networks fail; apps retry | Conditional create on the clinic number |
| Check data before sending it | A bad reading in the record is worse than a refused one | `$validate` against the IG profile; codes against the value set |
| Record a visit completely or not at all (UC2) | A diagnosis without its reading, or the reverse, misleads | One transaction per visit |
| Correct a reading without losing someone else's change | Two health workers may open the same record | `If-Match` with the version read |
| Show all a patient's readings (UC3) | Servers return results a page at a time | Follow the `next` links |
| Explain failures | "Error 400" helps nobody | Read the OperationOutcome |

## Run it

Start HAPI FHIR with the packages the IG builds on. The clinic patient is based on the IPS patient ([Part 13](../designing-an-ig/#build-on-what-exists)), so the server needs IPS, and IPS uses HL7's extensions package:

```bash
docker run -d --name fhir -p 127.0.0.1:8080:8080 \
  -e hapi.fhir.implementationguides.ips.name=hl7.fhir.uv.ips \
  -e hapi.fhir.implementationguides.ips.version=2.0.1 \
  -e hapi.fhir.implementationguides.ips.installMode=STORE_AND_INSTALL \
  -e hapi.fhir.implementationguides.ext.name=hl7.fhir.uv.extensions.r4 \
  -e hapi.fhir.implementationguides.ext.version=5.3.0 \
  -e hapi.fhir.implementationguides.ext.installMode=STORE_AND_INSTALL \
  hapiproject/hapi:v9.0.0-1
```

:::note[In the workbench]
The `fhir` profile already runs this server, with these packages installed; skip this command. See [running the examples](../../run-the-examples/).
:::

HAPI downloads both packages from the FHIR package registry when it starts. Then, from `examples/fhir`, compile the IG and run the day:

```bash
pip install requests
python3 check_ig.py ig-design
python3 capstone/run.py
```

The first step does what a server administrator does once: it loads the IG's profiles, value sets, code system and search parameter into the server, making the search parameter `active` ([Part 13](../designing-an-ig/#test-the-design-on-a-real-server) explains why).

## The client

`ClinicClient` wraps a `requests` session. Everything goes through one method, which turns any unexpected status into an exception that carries the server's own explanation:

```python
class FhirError(Exception):
    """An HTTP error from the server, with the messages from its OperationOutcome."""

    def __init__(self, status, issues):
        self.status = status
        self.issues = issues
        super().__init__(f"HTTP {status}: " + "; ".join(issues or ["no OperationOutcome"]))


def _send(self, method, url, body=None, headers=None, ok=(200, 201)):
    url = url if url.startswith("http") else f"{self.base}/{url.lstrip('/')}"
    h = {"Content-Type": FHIR_JSON} if body is not None else {}
    h.update(headers or {})
    r = self.http.request(method, url, json=body, headers=h, timeout=self.timeout)
    if r.status_code not in ok:
        try:
            issues = outcome_messages(r.json())
        except ValueError:
            issues = [r.text[:300]]
        raise FhirError(r.status_code, issues)
    return r
```

`outcome_messages` pulls the error and fatal messages out of an OperationOutcome ([Part 7](../the-rest-api/)). Every method below can then say *why* something failed.

### Check the server

```python
def check_server(self, required_capability):
    cap = self._send("GET", "metadata").json()
    problems = []
    if cap.get("fhirVersion") != "4.0.1":
        problems.append(f"FHIR version is {cap.get('fhirVersion')}, not 4.0.1")
    offered = {r["type"]: r for rest in cap.get("rest", []) for r in rest.get("resource", [])}
    for need in required_capability["rest"][0]["resource"]:
        have = offered.get(need["type"])
        if not have:
            problems.append(f"no {need['type']}")
            continue
        interactions = {i["code"] for i in have.get("interaction", [])}
        for i in need.get("interaction", []):
            if i["code"] not in interactions:
                problems.append(f"{need['type']}: no {i['code']}")
        if need.get("conditionalCreate") and not have.get("conditionalCreate"):
            problems.append(f"{need['type']}: no conditional create")
    return problems
```

The app reads the IG's requirements CapabilityStatement and checks the server against it when it starts, so a misconfigured server is reported in one clear message instead of failing on the first visit. It checks interactions, not search parameters: [Part 13](../designing-an-ig/#test-the-design-on-a-real-server) found that HAPI supports the IG's `position` search without listing it.

### UC1: register a patient

```python
def register_patient(self, clinic_number, given, family, sex, birth_date, script=None):
    patient = {
        "resourceType": "Patient",
        "meta": {"profile": [PROFILE["Patient"]]},
        "identifier": [{"system": CLINIC_NUMBER, "value": clinic_number}],
        "name": [{"given": [given], "family": family}],
        "gender": sex,
        "birthDate": birth_date,
    }
    if script:
        patient["extension"] = [{"url": SCRIPT_EXT, "valueCode": script}]
    r = self._send("POST", "Patient", patient,
                   {"If-None-Exist": f"identifier={CLINIC_NUMBER}|{clinic_number}"})
    pid = r.headers["Location"].split("/Patient/")[1].split("/")[0]
    return pid, r.status_code == 201
```

The conditional create makes registration safe to retry. The id comes from the `Location` header, because when the patient already exists HAPI returns `200 OK` with no body. `meta.profile` declares which profile the resource claims to meet; it is a claim, not a check.

### Check before sending

Two checks, on two different servers.

**The profile, on the FHIR server.** `$validate` asks the server to validate a resource against a profile without storing it:

```python
def validate(self, resource):
    profile = PROFILE[resource["resourceType"]]
    r = self._send("POST", f"{resource['resourceType']}/$validate?profile={profile}", resource,
                   ok=(200, 400, 412, 422))
    return outcome_messages(r.json())
```

It catches the swapped reading through the IG's invariant, before it reaches the record:

```text
ok   a 128/82 reading is valid
ok   an 82/128 reading is rejected before it is sent: Constraint failed: clinic-bp-1: 'Systolic
     pressure must be higher than diastolic pressure.'
```

Server-side validation is only as good as what the server has loaded. Before the extensions package was installed, HAPI reported errors on a perfectly valid patient, because it could not resolve two extensions the IPS patient profile refers to.

**The code, on a terminology server.** HAPI cannot check the diagnosis: the hypertension value set is a SNOMED CT `is-a` rule, and HAPI has no SNOMED CT hierarchy, so it reports *Unable to expand ValueSet* for every code, right or wrong. In our test, configuring HAPI to use `tx.fhir.org` for SNOMED CT did not change that. So the app sends the value set itself to a terminology server, which can expand it ([terminologies guide](../../terminology/terminology-server-operations/)):

```python
def code_in_value_set(self, coding, value_set):
    params = {
        "resourceType": "Parameters",
        "parameter": [
            {"name": "valueSet", "resource": value_set},
            {"name": "coding", "valueCoding": coding},
        ],
    }
    r = self.http.post(f"{self.terminology}/ValueSet/$validate-code", json=params,
                       headers={"Content-Type": FHIR_JSON}, timeout=self.timeout)
    r.raise_for_status()
    out = {p["name"]: p for p in r.json().get("parameter", [])}
    return out["result"]["valueBoolean"], out.get("message", {}).get("valueString", "")
```

```text
ok   59621000 Essential hypertension is in the hypertension value set
ok   44054006 Diabetes mellitus type 2 is not: The provided code 'http://snomed.info/sct#44054006
     ('Diabetes mellitus type 2')' is not in the value set ...
```

In production, use a terminology server licensed for it, with the SNOMED CT edition your country uses; `tx.fhir.org` is for development and testing.

### UC2: record a visit

```python
def record_visit(self, clinic_number, reading, diagnosis=None):
    patient_ref = f"Patient?identifier={CLINIC_NUMBER}|{clinic_number}"
    entries = []
    for resource in [reading] + ([diagnosis] if diagnosis else []):
        resource = dict(resource, subject={"reference": patient_ref})
        entries.append({
            "fullUrl": f"urn:uuid:{uuid.uuid4()}",
            "resource": resource,
            "request": {"method": "POST", "url": resource["resourceType"]},
        })
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": entries}
    result = self._send("POST", "", bundle).json()
    return [e["response"]["location"].split("/_history")[0] for e in result["entry"]]
```

Two ideas from [Part 9](../bundles-and-transactions/):

- **One transaction per visit.** The reading and the diagnosis are stored together or not at all.
- **A conditional reference.** `subject` is `Patient?identifier=...|CN-000123`, a search, not an id. The server resolves it when it processes the transaction, and stores the real reference. The app never needs the server's patient id, which matters when the app registered the patient on another day, or on another device.

```text
ok   visit 2: the reading and the new diagnosis: Observation/2719, Condition/2720
ok   the diagnosis refers to Rina's record: Patient/2716
ok   a visit for an unknown clinic number is refused: HTTP 404
```

The last line is the conditional reference earning its keep: a reading for a clinic number nobody registered is refused as a whole, instead of being stored against no one.

### Correct a reading safely

Two health workers open the same reading. Each update sends the version they read, in `If-Match` ([Part 7](../the-rest-api/)):

```python
def update(self, resource, etag):
    ref = f"{resource['resourceType']}/{resource['id']}"
    r = self._send("PUT", ref, resource, {"If-Match": etag})
    return r.headers.get("ETag")
```

```text
ok   the first correction is saved: W/"1" -> W/"2"
ok   a correction to an old version is refused: HTTP 409
```

The second correction is refused, so the first is not silently overwritten. The FHIR specification says a version mismatch returns **412 Precondition Failed**; HAPI returns **409 Conflict**. The app treats both as "changed since you read it": read again, show the person what changed, and let them decide. Real clients meet differences like this all the time, which is why the capstone runs against a real server rather than against the specification.

### UC3: review readings

```python
def _search(self, query):
    url = query
    while url:
        bundle = self._send("GET", url).json()
        for entry in bundle.get("entry", []):
            if entry.get("search", {}).get("mode", "match") == "match":
                yield entry["resource"]
        url = next((l["url"] for l in bundle.get("link", []) if l["relation"] == "next"), None)
```

The search asks for three readings a page (`_count=3`) to show paging; a real app would ask for more. It follows each `next` link exactly as the server wrote it ([Part 8](../search/)), and keeps only `match` entries, so an `_include` added later would not mix patients into the readings:

```text
     2027-06-05 126 80 sitting
     2027-05-05 128 82 sitting
     2027-04-05 130 84 sitting
     2027-03-05 134 86 sitting
     2027-02-05 138 88 sitting
     2027-01-05 142 92 standing
     2026-12-01 128 84 sitting
ok   all seven readings, across pages of three: 7 readings
ok   newest first
ok   the corrected value is the one stored: 128/84
```

### When the server says no

```text
ok   a malformed date is refused, with the server's reason: HTTP 400: HAPI-0450: Failed to parse
     request body as JSON resource. Error was: HAPI-1821: [element="effectiveDateTime"] ...
```

The error names the element. An app that showed only "HTTP 400" would leave its users guessing.

## What a real app adds

The capstone is a client you can read in one sitting. A clinic app in production also needs:

- **Security.** Sign-in and authorisation with SMART on FHIR, and TLS everywhere ([Part 14](../security/)); [Part 21](../smart-app-launch/) builds an app that launches with SMART.
- **Offline work.** Clinics lose connectivity. Queue visits on the device and send them when the network returns; conditional creates and conditional references make retries safe ([Part 22](../building-apps-and-libraries/#offline-first-and-mobile-apps)).
- **Retries with care.** Retry reads and conditional creates freely. Never retry a plain create blindly: a timeout does not mean it failed.
- **A user interface** that shows validation messages in words health workers understand.
- **Monitoring.** Log every refused request with its OperationOutcome; patterns in them find bugs and training needs.

## Things to try

1. Add UC4 to the client: list patients with hypertension, with `_has` ([Part 13](../designing-an-ig/#test-the-design-on-a-real-server)).
2. Make the second correction succeed: on a version conflict, read the latest version, apply the change to it if it touches a different value, and update again.
3. Add a visit for a new patient in one transaction: a Patient entry with `ifNoneExist`, and an Observation that refers to it by its `urn:uuid` ([Part 9](../bundles-and-transactions/)).
4. Point the app at another FHIR server and see what `check_server` reports, and which steps behave differently.

## Sources

- HL7, *FHIR R4*: RESTful API, including conditional create and managing resource contention with `If-Match` ([hl7.org/fhir/R4/http.html](https://www.hl7.org/fhir/R4/http.html)); transactions and conditional references ([hl7.org/fhir/R4/http.html#trules](https://www.hl7.org/fhir/R4/http.html#trules)); `$validate` ([hl7.org/fhir/R4/resource-operation-validate.html](https://hl7.org/fhir/R4/resource-operation-validate.html)); `ValueSet/$validate-code` ([hl7.org/fhir/R4/valueset-operation-validate-code.html](https://hl7.org/fhir/R4/valueset-operation-validate-code.html)).
- HAPI FHIR JPA server starter, Docker image `hapiproject/hapi:v9.0.0-1`, and its settings for installing implementation guides ([github.com/hapifhir/hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter)).
- HL7, *International Patient Summary* 2.0.1, and the FHIR extensions package `hl7.fhir.uv.extensions.r4` 5.3.0, from the FHIR package registry.
- The capstone in `examples/fhir/capstone/`, run against HAPI FHIR 9.0.0 and `tx.fhir.org`, December 2026.

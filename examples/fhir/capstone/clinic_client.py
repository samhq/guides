"""A small FHIR client for the clinic app in the FHIR guide's capstone.

It implements the use cases of the IG from "Designing an IG for a real setting" (examples/fhir/ig-design) against any FHIR
R4 server that meets the IG's requirements CapabilityStatement:

    UC1  register a patient, or find the one already registered     register_patient()
    UC2  record a follow-up visit, and a diagnosis the first time    record_visit()
    UC3  review a patient's readings, newest first                   readings()

and the things a real client needs around them: checking the server, validating before
sending, checking codes against a value set, safe updates, and errors that say what went
wrong. Decimals stay exact: JSON is read with Decimal and written with simplejson, so a
value recorded as 1.10 is never sent back as 1.1. It uses requests and simplejson.
"""
import json
import uuid
from decimal import Decimal

import requests
import simplejson
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
CANONICAL = "https://healthdataguides.com/ig/clinic"
PROFILE = {
    "Patient": f"{CANONICAL}/StructureDefinition/clinic-patient",
    "Observation": f"{CANONICAL}/StructureDefinition/clinic-blood-pressure",
    "Condition": f"{CANONICAL}/StructureDefinition/clinic-hypertension",
}
POSITION_EXT = f"{CANONICAL}/StructureDefinition/measurement-position"
POSITIONS = f"{CANONICAL}/CodeSystem/measurement-position"
SCRIPT_EXT = f"{CANONICAL}/StructureDefinition/preferred-script"
FHIR_JSON = "application/fhir+json"
STANDING = "final,amended,corrected"     # the reading statuses the app shows: never entered-in-error


def loads(response):
    """A response's JSON, with decimals kept exact (1.10 stays 1.10, not the float 1.1)."""
    return json.loads(response.content, parse_float=Decimal)


def dumps(resource):
    """JSON to send; simplejson writes a Decimal exactly, the json module cannot."""
    return simplejson.dumps(resource, use_decimal=True)


class FhirError(Exception):
    """An HTTP error from the server, with the messages from its OperationOutcome."""

    def __init__(self, status, issues):
        self.status = status
        self.issues = issues
        super().__init__(f"HTTP {status}: " + "; ".join(issues or ["no OperationOutcome"]))


def outcome_messages(outcome, severities=("error", "fatal")):
    """The messages in an OperationOutcome, for the given severities."""
    if not outcome or outcome.get("resourceType") != "OperationOutcome":
        return []
    return [
        i.get("diagnostics") or i.get("details", {}).get("text", "")
        for i in outcome.get("issue", [])
        if i.get("severity") in severities
    ]


class ClinicClient:
    def __init__(self, base, terminology="https://tx.fhir.org/r4", timeout=180):
        self.base = base.rstrip("/")
        self.terminology = terminology.rstrip("/")
        self.timeout = timeout
        self.http = requests.Session()
        self.http.headers.update({"Accept": FHIR_JSON})
        # The public terminology server sometimes drops out for a minute. Try its requests again, with
        # growing waits (about 70 seconds in all), before giving up. Only terminology requests are
        # retried: $validate-code is safe to repeat, while a repeated create on the FHIR server is not.
        retry = Retry(total=4, backoff_factor=5, status_forcelist=(429, 502, 503, 504), allowed_methods=None)
        self.http.mount(self.terminology + "/", HTTPAdapter(max_retries=retry))

    # --- plumbing -------------------------------------------------------------------

    def _send(self, method, url, body=None, headers=None, ok=(200, 201)):
        """Sends a request; returns the response, or raises FhirError with the server's messages."""
        url = url if url.startswith("http") else f"{self.base}/{url.lstrip('/')}"
        h = {"Content-Type": FHIR_JSON} if body is not None else {}
        h.update(headers or {})
        data = None if body is None else dumps(body)
        r = self.http.request(method, url, data=data, headers=h, timeout=self.timeout)
        if r.status_code not in ok:
            try:
                issues = outcome_messages(loads(r))
            except ValueError:
                issues = [r.text[:300]]
            raise FhirError(r.status_code, issues)
        return r

    def _search(self, query):
        """Yields every resource a search returns, following the server's 'next' links. It asks
        for fresh results: HAPI may answer a repeated search from a copy up to a minute old."""
        url = query
        while url:
            bundle = loads(self._send("GET", url, headers={"Cache-Control": "no-cache"}))
            for entry in bundle.get("entry", []):
                if entry.get("search", {}).get("mode", "match") == "match":
                    yield entry["resource"]
            url = next((l["url"] for l in bundle.get("link", []) if l["relation"] == "next"), None)

    # --- before anything: is this the right server? ----------------------------------

    def check_server(self, required_capability):
        """Compares the server's CapabilityStatement with the IG's requirements.

        Returns a list of problems; an empty list means the server says it supports
        everything the clinic app needs."""
        cap = loads(self._send("GET", "metadata"))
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

    # --- UC1: register a patient ------------------------------------------------------

    def register_patient(self, clinic_number, given, family, sex, birth_date, script=None):
        """Creates the patient unless one with this clinic number exists.

        Returns (patient id, True if created). Safe to retry: a conditional create
        cannot make a duplicate."""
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
        # The new or existing patient's id is in the Location header: .../Patient/{id}/_history/{v}
        pid = r.headers["Location"].split("/Patient/")[1].split("/")[0]
        return pid, r.status_code == 201

    # --- checking before sending --------------------------------------------------------

    def validate(self, resource):
        """Asks the server to validate a resource against its IG profile.

        Returns the error messages; an empty list means valid. The server must have
        the IG's profiles (and the packages they build on) loaded."""
        profile = PROFILE[resource["resourceType"]]
        r = self._send("POST", f"{resource['resourceType']}/$validate?profile={profile}", resource,
                       ok=(200, 400, 412, 422))
        return outcome_messages(loads(r))

    def code_in_value_set(self, coding, value_set):
        """Asks the terminology server whether a coding is in a value set.

        The value set is sent with the request, so the terminology server does not need
        to know the IG. Returns (True or False, the server's message)."""
        params = {
            "resourceType": "Parameters",
            "parameter": [
                {"name": "valueSet", "resource": value_set},
                {"name": "coding", "valueCoding": coding},
            ],
        }
        r = self.http.post(f"{self.terminology}/ValueSet/$validate-code", data=dumps(params),
                           headers={"Content-Type": FHIR_JSON}, timeout=self.timeout)
        r.raise_for_status()
        out = {p["name"]: p for p in loads(r).get("parameter", [])}
        return out["result"]["valueBoolean"], out.get("message", {}).get("valueString", "")

    # --- UC2: record a visit ------------------------------------------------------------

    @staticmethod
    def blood_pressure(when, systolic, diastolic, position, performer, subject):
        return {
            "resourceType": "Observation",
            "meta": {"profile": [PROFILE["Observation"]]},
            "status": "final",
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                      "code": "vital-signs"}]}],
            "code": {"coding": [{"system": "http://loinc.org", "code": "85354-9"}]},
            "subject": {"reference": subject},
            "effectiveDateTime": when,
            "performer": [{"reference": performer}],
            "extension": [{"url": POSITION_EXT,
                           "valueCodeableConcept": {"coding": [{"system": POSITIONS, "code": position}]}}],
            "component": [
                {"code": {"coding": [{"system": "http://loinc.org", "code": "8480-6"}]},
                 "valueQuantity": {"value": systolic, "unit": "mmHg",
                                   "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}},
                {"code": {"coding": [{"system": "http://loinc.org", "code": "8462-4"}]},
                 "valueQuantity": {"value": diastolic, "unit": "mmHg",
                                   "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}},
            ],
        }

    def record_visit(self, clinic_number, reading, diagnosis=None):
        """Sends a reading, and a diagnosis if given, in one transaction.

        Both refer to the patient by clinic number (a conditional reference), so the
        app does not need the server's patient id. The transaction succeeds or fails as
        a whole: a visit is never half-recorded. Returns the new resources' ids."""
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
        result = loads(self._send("POST", "", bundle))
        return [e["response"]["location"].split("/_history")[0] for e in result["entry"]]

    # --- correcting a reading safely ----------------------------------------------------

    def read(self, ref):
        """Returns (resource, its version tag for If-Match)."""
        r = self._send("GET", ref)
        return loads(r), r.headers.get("ETag")

    def update(self, resource, etag):
        """Updates a resource only if nobody changed it since it was read (If-Match).

        Raises FhirError if someone else got there first. FHIR says 412 Precondition
        Failed; HAPI answers 409 Conflict, so treat both as "changed since you read it".
        The caller must read the resource again and decide what to do."""
        ref = f"{resource['resourceType']}/{resource['id']}"
        r = self._send("PUT", ref, resource, {"If-Match": etag})
        return r.headers.get("ETag")

    # --- UC3: review readings -----------------------------------------------------------

    def readings(self, patient_id, page_size=50):
        """A patient's blood pressure readings, newest first, as (date, systolic, diastolic, position).
        Only readings that stand (final, amended, corrected): one entered in error is left out."""
        query = (f"Observation?patient=Patient/{patient_id}&status={STANDING}"
                 f"&code=http://loinc.org|85354-9&_sort=-date&_count={page_size}")
        rows = []
        for o in self._search(query):
            values = {c["code"]["coding"][0]["code"]: c["valueQuantity"]["value"] for c in o["component"]}
            position = next((e["valueCodeableConcept"]["coding"][0]["code"]
                             for e in o.get("extension", []) if e["url"] == POSITION_EXT), None)
            rows.append((o["effectiveDateTime"][:10], values["8480-6"], values["8462-4"], position))
        return rows

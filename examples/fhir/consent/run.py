"""The FHIR guide's Part 30: consent to share, and the provenance of data.

    python3 consent/run.py [FHIR base URL, default http://localhost:8080/fhir]

Records a patient's consent to share her record with the district hospital for treatment,
decides requests against it (who asks, why, for what), audits an emergency access, then
records who created and corrected a reading with Provenance. Exits non-zero if a check fails.
It removes what an earlier run left first.
"""
import datetime
import pathlib
import sys
import time
import uuid

import requests

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from consent import decide, filter_resources  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
ORG_ID = "https://healthdataguides.com/ig/clinic/sid/organization"
STAFF = "https://healthdataguides.com/ig/clinic/sid/staff"
JSON = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"}
FRESH = {"Accept": "application/fhir+json", "Cache-Control": "no-cache"}
SCT, LOINC = "http://snomed.info/sct", "http://loinc.org"
V3_ACTCODE = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
V3_REASON = "http://terminology.hl7.org/CodeSystem/v3-ActReason"
TODAY = datetime.date.today()
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
failures = 0


def step(title):
    print(f"\n== {title}")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def get(path):
    r = requests.get(f"{BASE}/{path}", headers=FRESH, timeout=60)
    r.raise_for_status()
    return r.json()


def search(path):
    return [e["resource"] for e in get(path).get("entry", [])]


def post(resource):
    r = requests.post(f"{BASE}/{resource['resourceType']}", json=resource, headers=JSON, timeout=60)
    r.raise_for_status()
    return r.json()


def ensure(resource, identifier):
    r = requests.post(f"{BASE}/{resource['resourceType']}", json=resource,
                      headers={**JSON, "If-None-Exist": f"identifier={identifier}"}, timeout=60)
    r.raise_for_status()
    if r.content:
        return r.json()
    return get("/".join(r.headers["Location"].split("/_history")[0].split("/")[-2:]))


def wait_for_server():
    for _ in range(72):
        try:
            if requests.get(f"{BASE}/metadata", timeout=10).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    sys.exit(f"no FHIR server at {BASE}")


def remove_earlier_run():
    removed = 0
    who = f"{CLINIC_NUMBER}|CN-000511"
    for p in search(f"Patient?identifier={who}&_elements=id"):
        ref = f"Patient/{p['id']}"
        # Provenance points at the readings, not the patient: find it through them.
        for obs in search(f"Observation?subject={ref}&_count=200&_elements=id"):
            for r in search(f"Provenance?target=Observation/{obs['id']}&_elements=id"):
                requests.delete(f"{BASE}/Provenance/{r['id']}", timeout=60).raise_for_status()
                removed += 1
        for query in (f"AuditEvent?patient={ref}", f"Observation?subject={ref}",
                      f"Condition?subject={ref}", f"MedicationStatement?subject={ref}", f"Consent?patient={ref}"):
            for r in search(f"{query}&_count=200&_elements=id"):
                requests.delete(f"{BASE}/{r['resourceType']}/{r['id']}", timeout=60).raise_for_status()
                removed += 1
        requests.delete(f"{BASE}/{ref}", timeout=60).raise_for_status()
        removed += 1
    return removed


def organization(code, name):
    return ensure({"resourceType": "Organization", "identifier": [{"system": ORG_ID, "value": code}], "name": name},
                  f"{ORG_ID}|{code}")


def record(pid):
    """The patient's record at the clinic. The depression diagnosis carries a security label
    (PSY: psychiatric information), which the consent below treats specially."""
    ref = f"Patient/{pid}"
    active = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]}
    mmhg = {"unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}
    return [post(r) for r in [
        {"resourceType": "Condition", "subject": {"reference": ref}, "clinicalStatus": active,
         "code": {"coding": [{"system": SCT, "code": "59621000", "display": "Essential hypertension"}]}},
        {"resourceType": "Condition", "subject": {"reference": ref}, "clinicalStatus": active,
         "meta": {"security": [{"system": V3_ACTCODE, "code": "PSY"}]},
         "code": {"coding": [{"system": SCT, "code": "35489007", "display": "Depressive disorder"}]}},
        {"resourceType": "MedicationStatement", "status": "active", "subject": {"reference": ref},
         "medicationCodeableConcept": {"coding": [{"system": "http://www.whocc.no/atc", "code": "C08CA01", "display": "amlodipine"}]}},
        {"resourceType": "Observation", "status": "final", "subject": {"reference": ref}, "effectiveDateTime": NOW,
         "code": {"coding": [{"system": LOINC, "code": "85354-9"}], "text": "Blood pressure"},
         "component": [{"code": {"coding": [{"system": LOINC, "code": "8480-6"}]}, "valueQuantity": {"value": 146, **mmhg}},
                       {"code": {"coding": [{"system": LOINC, "code": "8462-4"}]}, "valueQuantity": {"value": 90, **mmhg}}]},
    ]]


def consent_resource(pid, clinic, hospital):
    """Opt-in (nothing is shared unless she agreed): permit the district hospital to access the
    record for treatment, for one year; but never the psychiatric information."""
    return {
        "resourceType": "Consent",
        "status": "active",
        "scope": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/consentscope", "code": "patient-privacy"}]},
        "category": [{"coding": [{"system": LOINC, "code": "59284-0", "display": "Consent Document"}]}],
        "patient": {"reference": f"Patient/{pid}"},
        "dateTime": NOW,
        "performer": [{"reference": f"Patient/{pid}"}],
        "organization": [{"reference": f"Organization/{clinic['id']}"}],
        "policyRule": {"coding": [{"system": V3_ACTCODE, "code": "OPTIN"}]},
        "provision": {
            "type": "permit",
            "period": {"start": TODAY.isoformat(), "end": (TODAY + datetime.timedelta(days=365)).isoformat()},
            "actor": [{"role": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "IRCP"}]},
                       "reference": {"reference": f"Organization/{hospital['id']}"}}],
            "action": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/consentaction", "code": "access"}]}],
            "purpose": [{"system": V3_REASON, "code": "TREAT"}],
            "provision": [{"type": "deny", "securityLabel": [{"system": V3_ACTCODE, "code": "PSY"}]}],
        },
    }


def names(items):
    return ", ".join(sorted((r.get("code") or r.get("medicationCodeableConcept"))["coding"][0].get("display")
                            or r["code"].get("text") for r, _ in items))


def main():
    wait_for_server()
    step("Setup: remove what an earlier run left; the patient, her record and the organizations")
    print(f"     {remove_earlier_run()} resources removed")
    clinic = organization("RIVERSIDE", "Riverside Clinic")
    hospital = organization("NORTHBROOK-DH", "Northbrook District Hospital")
    university = organization("NORTHBROOK-UNI", "Northbrook University hypertension study")
    southfield = organization("SOUTHFIELD-GH", "Southfield General Hospital")
    nurse = ensure({"resourceType": "Practitioner", "identifier": [{"system": STAFF, "value": "S-017"}],
                    "name": [{"given": ["Moni"], "family": "Das"}]}, f"{STAFF}|S-017")
    patient = post({"resourceType": "Patient", "identifier": [{"system": CLINIC_NUMBER, "value": "CN-000511"}],
                    "name": [{"given": ["Nasima"], "family": "Begum"}], "gender": "female", "birthDate": "1975-07-21"})
    pid = patient["id"]
    resources = record(pid)
    print(f"     Patient/{pid} Nasima Begum, with {len(resources)} resources; one is labelled PSY")

    step("Record her consent")
    stored = post(consent_resource(pid, clinic, hospital))
    check("the Consent is stored", stored["resourceType"] == "Consent", f"Consent/{stored['id']}")
    consents = search(f"Consent?patient=Patient/{pid}&status=active")
    check("it is found as her active privacy consent", len(consents) == 1)
    hosp, uni = f"Organization/{hospital['id']}", f"Organization/{university['id']}"
    other = f"Organization/{southfield['id']}"

    step("Decide: the district hospital asks for her record, for treatment")
    request = {"actor": hosp, "purpose": "TREAT", "action": "access", "when": TODAY.isoformat()}
    shared, withheld = filter_resources(consents, request, resources)
    check("shared: the hypertension, the medicine and the blood pressure", len(shared) == 3, names(shared))
    check("withheld: the psychiatric diagnosis (the nested deny)", len(withheld) == 1 and
          withheld[0][0]["code"]["coding"][0]["code"] == "35489007", f"{names(withheld)}: {withheld[0][1]}")

    step("Decide: requests the consent does not cover")
    for label, req in [
        ("the same hospital, for research", {**request, "purpose": "HRESCH"}),
        ("the university, for treatment", {**request, "actor": uni}),
        ("the hospital, after the consent's year", {**request, "when": (TODAY + datetime.timedelta(days=400)).isoformat()}),
    ]:
        verdict, reason = decide(consents, {**req, "resource": resources[0]})
        check(f"{label}: deny", verdict == "deny", reason)

    step("Decide: what enforcement code must not get wrong")
    refusal = {"id": "refusal", "status": "active", "policyRule": {"coding": [{"system": V3_ACTCODE, "code": "OPTIN"}]},
               "provision": {"type": "deny", "actor": [{"reference": {"reference": uni}}]}}
    verdict, reason = decide([refusal], {**request, "resource": resources[0]})
    check("a consent that only refuses the university does not open the record to others", verdict == "deny", reason)
    research = {"id": "research", "status": "active", "dateTime": NOW,
                "policyRule": {"coding": [{"system": V3_ACTCODE, "code": "OPTIN"}]},
                "provision": {"type": "permit", "actor": [{"reference": {"reference": uni}}],
                              "purpose": [{"system": V3_REASON, "code": "HRESCH"}]}}
    both = consents + [research]
    hospital_says = decide(both, {**request, "resource": resources[0]})
    uni_says = decide(both, {**request, "actor": uni, "purpose": "HRESCH", "resource": resources[0]})
    check("a newer consent for research adds to the older one; it does not replace it",
          (hospital_says[0], uni_says[0]) == ("permit", "permit"), f"hospital: {hospital_says[1]}; university: {uni_says[1]}")
    opt_out = dict(refusal, policyRule={"coding": [{"system": V3_ACTCODE, "code": "OPTOUT"}]})
    verdict, reason = decide([opt_out], {**request, "resource": resources[0]})
    check("the same refusal under an opt-out policy shares with the hospital", verdict == "permit", reason)
    unknown = dict(refusal, policyRule={"coding": [{"system": "https://example.org/policy", "code": "local"}]})
    verdict, reason = decide([unknown], {**request, "resource": resources[0]})
    check("under a policy the code does not know, it denies", verdict == "deny", reason)

    step("Break the glass: an emergency, at a hospital the consent does not name")
    emergency = {**request, "actor": other, "purpose": "ETREAT", "role": "emergency-clinician"}
    verdict, reason = decide(consents, {**emergency, "resource": resources[0]})
    check("emergency treatment by an emergency clinician is permitted", verdict == "permit", reason)
    verdict, reason = decide(consents, {**emergency, "role": "receptionist", "resource": resources[0]})
    check("anyone else claiming an emergency is refused", verdict == "deny", reason)
    verdict, reason = decide(consents, {**emergency, "resource": resources[1]})
    check("an emergency does not open the psychiatric diagnosis", verdict == "deny", reason)
    audit = post({
        "resourceType": "AuditEvent",
        "type": {"system": "http://dicom.nema.org/resources/ontology/DCM", "code": "110110", "display": "Patient Record"},
        "action": "R", "recorded": NOW, "outcome": "0",
        "purposeOfEvent": [{"coding": [{"system": V3_REASON, "code": "ETREAT"}]}],
        "agent": [{"who": {"reference": other}, "requestor": True}],
        "source": {"observer": {"reference": f"Organization/{clinic['id']}"}},
        "entity": [{"what": {"reference": f"Patient/{pid}"}}],
    })
    check("and the access is recorded in an AuditEvent", len(search(f"AuditEvent?patient=Patient/{pid}")) == 1,
          f"AuditEvent/{audit['id']}")

    step("She withdraws her consent")
    withdrawn = dict(stored, status="inactive")
    r = requests.put(f"{BASE}/Consent/{stored['id']}", json=withdrawn, headers=JSON, timeout=60)
    check("the Consent is updated to inactive", r.status_code == 200)
    consents = search(f"Consent?patient=Patient/{pid}&status=active")
    verdict, reason = decide(consents, {**request, "resource": resources[0]})
    check("the hospital's treatment request is now denied", verdict == "deny", reason)
    history = get(f"Consent/{stored['id']}/_history")
    check("the server keeps both versions of the Consent", history["total"] == 2)

    step("Provenance: who recorded a new reading, on whose behalf, from what")
    obs_url, prov_url = f"urn:uuid:{uuid.uuid4()}", f"urn:uuid:{uuid.uuid4()}"
    reading = dict(resources[3], effectiveDateTime=NOW)
    reading.pop("id"), reading.pop("meta")
    provenance = {
        "resourceType": "Provenance", "target": [{"reference": obs_url}], "recorded": NOW,
        "activity": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation", "code": "CREATE"}]},
        "agent": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "author"}]},
                   "who": {"reference": f"Practitioner/{nurse['id']}"},
                   "onBehalfOf": {"reference": f"Organization/{clinic['id']}"}}],
        "entity": [{"role": "source", "what": {"display": "Paper vital signs chart, follow-up clinic"}}],
    }
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": [
        {"fullUrl": obs_url, "resource": reading, "request": {"method": "POST", "url": "Observation"}},
        {"fullUrl": prov_url, "resource": provenance, "request": {"method": "POST", "url": "Provenance"}}]}
    r = requests.post(BASE, json=bundle, headers=JSON, timeout=60)
    check("the reading and its Provenance are stored together", r.status_code == 200)
    obs_id = r.json()["entry"][0]["response"]["location"].split("/")[1]
    found = search(f"Observation?_id={obs_id}&_revinclude=Provenance:target")
    prov = [x for x in found if x["resourceType"] == "Provenance"]
    check("_revinclude finds the Provenance that points at the reading", len(prov) == 1,
          f"author {prov[0]['agent'][0]['who']['reference']} on behalf of {prov[0]['agent'][0]['onBehalfOf']['reference']}" if prov else "")

    step("Provenance: a correction")
    current = get(f"Observation/{obs_id}")
    current["status"] = "amended"
    current["component"][0]["valueQuantity"]["value"] = 164
    r = requests.put(f"{BASE}/Observation/{obs_id}", json=current, headers={**JSON, "If-Match": f'W/"{current["meta"]["versionId"]}"'}, timeout=60)
    check("the reading is corrected (a new version)", r.status_code == 200, r.headers.get("ETag", ""))
    version = r.json()["meta"]["versionId"]
    post({"resourceType": "Provenance", "target": [{"reference": f"Observation/{obs_id}/_history/{version}"}], "recorded": NOW,
          "activity": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation", "code": "UPDATE"}]},
          "reason": [{"text": "Systolic value mistyped as 146; the chart says 164"}],
          "agent": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "author"}]},
                     "who": {"reference": f"Practitioner/{nurse['id']}"}, "onBehalfOf": {"reference": f"Organization/{clinic['id']}"}}],
          "entity": [{"role": "revision", "what": {"reference": f"Observation/{obs_id}/_history/{int(version) - 1}"}}]})
    trail = search(f"Provenance?target=Observation/{obs_id}&_sort=recorded")
    check("two Provenance records: created, then corrected", [p["activity"]["coding"][0]["code"] for p in trail] == ["CREATE", "UPDATE"],
          "; ".join(f"{p['activity']['coding'][0]['code']} -> {p['target'][0]['reference']}" for p in trail))
    check("the correction says why", trail[-1]["reason"][0]["text"].startswith("Systolic"), trail[-1]["reason"][0]["text"])
    stored_ref = trail[-1]["target"][0]["reference"]
    check("this server dropped the version from the stored references (HAPI's default)",
          stored_ref == f"Observation/{obs_id}", f"sent Observation/{obs_id}/_history/{version}, stored {stored_ref}")
    versions = get(f"Observation/{obs_id}/_history")["entry"]
    check("the history still has both versions, which the recorded times line up with", len(versions) == 2,
          ", ".join(f"v{v['resource']['meta']['versionId']} {v['resource']['component'][0]['valueQuantity']['value']}"
                    for v in reversed(versions)))

    print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

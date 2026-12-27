"""The FHIR guide's forms part: a follow-up visit at the clinic, through a form.

    python3 forms/run.py [base URL, default http://localhost:8080/fhir]

Stores the hypertension follow-up Questionnaire, fills it in for a patient (pre-filled from
her record), checks it, sends it with the Observations extracted from it, and reads them back.
Each step prints what happened and checks it. Exits non-zero if a check fails. It removes
what an earlier run left first, so it can run again on the same server.
"""
import copy
import datetime
import json
import pathlib
import sys
import time
import uuid
from decimal import Decimal

import requests
import simplejson

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "capstone"))
import forms  # noqa: E402
from clinic_client import ClinicClient  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
STAFF = "https://healthdataguides.com/ig/clinic/sid/staff"
LOINC = "http://loinc.org"
JSON = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"}
FRESH = {"Accept": "application/fhir+json", "Cache-Control": "no-cache"}
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
failures = 0


def dumps(resource):
    """JSON with Decimals written exactly (68.50 stays 68.50); the json module cannot write them."""
    return simplejson.dumps(resource, use_decimal=True)


def step(title):
    print(f"\n== {title}")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def get(path):
    r = requests.get(f"{BASE}/{path}", headers=FRESH, timeout=60)
    r.raise_for_status()
    return r.json(parse_float=Decimal)          # decimals stay exact


def search(path):
    return [e["resource"] for e in get(path).get("entry", [])]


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
    """Observations first (they point at the response), then responses, then the patient."""
    who = f"{CLINIC_NUMBER}|CN-000245"
    removed = 0
    # safety-ok: clean-up must find every reading, whatever its status
    for query in (f"Observation?subject:Patient.identifier={who}",
                  f"QuestionnaireResponse?subject:Patient.identifier={who}",
                  f"Patient?identifier={who}"):
        for r in search(f"{query}&_count=200&_elements=id"):
            requests.delete(f"{BASE}/{r['resourceType']}/{r['id']}", timeout=60).raise_for_status()
            removed += 1
    return removed


def ensure(resource, identifier):
    """Create a resource unless one with this identifier exists (a conditional create)."""
    r = requests.post(f"{BASE}/{resource['resourceType']}", data=dumps(resource),
                      headers={**JSON, "If-None-Exist": f"identifier={identifier}"}, timeout=60)
    r.raise_for_status()
    if r.content:
        return r.json(parse_float=Decimal)
    # When one already exists, HAPI answers 200 with its location and no body.
    return get("/".join(r.headers["Location"].split("/_history")[0].split("/")[-2:]))


def measurement(patient_id, code, display, value, unit, days_ago, status="final"):
    when = (NOW - datetime.timedelta(days=days_ago)).isoformat()
    obs = {"resourceType": "Observation", "status": status,
           "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                     "code": "vital-signs"}]}],
           "code": {"coding": [{"system": LOINC, "code": code, "display": display}]},
           "subject": {"reference": f"Patient/{patient_id}"}, "effectiveDateTime": when,
           "valueQuantity": {"value": value, "unit": unit, "system": "http://unitsofmeasure.org", "code": unit}}
    r = requests.post(f"{BASE}/Observation", data=dumps(obs), headers=JSON, timeout=60)
    r.raise_for_status()
    return r.json()["id"]


def find_latest_for(patient_id):
    """What populate() needs: the newest Observation with a code, taken since a date. Only results
    that stand (final, amended, corrected): a reading entered in error must never fill a form."""
    def find_latest(code, since):
        found = search(f"Observation?subject=Patient/{patient_id}&status=final,amended,corrected"
                       f"&code={LOINC}|{code}&date=ge{since.date().isoformat()}&_sort=-date&_count=1")
        return found[0] if found else None
    return find_latest


def server_validate(response):
    r = requests.post(f"{BASE}/QuestionnaireResponse/$validate", data=dumps(response), headers=JSON, timeout=120)
    issues = r.json().get("issue", [])
    return [i.get("diagnostics", "") for i in issues if i["severity"] in ("error", "fatal")]


def main():
    wait_for_server()
    questionnaire = json.loads((HERE / "questionnaire.json").read_text(), parse_float=Decimal)

    step("Setup: remove what an earlier run left, and store the form")
    print(f"     {remove_earlier_run()} resources removed")
    r = requests.put(f"{BASE}/Questionnaire/{questionnaire['id']}", data=dumps(questionnaire), headers=JSON, timeout=60)
    check("the Questionnaire is stored", r.status_code in (200, 201), f"Questionnaire/{questionnaire['id']}")
    found = search(f"Questionnaire?url={questionnaire['url']}&version={questionnaire['version']}")
    check("it can be found by its canonical URL and version", len(found) == 1)

    step("Setup: the patient, the nurse and what the record already holds")
    patient = ensure({"resourceType": "Patient",
                      "identifier": [{"system": CLINIC_NUMBER, "value": "CN-000245"}],
                      "name": [{"given": ["Laila"], "family": "Rahman"}],
                      "gender": "female", "birthDate": "1971-08-03"}, f"{CLINIC_NUMBER}|CN-000245")
    nurse = ensure({"resourceType": "Practitioner", "identifier": [{"system": STAFF, "value": "S-017"}],
                    "name": [{"given": ["Moni"], "family": "Das"}]}, f"{STAFF}|S-017")
    pid = patient["id"]
    measurement(pid, "29463-7", "Body weight", Decimal("70.0"), "kg", 150)
    measurement(pid, "29463-7", "Body weight", Decimal("68.5"), "kg", 40)
    measurement(pid, "29463-7", "Body weight", Decimal("86.5"), "kg", 10, status="entered-in-error")
    height_id = measurement(pid, "8302-2", "Body height", 158, "cm", 240)
    print(f"     Patient/{pid} Laila Rahman; weights 150 and 40 days ago, height 240 days ago;")
    print("     and a weight 10 days ago that was entered in error")

    step("Populate: open the form with what the record already says")
    response, prefilled = forms.populate(questionnaire, patient, find_latest_for(pid), now=NOW)
    check("name from the patient record (initialExpression)", forms.answer(response, "patient.name") == "Laila Rahman")
    check("date of birth from the patient record", forms.answer(response, "patient.birthDate") == "1971-08-03")
    check("weight: the newest one within 90 days (observationLinkPeriod), never one entered in error",
          forms.answer(response, "body.weight") == Decimal("68.5"), f"{forms.answer(response, 'body.weight')} kg")
    check("height: within a year, so it is used", forms.answer(response, "body.height") == 158,
          f"{forms.answer(response, 'body.height')} cm, from {prefilled.get('body.height', {}).get('observation')}")
    check("BMI calculated from them (calculatedExpression)", forms.answer(response, "body.bmi") == Decimal("27.4"),
          f"{forms.answer(response, 'body.bmi')}")
    check("position starts as sitting (initialSelected)", forms.answer(response, "bp.position")["code"] == "sitting")
    problems = forms.check(questionnaire, response)
    check("the empty parts are reported", set(problems) == {
        "bp.systolic: required, but not answered", "bp.diastolic: required, but not answered",
        "headache: required, but not answered", "adherence: required, but not answered"}, "; ".join(problems))

    step("The nurse fills in the form")
    q = {i["linkId"]: i for i in forms.walk(questionnaire["item"])}
    forms.set_answer(response, q["bp.systolic"], 148)
    forms.set_answer(response, q["bp.diastolic"], 92)
    forms.set_answer(response, q["body.weight"], Decimal("68.0"))          # she weighs the patient again
    forms.recalculate(questionnaire, response)
    check("BMI follows the new weight", forms.answer(response, "body.bmi") == Decimal("27.2"), f"{forms.answer(response, 'body.bmi')}")
    forms.set_answer(response, q["headache"], True)
    check("the details question appears once headache is yes (enableWhen)",
          forms.enabled(q["headache.details"], response))
    forms.set_answer(response, q["headache.details"], "Mornings, about twice a week, mild")
    forms.set_answer(response, q["adherence"], q["adherence"]["answerOption"][1]["valueCoding"])
    response.update({"status": "completed", "authored": NOW.isoformat(),
                     "author": {"reference": f"Practitioner/{nurse['id']}"}})
    problems = forms.check(questionnaire, response)
    check("the completed form has no problems", not problems, "; ".join(problems))

    step("Checks catch mistakes")
    broken = copy.deepcopy(response)
    forms.set_answer(broken, q["headache"], False)
    check("an answer to a hidden question", forms.check(questionnaire, broken) ==
          ["headache.details: answered, but the question is not shown"], "; ".join(forms.check(questionnaire, broken)))
    broken = copy.deepcopy(response)
    forms.set_answer(broken, q["body.bmi"], Decimal("31.0"))
    check("a calculated answer that was changed by hand", forms.check(questionnaire, broken) ==
          ["body.bmi: 31.0 does not match the calculation (27.2)"], "; ".join(forms.check(questionnaire, broken)))
    broken = copy.deepcopy(response)
    forms.set_answer(broken, q["bp.systolic"], 480)
    check("a value above the maximum", forms.check(questionnaire, broken) ==
          ["bp.systolic: 480 is above the maximum"], "; ".join(forms.check(questionnaire, broken)))

    step("The server checks the response against the form")
    errors = server_validate(response)
    check("the completed response validates on the server", not errors, "; ".join(errors)[:300])
    broken = copy.deepcopy(response)
    forms.find(broken, "adherence")["answer"] = [{"valueCoding": {
        "system": "https://healthdataguides.com/ig/clinic/CodeSystem/medication-adherence", "code": "sometimes"}}]
    errors = server_validate(broken)
    check("an answer that is not an option is refused by the server", bool(errors), (errors or [""])[0][:200])

    step("Extract: Observations from the answers, sent with the response in one transaction")
    response_ref = f"urn:uuid:{uuid.uuid4()}"
    observations = forms.extract(questionnaire, response, prefilled, response_ref)
    codes = sorted(o["code"]["coding"][0]["code"] for o in observations)
    check("weight and BMI are extracted; the unchanged height is not", codes == ["29463-7", "39156-5"], ", ".join(codes))
    bp = ClinicClient.blood_pressure(NOW.isoformat(), forms.answer(response, "bp.systolic"),
                                     forms.answer(response, "bp.diastolic"), forms.answer(response, "bp.position")["code"],
                                     f"Practitioner/{nurse['id']}", f"Patient/{pid}")
    bp["derivedFrom"] = [{"reference": response_ref}]
    entries = [{"fullUrl": response_ref, "resource": response,
                "request": {"method": "POST", "url": "QuestionnaireResponse"}}]
    entries += [{"fullUrl": f"urn:uuid:{uuid.uuid4()}", "resource": o, "request": {"method": "POST", "url": "Observation"}}
                for o in observations + [bp]]
    r = requests.post(BASE, data=dumps({"resourceType": "Bundle", "type": "transaction", "entry": entries}), headers=JSON, timeout=120)
    check("the transaction succeeds", r.status_code == 200, f"HTTP {r.status_code}")
    locations = [e["response"]["location"] for e in r.json()["entry"]]
    qr_id = locations[0].split("/")[1]
    print("     " + "\n     ".join(l.split("/_history")[0] for l in locations))

    step("Read back")
    derived = search(f"Observation?derived-from=QuestionnaireResponse/{qr_id}&status=final,amended,corrected")
    check("three Observations point back to the response (derivedFrom)", len(derived) == 3,
          ", ".join(sorted(o["code"]["coding"][0]["code"] for o in derived)))
    stored = get(f"QuestionnaireResponse/{qr_id}")
    check("the stored response keeps the details text", forms.answer(stored, "headache.details").startswith("Mornings"))
    latest = find_latest_for(pid)("29463-7", NOW - datetime.timedelta(days=1))
    check("the new weight is now the latest", latest and str(latest["valueQuantity"]["value"]) == "68.0")
    heights = search(f"Observation?subject=Patient/{pid}&status=final,amended,corrected&code={LOINC}|8302-2")
    check("there is still one height measurement", len(heights) == 1 and heights[0]["id"] == height_id)

    print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

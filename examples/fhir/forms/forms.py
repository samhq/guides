"""A small implementation of the parts of Structured Data Capture (SDC) the FHIR guide's forms part teaches.

    populate(questionnaire, patient, find_latest)  ->  a QuestionnaireResponse with answers filled in
    recalculate(questionnaire, response)            ->  updates calculated answers (calculatedExpression)
    check(questionnaire, response)                  ->  a list of problems; empty when the form is complete
    extract(questionnaire, response, prefilled)     ->  Observations made from the answers

It handles only the SDC features the example form uses: launchContext, initialExpression,
observationLinkPeriod, variable, calculatedExpression, enableWhen, required, readOnly, minValue,
maxValue and observation-based extraction. Real form engines (see the guide) handle many more.
It uses fhirpathpy to evaluate FHIRPath.
"""
import copy
import datetime
from decimal import Decimal

from fhirpathpy import evaluate
from fhirpathpy.models import models

SDC = "http://hl7.org/fhir/uv/sdc/StructureDefinition/"
CORE = "http://hl7.org/fhir/StructureDefinition/"
R4 = models["r4"]

# The value[x] each item type uses, in a QuestionnaireResponse answer.
VALUE = {"boolean": "valueBoolean", "decimal": "valueDecimal", "integer": "valueInteger",
         "date": "valueDate", "dateTime": "valueDateTime", "string": "valueString",
         "text": "valueString", "choice": "valueCoding", "quantity": "valueQuantity"}


# --- small helpers -------------------------------------------------------------------------

def ext(element, url):
    """The first extension on an element with this URL, or None."""
    return next((e for e in element.get("extension", []) if e["url"] == url), None)


def walk(items):
    """Every item, depth first, at any level."""
    for item in items:
        yield item
        yield from walk(item.get("item", []))


def find(response, link_id):
    """The response item with this linkId, or None."""
    return next((i for i in walk(response.get("item", [])) if i["linkId"] == link_id), None)


def answer(response, link_id):
    """The value of the first answer to an item, or None."""
    item = find(response, link_id)
    if not item or not item.get("answer"):
        return None
    return next(v for k, v in item["answer"][0].items() if k.startswith("value"))


def set_answer(response, q_item, value):
    """Sets (or, with None, clears) the answer to an item. A response saved by another renderer
    may leave out items it has no answer for; an answer to one of those is added at the top
    level, which is enough for find() and answer(), which look through the whole tree."""
    item = find(response, q_item["linkId"])
    if item is None:
        if value is None:
            return
        item = {"linkId": q_item["linkId"], "text": q_item.get("text")}
        response.setdefault("item", []).append(item)
    if value is None:
        item.pop("answer", None)
    else:
        item["answer"] = [{VALUE[q_item["type"]]: value}]


def fhirpath(resource, expression, variables):
    """The first result, or None. Numbers stay Decimals, so 72.50 stays 72.50: send them with a
    Decimal-aware encoder such as simplejson.dumps(..., use_decimal=True), never as floats."""
    result = evaluate(resource, expression, variables, model=R4)
    return result[0] if result else None


def skeleton(items):
    """Response items mirroring the questionnaire's items, without answers."""
    out = []
    for item in items:
        r = {"linkId": item["linkId"], "text": item.get("text")}
        if item.get("item"):
            r["item"] = skeleton(item["item"])
        out.append(r)
    return out


# --- population ----------------------------------------------------------------------------

def period_start(duration, now):
    days = {"d": 1, "wk": 7, "mo": 30, "a": 365}[duration["code"]] * duration["value"]
    return now - datetime.timedelta(days=days)


def populate(questionnaire, patient, find_latest, now=None):
    """Makes a QuestionnaireResponse for a patient, with what the record already says filled in.

    find_latest(code, since) must return the patient's most recent Observation with that
    LOINC code taken on or after `since`, or None.

    Returns the response and a dict of the answers taken from existing Observations
    (linkId -> {"value": ..., "observation": "Observation/id"}). extract() uses it to avoid
    copying an old measurement into a new Observation.
    """
    now = now or datetime.datetime.now(datetime.timezone.utc)
    response = {
        "resourceType": "QuestionnaireResponse",
        "questionnaire": f"{questionnaire['url']}|{questionnaire['version']}",
        "status": "in-progress",
        "subject": {"reference": f"Patient/{patient['id']}"},
        "item": skeleton(questionnaire["item"]),
    }
    variables = {"patient": patient}   # the launch context: the form's %patient
    prefilled = {}
    for item in walk(questionnaire["item"]):
        initial = ext(item, SDC + "sdc-questionnaire-initialExpression")
        link = ext(item, SDC + "sdc-questionnaire-observationLinkPeriod")
        if initial:
            set_answer(response, item, fhirpath(patient, initial["valueExpression"]["expression"], variables))
        elif link and item.get("code"):
            obs = find_latest(item["code"][0]["code"], period_start(link["valueDuration"], now))
            if obs and "valueQuantity" in obs:
                value = obs["valueQuantity"]["value"]
                set_answer(response, item, value)
                prefilled[item["linkId"]] = {"value": value, "observation": f"Observation/{obs['id']}"}
        elif any(o.get("initialSelected") for o in item.get("answerOption", [])):
            set_answer(response, item, next(o["valueCoding"] for o in item["answerOption"] if o.get("initialSelected")))
    recalculate(questionnaire, response)
    return response, prefilled


# --- calculation ---------------------------------------------------------------------------

def recalculate(questionnaire, response):
    """Works out every calculated answer again from the current answers, as a form does
    each time an answer changes. Variables are in scope for the item that declares them
    and the items below it."""
    def visit(items, variables):
        for item in items:
            scope = dict(variables)
            for v in item.get("extension", []):
                if v["url"] == CORE + "variable":
                    e = v["valueExpression"]
                    scope[e["name"]] = fhirpath(response, e["expression"], scope)
            calc = ext(item, SDC + "sdc-questionnaire-calculatedExpression")
            if calc:
                try:
                    value = fhirpath(response, calc["valueExpression"]["expression"], scope)
                except Exception:   # a missing answer makes the arithmetic fail: no value yet
                    value = None
                set_answer(response, item, value)
            visit(item.get("item", []), scope)
    visit(questionnaire["item"], {"resource": response})
    return response


# --- checking ------------------------------------------------------------------------------

def enabled(item, response):
    """Whether an item is shown, by its enableWhen conditions (any one is enough, the default)."""
    conditions = item.get("enableWhen", [])
    if not conditions:
        return True
    results = []
    for c in conditions:
        value = answer(response, c["question"])
        expected = next(v for k, v in c.items() if k.startswith("answer"))
        if c["operator"] == "exists":
            results.append((value is not None) == expected)
        elif c["operator"] == "=":
            results.append(value == expected)
        elif c["operator"] == "!=":
            results.append(value != expected)
        else:
            raise ValueError(f"operator {c['operator']} not supported here")
    return all(results) if item.get("enableBehavior") == "all" else any(results)


def check(questionnaire, response):
    """Returns a list of problems. An empty list means the form is complete and consistent."""
    problems = []
    expected = recalculate(questionnaire, copy.deepcopy(response))
    for item in walk(questionnaire["item"]):
        if item["type"] == "group":
            continue
        link_id, value = item["linkId"], answer(response, item["linkId"])
        shown = enabled(item, response)
        if not shown:
            if value is not None:
                problems.append(f"{link_id}: answered, but the question is not shown")
            continue
        if item.get("required") and value is None:
            problems.append(f"{link_id}: required, but not answered")
            continue
        if value is None:
            continue
        r_item = find(response, link_id)
        if VALUE[item["type"]] not in r_item["answer"][0]:
            problems.append(f"{link_id}: the answer should be a {VALUE[item['type']]}")
            continue
        low, high = ext(item, CORE + "minValue"), ext(item, CORE + "maxValue")
        if low and value < next(v for k, v in low.items() if k.startswith("value")):
            problems.append(f"{link_id}: {value} is below the minimum")
        if high and value > next(v for k, v in high.items() if k.startswith("value")):
            problems.append(f"{link_id}: {value} is above the maximum")
        if item["type"] == "choice":
            allowed = {(o["valueCoding"]["system"], o["valueCoding"]["code"]) for o in item["answerOption"]}
            if (value.get("system"), value.get("code")) not in allowed:
                problems.append(f"{link_id}: {value.get('code')} is not one of the options")
        if ext(item, SDC + "sdc-questionnaire-calculatedExpression"):
            if value != answer(expected, link_id):
                problems.append(f"{link_id}: {value} does not match the calculation ({answer(expected, link_id)})")
    return problems


# --- extraction ----------------------------------------------------------------------------

def extract(questionnaire, response, prefilled=None, response_ref="urn:uuid:response"):
    """Observation-based extraction: one Observation for each answered item marked
    observationExtract, coded with the item's code. Answers that are unchanged copies of an
    existing Observation (from populate) are skipped: re-recording them would make an old
    measurement look new."""
    prefilled = prefilled or {}
    observations = []
    for item in walk(questionnaire["item"]):
        flag = ext(item, SDC + "sdc-questionnaire-observationExtract")
        value = answer(response, item["linkId"])
        if not (flag and flag["valueBoolean"]) or value is None:
            continue
        if item["linkId"] in prefilled and prefilled[item["linkId"]]["value"] == value:
            continue
        unit = ext(item, CORE + "questionnaire-unit")["valueCoding"]
        observations.append({
            "resourceType": "Observation",
            "status": "final",
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                      "code": "vital-signs"}]}],
            "code": {"coding": item["code"]},
            "subject": response["subject"],
            "effectiveDateTime": response["authored"],
            "valueQuantity": {"value": value, "unit": unit["display"],
                              "system": unit["system"], "code": unit["code"]},
            "derivedFrom": [{"reference": response_ref}],
        })
    return observations


if __name__ == "__main__":
    # python3 forms/forms.py response.json : checks a QuestionnaireResponse saved from any form
    # renderer (for example the LHC-Forms page in render/) against the example Questionnaire.
    import json
    import pathlib
    import sys

    here = pathlib.Path(__file__).resolve().parent
    q = json.loads((here / "questionnaire.json").read_text(), parse_float=Decimal)
    r = json.loads(pathlib.Path(sys.argv[1]).read_text(), parse_float=Decimal)
    found = check(q, r)
    print("\n".join(found) if found else "no problems")
    sys.exit(1 if found else 0)

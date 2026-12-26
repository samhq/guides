"""The client registry, as the exchange presents it: one person for every set of matched records.

The client registry (HAPI FHIR with MDM) keeps every facility's registration as a "source" Patient
and links each one to a "golden" Patient that stands for the person. Each golden Patient has an
enterprise ID (EUID). Everywhere in the exchange, a person is Patient/<EUID>.

This module answers:
  resolve()  a reference in any form -> the person's EUID (used before every clinical write or read)
  person()   Patient/<EUID>, with every facility's identifier for that person
  pix()      IHE PIXm: "what are this patient's identifiers elsewhere?"   (ITI-83)
  pdq()      IHE PDQm: "find patients by name, birth date and so on"     (ITI-78)
  match()    IHE PDQm: "who might this be?", scored                       (ITI-119)
"""
from __future__ import annotations

import copy
import re
from datetime import date

from common import CR, EUID, GOLDEN_TAG, HIM, LOCAL_SYSTEM, NATIONAL_ID, ORG_SYSTEM
from consent import ORG_OF_CLIENT
from exchange import Exchange, Problem

NOT_GOLDEN = {"_tag:not": GOLDEN_TAG}
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def entries(bundle: dict) -> list[dict]:
    return [e["resource"] for e in bundle.get("entry", [])]


def links(ex: Exchange, **params) -> list[dict]:
    """MDM links, from HAPI's $mdm-query-links operation, as plain dictionaries."""
    r = ex.call("Client registry: MDM links", "GET", f"{CR}/$mdm-query-links", params={"_count": 100, **params})
    r.raise_for_status()
    found = []
    for p in r.json().get("parameter", []):
        if p["name"] == "link":
            found.append({part["name"]: next((v for k, v in part.items() if k.startswith("value")), None) for part in p["part"]})
    return found


def source_by_identifier(ex: Exchange, system: str, value: str) -> dict | None:
    """The registration with this identifier. For a facility's own numbering, only a record that
    facility registered (managingOrganization) counts: feed.tidy refuses other facilities' numbers,
    and this check does not rely on that alone."""
    r = ex.call("Client registry: find the facility's record", "GET", f"{CR}/Patient",
                params={"identifier": f"{system}|{value}", **NOT_GOLDEN})
    r.raise_for_status()
    found = entries(r.json())
    owner = next((ORG_OF_CLIENT[c] for c, s in LOCAL_SYSTEM.items() if s == system and c in ORG_OF_CLIENT), None)
    if owner is not None:
        found = [p for p in found
                 if (p.get("managingOrganization") or {}).get("identifier") == {"system": ORG_SYSTEM, "value": owner}]
    return found[0] if found else None


def golden_for_source(ex: Exchange, source_id: str) -> dict | None:
    """The golden Patient a facility's record is linked to as a MATCH, if there is one yet."""
    matched = links(ex, resourceId=f"Patient/{source_id}", matchResult="MATCH")
    if not matched:
        return None
    r = ex.call("Client registry: read the golden record", "GET", f"{CR}/{matched[0]['goldenResourceId']}")
    r.raise_for_status()
    return r.json()


def golden_by_euid(ex: Exchange, euid: str) -> dict | None:
    r = ex.call("Client registry: find the person", "GET", f"{CR}/Patient",
                params={"identifier": f"{EUID}|{euid}", "_tag": GOLDEN_TAG})
    r.raise_for_status()
    found = entries(r.json())
    return found[0] if found else None


def euid_of(golden: dict) -> str:
    """The person's EUID. After a steward merges two golden records, HAPI copies the merged one's
    EUID onto the survivor, after its own: the first EUID is the one to use, the others are old."""
    return next(i["value"] for i in golden.get("identifier", []) if i.get("system") == EUID)


def old_euids(golden: dict) -> list[str]:
    return [i["value"] for i in golden.get("identifier", []) if i.get("system") == EUID][1:]


def euids_of(ex: Exchange, euid: str) -> tuple[str, ...]:
    """Every EUID of the person who has (or had) this EUID: the surviving one first, then the ones
    merged into it. The shared record keeps records written before a merge under the old EUID, so
    a search, or a consent decision, about the person must cover all of them."""
    golden = golden_by_euid(ex, euid)
    if golden is None:
        return (euid,)
    found = [euid_of(golden)] + old_euids(golden)
    return tuple(found if euid in found else found + [euid])


def members(ex: Exchange, golden_id: str) -> list[dict]:
    """Every facility record linked to this golden record as a MATCH."""
    ids = [link["sourceResourceId"].split("/")[1]
           for link in links(ex, goldenResourceId=f"Patient/{golden_id}", matchResult="MATCH")]
    if not ids:
        return []
    r = ex.call("Client registry: read the linked records", "GET", f"{CR}/Patient",
                params={"_id": ",".join(ids), "_count": 100})
    r.raise_for_status()
    return entries(r.json())


def person(ex: Exchange, golden: dict) -> dict:
    """The golden record as the exchange shows it: id = EUID, with all the person's identifiers."""
    shown = copy.deepcopy(golden)
    euid = euid_of(golden)
    shown["id"] = euid
    shown.pop("meta", None)
    identifiers = [{"use": "official", "system": EUID, "value": euid}]
    identifiers += [{"use": "old", "system": EUID, "value": e} for e in old_euids(golden)]
    seen = set()
    for record in members(ex, golden["id"]):
        for ident in record.get("identifier", []):
            key = (ident.get("system"), ident.get("value"))
            if key not in seen:
                seen.add(key)
                identifiers.append({k: v for k, v in ident.items() if k in ("use", "system", "value")})
    shown["identifier"] = identifiers
    return shown


def resolve(ex: Exchange, reference: dict | str) -> str:
    """Turn any way of naming a patient into the person's EUID.

    Accepts {"reference": "Patient/<EUID>"}, {"identifier": {"system": ..., "value": ...}},
    or a conditional reference "Patient?identifier=<system>|<value>".
    """
    if isinstance(reference, str):
        reference = {"reference": reference}
    ref = reference.get("reference", "")
    identifier = reference.get("identifier")
    if ref.startswith("Patient?identifier="):
        system, _, value = ref.split("=", 1)[1].partition("|")
        identifier = {"system": system, "value": value}
    if identifier:
        if identifier.get("system") == EUID:
            return resolve(ex, f"Patient/{identifier['value']}")
        if identifier.get("system") == NATIONAL_ID:
            return by_national_id(ex, identifier.get("value", ""))
        source = source_by_identifier(ex, identifier.get("system", ""), identifier.get("value", ""))
        if source is None:
            raise Problem(422, f"No patient is registered with {identifier.get('system')}|{identifier.get('value')}. "
                               "Register the patient first (POST /fhir/Patient).", code="not-found")
        golden = golden_for_source(ex, source["id"])
        if golden is None:
            raise Problem(409, f"Patient {identifier.get('value')} may be the same person as another patient, "
                               "and a data steward has not decided yet. Try again once the client registry has "
                               "linked the record.", code="conflict")
        return euid_of(golden)
    match = re.fullmatch(r"(?:.*/)?Patient/([^/]+)", ref)
    if match and UUID.match(match.group(1)):
        golden = golden_by_euid(ex, match.group(1))
        if golden is None:
            raise Problem(422, f"There is no person {match.group(1)} in the client registry.", code="not-found")
        # An EUID from before a merge finds the surviving person: use that person's EUID, so the
        # shared record keeps everything under one id.
        return euid_of(golden)
    raise Problem(422, f"Cannot tell which patient {ref or reference} is. Use Patient/<EUID> or an identifier.",
                  code="invalid")


def by_national_id(ex: Exchange, value: str) -> str:
    """The person a national ID names. No facility owns that numbering, and any facility may put it on
    a registration, so it counts only if every record carrying it belongs to one person."""
    r = ex.call("Client registry: records with this national ID", "GET", f"{CR}/Patient",
                params={"identifier": f"{NATIONAL_ID}|{value}", **NOT_GOLDEN, "_count": 20})
    r.raise_for_status()
    if any(link.get("relation") == "next" for link in r.json().get("link", [])):
        raise Problem(409, f"More than 20 records carry national ID {value}; the exchange cannot tell whose it is.",
                      code="conflict")
    people = set()
    for source in entries(r.json()):
        golden = golden_for_source(ex, source["id"])
        if golden is None:
            raise Problem(409, f"A record with national ID {value} waits for a data steward.", code="conflict")
        people.add(euid_of(golden))
    if len(people) != 1:
        raise Problem(422 if not people else 409, f"National ID {value} names {len(people)} people in the client registry; "
                      "name the patient by a facility's number or the EUID.", code="not-found" if not people else "conflict")
    return people.pop()


def read(ex: Exchange, euid: str) -> tuple[int, dict, dict]:
    golden = golden_by_euid(ex, euid)
    if golden is None:
        raise Problem(404, f"There is no person {euid} in the client registry.", code="not-found")
    return 200, person(ex, golden), {}


def pix(ex: Exchange, params: dict) -> tuple[int, dict, dict]:
    """PIXm Query (ITI-83): the identifiers a patient has in other systems."""
    source_identifier = params.get("sourceIdentifier", "")
    system, _, value = source_identifier.partition("|")
    if not system or not value:
        raise Problem(400, "sourceIdentifier must be system|value.", code="required")
    known = set(LOCAL_SYSTEM.values()) | {NATIONAL_ID, EUID}
    if system not in known:     # ITI-83's error cases: 400, 404 and 403
        raise Problem(400, "sourceIdentifier Assigning Authority not found", code="code-invalid")
    targets = params.get("targetSystem", [])
    targets = targets if isinstance(targets, list) else [targets]
    if any(t not in known for t in targets):
        raise Problem(403, "targetSystem not found", code="code-invalid")
    try:
        euid = resolve(ex, {"identifier": {"system": system, "value": value}})
    except Problem as p:
        if p.status == 409:     # registered, not linked to a person yet: no cross-references to give
            return 200, {"resourceType": "Parameters"}, {}
        raise Problem(404, "sourceIdentifier Patient Identifier not found", code="not-found") from p
    shown = person(ex, golden_by_euid(ex, euid))
    answer = [{"name": "targetIdentifier", "valueIdentifier": i} for i in shown["identifier"]
              if (i["system"], i["value"]) != (system, value) and (not targets or i["system"] in targets)]
    answer.append({"name": "targetId", "valueReference": {"reference": f"Patient/{euid}"}})
    return 200, {"resourceType": "Parameters", "parameter": answer}, {}


# The PDQm search parameters the exchange passes, each once, in these forms: no comma (FHIR's "or"),
# no prefixes or modifiers, no blank or padded values, so a search cannot widen itself. A name is a
# whole name of 3 to 64 characters, with no space at either end and no control characters (and no
# _ or %, kept out anyway), and the client registry is asked for it exactly (family:exact): HAPI's
# plain string search matches the start of a name, so "N" would find every Nasrin and Nur.
NAME = r"[^\s|,%&=*_][^|,%&=*_\x00-\x1f\x7f]{1,62}[^\s|,%&=*_]"
PHONE = r"\+?[0-9][0-9\- ]{4,18}[0-9]"          # starts and ends with a digit: never blank
ID_PART = r"[^|,\s]{1,200}"
STRING_PARAMS = {"family", "given", "name", "address-city"}
PDQ_PARAMS = {
    "identifier": rf"{ID_PART}\|{ID_PART}",
    "family": NAME, "given": NAME, "name": NAME,
    "birthdate": r"\d{4}-\d{2}-\d{2}",           # and a real date (valid_date)
    "gender": r"male|female|other|unknown",
    "telecom": PHONE, "phone": PHONE,
    "address-city": NAME,
    "_count": r"[1-9]|1[0-9]|20",
}
NAMES = {"family", "given", "name"}
PERSONAL = {"birthdate", "telecom", "phone"}
GENDERS = {"male", "female", "other", "unknown"}


def valid_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def check_pdq(params: dict) -> None:
    """A PDQm search must be narrow enough to look for one person, not list people: an identifier; or
    a given and a family name; or one name (given, family or name) with the birth date or the phone.
    `name` matches any part of a name, so it cannot be combined with given or family. Sex and village
    only narrow such a search further. This bounds what one request returns (20 people at most); it
    cannot stop a facility searching for one person after another, which the transaction log shows."""
    for key, value in params.items():
        form = PDQ_PARAMS.get(key)
        if form is None:
            raise Problem(400, f"The exchange does not pass the search parameter {key} on Patient. It passes: "
                               f"{', '.join(sorted(PDQ_PARAMS))}.", code="not-supported")
        if not isinstance(value, str) or not re.fullmatch(form, value) or (key == "birthdate" and not valid_date(value)):
            raise Problem(400, f"The exchange passes {key} once, in the form the guide uses.", code="not-supported")
    keys = set(params)
    if "name" in keys and keys & {"given", "family"}:
        raise Problem(400, "name matches any part of a name, so it cannot be combined with given or family.",
                      code="not-supported")
    narrow = ("identifier" in keys or {"given", "family"} <= keys or (len(keys & NAMES) == 1 and keys & PERSONAL))
    if not narrow:
        raise Problem(400, "A patient search must be narrow enough to look for one person: an identifier, a given and "
                           "a family name, or one name with the birth date or the phone. Demographics are shared, "
                           "but not as a list.", code="not-supported")


def pdq(ex: Exchange, params: dict) -> tuple[int, dict, dict]:
    """PDQm Query (ITI-78): search every facility's version of the patient, answer with people."""
    from feed import phone_e164   # feed imports this module: import here, not at the top
    check_pdq(params)
    if params.get("identifier", "").startswith(EUID + "|"):
        golden = golden_by_euid(ex, params["identifier"].split("|", 1)[1])
        people = [golden] if golden else []
    else:
        # Phones are kept in +880 form (feed.py), so the search asks in that form too.
        asked = {k: phone_e164(v) if k in ("phone", "telecom") else v for k, v in params.items()}
        exact = {f"{k}:exact" if k in STRING_PARAMS else k: v for k, v in asked.items()}
        r = ex.call("Client registry: search facility records", "GET", f"{CR}/Patient",
                    params={**exact, **NOT_GOLDEN, "_count": params.get("_count", 20)})
        if 400 <= r.status_code < 500:
            raise Problem(400, "The client registry could not run that search.", code="not-supported")
        r.raise_for_status()
        phone = asked.get("phone") or asked.get("telecom")
        people, seen = [], set()
        for source in entries(r.json()):
            # A parameter the registry ignored must never widen the answer: keep only records with the phone.
            if phone and phone not in {t.get("value") for t in source.get("telecom", [])}:
                continue
            golden = golden_for_source(ex, source["id"])
            if golden and golden["id"] not in seen:
                seen.add(golden["id"])
                people.append(golden)
    found = [person(ex, g) for g in people]
    return 200, {"resourceType": "Bundle", "type": "searchset", "total": len(found),
                 "entry": [{"fullUrl": f"{HIM}/fhir/Patient/{p['id']}", "resource": p, "search": {"mode": "match"}} for p in found]}, {}


def match_patient(patient) -> dict:
    """The Patient $match sends to the client registry, built from the request, not copied: one name
    (a family name and up to two given names), the birth date, the sex, one address (its city), up to
    two phones and up to two identifiers. MDM compares every value with every value, so a Patient with
    twenty given names or every village would match a crowd; anything that does not fit is refused."""
    from feed import for_matching, phone_e164
    def refuse(text: str):
        raise Problem(400, f"$match takes one person's details: {text}", code="not-supported")
    if not isinstance(patient, dict) or patient.get("resourceType") != "Patient":
        raise Problem(400, "The 'resource' parameter must be a Patient.", code="invalid")
    extra = set(patient) - {"resourceType", "name", "birthDate", "gender", "address", "telecom", "identifier"}
    if extra:
        refuse(f"not {', '.join(sorted(extra))}.")
    def items(key, most):
        value = patient.get(key, [])
        if not isinstance(value, list) or len(value) > most or not all(isinstance(v, dict) for v in value):
            refuse(f"at most {most} {key}.")
        return value
    built = {"resourceType": "Patient"}
    names = items("name", 1)
    if names:
        name = names[0]
        if set(name) - {"use", "family", "given"}:
            refuse("a name has only family and given.")
        given = name.get("given", [])
        if not isinstance(given, list) or len(given) > 2 or not all(isinstance(g, str) and re.fullmatch(NAME, g) for g in given):
            refuse("up to two given names, each a whole name.")
        if "family" in name and not (isinstance(name["family"], str) and re.fullmatch(NAME, name["family"])):
            refuse("one family name, a whole name.")
        kept = {k: name[k] for k in ("family", "given") if k in name}
        built["name"] = [kept, for_matching(kept)]
    if "birthDate" in patient:
        if not (isinstance(patient["birthDate"], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", patient["birthDate"])
                and valid_date(patient["birthDate"])):
            refuse("a birth date as YYYY-MM-DD.")
        built["birthDate"] = patient["birthDate"]
    if "gender" in patient:
        if patient["gender"] not in GENDERS:
            refuse("a sex from the FHIR list.")
        built["gender"] = patient["gender"]
    addresses = items("address", 1)
    if addresses:
        city = addresses[0].get("city")
        if set(addresses[0]) - {"use", "city"} or not (isinstance(city, str) and re.fullmatch(NAME, city)):
            refuse("one address, with its city only.")
        built["address"] = [{"city": city}]
    phones = items("telecom", 2)
    for t in phones:
        if t.get("system") != "phone" or set(t) - {"system", "value", "use"} or not re.fullmatch(PHONE, str(t.get("value", ""))):
            refuse("up to two phone numbers.")
    if phones:
        built["telecom"] = [{"system": "phone", "value": phone_e164(t["value"])} for t in phones]
    ids = items("identifier", 2)
    for i in ids:
        if set(i) - {"system", "value", "use"} or not (re.fullmatch(ID_PART, str(i.get("system", "")))
                                                      and re.fullmatch(ID_PART, str(i.get("value", "")))):
            refuse("up to two identifiers, each with a system and a value.")
    if ids:
        built["identifier"] = [{"system": i["system"], "value": i["value"]} for i in ids]
    return built


def match(ex: Exchange, body: dict) -> tuple[int, dict, dict]:
    """PDQm Patient Demographics Match (ITI-119): score a patient's details against everyone, and
    answer with people, best first. The registration desk's question before it creates a record.

    HAPI's $mdm-match scores the details with the client registry's own MDM rules. Those rules
    match on the copy of the name made for matching, and on phone numbers in +880 form (feed.py), so
    the details get the same treatment."""
    if body.get("resourceType") != "Parameters" or not isinstance(body.get("parameter"), list):
        raise Problem(400, "Send a Parameters resource with a 'resource' parameter (ITI-119).", code="invalid")
    names = [p.get("name") if isinstance(p, dict) else None for p in body["parameter"]]
    if len(names) != len(set(names)) or set(names) - {"resource", "count", "onlyCertainMatches"}:
        raise Problem(400, "$match takes resource, count and onlyCertainMatches, each once.", code="not-supported")
    params = dict(zip(names, body["parameter"]))
    patient = match_patient(params.get("resource", {}).get("resource"))
    count = params.get("count", {}).get("valueInteger", 10)
    if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= 10:
        raise Problem(400, "count must be a whole number from 1 to 10: $match finds a person, it does not list people.",
                      code="not-supported")
    only_certain = params.get("onlyCertainMatches", {}).get("valueBoolean", False) is True
    r = ex.call("Client registry: score the details against every record", "POST", f"{CR}/$mdm-match",
                json={"resourceType": "Parameters", "parameter": [
                    {"name": "resource", "resource": patient}, {"name": "resourceType", "valueString": "Patient"}]})
    if 400 <= r.status_code < 500:
        raise Problem(400, "The client registry could not score those details.", code="not-supported")
    r.raise_for_status()
    best: dict[str, tuple[float, str, dict]] = {}
    for entry in r.json().get("entry", []):
        record, search = entry["resource"], entry.get("search", {})
        grade = next((e["valueCode"] for e in search.get("extension", [])
                      if e["url"] == "http://hl7.org/fhir/StructureDefinition/match-grade"), "possible")
        golden_tag = GOLDEN_TAG.split("|")[1]
        golden = record if any(t.get("code") == golden_tag for t in record.get("meta", {}).get("tag", [])) \
            else golden_for_source(ex, record["id"])
        if golden is None or (only_certain and grade != "certain"):
            continue
        score = search.get("score", 0)
        if golden["id"] not in best or score > best[golden["id"]][0]:
            best[golden["id"]] = (score, grade, golden)
    ranked = sorted(best.values(), key=lambda b: (-b[0], euid_of(b[2])))[:count]
    found = [(score, grade, person(ex, golden)) for score, grade, golden in ranked]
    return 200, {"resourceType": "Bundle", "type": "searchset", "total": len(found), "entry": [
        {"fullUrl": f"{HIM}/fhir/Patient/{p['id']}", "resource": p,
         "search": {"mode": "match", "score": score, "extension": [
             {"url": "http://hl7.org/fhir/StructureDefinition/match-grade", "valueCode": grade}]}}
        for score, grade, p in found]}, {}

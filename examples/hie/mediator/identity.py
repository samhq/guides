"""The client registry, as the exchange presents it: one person for every set of matched records.

The client registry (HAPI FHIR with MDM) keeps every facility's registration as a "source" Patient
and links each one to a "golden" Patient that stands for the person. Each golden Patient has an
enterprise ID (EUID). Everywhere in the exchange, a person is Patient/<EUID>.

This module answers:
  resolve()  a reference in any form -> the person's EUID (used before every clinical write or read)
  person()   Patient/<EUID>, with every facility's identifier for that person
  pix()      IHE PIXm: "what are this patient's identifiers elsewhere?"   (ITI-83)
  pdq()      IHE PDQm: "find patients by name, birth date and so on"     (ITI-78)
"""
from __future__ import annotations

import copy
import re

from common import CR, EUID, GOLDEN_TAG, HIM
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
    r = ex.call("Client registry: find the facility's record", "GET", f"{CR}/Patient",
                params={"identifier": f"{system}|{value}", **NOT_GOLDEN})
    r.raise_for_status()
    found = entries(r.json())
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
    return next(i["value"] for i in golden.get("identifier", []) if i.get("system") == EUID)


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
        if golden_by_euid(ex, match.group(1)) is None:
            raise Problem(422, f"There is no person {match.group(1)} in the client registry.", code="not-found")
        return match.group(1)
    raise Problem(422, f"Cannot tell which patient {ref or reference} is. Use Patient/<EUID> or an identifier.",
                  code="invalid")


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
    euid = resolve(ex, {"identifier": {"system": system, "value": value}})
    shown = person(ex, golden_by_euid(ex, euid))
    targets = params.get("targetSystem", [])
    targets = targets if isinstance(targets, list) else [targets]
    answer = [{"name": "targetIdentifier", "valueIdentifier": i} for i in shown["identifier"]
              if (i["system"], i["value"]) != (system, value) and (not targets or i["system"] in targets)]
    answer.append({"name": "targetId", "valueReference": {"reference": f"Patient/{euid}"}})
    return 200, {"resourceType": "Parameters", "parameter": answer}, {}


PDQ_PARAMS = {"family", "given", "name", "birthdate", "gender", "identifier", "telecom", "phone", "address-city", "_count"}


def pdq(ex: Exchange, params: dict) -> tuple[int, dict, dict]:
    """PDQm Query (ITI-78): search every facility's version of the patient, answer with people."""
    unknown = set(params) - PDQ_PARAMS
    if unknown:
        raise Problem(400, f"Unsupported search parameter(s): {', '.join(sorted(unknown))}", code="not-supported")
    if params.get("identifier", "").startswith(EUID + "|"):
        golden = golden_by_euid(ex, params["identifier"].split("|", 1)[1])
        people = [golden] if golden else []
    else:
        r = ex.call("Client registry: search facility records", "GET", f"{CR}/Patient",
                    params={**params, **NOT_GOLDEN, "_count": params.get("_count", 50)})
        r.raise_for_status()
        people, seen = [], set()
        for source in entries(r.json()):
            golden = golden_for_source(ex, source["id"])
            if golden and golden["id"] not in seen:
                seen.add(golden["id"])
                people.append(golden)
    found = [person(ex, g) for g in people]
    return 200, {"resourceType": "Bundle", "type": "searchset", "total": len(found),
                 "entry": [{"fullUrl": f"{HIM}/fhir/Patient/{p['id']}", "resource": p, "search": {"mode": "match"}} for p in found]}, {}

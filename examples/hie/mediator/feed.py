"""Patient registrations from facilities: checked, tidied, then sent to the client registry.

A facility registers a patient with POST /fhir/Patient through the exchange. Before the record
reaches the client registry, the mediator:
  - checks the record carries the facility's own patient number (a facility can only register
    patients under its own numbers);
  - moves honorifics such as "Md." out of the given names, where they would make every
    "Md." look like every other "Md." to the matching rules;
  - writes phone numbers one way (+880...);
  - records which facility sent the record, from OpenHIM's client ID, not from the record itself.
Then it creates or updates the facility's record with a conditional update, so sending the same
registration twice changes nothing, and waits briefly for the client registry to link it. With
"Prefer: return=minimal" it answers as soon as the record is stored, for loading many at once.
"""
from __future__ import annotations

import copy
import re
import time

from common import CR, HIM, LOCAL_SYSTEM, ORG_SYSTEM
from exchange import Exchange, Problem
from identity import euid_of, golden_for_source, person

HONORIFICS = {"md", "md.", "mohammad", "mohammed", "muhammad", "mohd", "mohd.", "mst", "mst.", "mosammat"}
FACILITY = {"riverside-clinic": ("RIVERSIDE", "Riverside Clinic"),
            "northbrook-dh": ("NORTHBROOK-DH", "Northbrook District Hospital"),
            "southfield-gh": ("SOUTHFIELD-GH", "Southfield General Hospital")}


def phone_e164(number: str) -> str:
    digits = re.sub(r"\D", "", number)
    if digits.startswith("880"):
        digits = digits[3:]
    if digits.startswith("0"):
        digits = digits[1:]
    return f"+880{digits}" if len(digits) == 10 else number


def tidy(patient: dict, client_id: str) -> tuple[dict, dict]:
    """The record as the client registry should keep it, and the facility's own identifier."""
    if client_id not in FACILITY:
        raise Problem(403, f"{client_id} is not a facility and cannot register patients.", code="forbidden")
    if patient.get("resourceType") != "Patient":
        raise Problem(400, "Send a Patient resource.", code="invalid")
    own_system = LOCAL_SYSTEM[client_id]
    own = [i for i in patient.get("identifier", []) if i.get("system") == own_system and i.get("value")]
    if len(own) != 1:
        raise Problem(422, f"A registration from {client_id} needs exactly one identifier in {own_system}.",
                      code="required")
    clean = copy.deepcopy(patient)
    clean.pop("id", None)
    clean.pop("meta", None)
    for name in clean.get("name", []):
        given = name.get("given", [])
        prefixes = [g for g in given if g.lower() in HONORIFICS]
        if prefixes:
            name["given"] = [g for g in given if g.lower() not in HONORIFICS]
            name["prefix"] = name.get("prefix", []) + prefixes
    for telecom in clean.get("telecom", []):
        if telecom.get("system") == "phone":
            telecom["value"] = phone_e164(telecom["value"])
    code, display = FACILITY[client_id]
    clean["managingOrganization"] = {"identifier": {"system": ORG_SYSTEM, "value": code}, "display": display}
    return clean, own[0]


def register(ex: Exchange, patient: dict, wait: bool = True) -> tuple[int, dict, dict]:
    clean, own = tidy(patient, ex.client_id)
    ex.properties["registered"] = f"{own['system']}|{own['value']}"
    r = ex.call("Client registry: create or update the facility's record", "PUT", f"{CR}/Patient",
                params={"identifier": f"{own['system']}|{own['value']}"}, json=clean)
    if r.status_code >= 400:
        raise Problem(r.status_code, f"The client registry refused the record: {r.text[:500]}")
    source = r.json()
    status = r.status_code                      # 201 for a new record, 200 for an update
    if not wait:                                # "Prefer: return=minimal": stored, linking still to come
        return status, "", {}

    # MDM links records in the background, usually within a second or two.
    for attempt in range(1, 31):
        golden = golden_for_source(ex, source["id"])
        ex.properties["link checks"] = str(attempt)
        if golden:
            euid = euid_of(golden)
            ex.properties["euid"] = euid
            return status, person(ex, golden), {"Location": f"{HIM}/fhir/Patient/{euid}"}
        ex.orchestrations.pop()                 # keep the log short: only the check that found the link
        time.sleep(0.5)
    ex.properties["identity"] = "under review"
    outcome = {"resourceType": "OperationOutcome", "issue": [{
        "severity": "warning", "code": "conflict",
        "diagnostics": "Registered. The client registry thinks this may be the same person as an existing patient; "
                       "a data steward will decide. Until then, clinical records for this patient are refused."}]}
    return 202, outcome, {}

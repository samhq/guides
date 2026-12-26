"""Patient registrations from facilities: checked, given a matching form, then sent to the client registry.

A facility registers a patient with IHE PIXm's Patient Identity Feed (ITI-104): a conditional
update, PUT /fhir/Patient?identifier=<its system>|<its number>, through the exchange. (The
exchange also accepts POST /fhir/Patient, for systems that cannot send a conditional update, and
treats it the same way.) Before the record reaches the client registry, the mediator:
  - checks the record carries the facility's own patient number, and that a PUT names that same
    number (a facility can only register patients under its own numbers), and that it carries no
    identifier but that number and the national ID;
  - keeps the name exactly as the facility sent it, and adds a second copy for matching, with
    name prefixes such as "Md." moved out of the given names: "Md." is part of many legal names,
    but to the matching rules it would make every "Md." look like every other "Md.";
  - writes phone numbers one way (+880...);
  - records which facility sent the record, from OpenHIM's client ID, not from the record itself.
Then it creates or updates the facility's record with a conditional update, so sending the same
registration twice changes nothing, and waits briefly for the client registry to link it. With
"Prefer: return=minimal" it answers as soon as the record is stored, for loading many at once.

ITI-104 can also merge two records (a link of type replaced-by) and delete one; this mediator
does neither. Part 9 of the HIE guide says what it leaves out.
"""
from __future__ import annotations

import copy
import re
import time

from common import CR, HIM, LOCAL_SYSTEM, MATCHING_NAME, NATIONAL_ID, ORG_SYSTEM
from exchange import Exchange, Problem
from identity import euid_of, golden_for_source, person

NAME_PREFIXES = {"md", "md.", "mohammad", "mohammed", "muhammad", "mohd", "mohd.", "mst", "mst.", "mosammat"}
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


def for_matching(name: dict) -> dict:
    """A copy of a name for the matching rules: prefixes moved out of the given names. If the
    prefixes are all the given names there are (a man named only Mohammad), they stay."""
    given = name.get("given", [])
    kept = [g for g in given if g.lower() not in NAME_PREFIXES]
    copy_ = {"extension": [{"url": MATCHING_NAME, "valueBoolean": True}]}
    if name.get("family"):
        copy_["family"] = name["family"]
    copy_["given"] = kept or given
    prefixes = [g for g in given if g not in copy_["given"]]
    if name.get("prefix") or prefixes:
        copy_["prefix"] = name.get("prefix", []) + prefixes
    return copy_


def tidy(patient: dict, client_id: str, put_identifier: str | None = None) -> tuple[dict, dict]:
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
    if put_identifier is not None and put_identifier != f"{own[0]['system']}|{own[0]['value']}":
        raise Problem(422, f"The PUT names {put_identifier}, but the record's own identifier is "
                           f"{own[0]['system']}|{own[0]['value']}.", code="invalid")
    # Only the facility's own number and the national ID: another facility's number on this record
    # could make that facility's patient resolve to this one (identity.source_by_identifier).
    others = sorted({str(i.get("system")) for i in patient.get("identifier", [])} - {own_system, NATIONAL_ID})
    if others:
        raise Problem(422, f"A registration from {client_id} may carry only its own number and the national ID, "
                           f"not identifiers in {', '.join(others)}.", code="invalid")
    clean = copy.deepcopy(patient)
    clean.pop("id", None)
    clean.pop("meta", None)
    sent = [n for n in clean.get("name", []) if not any(e.get("url") == MATCHING_NAME for e in n.get("extension", []))]
    clean["name"] = sent + [for_matching(n) for n in sent[:1]]   # as sent, then one copy for matching
    for telecom in clean.get("telecom", []):
        if telecom.get("system") == "phone":
            telecom["value"] = phone_e164(telecom["value"])
    code, display = FACILITY[client_id]
    clean["managingOrganization"] = {"identifier": {"system": ORG_SYSTEM, "value": code}, "display": display}
    return clean, own[0]


def register(ex: Exchange, patient: dict, wait: bool = True, put_identifier: str | None = None) -> tuple[int, dict, dict]:
    clean, own = tidy(patient, ex.client_id, put_identifier)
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

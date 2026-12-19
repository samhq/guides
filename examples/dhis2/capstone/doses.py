"""First measles doses (MCV1) from FHIR records, one row per dose.

The same logic as MeaslesDosesDHIS2.cql, written in plain Python.
A dose counts if it is completed, not subpotent, a measles-containing vaccine,
dose number 1, and given in the period. Each row says where it was given, the
session type (fixed or outreach) and the age group at the dose (<1y or >1y).

Usage: python3 doses.py [START END]     dates as YYYY-MM-DD, END exclusive
"""
import calendar
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
ORG_UNIT_CODE = "https://example.org/dhis2/orgunit-code"
ACT_CODE = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
SESSION_BY_CLASS = {"AMB": "FIXED", "FLD": "OUTREACH"}


def load_value_set(url):
    sets = json.loads((HERE / "valuesets.json").read_text())
    return {(c["system"], c["code"]) for c in sets[url][""]}


MEASLES = load_value_set("https://example.org/fhir/ValueSet/measles-containing-vaccines")


def recorded_date(text):
    """The calendar date of a FHIR date or dateTime, as written in the record.

    A timestamp keeps its own offset, so "2026-11-30T23:30:00+06:00" is 30 November.
    A partial date ("2026-11") has no day and returns None: it cannot be placed.
    """
    try:
        return date.fromisoformat(text[:10]) if len(text) >= 10 else None
    except ValueError:
        return None


def months_between(born, on):
    """Whole calendar months from born to on, as the CQL engine counts them.

    A month is complete once the day of the month is reached. When the birth day
    does not exist in the later month (born on the 31st, or on 29 February), the
    last day of that month completes it.
    """
    months = (on.year - born.year) * 12 + (on.month - born.month)
    last_day = calendar.monthrange(on.year, on.month)[1]
    if on.day < born.day and on.day != last_day:
        months -= 1
    return months


def by_reference(resources, reference):
    """Find the resource a relative reference such as 'Encounter/abc' points at."""
    if not reference:
        return None
    rtype, _, rid = reference.rpartition("/")
    return next((r for r in resources if r["resourceType"] == rtype.split("/")[-1] and r["id"] == rid), None)


def dose_number(protocol):
    if "doseNumberPositiveInt" in protocol:
        return protocol["doseNumberPositiveInt"]
    try:
        return int(protocol.get("doseNumberString", ""))
    except ValueError:
        return None


def is_mcv1_in_period(imm, start, end):
    """start and end are dates; the period runs from start up to, not including, end."""
    codes = {(c.get("system"), c.get("code")) for c in imm.get("vaccineCode", {}).get("coding", [])}
    given_on = recorded_date(imm.get("occurrenceDateTime", ""))
    return (
        imm.get("status") == "completed"
        and imm.get("isSubpotent") is not True
        and bool(codes & MEASLES)
        and any(dose_number(p) == 1 for p in imm.get("protocolApplied", []))
        and given_on is not None
        and start <= given_on < end
    )


def dose_rows(bundles, start, end):
    rows = []
    for bundle in bundles:
        resources = [e["resource"] for e in bundle.get("entry", [])]
        patient = next(r for r in resources if r["resourceType"] == "Patient")
        for imm in (r for r in resources if r["resourceType"] == "Immunization"):
            if not is_mcv1_in_period(imm, start, end):
                continue
            location = by_reference(resources, imm.get("location", {}).get("reference"))
            facility = next((i["value"] for i in (location or {}).get("identifier", [])
                             if i.get("system") == ORG_UNIT_CODE), None)
            encounter = by_reference(resources, imm.get("encounter", {}).get("reference"))
            klass = (encounter or {}).get("class", {})
            session = SESSION_BY_CLASS.get(klass.get("code")) if klass.get("system") == ACT_CODE else None
            months = age_group = None
            born = recorded_date(patient.get("birthDate", ""))
            if born:  # a missing or partial birth date leaves the age unknown
                months = months_between(born, recorded_date(imm["occurrenceDateTime"]))
                age_group = "<1y" if months < 12 else ">1y"
            rows.append({"immunization": imm["id"], "facility": facility, "session": session,
                         "ageInMonths": months, "ageGroup": age_group})
    return sorted(rows, key=lambda r: r["immunization"])


def period_bounds(start, end):
    return date.fromisoformat(start), date.fromisoformat(end)


if __name__ == "__main__":
    start, end = (sys.argv[1:3] if len(sys.argv) >= 3 else ["2026-11-01", "2026-12-01"])
    bundles = json.loads((HERE / "fhir" / "records.json").read_text())
    print(json.dumps(dose_rows(bundles, *period_bounds(start, end)), indent=2))

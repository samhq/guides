"""The consent evaluator's negative tests: Consents it cannot fully evaluate (HIE guide, Part 16).

    python3 consent_tests.py

No servers needed: it calls mediator/consent.py directly, with made-up records and Consents. Most
lines are a case where an evaluator that guessed would show a record it should not; a few check
that the evaluator still shows what it should.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "mediator")]

import consent  # noqa: E402
from common import EUID, ORG_SYSTEM  # noqa: E402
from exchange import Exchange, Problem  # noqa: E402
from privacy import consent as nasrins_consent  # noqa: E402

ACT = consent.ACT_CODE
PSY = [{"system": ACT, "code": "PSY"}]
# What names_of() found in the facility registry: one literal reference, and the facility codes.
NAMES = {"Organization/12": "RIVERSIDE"} | {f"{ORG_SYSTEM}|{code}": code for code in ("RIVERSIDE", "NORTHBROOK-DH", "SOUTHFIELD-GH")}
failures = 0


def expect(name: str, ok: bool) -> None:
    global failures
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}")


def record(label: str | None = None, source: str = "NORTHBROOK-DH") -> dict:
    meta = {"tag": [{"system": consent.SOURCE_TAG, "code": source}]}
    if label:
        meta["security"] = [{"system": ACT, "code": label}]
    return {"resourceType": "Condition", "subject": {"reference": "Patient/1"}, "meta": meta}


def org(code: str) -> dict:
    return {"identifier": {"system": ORG_SYSTEM, "value": code}}


def to(kind: str, who: dict, role: str = "IRCP", **more) -> dict:
    """A nested provision for one actor."""
    return {"type": kind, "actor": [{"role": {"coding": [{"system": consent.IRCP[0], "code": role}]}, "reference": who}], **more}


def privacy(*inner: dict, **changes) -> dict:
    """An active patient-privacy Consent: permit, with these exceptions."""
    c = {"resourceType": "Consent", "status": "active",
         "scope": {"coding": [{"system": consent.PRIVACY[0], "code": "patient-privacy"}]},
         "policyRule": {"coding": [{"system": ACT, "code": "OPTIN"}]},
         "provision": {"type": "permit", "provision": list(inner)}}
    return {**c, **changes}


def sees(resource: dict, c: dict, facility: str) -> bool:
    return consent.decide(resource, c, facility, True, NAMES)


def main() -> None:
    psy, plain = record("PSY"), record()
    print("still shown, as before")
    nasrin = nasrins_consent("active")
    expect("Nasrin's consent (privacy.py): Riverside sees her PSY record, Southfield sees nothing",
           sees(psy, nasrin, "RIVERSIDE") and not sees(plain, nasrin, "SOUTHFIELD-GH"))
    literal = privacy(to("permit", {"reference": "Organization/12"}, securityLabel=PSY))
    expect("a permit naming Riverside by a literal reference (Organization/12) opens PSY to Riverside",
           sees(psy, literal, "RIVERSIDE"))
    expect("a permit within its period applies", sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY,
                                                                       period={"start": "2026-01-01"})), "SOUTHFIELD-GH"))
    expect("a deny whose period ended in 2020 no longer applies",
           sees(plain, privacy(to("deny", org("SOUTHFIELD-GH"), period={"end": "2020-12-31"})), "SOUTHFIELD-GH"))
    expect("a facility sees what it wrote itself, whatever the Consent",
           sees(record("PSY", source="SOUTHFIELD-GH"), privacy(to("deny", org("SOUTHFIELD-GH"))), "SOUTHFIELD-GH"))

    print("\nactors")
    expect("the permit naming Riverside by a literal reference opens PSY to nobody else",
           not sees(psy, literal, "SOUTHFIELD-GH"))
    unknown = {"reference": "Organization/99"}
    expect("a permit naming an Organization the registry does not know applies to nobody",
           not sees(psy, privacy(to("permit", unknown, securityLabel=PSY)), "SOUTHFIELD-GH"))
    expect("a deny naming an Organization the registry does not know applies to everyone",
           not sees(plain, privacy(to("deny", unknown)), "RIVERSIDE"))
    expect("an actor named by an identifier in another system is not trusted",
           not sees(psy, privacy(to("permit", {"identifier": {"system": "urn:anything", "value": "SOUTHFIELD-GH"}},
                                    securityLabel=PSY)), "SOUTHFIELD-GH"))
    expect("an actor in a role other than information recipient (IRCP) makes a permit unclear",
           not sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"), role="AUT", securityLabel=PSY)), "SOUTHFIELD-GH"))
    odd = to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY)
    odd["actor"][0]["modifierExtension"] = [{"url": "https://example.org/except-weekends", "valueBoolean": True}]
    expect("an actor with a modifier extension makes a permit unclear", not sees(psy, privacy(odd), "SOUTHFIELD-GH"))
    odd = to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY)
    odd["actor"][0]["role"]["coding"].append({"system": consent.IRCP[0], "code": "CST"})
    expect("an actor role with a second coding (IRCP and CST) makes a permit unclear", not sees(psy, privacy(odd), "SOUTHFIELD-GH"))
    expect("an actor whose reference says it is a Practitioner makes a permit unclear",
           not sees(psy, privacy(to("permit", {**org("SOUTHFIELD-GH"), "type": "Practitioner"}, securityLabel=PSY)), "SOUTHFIELD-GH"))
    expect("a deny naming a facility code the registry does not have (SOUTHFIELD_GH) applies to everyone",
           not sees(plain, privacy(to("deny", org("SOUTHFIELD_GH"))), "RIVERSIDE"))
    expect("so does a deny naming a code in the wrong case (southfield-gh)",
           not sees(plain, privacy(to("deny", org("southfield-gh"))), "SOUTHFIELD-GH"))

    print("\nperiods")
    expect("a permit whose period ended in 2020 does not apply",
           not sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY, period={"end": "2020-12-31"})),
                    "SOUTHFIELD-GH"))
    expect("a permit that starts in 2099 does not apply yet",
           not sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY, period={"start": "2099-01-01"})),
                    "SOUTHFIELD-GH"))
    expect("a period it cannot read makes a permit unclear",
           not sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY, period={"end": "next year"})),
                    "SOUTHFIELD-GH"))

    print("\nwhat the evaluator does not read")
    research = [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HRESCH"}]}]
    treat = [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "TREAT"}]

    def top(extra: dict, *inner: dict) -> dict:
        """A Consent whose top permit has something the evaluator cannot read, with exceptions under it."""
        c = privacy(*inner)
        c["provision"].update(extra)
        return c
    expect("an unclear permit at the top (a purpose) still keeps the deny nested under it",
           not sees(plain, top({"purpose": treat}, to("deny", org("SOUTHFIELD-GH"))), "SOUTHFIELD-GH"))
    expect("so does a top permit with a period it cannot read (no time zone)",
           not sees(plain, top({"period": {"start": "2026-01-01T00:00:00"}}, to("deny", org("SOUTHFIELD-GH"))), "SOUTHFIELD-GH"))
    expect("a permit nested under an unclear permit (an action) opens nothing",
           not sees(psy, top({"action": [{"coding": [{"code": "access"}]}]},
                             to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY)), "SOUTHFIELD-GH"))
    expect("a permit limited to research (purpose HRESCH) does not open records for care",
           not sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY, purpose=research)), "SOUTHFIELD-GH"))
    expect("a deny limited to research still applies (deny on doubt)",
           not sees(plain, privacy(to("deny", org("SOUTHFIELD-GH"), purpose=research)), "SOUTHFIELD-GH"))
    scope = {"coding": [{"system": consent.PRIVACY[0], "code": "research"}]}
    expect("a Consent with another scope (research) is not read: the record is withheld",
           not sees(plain, privacy(scope=scope), "RIVERSIDE"))
    optout = {"coding": [{"system": ACT, "code": "OPTOUT"}]}
    expect("a Consent with a policy rule other than OPTIN is not read: the record is withheld",
           not sees(plain, privacy(policyRule=optout), "RIVERSIDE"))
    both_scopes = {"coding": [{"system": consent.PRIVACY[0], "code": "patient-privacy"}, scope["coding"][0]]}
    expect("a scope with a second coding (patient-privacy and research) is not read",
           not sees(plain, privacy(scope=both_scopes), "RIVERSIDE"))
    expect("nor is a policy rule with a second coding (OPTIN and OPTOUT)",
           not sees(plain, privacy(policyRule={"coding": [{"system": ACT, "code": "OPTIN"}, optout["coding"][0]]}), "RIVERSIDE"))
    expect("nor is a Consent with implicit rules (a modifier element)",
           not sees(plain, privacy(implicitRules="https://example.org/rules"), "RIVERSIDE"))
    expect("a provision of an unknown type counts as a deny",
           not sees(plain, privacy({"type": "maybe"}), "RIVERSIDE"))

    print("\nsensitive records and conflicts")
    expect("a permit that does not name PSY does not open a PSY record",
           not sees(psy, privacy(to("permit", org("SOUTHFIELD-GH"))), "SOUTHFIELD-GH"))
    both = [to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY), to("deny", org("SOUTHFIELD-GH"))]
    expect("a permit and a deny side by side, in either order: the deny wins",
           not sees(psy, privacy(*both), "SOUTHFIELD-GH") and not sees(psy, privacy(*reversed(both)), "SOUTHFIELD-GH"))
    deny = privacy(to("deny", org("SOUTHFIELD-GH")))                       # recorded at Riverside
    own = privacy(to("permit", org("SOUTHFIELD-GH"), securityLabel=PSY))   # Southfield's own permit for itself
    shown = lambda r, cs: consent.allowed_by_all(r, cs, "SOUTHFIELD-GH", True, NAMES)  # noqa: E731
    expect("with two active Consents, a record is shown only if both allow it: Southfield's own permit does not undo "
           "Riverside's deny, in either order, and opens PSY to it when it is the only one",
           not any(shown(r, cs) for r in (plain, psy) for cs in ([deny, own], [own, deny])) and shown(psy, [own]))

    print("\nreading the consents")

    class FullPage:      # what the shared record answers when a patient has more Consents than one page holds
        ok, status_code = True, 200

        def json(self):
            return {"resourceType": "Bundle", "entry": [{"resource": privacy()}] * 100,
                    "link": [{"relation": "next", "url": "http://localhost:5001/fhir?_getpages=x"}]}
    reader = Exchange("southfield-gh", "test", {})
    reader.call = lambda *args, **kwargs: FullPage()
    try:
        consent.consents_for(reader, ("1",), {})
        status = 200
    except Problem as p:
        status = p.status
    expect(f"a patient with more Consents than one page holds is refused, not judged on the first page: HTTP {status}",
           status == 502)

    print("\nbreaking the glass")

    class Answer:
        def __init__(self, status: int, body: dict | None = None):
            self.status_code, self.ok, self.body = status, status < 400, body or {}

        def json(self):
            return self.body

        def raise_for_status(self):
            pass
    golden = {"resourceType": "Patient", "id": "1", "identifier": [{"system": EUID, "value": "1"}]}

    def unrecorded(name, method, url, **kwargs):  # the client registry answers; storing the AuditEvent fails
        if method == "POST" and url.endswith("/AuditEvent"):
            return Answer(500)
        return Answer(200, {"resourceType": "Bundle", "entry": [{"resource": golden}]})
    doctor = Exchange("southfield-gh", "test", {})
    doctor.call, doctor.purpose, doctor.patient_scoped, doctor.scoped_euid = unrecorded, "ETREAT", True, "1"
    doctor.user = {"iss": "https://idp.northbrook.example", "sub": "sg-dr-farhan", "extensions": {"ihe_iua": {
        "subject_name": "Dr Farhan Kabir", "subject_role": {"system": "urn:role", "code": "doctor"}}}}
    try:
        consent.enforce(doctor, {"resourceType": "Bundle", "entry": [{"resource": psy}]})
        status = 200
    except Problem as p:
        status = p.status
    expect(f"a doctor breaking the glass sees nothing if the AuditEvent cannot be stored: HTTP {status}", status == 503)

    print("\nclients")
    try:
        consent.enforce(Exchange("kalibari-cc", "test", {}), {"resourceType": "Bundle", "entry": [{"resource": plain}]})
        status = 200
    except Problem as p:
        status = p.status
    expect(f"a client with no facility code is refused, not shown everything: HTTP {status}", status == 403)

    print(f"\n{'every case denied or shown as it should be' if not failures else f'{failures} case(s) wrong'}")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()

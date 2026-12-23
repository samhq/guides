"""Deciding access from FHIR R4 Consent resources (FHIR guide, Part 27).

FHIR records consent; it does not enforce it. Something has to read the Consent and decide,
for each request, whether to share. This is a small version of that decision:

    decide(consents, request)  ->  ("permit" | "deny", reason)
    filter_resources(consents, request, resources)  ->  the resources that may be shared

A request says who is asking (actor), why (purpose), what for (action), when, and about what
resource. The rules follow the R4 Consent model: a consent's base provision has a type
(permit or deny); nested provisions are exceptions to their parent; the most specific provision
that matches the request decides.
"""
import datetime

PURPOSE = "http://terminology.hl7.org/CodeSystem/v3-ActReason"
BREAK_GLASS = "ETREAT"     # emergency treatment: allowed even without consent, but always audited


def _codes(concepts):
    return {(c.get("system"), c.get("code")) for cc in concepts for c in (cc.get("coding", []) if "coding" in cc else [cc])}


def _in_period(period, when):
    if not period:
        return True
    start = period.get("start")
    end = period.get("end")
    return (not start or start <= when) and (not end or when <= end)


def matches(provision, request):
    """Whether every condition a provision states holds for the request. A condition the
    provision does not state matches anything."""
    if not _in_period(provision.get("period"), request["when"]):
        return False
    if provision.get("actor"):
        if request["actor"] not in {a["reference"]["reference"] for a in provision["actor"]}:
            return False
    if provision.get("action"):
        if not ({("http://terminology.hl7.org/CodeSystem/consentaction", request["action"])} & _codes(provision["action"])):
            return False
    if provision.get("purpose"):
        if (PURPOSE, request["purpose"]) not in _codes(provision["purpose"]):
            return False
    resource = request.get("resource")
    if resource is not None:
        if provision.get("class"):
            if resource["resourceType"] not in {c["code"] for c in provision["class"]}:
                return False
        if provision.get("securityLabel"):
            labels = {(s.get("system"), s.get("code")) for s in resource.get("meta", {}).get("security", [])}
            if not labels & _codes(provision["securityLabel"]):
                return False
    return True


def _evaluate(provision, request, depth=0):
    """The decision of the most specific matching provision under this one, or None."""
    if not matches(provision, request):
        return None
    best = (provision["type"], depth)
    for child in provision.get("provision", []):
        child = {"type": "permit" if provision["type"] == "deny" else "deny", **child}
        found = _evaluate(child, request, depth + 1)
        if found and found[1] >= best[1]:
            best = found
    return best


def decide(consents, request):
    """Decides one request. With no active consent the answer is deny (an opt-in policy)."""
    if request["purpose"] == BREAK_GLASS:
        return "permit", "emergency treatment (break the glass): permitted, and must be audited"
    active = [c for c in consents if c["status"] == "active"]
    if not active:
        return "deny", "no active consent"
    for consent in sorted(active, key=lambda c: c.get("dateTime", ""), reverse=True):   # the newest first
        base = consent["provision"]
        if not base.get("period") or _in_period(base["period"], request["when"]):
            found = _evaluate(base, request)
            if found:
                return found[0], f"Consent/{consent.get('id', '?')}, provision at depth {found[1]}"
            return ("deny" if base["type"] == "permit" else "permit"), f"Consent/{consent.get('id', '?')}: outside its terms"
    return "deny", "the consent has expired"


def filter_resources(consents, request, resources):
    """Keeps the resources this request may see; reports what was withheld, and why."""
    shared, withheld = [], []
    for r in resources:
        verdict, reason = decide(consents, {**request, "resource": r})
        (shared if verdict == "permit" else withheld).append((r, reason))
    return shared, withheld


def today():
    return datetime.date.today().isoformat()

"""Deciding access from FHIR R4 Consent resources (FHIR guide, Part 30).

FHIR records consent; it does not enforce it. Something has to read the Consent and decide,
for each request, whether to share. This is a small version of that decision:

    decide(consents, request)  ->  ("permit" | "deny", reason)
    filter_resources(consents, request, resources)  ->  the resources that may be shared

A request says who is asking (actor), in what role, why (purpose), what for (action), when,
and about what resource. The rules follow the R4 Consent model:

- A consent's base provision applies only when all its conditions match the request. Nested
  provisions are exceptions to their parent, and the most specific matching one decides.
- When no provision of a consent matches, its policyRule decides: OPTIN (nothing is shared
  unless the patient agreed) means deny; OPTOUT (shared unless the patient refused) means
  permit. Any other policy, or no consent at all, means deny: the code fails closed.
- With several active consents, an explicit deny in any of them wins, then an explicit permit
  in any of them, then the policies' default. A newer, narrower consent therefore adds to an
  older one instead of silently replacing it.

Break the glass is the organisation's policy, not the patient's consent: here it needs an
emergency role, never opens resources labelled with a code in SEALED, and must be audited.
"""
import datetime

PURPOSE = "http://terminology.hl7.org/CodeSystem/v3-ActReason"
ACTCODE = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
BREAK_GLASS = "ETREAT"                  # emergency treatment
EMERGENCY_ROLES = {"emergency-clinician"}   # who may break the glass: from your staff directory
SEALED = {(ACTCODE, "PSY")}             # labels an emergency does not open, by this policy
DEFAULT = {"OPTIN": "deny", "OPTOUT": "permit"}


def _codes(concepts):
    return {(c.get("system"), c.get("code")) for cc in concepts for c in (cc.get("coding", []) if "coding" in cc else [cc])}


def _labels(resource):
    return {(s.get("system"), s.get("code")) for s in (resource or {}).get("meta", {}).get("security", [])}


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
            if not _labels(resource) & _codes(provision["securityLabel"]):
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


def _policy(consent):
    codes = {c.get("code") for c in consent.get("policyRule", {}).get("coding", [])}
    return next((c for c in codes if c in DEFAULT), None)


def break_the_glass(request):
    if request.get("role") not in EMERGENCY_ROLES:
        return "deny", f"break the glass needs an emergency role, not {request.get('role')!r}"
    if _labels(request.get("resource")) & SEALED:
        return "deny", "emergency access does not open sealed information (PSY)"
    return "permit", "emergency treatment (break the glass): permitted, and must be audited"


def decide(consents, request):
    """Decides one request. With no active consent the answer is deny."""
    if request["purpose"] == BREAK_GLASS:
        return break_the_glass(request)
    active = [c for c in consents if c["status"] == "active"]
    if not active:
        return "deny", "no active consent"
    permits, denies, defaults = [], [], set()
    for consent in active:
        name = f"Consent/{consent.get('id', '?')}"
        found = _evaluate(consent["provision"], request)
        if found:
            (permits if found[0] == "permit" else denies).append(f"{name}, provision at depth {found[1]}")
        else:
            defaults.add(DEFAULT.get(_policy(consent), "deny"))     # an unknown policy fails closed
    if denies:
        return "deny", denies[0]
    if permits:
        return "permit", permits[0]
    if defaults == {"permit"}:
        return "permit", "outside every consent's terms; the policy is opt-out"
    return "deny", "outside the terms of every active consent"


def filter_resources(consents, request, resources):
    """Keeps the resources this request may see; reports what was withheld, and why."""
    shared, withheld = [], []
    for r in resources:
        verdict, reason = decide(consents, {**request, "resource": r})
        (shared if verdict == "permit" else withheld).append((r, reason))
    return shared, withheld


def today():
    return datetime.date.today().isoformat()

"""Set up an integration user that is not a superuser, and watch DHIS2 enforce its limits
(DHIS2 guide, Part 15, "An integration user, not a superuser").

    python3 integration_user.py [base URL]       # default http://localhost:8080; run setup.py first

As admin, it creates a user role with only the data value authorities, a user group, and a user
whose data capture scope is North District. It then logs in as that user, creates a personal
access token, and sends data with the token, step by step:

  1. before any sharing                  -> refused: the user cannot write to the data set
  2. after sharing the data set          -> refused: nor to the category options
  3. after sharing the category options  -> stored, at Riverside Clinic
  4. at Example Country                  -> refused: outside the user's capture scope
  5. at North District                   -> refused: the data set is not assigned there
  6. a data element, in a metadata import -> refused: the role has no metadata authority

The user's password is generated afresh on every run and never printed or saved; the token
lives only in memory and is deleted at the end. Safe to run more than once: it removes the user
it made last time first. Only for a DHIS2 of your own, never a shared server. Needs Python
3.11 or later; standard library only.
"""
import base64
import json
import os
import secrets
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

args = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = (args[0] if args else "http://localhost:8080").rstrip("/")
ADMIN = "Basic " + base64.b64encode(os.environ.get("DHIS2_AUTH", "admin:district").encode()).decode()
USERNAME = "hdg-integration"
ROLE, GROUP, USER = "HdgRoleInt1", "HdgGrpInt01", "HdgUserInt1"   # fixed UIDs, so reruns find them
PERIOD = "202610"
failures = 0

if urllib.parse.urlparse(BASE).hostname in ("play.dhis2.org", "play.im.dhis2.org"):
    sys.exit("This script creates users and changes sharing: run it only on a DHIS2 of your own.")


def api(method, path, body=None, auth=ADMIN):
    req = urllib.request.Request(f"{BASE}/api/{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Authorization", auth)
    req.add_header("Accept", "application/json")
    req.add_header("X-Requested-With", "XMLHttpRequest")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


def step(title):
    print(f"\n== {title}")


def password():
    """A throwaway password that meets DHIS2's default rules: upper, lower, digit, symbol."""
    while True:
        p = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(20)) + "!7aA"
        if any(c.isupper() for c in p) and any(c.isdigit() for c in p):
            return p


def send(auth, org_unit, value="7"):
    """Send one value of 'Patients with hypertension seen' (New) as the integration user."""
    dvs = {"dataSet": "HdgDsHtnMon", "period": PERIOD, "orgUnit": org_unit, "dataValues": [
        {"dataElement": "HdgDeSeen01", "categoryOptionCombo": "HdgCocNew01", "value": value}]}
    status, body = api("POST", "dataValueSets", dvs, auth)
    report = body.get("response", body) if isinstance(body, dict) else {}
    codes = sorted({c.get("errorCode") for c in report.get("conflicts", [])})
    print(f"     HTTP {status}, status {report.get('status')}, counts {report.get('importCount')}")
    for c in report.get("conflicts", []):
        print(f"     {c.get('errorCode')}: {c.get('value')}")
    return status, report, codes


def share(kind, uid, access):
    """Give the integration group this access to one object, keeping public access as it is."""
    status, current = api("GET", f"sharing?type={kind}&id={uid}")
    obj = current["object"]
    body = {"object": {"publicAccess": obj.get("publicAccess", "--------"),
                       "userGroupAccesses": [{"id": GROUP, "access": access}]}}
    status, _ = api("POST", f"sharing?type={kind}&id={uid}", body)
    return status


def main():
    status, info = api("GET", "system/info")
    if status != 200:
        sys.exit(f"no DHIS2 at {BASE} (HTTP {status})")
    print(f"DHIS2 {info['version']} at {BASE}")
    if api("GET", "dataSets/HdgDsHtnMon?fields=id")[0] != 200:
        sys.exit("Run setup.py first: the Hypertension data set is not there.")

    step("Start clean: remove the user, group and role from an earlier run")
    for path in (f"users/{USER}", f"userGroups/{GROUP}", f"userRoles/{ROLE}"):
        api("DELETE", path)
    # Undo sharing from an earlier run, so step 1 sees the data set as setup.py left it.
    for kind, uid in (("dataSet", "HdgDsHtnMon"), ("categoryOption", "HdgCoNew001"), ("categoryOption", "HdgCoRet001")):
        _, current = api("GET", f"sharing?type={kind}&id={uid}")
        api("POST", f"sharing?type={kind}&id={uid}",
            {"object": {"publicAccess": current["object"].get("publicAccess", "--------"), "userGroupAccesses": []}})

    step("Create a role, a group and a user (as admin)")
    status, body = api("POST", "userRoles", {
        "id": ROLE, "name": "Hypertension integration",
        "description": "Sends and deletes data values; nothing else",
        "authorities": ["F_DATAVALUE_ADD", "F_DATAVALUE_DELETE"]})
    check("role with only the data value authorities", status in (200, 201), f"HTTP {status}")
    status, _ = api("POST", "userGroups", {"id": GROUP, "name": "Hypertension integrators"})
    check("user group", status in (200, 201), f"HTTP {status}")
    secret = password()
    status, body = api("POST", "users", {
        "id": USER, "username": USERNAME, "password": secret,
        "firstName": "Hypertension", "surname": "Integration",
        "userRoles": [{"id": ROLE}], "userGroups": [{"id": GROUP}],
        "organisationUnits": [{"id": "HdgNorthDst"}],            # data capture: where it may write
        "dataViewOrganisationUnits": [{"id": "HdgNorthDst"}]})   # data view: where it may read
    check("user with data capture at North District", status in (200, 201),
          f"HTTP {status}" + ("" if status in (200, 201) else f" {body}"))
    user_auth = "Basic " + base64.b64encode(f"{USERNAME}:{secret}".encode()).decode()

    step("As the user: create a personal access token, and use only the token from here on")
    expires = int((time.time() + 24 * 3600) * 1000)   # one day, in milliseconds
    status, body = api("POST", "apiToken", {"expire": expires}, user_auth)
    key = (body or {}).get("response", {}).get("key", "") if isinstance(body, dict) else ""
    token_uid = (body or {}).get("response", {}).get("uid") if isinstance(body, dict) else None
    check("token created", status in (200, 201) and key.startswith("d2p_"), f"HTTP {status}")
    token = f"ApiToken {key}"
    status, me = api("GET", "me?fields=username,authorities", auth=token)
    check("the token logs in as the user", status == 200 and me.get("username") == USERNAME,
          f"{me.get('username')}, authorities {sorted(me.get('authorities', []))}")

    step("1. Send before any sharing")
    _, _, codes = send(token, "HdgRiverCl1")
    check("refused: the user cannot write to the data set (E8010)", "E8010" in codes, str(codes))

    step("2. Share the data set: metadata read, data read and write")
    check("data set shared with the group (r-rw----)", share("dataSet", "HdgDsHtnMon", "r-rw----") == 200)
    _, _, codes = send(token, "HdgRiverCl1")
    check("refused: nor to the category option New (E8012)", "E8012" in codes, str(codes))

    step("3. Share the category options too")
    for option in ("HdgCoNew001", "HdgCoRet001"):
        check(f"category option {option} shared with the group (r-rw----)",
              share("categoryOption", option, "r-rw----") == 200)
    _, report, codes = send(token, "HdgRiverCl1")
    counts = report.get("importCount", {})
    check("stored at Riverside Clinic", not codes and counts.get("imported", 0) + counts.get("updated", 0) == 1,
          json.dumps(counts))

    step("4. Send for Example Country, above the user's capture scope")
    _, _, codes = send(token, "HdgCountry1")
    check("refused: outside the user's org units (E8011)", "E8011" in codes, str(codes))

    step("5. Send for North District, inside the scope but not assigned to the data set")
    _, _, codes = send(token, "HdgNorthDst")
    check("refused: data set not assigned to that org unit (E8022)", "E8022" in codes, str(codes))

    step("6. Try to import metadata with the token")
    status, body = api("POST", "metadata?importMode=VALIDATE",
                       {"dataElements": [{"id": "HdgDeTry001", "name": "Integration test element", "shortName": "Int test",
                         "valueType": "NUMBER", "domainType": "AGGREGATE", "aggregationType": "SUM"}]}, token)
    errors = [e for t in (body or {}).get("response", {}).get("typeReports", [])
              for o in t.get("objectReports", []) for e in o.get("errorReports", [])]
    for e in errors:
        print(f"     {e['errorCode']}: {e['message']}")
    check("refused: not allowed to create a data element (E3000)",
          status == 409 and [e["errorCode"] for e in errors] == ["E3000"], f"HTTP {status}")

    step("Clean up: delete the token")
    if token_uid:
        status, _ = api("DELETE", f"apiToken/{token_uid}", auth=user_auth)
        check("token deleted", status in (200, 204), f"HTTP {status}")
        status, _ = api("GET", "me", auth=token)
        check("the deleted token no longer logs in", status == 401, f"HTTP {status}")

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

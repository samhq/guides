"""Check, dry-run, send and read back a data value set.

Usage:
  python3 send.py out/dvs.json            preflight checks and a dry run only
  python3 send.py out/dvs.json --send     ... then import, and read the values back
  python3 send.py out/dvs.json --delete   remove these values again (soft delete)

--send and --delete refuse to run against the shared public demo (play.dhis2.org and
play.im.dhis2.org): write to a DHIS2 of your own. --send also stops if the target cells already
hold values that another user stored, unless you add --overwrite.

Environment:
  DHIS2        base URL, for example https://play.im.dhis2.org/stable-2-43-3
  DHIS2_TOKEN  a personal access token, or
  AUTH         user:password (the public demo uses admin:district)
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
BASE = os.environ.get("DHIS2", "").rstrip("/")
PUBLIC_DEMOS = ("play.dhis2.org", "play.im.dhis2.org")


def call(method, path, params=None, body=None):
    url = f"{BASE}/api/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, method=method)
    req.add_header("Accept", "application/json")
    req.add_header("X-Requested-With", "XMLHttpRequest")   # a bad login gives 401, not a 302 to the login page
    if os.environ.get("DHIS2_TOKEN"):
        req.add_header("Authorization", f"ApiToken {os.environ['DHIS2_TOKEN']}")
    else:
        req.add_header("Authorization", "Basic " + base64.b64encode(os.environ["AUTH"].encode()).decode())
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data=data, timeout=120) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def get(path, **params):
    status, body = call("GET", path, params)
    if status != 200:
        sys.exit(f"GET {path} failed with {status}: {body}")
    return body


def preflight(dvs, mapping):
    """Stop before sending anything if live metadata no longer matches the mapping."""
    problems = []
    info = get("system/info")
    print(f"DHIS2 {info['version']} at {BASE}")
    # Period codes such as 202611 are computed here from Python dates, and that has been checked only
    # on an instance whose system calendar is ISO 8601; refuse every other calendar (fail closed).
    if info.get("calendar") != "iso8601":
        print(f"Preflight failed:\n  system calendar is {info.get('calendar')!r}, but these period codes assume 'iso8601'")
        sys.exit(1)

    ds = get(f"dataSets/{dvs['dataSet']}", fields="id,name,periodType,"
             "dataSetElements[dataElement[id,categoryCombo[id]],categoryCombo[id]]")
    if ds["periodType"] != "Monthly":
        problems.append(f"data set period type is {ds['periodType']}, expected Monthly")
    elements = {e["dataElement"]["id"]: e for e in ds["dataSetElements"]}
    de = elements.get(mapping["dataElement"])
    if not de:
        problems.append(f"data element {mapping['dataElement']} is not in data set {ds['name']}")
    else:
        combo = (de.get("categoryCombo") or de["dataElement"]["categoryCombo"])["id"]
        if combo != mapping["categoryCombo"]:
            problems.append(f"category combo is {combo}, mapping expects {mapping['categoryCombo']}")
        cc = get(f"categoryCombos/{combo}", fields="categoryOptionCombos[id,categoryOptions[id]]")
        live = {c["id"]: set(o["id"] for o in c["categoryOptions"]) for c in cc["categoryOptionCombos"]}
        for cell in mapping["cells"]:
            if live.get(cell["coc"]) != set(cell["options"]):
                problems.append(f"COC {cell['coc']} no longer means options {cell['options']}")
        extra = set(live) - {c["coc"] for c in mapping["cells"]}
        if extra:
            problems.append(f"combo has COCs the mapping does not cover: {sorted(extra)}")

    for code, uid in mapping["orgUnits"].items():
        ou = get(f"organisationUnits/{uid}", fields="id,code,name,closedDate,dataSets[id]")
        if ou.get("code") != code:
            problems.append(f"org unit {uid} has code {ou.get('code')}, mapping says {code}")
        if ou.get("closedDate"):
            problems.append(f"org unit {ou['name']} closed on {ou['closedDate']}")
        if dvs["dataSet"] not in {d["id"] for d in ou.get("dataSets", [])}:
            problems.append(f"org unit {ou['name']} is not assigned to data set {ds['name']}")

    if problems:
        print("Preflight failed:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("Preflight: mapping matches live metadata")


def import_values(dvs, **params):
    status, body = call("POST", "dataValueSets", params, dvs)
    report = body.get("response", body) if isinstance(body, dict) else body
    conflicts = report.get("conflicts", [])
    print(f"  HTTP {status}, status {report.get('status')}, counts {report.get('importCount')}")
    for c in conflicts:
        print(f"  conflict {c.get('errorCode')}: {c.get('value')}")
    if status >= 400 or report.get("status") == "ERROR" or conflicts:
        sys.exit("Import did not go through cleanly; nothing more is sent.")


def stored_values(dvs):
    """The values DHIS2 holds now in the cells this data value set writes, by (org unit, COC)."""
    org_units = sorted({v["orgUnit"] for v in dvs["dataValues"]})
    got = get("dataValueSets", dataSet=dvs["dataSet"], period=dvs["period"], orgUnit=org_units)
    # When all values share an org unit (or period), DHIS2 moves it to the top of
    # the response and leaves it out of each value.
    element = dvs["dataValues"][0]["dataElement"]
    return {(v.get("orgUnit", got.get("orgUnit")), v["categoryOptionCombo"]): v
            for v in got.get("dataValues", []) if v["dataElement"] == element}


def check_targets(dvs):
    """Stop if a target cell holds a value someone else stored: this send would replace it."""
    me = get("me", fields="username")["username"]
    others = {k: (v["value"], v.get("storedBy")) for k, v in stored_values(dvs).items()
              if v.get("storedBy") != me}
    if others and "--overwrite" not in sys.argv:
        print("These cells already hold values stored by another user (cell: value, stored by):")
        for k, v in sorted(others.items()):
            print(f"  {k}: {v}")
        sys.exit("Not sending. Choose another period, or add --overwrite if replacing them is intended.")


def read_back(dvs):
    want = {(v["orgUnit"], v["categoryOptionCombo"]): v["value"] for v in dvs["dataValues"]}
    element = dvs["dataValues"][0]["dataElement"]
    zero_significant = get(f"dataElements/{element}", fields="zeroIsSignificant").get("zeroIsSignificant", False)
    have = {k: v["value"] for k, v in stored_values(dvs).items()}
    # A data element with zeroIsSignificant=false may not store zeros: some DHIS2 versions skip
    # them on import. "Sent 0, nothing stored" then means the same as "0 stored".
    bad = {k: (w, have.get(k)) for k, w in want.items()
           if have.get(k) != w and not (w == "0" and k not in have and not zero_significant)}
    if bad:
        sys.exit(f"Read-back mismatch (sent, stored): {bad}")
    print(f"Read back: all {len(want)} values stored as sent")


def main():
    if not BASE or not (os.environ.get("DHIS2_TOKEN") or os.environ.get("AUTH")):
        sys.exit("Set DHIS2 and either DHIS2_TOKEN or AUTH")
    dvs = json.loads(Path(sys.argv[1]).read_text())
    mapping = json.loads((HERE / "mapping.json").read_text())

    writes = "--send" in sys.argv or "--delete" in sys.argv
    if writes and urllib.parse.urlparse(BASE).hostname in PUBLIC_DEMOS:
        sys.exit(f"{BASE} is the shared public demo: writing there changes data for everyone. "
                 "Point DHIS2 at your own copy (http://localhost:8080 in the workbench).")

    if "--delete" in sys.argv:
        print("Deleting:")
        import_values(dvs, importStrategy="DELETE")
        return

    preflight(dvs, mapping)
    print("Dry run:")
    import_values(dvs, dryRun="true", atomic="true")
    if "--send" not in sys.argv:
        print("Dry run only. Add --send to import.")
        return
    check_targets(dvs)
    print("Import:")
    import_values(dvs, atomic="true")
    read_back(dvs)


if __name__ == "__main__":
    main()

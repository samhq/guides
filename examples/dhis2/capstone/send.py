"""Check, dry-run, send and read back a data value set.

Usage:
  python3 send.py out/dvs.json            preflight checks and a dry run only
  python3 send.py out/dvs.json --send     ... then import, and read the values back
  python3 send.py out/dvs.json --delete   remove these values again (soft delete)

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


def call(method, path, params=None, body=None):
    url = f"{BASE}/api/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, method=method)
    req.add_header("Accept", "application/json")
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


def read_back(dvs):
    want = {(v["orgUnit"], v["categoryOptionCombo"]): v["value"] for v in dvs["dataValues"]}
    org_units = sorted({ou for ou, _ in want})
    got = get("dataValueSets", dataSet=dvs["dataSet"], period=dvs["period"], orgUnit=org_units)
    # When all values share an org unit (or period), DHIS2 moves it to the top of
    # the response and leaves it out of each value.
    have = {(v.get("orgUnit", got.get("orgUnit")), v["categoryOptionCombo"]): v["value"]
            for v in got.get("dataValues", []) if v["dataElement"] == dvs["dataValues"][0]["dataElement"]}
    bad = {k: (w, have.get(k)) for k, w in want.items() if have.get(k) != w}
    if bad:
        sys.exit(f"Read-back mismatch (sent, stored): {bad}")
    print(f"Read back: all {len(want)} values stored as sent")


def main():
    if not BASE or not (os.environ.get("DHIS2_TOKEN") or os.environ.get("AUTH")):
        sys.exit("Set DHIS2 and either DHIS2_TOKEN or AUTH")
    dvs = json.loads(Path(sys.argv[1]).read_text())
    mapping = json.loads((HERE / "mapping.json").read_text())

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
    print("Import:")
    import_values(dvs, atomic="true")
    read_back(dvs)


if __name__ == "__main__":
    main()

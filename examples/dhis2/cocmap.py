"""List the category option combos a data element accepts in a given data set.

Usage:  python3 cocmap.py DATASET_UID DATAELEMENT_UID
Needs:  DHIS2 (base URL) and AUTH (user:password) in the environment.

The combo can be set on the data element, or overridden for one data set,
so this script asks the data set first and falls back to the data element.
Each COC is printed with the options it stands for: map by those, not by name.
"""
import base64, json, os, sys, urllib.request

BASE, AUTH = os.environ["DHIS2"], os.environ["AUTH"]

def get(path):
    req = urllib.request.Request(f"{BASE}/api/{path}", headers={
        "Accept": "application/json",
        "X-Requested-With": "XMLHttpRequest",   # a bad login gives 401, not a redirect
        "Authorization": "Basic " + base64.b64encode(AUTH.encode()).decode()})
    with urllib.request.urlopen(req) as r:
        if "json" not in r.headers.get("Content-Type", ""):
            sys.exit("Not JSON: are you logged in?")   # DHIS2 redirects to a login page
        return json.load(r)

ds_uid, de_uid = sys.argv[1], sys.argv[2]
combo_fields = "id,name,categories[id,code,name,categoryOptions[id]],categoryOptionCombos[id,code,name,categoryOptions[id,code,name]]"
ds = get(f"dataSets/{ds_uid}?fields=name,dataSetElements[dataElement[id,name,"
         f"categoryCombo[{combo_fields}]],categoryCombo[{combo_fields}]]")
match = [e for e in ds["dataSetElements"] if e["dataElement"]["id"] == de_uid]
if not match:
    sys.exit(f"{de_uid} is not in data set {ds['name']}")
e = match[0]
combo = e.get("categoryCombo") or e["dataElement"]["categoryCombo"]
source = "data set override" if e.get("categoryCombo") else "data element"

print(f"{e['dataElement']['name']} in {ds['name']}: combo '{combo['name']}' (from {source})")
# Print each COC's options in the order of the combo's categories, not in whatever order DHIS2 sends.
position = {o["id"]: i for i, c in enumerate(combo["categories"]) for o in c["categoryOptions"]}
for coc in sorted(combo["categoryOptionCombos"], key=lambda c: c["name"]):
    options = sorted(coc["categoryOptions"], key=lambda o: position.get(o["id"], len(position)))
    opts = ", ".join(f"{o['name']} [{o['id']}, code {o.get('code')!r}]" for o in options)
    print(f"  {coc['id']}  code={coc.get('code')!r:12}  {opts}")

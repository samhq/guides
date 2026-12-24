"""The DHIS2 guide's capstone, end to end, on a copy of the demo (never the public one).

    python3 demo/capstone_on_copy.py [base URL, default http://localhost:8080]

Builds the November 2026 report from the FHIR records, sends it with send.py (preflight, dry
run, import, read-back), rebuilds this year's aggregate analytics tables, checks that Ngelehun
CHC's measles coverage for November is the 42.54 the page predicts, and deletes the values again.
Refuses to run against anything but localhost. Standard library only.
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")
if not BASE.startswith(("http://localhost", "http://127.0.0.1")):
    sys.exit("This writes data: point it at your own copy of the demo, on localhost.")
HERE = Path(__file__).resolve().parents[1] / "capstone"
AUTH = "Basic " + base64.b64encode(b"admin:district").decode()
env = {**os.environ, "DHIS2": BASE, "AUTH": "admin:district", "NO_PROXY": "*", "no_proxy": "*"}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(method, path):
    req = urllib.request.Request(f"{BASE}{path}", method=method, headers={"Authorization": AUTH, "Accept": "application/json"})
    with opener.open(req, timeout=120) as r:
        return json.load(r)


def run(*args):
    out = subprocess.run([sys.executable, *args], cwd=HERE, env=env, capture_output=True, text=True)
    print(out.stdout.strip())
    if out.returncode:
        sys.exit(out.stderr)
    return out.stdout


run("build_report.py", "--period", "202611", "--out", "out/dvs.json")
sent = run("send.py", "out/dvs.json", "--send")
ok = "Read back: all 4 values stored as sent" in sent
job = call("POST", "/api/resourceTables/analytics?lastYears=1&skipEvents=true&skipEnrollment=true&skipTrackedEntities=true")["response"]["id"]
for _ in range(120):
    time.sleep(10)
    tasks = call("GET", f"/api/system/tasks/ANALYTICS_TABLE/{job}")
    if tasks and tasks[0].get("completed"):
        print(tasks[0].get("message"))
        break
rows = call("GET", "/api/analytics?dimension=dx:FbKK4ofIv5R&dimension=pe:202611&filter=ou:DiszpKrYNg8").get("rows")
print(f"Measles Coverage <1y, Ngelehun CHC, November 2026: {rows}")
ok = ok and rows == [["FbKK4ofIv5R", "202611", "42.54"]]
run("send.py", "out/dvs.json", "--delete")
print("capstone on the copy: ok" if ok else "capstone on the copy: FAIL")
sys.exit(0 if ok else 1)

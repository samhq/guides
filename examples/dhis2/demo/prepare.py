"""Get the local copy of the DHIS2 demo ready: wait for it to start, then build its analytics tables.

    python3 demo/prepare.py [--last-years N] [base URL, default http://localhost:8080]

The workbench's dhis2-demo profile restores DHIS2's Sierra Leone 2.43.3 demo database. The raw
data is there at once, but every /api/analytics request answers from analytics tables, which
DHIS2 builds from the raw data. This script builds them, once: 10 minutes or more on a small machine,
such as a laptop with two cores. Metadata reads and dry runs work while it runs. Running it again
does nothing if the tables are already built. It refuses any server that is not on localhost.
Standard library only.
"""
import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

args = sys.argv[1:]
LAST_YEARS = None
if args[:1] == ["--last-years"]:          # CI builds only recent years, to save disk and time
    LAST_YEARS, args = int(args[1]), args[2:]
BASE = (args[0] if args else "http://localhost:8080").rstrip("/")
if urllib.parse.urlparse(BASE).hostname not in ("localhost", "127.0.0.1", "::1"):
    # Building analytics tables changes the server and loads it for minutes: never on a shared one.
    sys.exit(f"{BASE} is not on this computer. prepare.py builds analytics tables, which changes the "
             "server: point it at your own copy of the demo, on localhost.")
AUTH = "Basic " + base64.b64encode(b"admin:district").decode()   # the demo's published login
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # local: never via a proxy


def call(method, path):
    req = urllib.request.Request(f"{BASE}{path}", method=method, headers={"Authorization": AUTH, "Accept": "application/json"})
    with opener.open(req, timeout=60) as r:
        return json.load(r)


print(f"waiting for DHIS2 at {BASE} (the first start restores the database: a few minutes)", flush=True)
for _ in range(180):
    try:
        info = call("GET", "/api/system/info")
        break
    except (urllib.error.URLError, ConnectionError, TimeoutError, json.JSONDecodeError):
        time.sleep(10)
else:
    sys.exit("DHIS2 did not start. Look at its log: docker compose --profile dhis2-demo logs dhis2-demo")
print(f"DHIS2 {info['version']} is up", flush=True)

def analytics_answers() -> bool:
    """The restored database remembers when the original server last built its tables, but the
    tables themselves are not in the dump. So ask a real question: measles coverage in 2026."""
    try:
        rows = call("GET", "/api/analytics?dimension=dx:FbKK4ofIv5R&filter=pe:2026&filter=ou:ImspTQPwCqd").get("rows")
        return bool(rows)
    except urllib.error.HTTPError:
        return False


if analytics_answers():
    print("analytics tables already built: nothing to do")
    sys.exit(0)

job = call("POST", "/api/resourceTables/analytics" + (f"?lastYears={LAST_YEARS}" if LAST_YEARS else ""))["response"]
print(f"building the analytics tables: job {job['id']}", flush=True)
started, last = time.time(), ""
while True:
    time.sleep(15)
    tasks = call("GET", f"/api/system/tasks/ANALYTICS_TABLE/{job['id']}")
    if tasks:
        latest = tasks[0]
        if latest.get("message") != last:
            last = latest.get("message", "")
            print(f"  {int(time.time() - started):4d}s  {last}", flush=True)
        if latest.get("completed"):
            break
if not analytics_answers():
    sys.exit("analytics finished, but a test question gets no answer; see the messages above")
print(f"done in {int(time.time() - started)}s. Now: export DHIS2={BASE}")

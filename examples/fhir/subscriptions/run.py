"""The FHIR guide's Subscriptions and Bulk Data part: both, on the lab's HAPI server.

    python3 subscriptions/run.py [FHIR base URL, default http://localhost:8080/fhir]

1. Starts a small receiver on localhost:8075, subscribes it to one patient's blood
   pressure readings (an R4 rest-hook Subscription), records readings, and checks which
   notifications arrive.
2. Runs a Bulk Data export of what this run created (_since), polls it, downloads the
   NDJSON files and counts them.
The server needs hapi.fhir.subscription.resthook_enabled and hapi.fhir.bulk_export_enabled,
as the workbench sets. Exits non-zero if a check fails.
"""
import datetime
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir").rstrip("/")
H = {"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"}
SECRET = "Bearer receiver-secret-1"
LOINC = "http://loinc.org"
failures = 0
received = []


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


class Receiver(BaseHTTPRequestHandler):
    """What your system runs to receive notifications. It checks the header the
    Subscription asked the server to send, and answers quickly."""
    def log_message(self, *args):
        pass

    def do_PUT(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.headers.get("Authorization") != SECRET:
            self.send_response(401)
        else:
            received.append((self.command, self.path, json.loads(body) if body else None))
            self.send_response(200)
        self.end_headers()

    do_POST = do_PUT


def reading(pid, code, display, value, unit):
    return {"resourceType": "Observation", "status": "final",
            "code": {"coding": [{"system": LOINC, "code": code, "display": display}]},
            "subject": {"reference": f"Patient/{pid}"}, "effectiveDateTime": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "valueQuantity": {"value": value, "unit": unit, "system": "http://unitsofmeasure.org", "code": unit}}


def post(resource):
    r = requests.post(f"{BASE}/{resource['resourceType']}", json=resource, headers=H, timeout=60)
    r.raise_for_status()
    return r.json()["id"]


start = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=2)).isoformat(timespec="seconds")
print("== Subscriptions: tell me when Amina has a new reading")
server = ThreadingHTTPServer(("127.0.0.1", 8075), Receiver)
threading.Thread(target=server.serve_forever, daemon=True).start()
pid = post({"resourceType": "Patient", "name": [{"family": "Rahman", "given": ["Amina"]}], "birthDate": "1988-04-12"})
subscription = {
    "resourceType": "Subscription",
    "status": "requested",
    "reason": "Notify the clinic app of Amina's new blood pressure readings",
    # safety-ok: a notification criterion, not a list of results: the app must hear when a reading is withdrawn too
    "criteria": f"Observation?subject=Patient/{pid}&code={LOINC}|85354-9",
    "channel": {"type": "rest-hook", "endpoint": "http://localhost:8075/notify",
                "payload": "application/fhir+json", "header": [f"Authorization: {SECRET}"]},
}
sid = post(subscription)
for _ in range(30):
    status = requests.get(f"{BASE}/Subscription/{sid}", headers=H, timeout=60).json()["status"]
    if status == "active":
        break
    time.sleep(2)
check("the server turns the Subscription from requested to active", status == "active", f"Subscription/{sid}")

bp = reading(pid, "85354-9", "Blood pressure panel with all children optional", 120, "mm[Hg]")
bp.pop("valueQuantity")
bp_id = post(bp)
post(reading(pid, "29463-7", "Body weight", 61.5, "kg"))
for _ in range(20):
    if received:
        break
    time.sleep(1)
time.sleep(3)
check("one notification: the blood pressure, not the weight", len(received) == 1,
      f"{received[0][0]} {received[0][1]}" if received else "none")
check("it carries the whole resource, as the payload asked",
      bool(received) and bool(received[0][2]) and received[0][2].get("id") == bp_id)
requests.delete(f"{BASE}/Subscription/{sid}", timeout=60)
server.shutdown()

print("\n== Bulk Data: export what this run created")
kick = requests.get(f"{BASE}/$export", params={"_type": "Patient,Observation", "_since": start},
                    headers={"Accept": "application/fhir+json", "Prefer": "respond-async"}, timeout=60)
check("kick-off: 202 Accepted, with a status URL in Content-Location", kick.status_code == 202,
      kick.headers.get("Content-Location", "")[:70] + "...")
started, polls = time.time(), 0
while True:
    polls += 1
    status = requests.get(kick.headers["Content-Location"], headers={"Accept": "application/json"}, timeout=60)
    if status.status_code != 202 or time.time() - started > 300:
        break
    time.sleep(int(status.headers.get("Retry-After", "5")))
manifest = status.json() if status.status_code == 200 else {}
check("poll: 202 while it runs, then 200 with a manifest", status.status_code == 200,
      f"after {polls} polls, {int(time.time() - started)} s")
counts = {}
for item in manifest.get("output", []):
    ndjson = requests.get(item["url"], headers={"Accept": "application/fhir+ndjson"}, timeout=60).text
    counts[item["type"]] = counts.get(item["type"], 0) + len([line for line in ndjson.splitlines() if line.strip()])
check("download: one NDJSON line per resource", counts.get("Patient", 0) >= 1 and counts.get("Observation", 0) >= 2,
      ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

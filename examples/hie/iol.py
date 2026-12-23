"""The interoperability layer at work: one front door, clients, channels, and a log of everything.

    python3 iol.py

1. Lists the channels setup.py made: which paths go where, and who may use them.
2. Riverside Clinic reads the facility registry through the front door (a channel with no mediator).
3. Four requests OpenHIM refuses: a wrong password, no password, a facility changing the facility
   registry, and a path no channel matches.
4. Reads OpenHIM's transaction log for Riverside's request: request, response, timing.
"""
from __future__ import annotations

import json
from datetime import datetime

import requests

from common import HIM, HIM_API, ORG_SYSTEM, admin, client


def main() -> None:
    s = admin()
    print("channels, in the order OpenHIM tries them:")
    for c in sorted(s.get(f"{HIM_API}/channels").json(), key=lambda c: (c.get("priority", 99), c["name"])):
        routes = ", ".join(f"{r['host']}:{r['port']}" for r in c["routes"])
        print(f"  {c.get('priority', '-')}  {c['name']:34} {c['urlPattern'][:44]:44} {','.join(c['methods']):15} "
              f"roles {','.join(c['allow']):24} -> {routes}")

    clinic = client("riverside-clinic")
    r = clinic.get(f"{HIM}/fhir/Organization", params={"identifier": f"{ORG_SYSTEM}|NORTHBROOK-DH"})
    names = [e["resource"]["name"] for e in r.json().get("entry", [])]
    transaction = r.headers.get("X-OpenHIM-TransactionID", "")
    print(f"\nRiverside reads the facility registry: HTTP {r.status_code}, found {names or 'nothing yet (run facilities.py)'}")

    plain = requests.Session()
    plain.trust_env = False
    tries = [
        ("wrong password", lambda: plain.get(f"{HIM}/fhir/Organization", auth=("riverside-clinic", "not-the-password"))),
        ("no password", lambda: plain.get(f"{HIM}/fhir/Organization")),
        ("a facility changes the registry", lambda: clinic.post(f"{HIM}/fhir/Organization", json={"resourceType": "Organization"},
                                                                headers={"Content-Type": "application/fhir+json"})),
        ("a path no channel matches", lambda: clinic.get(f"{HIM}/admin/everything")),
    ]
    for label, call in tries:
        r = call()
        print(f"  {label:34} HTTP {r.status_code}")

    found = s.get(f"{HIM_API}/transactions", params={"filterRepresentation": "full", "filterLimit": 20,
                  "filters": json.dumps({"request.path": "/fhir/Organization", "response.status": 200})}).json()
    t = next((t for t in found if t["_id"] == transaction), found[0] if found else None)
    if t:
        took = round((datetime.fromisoformat(t["response"]["timestamp"].replace("Z", "+00:00"))
                      - datetime.fromisoformat(t["request"]["timestamp"].replace("Z", "+00:00"))).total_seconds() * 1000)
        print(f"\nOpenHIM's record of Riverside's request (transaction {t['_id']}):")
        print(f"  request   {t['request']['method']} {t['request']['path']}?{t['request']['querystring']}")
        print(f"  response  {t['response']['status']}, {len(t['response'].get('body', ''))} characters, {took} ms; status {t['status']}")


if __name__ == "__main__":
    main()

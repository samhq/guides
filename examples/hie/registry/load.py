"""Register the district's patients through the exchange, as each facility would.

    python3 registry/load.py

Sends every registration in data/out/patients/ as an IHE ITI-104 Patient Identity Feed,
PUT /fhir/Patient?identifier=<system>|<number>, as the facility that holds it (riverside-clinic,
northbrook-dh or southfield-gh), with "Prefer: return=minimal" so the
mediator does not wait for each link. Leaves out Nasrin Akter's hospital record, DH-80431: the
guide registers that one by hand. Then waits until the client registry has linked everything.
Safe to run again: registrations are conditional updates.
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import CR, HIM, client  # noqa: E402

PATIENTS = Path(__file__).resolve().parent.parent / "data" / "out" / "patients"
CLIENT_OF = {"RIVERSIDE": "riverside-clinic", "NORTHBROOK-DH": "northbrook-dh", "SOUTHFIELD-GH": "southfield-gh"}
LATER = {"DH-80431"}


def link_count() -> int:
    import requests
    r = requests.get(f"{CR}/$mdm-query-links", params={"_count": 1}, timeout=30)
    return int(next(p["valueDecimal"] for p in r.json()["parameter"] if p["name"] == "total"))


def main() -> None:
    files = [f for f in sorted(PATIENTS.glob("*.json")) if f.stem not in LATER]
    if not files:
        raise SystemExit(f"No registrations yet: run python3 data/generate.py first.")
    sessions = {name: client(name) for name in CLIENT_OF.values()}

    def send(path: Path) -> int:
        patient = json.loads(path.read_text())
        name = CLIENT_OF[patient["managingOrganization"]["identifier"]["value"]]
        own = patient["identifier"][0]
        r = sessions[name].put(f"{HIM}/fhir/Patient", params={"identifier": f"{own['system']}|{own['value']}"},
                               json=patient, headers={"Prefer": "return=minimal"})
        return r.status_code

    started = time.time()
    with ThreadPoolExecutor(6) as pool:
        codes = Counter(pool.map(send, files))
    print(f"sent {len(files)} registrations in {time.time() - started:.0f} s: {dict(codes)}")
    if set(codes) - {200, 201}:
        raise SystemExit("some registrations were refused; see OpenHIM's transaction log")

    print("waiting for the client registry to finish linking", end="", flush=True)
    last, steady = -1, 0
    while steady < 3:
        time.sleep(5)
        now = link_count()
        steady = steady + 1 if now == last else 0
        last = now
        print(".", end="", flush=True)
    print(f" {last} links")


if __name__ == "__main__":
    main()

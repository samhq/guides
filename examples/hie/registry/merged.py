"""After a merge: an enterprise ID a facility stored before the steward merged two golden records.

    python3 registry/merged.py

Run after registry/steward.py --apply. The steward helper merged golden records it was sure were
one person. A facility may have stored the EUID of the record that was merged away. This lab
takes one merge from the client registry and asks the exchange, as Riverside Clinic, for that
old EUID: the answer is the surviving person, with the old EUID kept as an "old" identifier.
The mediator writes clinical records under the surviving EUID too, so nothing new is split.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import EUID, HIM, client  # noqa: E402

REGISTRY = f"{HIM}/registry"


def main() -> None:
    steward = client("data-steward")
    r = steward.get(f"{REGISTRY}/$mdm-query-links", params={"matchResult": "REDIRECT", "_count": 100})
    r.raise_for_status()
    redirects = [{part["name"]: part.get("valueString") for part in p["part"]}
                 for p in r.json().get("parameter", []) if p["name"] == "link"]
    total = next((int(p["valueDecimal"]) for p in r.json().get("parameter", []) if p["name"] == "total"), len(redirects))
    print(f"REDIRECT links in the client registry: {total}")
    if not redirects:
        raise SystemExit("No merges yet: run python3 registry/steward.py --apply first.")
    # In a REDIRECT link, HAPI names the merged-away golden record goldenResourceId and the
    # survivor sourceResourceId.
    link = sorted(redirects, key=lambda l: l["goldenResourceId"])[0]
    gone = steward.get(f"{REGISTRY}/{link['goldenResourceId']}").json()
    old = next(i["value"] for i in gone["identifier"] if i["system"] == EUID)
    status = next(t["code"] for t in gone["meta"]["tag"] if t["system"].endswith("mdm-record-status"))
    print(f"merged away: {link['goldenResourceId']}, tagged {status}, EUID {old}")

    clinic = client("riverside-clinic")
    r = clinic.get(f"{HIM}/fhir/Patient/{old}")
    person = r.json()
    olds = [i["value"] for i in person["identifier"] if i["system"] == EUID and i.get("use") == "old"]
    print(f"Riverside asks for Patient/{old[:8]}...: HTTP {r.status_code}, the person is Patient/{person['id']}")
    print(f"  the old EUID is kept as an old identifier: {old in olds}")
    r = clinic.get(f"{HIM}/fhir/Patient", params={"identifier": f"{EUID}|{old}"})
    print(f"  PDQm by the old EUID finds Patient/{r.json()['entry'][0]['resource']['id']}")


if __name__ == "__main__":
    main()

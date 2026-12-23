"""How well did the client registry match? MDM's links, measured against truth.csv.

    python3 registry/measure.py

Reads every MDM link from the client registry, turns MATCH links into clusters (one per golden
record), and scores the clusters as linkage/evaluate.py scores any linkage. Also counts the
POSSIBLE_MATCH links still waiting for a data steward, and how many of them are right.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "linkage"))
from common import CR  # noqa: E402
from evaluate import clusters_to_pairs, report, scores, true_pairs  # noqa: E402

import csv  # noqa: E402

TRUTH = HERE.parent / "data" / "out" / "truth.csv"
LOCAL = ("clinic-number", "/mrn")


def all_links() -> list[dict]:
    found, offset = [], 0
    while True:
        r = requests.get(f"{CR}/$mdm-query-links", params={"_count": 100, "_offset": offset}, timeout=60)
        page = [{part["name"]: next((v for k, v in part.items() if k.startswith("value")), None) for part in p["part"]}
                for p in r.json().get("parameter", []) if p["name"] == "link"]
        found += page
        if len(page) < 100:
            return found
        offset += 100


def local_ids(resource_ids: set[str]) -> dict[str, str]:
    """Patient/<id> in the client registry -> the facility's own patient number."""
    out, ids = {}, sorted(i.split("/")[1] for i in resource_ids)
    for i in range(0, len(ids), 100):
        r = requests.get(f"{CR}/Patient", params={"_id": ",".join(ids[i:i + 100]), "_count": 100}, timeout=60)
        for entry in r.json().get("entry", []):
            p = entry["resource"]
            for ident in p.get("identifier", []):
                if ident.get("system", "").endswith(LOCAL):
                    out[f"Patient/{p['id']}"] = ident["value"]
    return out


def measure(quiet: bool = False) -> dict:
    with open(TRUTH, newline="") as f:
        person_of = {row["local_id"]: row["person_id"] for row in csv.DictReader(f)}
    links = all_links()
    kinds = defaultdict(int)
    for link in links:
        kinds[link["matchResult"]] += 1
    local = local_ids({l["sourceResourceId"] for l in links})
    cluster_of, possible = {}, defaultdict(list)
    for link in links:
        record = local.get(link["sourceResourceId"])
        if record is None or record not in person_of:
            continue                                    # golden-to-golden links, or a patient not in truth.csv
        if link["matchResult"] == "MATCH":
            cluster_of[record] = link["goldenResourceId"]
        elif link["matchResult"] == "POSSIBLE_MATCH":
            possible[record].append(link["goldenResourceId"])
    members = defaultdict(list)
    for record, golden in cluster_of.items():
        members[golden].append(record)
    known = {r: p for r, p in person_of.items() if r in local.values()}
    result = scores(clusters_to_pairs(cluster_of), true_pairs(known))
    right = sum(any(person_of[record] in {person_of[m] for m in members[g]} for g in goldens)
                for record, goldens in possible.items())
    if not quiet:
        print(f"{len(links)} links: " + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())))
        print(f"{len(members)} golden records for {len(set(known.values()))} real people; "
              f"{len(possible)} records wait for a steward, with no golden record of their own")
        report("MATCH links", result)
        print(f"possible matches: {right} of {len(possible)} records are the person MDM suspects")
    return {"scores": result, "possible": len(possible), "possible_right": right, "kinds": dict(kinds)}


if __name__ == "__main__":
    measure()

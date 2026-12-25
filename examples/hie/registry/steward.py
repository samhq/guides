"""A data steward's helper: settle the client registry's doubtful cases with a linkage model.

    python3 registry/steward.py            show what it would do
    python3 registry/steward.py --apply    do it

HAPI's MDM rules are strict on purpose, so they leave work behind: POSSIBLE_MATCH links that no
rule could settle, and people split over two golden records. This script reads the registry
through the exchange (as the data-steward client, so every call is in OpenHIM's log), trains the
Fellegi-Sunter model from Part 7 on the registry's own records, and then:
  1. for each POSSIBLE_MATCH: accepts it (MATCH) when the model is sure, rejects it (NO_MATCH)
     when the model is sure it is wrong, and leaves the rest for a person to review;
  2. merges golden records whose records the model says, with near certainty, are one person.
Everything it leaves for review is written to out/registry/review.csv.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "linkage"))
from by_hand import block, score, train, vetoed  # noqa: E402
from common import HIM, NATIONAL_ID, client  # noqa: E402
from compare import compare  # noqa: E402
from standardise import standardise  # noqa: E402

REGISTRY = f"{HIM}/registry"
OUT = HERE.parent / "out" / "registry"
ACCEPT, REJECT, MERGE = 0.99, 0.05, 0.999       # match probabilities


def links(s) -> list[dict]:
    found, offset = [], 0
    while True:
        r = s.get(f"{REGISTRY}/$mdm-query-links", params={"_count": 100, "_offset": offset})
        r.raise_for_status()
        page = [{part["name"]: next((v for k, v in part.items() if k.startswith("value")), None) for part in p["part"]}
                for p in r.json().get("parameter", []) if p["name"] == "link"]
        found += page
        if len(page) < 100:
            return found
        offset += 100


def patients(s, ids: set[str]) -> dict[str, dict]:
    out, ids = {}, sorted(i.split("/")[1] for i in ids)
    for i in range(0, len(ids), 100):
        r = s.get(f"{REGISTRY}/Patient", params={"_id": ",".join(ids[i:i + 100]), "_count": 100})
        r.raise_for_status()
        out.update({f"Patient/{e['resource']['id']}": e["resource"] for e in r.json().get("entry", [])})
    return out


def as_row(ref: str, p: dict) -> dict:
    """A client-registry Patient in the form the linkage code reads (data/out/records.csv)."""
    name = (p.get("name") or [{}])[0]               # the name as the facility sent it
    local = next((i["value"] for i in p.get("identifier", []) if i.get("system") != NATIONAL_ID), "")
    return standardise({
        "record_id": ref, "facility": p.get("managingOrganization", {}).get("identifier", {}).get("value", ""),
        "local_id": local, "given": " ".join(name.get("prefix", []) + name.get("given", [])),
        "family": name.get("family", ""), "sex": {"female": "F", "male": "M"}.get(p.get("gender"), ""),
        "birth_date": p.get("birthDate", ""),
        "phone": next((t["value"] for t in p.get("telecom", []) if t.get("system") == "phone"), ""),
        "national_id": next((i["value"] for i in p.get("identifier", []) if i.get("system") == NATIONAL_ID), ""),
        "village": (p.get("address") or [{}])[0].get("city", ""),
    })


def bits(probability: float, prior_bits: float) -> float:
    import math
    return math.log2(probability / (1 - probability)) - prior_bits


def operation(s, name: str, **params) -> bool:
    body = {"resourceType": "Parameters", "parameter": [{"name": k, "valueString": v} for k, v in params.items()]}
    r = s.post(f"{REGISTRY}/${name}", json=body, headers={"Content-Type": "application/fhir+json"})
    if r.status_code >= 400 and "HAPI-0752" not in r.text:
        print(f"    {name} refused: {r.status_code} {r.text[:300]}")
    return r.status_code < 400


def main(apply: bool) -> None:
    s = client("data-steward")
    all_links = links(s)
    sources = {l["sourceResourceId"] for l in all_links if l["matchResult"] in ("MATCH", "POSSIBLE_MATCH")}
    rows = {ref: as_row(ref, p) for ref, p in patients(s, sources).items()}
    # Train on the records in a fixed order (by facility and number), not in the order the server
    # stored them, which depends on how background linking went: the same registry, the same model.
    records = sorted(rows.values(), key=lambda r: (r["facility"], r["local_id"]))
    n = len(records)
    candidates = block(records)
    vectors = {pair: compare(rows[pair[0]], rows[pair[1]]) for pair in candidates}
    model = train(records, vectors, n * (n - 1) // 2)
    accept, reject, merge = (bits(p, model["prior_bits"]) for p in (ACCEPT, REJECT, MERGE))
    print(f"model trained on {n} registry records; accept at {accept:.1f} bits, reject below {reject:.1f}, "
          f"merge golden records at {merge:.1f}")

    golden_of, members = {}, defaultdict(list)
    for l in all_links:
        if l["matchResult"] == "MATCH":
            golden_of[l["sourceResourceId"]] = l["goldenResourceId"]
            members[l["goldenResourceId"]].append(l["sourceResourceId"])

    def best(source: str, golden: str) -> float:
        """The source's score against the golden record's closest member; a veto caps it at "review"."""
        values = []
        for m in members[golden]:
            if m in rows:
                vector = compare(rows[source], rows[m])
                values.append(min(score(model, vector), accept - 0.1) if vetoed(vector) else score(model, vector))
        return max(values, default=-99)

    # 1. Possible matches.
    possible = defaultdict(list)
    for l in all_links:
        if l["matchResult"] == "POSSIBLE_MATCH" and l["sourceResourceId"] in rows:
            possible[l["sourceResourceId"]].append(l["goldenResourceId"])
    review, decided, merges = [], defaultdict(int), set()
    for source, goldens in sorted(possible.items()):
        ranked = sorted(((best(source, g), g) for g in goldens), reverse=True)
        sure = [g for value, g in ranked if value >= accept]
        if sure and source not in golden_of:
            decided["MATCH"] += 1
            if apply:
                operation(s, "mdm-update-link", goldenResourceId=sure[0], resourceId=source, matchResult="MATCH")
            golden_of[source] = sure[0]
        for g in sure:                       # sure of two golden records: they are one person
            if g != golden_of.get(source):
                merges.add(tuple(sorted((golden_of[source], g))))
        for value, golden in ranked:
            if golden in sure:
                continue
            if value <= reject:
                decided["NO_MATCH"] += 1
                if apply:
                    operation(s, "mdm-update-link", goldenResourceId=golden, resourceId=source, matchResult="NO_MATCH")
            else:
                review.append((source, golden, value))
    print(f"possible matches: {decided['MATCH']} accepted, {decided['NO_MATCH']} rejected, {len(review)} left for review")

    # 2. One person, two golden records.
    for (a, b), vector in vectors.items():
        ga, gb = golden_of.get(a), golden_of.get(b)
        if ga and gb and ga != gb and score(model, vector) >= merge and not vetoed(vector):
            merges.add(tuple(sorted((ga, gb))))
    done, refused = set(), 0
    for ga, gb in sorted(merges):
        if ga in done or gb in done:
            continue                                 # merged already this run; the next run picks it up
        done |= {ga, gb}
        if apply:
            refused += not operation(s, "mdm-merge-golden-resources", fromGoldenResourceId=gb, toGoldenResourceId=ga)
    print(f"golden records to merge: {len(merges)} pairs{'' if apply else ' (not merged: run with --apply)'}"
          + (f"; {refused} refused because a steward's earlier decision contradicts them" if refused else ""))

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "review.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "source_local_id", "golden", "bits", "source_name", "source_birth_date", "golden_members"])
        for source, golden, value in sorted(review, key=lambda x: -x[2]):
            w.writerow([source, rows[source]["local_id"], golden, f"{value:.1f}", rows[source]["name"], rows[source]["dob"],
                        "; ".join(f"{rows[m]['local_id']} {rows[m]['name']} {rows[m]['dob']}" for m in members[golden] if m in rows)])
    print(f"wrote {OUT.relative_to(HERE.parent)}/review.csv")


if __name__ == "__main__":
    main("--apply" in sys.argv)

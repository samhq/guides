"""Probabilistic record linkage written out in full: Fellegi-Sunter, with no library.

    python3 linkage/by_hand.py

1. Blocking: only compare records that share something, or 3,177 records make 5 million pairs.
2. Comparison: how closely each field agrees (compare.py).
3. u-probabilities: how often each level happens between two random records.
4. m-probabilities: how often it happens between two records of the same person, measured on
   "anchor" pairs we are sure of without labels.
5. Weights: log2(m/u) per field, added up into one score per pair.
6. A threshold, then clusters, then a check against truth.csv.
7. Clusters again, this time refusing any join that would put two records that veto each other
   in one cluster.

Writes out/linkage/hand_pairs.csv (every scored pair) and out/linkage/hand_clusters.csv.
"""
from __future__ import annotations

import csv
import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from compare import FIELDS, compare
from evaluate import Clusters, clusters_to_pairs, report, scores, true_pairs, truth
from standardise import load

OUT = Path(__file__).resolve().parent.parent / "out" / "linkage"

BLOCKING_RULES = {
    "same phone": lambda r: r["phone"],
    "same national ID": lambda r: r["nid"],
    "same birth date": lambda r: r["dob"],
    "same first name, sex and birth year": lambda r: r["first"] and f"{r['first']}|{r['sex']}|{r['dob'][:4]}",
    "same last name, village and sex": lambda r: r["last"] and f"{r['last']}|{r['village']}|{r['sex']}",
}


def block(records: list[dict]) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    for rule, key in BLOCKING_RULES.items():
        groups = defaultdict(list)
        for r in records:
            k = key(r)
            if k:
                groups[k].append(r["record_id"])
        found = {p for g in groups.values() for p in combinations(sorted(g), 2)}
        print(f"  {rule:38} {len(found):6} pairs")
        pairs |= found
    return pairs


def level_frequencies(vectors: list[dict]) -> dict[str, list[float]]:
    """For each field, the share of pairs at each level (empty fields left out), smoothed."""
    freq = {}
    for field, (_how, levels) in FIELDS.items():
        counts = Counter(v[field] for v in vectors if v[field] is not None)
        total = sum(counts.values())
        freq[field] = [(counts[level] + 0.5) / (total + 0.5 * levels) for level in range(levels)]
    return freq


def train(records: list[dict], vectors: dict, total_pairs: int) -> dict:
    """Fellegi-Sunter weights from unlabelled records: u from random pairs, m from anchor pairs."""
    rng = random.Random(7)
    by_id = {r["record_id"]: r for r in records}
    ids = list(by_id)
    # u: two random records are almost never the same person, so random pairs measure u.
    random_pairs = [tuple(rng.sample(ids, 2)) for _ in range(50_000)]
    u = level_frequencies([compare(by_id[a], by_id[b]) for a, b in random_pairs])
    # m: pairs that share a national ID are the same person, and the ID was typed separately from
    # the rest, so they show how often the other fields agree for one person. The ID's own m comes
    # from pairs that agree exactly on both names, birth date and sex.
    anchors = [v for v in vectors.values() if v["nid"] == 1]
    m = level_frequencies(anchors)
    name_anchors = [v for v in vectors.values()
                    if v["first"] == 3 and v["last"] == 3 and v["dob"] == 4 and v["sex"] == 1]
    m["nid"] = level_frequencies(name_anchors)["nid"]
    weights = {f: [math.log2(m[f][lv] / u[f][lv]) for lv in range(len(u[f]))] for f in FIELDS}
    # The prior: how likely two random records are to match before looking at them. Estimated
    # from a strict rule, assuming that rule finds about 60% of matches.
    strict = sum(1 for v in vectors.values() if v["nid"] == 1 or (v["first"] == 3 and v["dob"] == 4 and v["sex"] == 1))
    prior = strict / 0.6 / total_pairs
    return {"weights": weights, "m": m, "u": u, "prior_bits": math.log2(prior / (1 - prior)),
            "anchors": len(anchors), "name_anchors": len(name_anchors)}


def vetoed(vector: dict) -> bool:
    """Evidence no score should outvote: birth dates years apart, different sexes, or two different
    national IDs. Fellegi-Sunter treats fields as independent; a father and the son named after him
    share name, phone and village, and the score adds all three up as if they were separate clues."""
    return vector["dob"] == 0 or vector["sex"] == 0 or vector["nid"] == 0


def score(model: dict, vector: dict) -> float:
    return sum(model["weights"][f][lv] for f, lv in vector.items() if lv is not None)


def main() -> None:
    records = load()
    by_id = {r["record_id"]: r for r in records}
    ids = list(by_id)
    total_pairs = len(ids) * (len(ids) - 1) // 2
    actual = true_pairs(truth())

    print(f"{len(records)} records make {total_pairs:,} possible pairs. Blocking:")
    candidates = block(records)
    covered = len(candidates & actual)
    print(f"  {'all rules together':38} {len(candidates):6} pairs, {len(candidates) / total_pairs:.2%} of all; "
          f"they include {covered} of the {len(actual)} true pairs ({covered / len(actual):.1%})")

    vectors = {pair: compare(by_id[pair[0]], by_id[pair[1]]) for pair in candidates}
    model = train(records, vectors, total_pairs)
    weights, prior_bits = model["weights"], model["prior_bits"]
    print(f"\nm measured on {model['anchors']} pairs sharing a national ID ({model['name_anchors']} name anchors for the ID itself)")
    print("\nfield     level:  m       u        weight (bits)")
    for f in FIELDS:
        for lv in range(len(weights[f])):
            print(f"{f:8} {lv:5}   {model['m'][f][lv]:.3f}  {model['u'][f][lv]:.5f}  {weights[f][lv]:+6.2f}")
    print(f"\nprior: about {2 ** prior_bits / (1 + 2 ** prior_bits):.6f} ({prior_bits:+.1f} bits); "
          f"a pair is more likely a match than not above {-prior_bits:.1f} bits")

    scored = {pair: score(model, v) for pair, v in vectors.items()}

    print("\nthreshold (bits)  probability")
    for threshold in (6, 10, 14, 18, 22):
        p = 1 / (1 + 2 ** -(threshold + prior_bits))
        report(f"  {threshold:3}             {p:6.3f}", scores({k for k, s in scored.items() if s >= threshold}, actual))
    threshold = -prior_bits + 2                                 # a little above even odds
    accepted = {k for k, s in scored.items() if s >= threshold}
    print(f"\nchosen threshold {threshold:.1f} bits (match probability {1 / (1 + 2 ** -(threshold + prior_bits)):.2f})")
    report("accepted pairs", scores(accepted, actual))
    accepted = {k for k in accepted if not vetoed(vectors[k])}
    report("accepted pairs, after the vetoes", scores(accepted, actual))

    clusters = Clusters(ids)
    for a, b in accepted:
        clusters.join(a, b)
    assignment = clusters.assignment()
    report("after clustering", scores(clusters_to_pairs(assignment), actual))
    sizes = Counter(Counter(assignment.values()).values())
    print(f"clusters: {len(set(assignment.values()))} for {len(set(truth().values()))} real people; sizes {dict(sorted(sizes.items()))}")
    broken = sum(1 for a, b in clusters_to_pairs(assignment) if vetoed(compare(by_id[a], by_id[b])))
    print(f"pairs inside a cluster that veto each other: {broken}")

    # Clustering joins records through a third one, so it can undo a veto: A and B are vetoed, but
    # A matches C and C matches B. Join the strongest pairs first, and refuse a join that would put
    # two records that veto each other in one cluster.
    careful = Clusters(ids)
    members = {i: [i] for i in ids}
    refused = 0
    for a, b in sorted(accepted, key=lambda k: (-scored[k], k)):
        ra, rb = careful.find(a), careful.find(b)
        if ra == rb:
            continue
        if any(vetoed(compare(by_id[x], by_id[y])) for x in members[ra] for y in members[rb]):
            refused += 1
            continue
        careful.join(a, b)
        members[careful.find(a)] = members.pop(ra) + members.pop(rb)
    assignment = careful.assignment()
    report("clusters that respect the vetoes", scores(clusters_to_pairs(assignment), actual))
    print(f"joins refused because they would break a veto: {refused}")

    nasrin = next(r["record_id"] for r in records if r["local_id"] == "CN-000512")
    hospital = next(r["record_id"] for r in records if r["local_id"] == "DH-80431")
    pair = tuple(sorted((nasrin, hospital)))
    print(f"\nCN-000512 'Nasrin Akter' and DH-80431 'Nasreen Akhter': {scored[pair]:+.1f} bits")
    for f, lv in vectors[pair].items():
        print(f"  {f:8} level {lv!s:4}  {'' if lv is None else f'{weights[f][lv]:+.2f}'}")

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "hand_pairs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record_a", "record_b", "bits", *FIELDS])
        for (a, b), s in sorted(scored.items(), key=lambda kv: -kv[1]):
            w.writerow([a, b, f"{s:.2f}", *(vectors[(a, b)][field] for field in FIELDS)])
    with open(OUT / "hand_clusters.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record_id", "cluster"])
        w.writerows(sorted(assignment.items()))


if __name__ == "__main__":
    main()

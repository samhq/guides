"""Measure a linkage against truth.csv: precision, recall and how the clusters came out.

truth.csv says which person each registration belongs to. It exists only because the data is
synthetic. Real projects have no such file; they review a sample of pairs by hand instead (Part 7).
"""
from __future__ import annotations

import csv
from collections import defaultdict
from itertools import combinations

from standardise import TRUTH


def truth() -> dict[str, str]:
    with open(TRUTH, newline="") as f:
        return {row["record_id"]: row["person_id"] for row in csv.DictReader(f)}


def true_pairs(person_of: dict[str, str]) -> set[tuple[str, str]]:
    members = defaultdict(list)
    for record, person in person_of.items():
        members[person].append(record)
    return {pair for group in members.values() for pair in combinations(sorted(group), 2)}


def clusters_to_pairs(cluster_of: dict[str, str]) -> set[tuple[str, str]]:
    members = defaultdict(list)
    for record, cluster in cluster_of.items():
        members[cluster].append(record)
    return {pair for group in members.values() for pair in combinations(sorted(group), 2)}


def scores(predicted: set[tuple[str, str]], actual: set[tuple[str, str]]) -> dict:
    tp = len(predicted & actual)
    precision = tp / len(predicted) if predicted else 1.0
    recall = tp / len(actual) if actual else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"pairs": len(predicted), "correct": tp, "wrong": len(predicted) - tp, "missed": len(actual) - tp,
            "precision": precision, "recall": recall, "f1": f1}


def report(label: str, s: dict) -> None:
    print(f"{label:34} precision {s['precision']:.3f}  recall {s['recall']:.3f}  "
          f"({s['correct']} right, {s['wrong']} wrong, {s['missed']} missed)")


class Clusters:
    """Union-find: records joined by any accepted pair end up in one cluster."""

    def __init__(self, records):
        self.parent = {r: r for r in records}

    def find(self, r: str) -> str:
        while self.parent[r] != r:
            self.parent[r] = self.parent[self.parent[r]]
            r = self.parent[r]
        return r

    def join(self, a: str, b: str) -> None:
        self.parent[self.find(a)] = self.find(b)

    def assignment(self) -> dict[str, str]:
        return {r: self.find(r) for r in self.parent}

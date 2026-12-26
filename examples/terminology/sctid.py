"""Check SNOMED CT identifiers locally: the Verhoeff check digit and the partition identifier.

    python3 sctid.py 398254007 2231000221105 398254008

A valid check digit does not prove the concept exists; only a terminology server or the release
files can tell you that. Standard library only.
"""
import sys

# Verhoeff check, as used for SNOMED CT identifiers
D = [[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],
     [4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],
     [8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]]
P = [[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],
     [9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]]


def valid_sctid(sctid: str) -> bool:
    if not (sctid.isdigit() and 6 <= len(sctid) <= 18):
        return False
    c = 0
    for i, digit in enumerate(reversed(sctid)):
        c = D[c][P[i % 8][int(digit)]]
    return c == 0


def describe(sctid: str) -> str:
    partition = sctid[-3:-1]
    kind = {"0": "concept", "1": "description", "2": "relationship"}.get(partition[1], "unknown kind")
    if partition[0] == "0":
        return f"{kind}, short format"
    return f"{kind}, long format, namespace {sctid[-10:-3]}"


for s in sys.argv[1:]:
    print(s, valid_sctid(s), describe(s) if valid_sctid(s) else "")

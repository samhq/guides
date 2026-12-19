"""Group coded records by SNOMED CT hierarchy, for analytics.

Each reporting group is an ECL expression. The script expands each group once on the
terminology server, then counts records whose code is in the group. A record can count
in more than one group, because the groups nest.

    python3 rollup.py
"""
from collections import Counter

import tx

SCT = "http://snomed.info/sct"

GROUPS = {
    "Any pre-eclampsia": "<< 398254007 |Pre-eclampsia|",
    "Severe pre-eclampsia (any kind)": "<< 46764007 |Severe pre-eclampsia|",
    "Eclampsia": "<< 15938005 |Eclampsia|",
}

# Diagnosis codes as they arrived from three facilities.
RECORDS = ["46764007", "95605009", "41114007", "398254007", "46764007", "15938005", "38341003"]


def members(ecl):
    valueset = {"resourceType": "ValueSet", "compose": {"include": [
        {"system": SCT, "filter": [{"property": "constraint", "op": "=", "value": ecl}]}]}}
    return {c["code"] for c in tx.expand(valueset).get("expansion", {}).get("contains", [])}


def main():
    groups = {name: members(ecl) for name, ecl in GROUPS.items()}
    counts = Counter()
    for code in RECORDS:
        hits = [name for name, codes in groups.items() if code in codes]
        for name in hits:
            counts[name] += 1
        print(f"{code:<10} {', '.join(hits) or '(no group)'}")
    print()
    for name in GROUPS:
        print(f"{name:<32} {counts[name]}")


if __name__ == "__main__":
    main()

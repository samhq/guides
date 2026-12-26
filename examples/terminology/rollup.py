"""Group coded records by hierarchy, for analytics, on the guide's invented teaching codes.

The codes here (T-1211 and so on) are INVENTED teaching codes with made-up names, not SNOMED CT: load them first
with `python3 teaching_codes.py`. Each reporting group is "this concept and every kind of it", an
`is-a` filter. The script expands each group once on the local FHIR server, then counts records
whose code is in the group. A record can count in more than one group, because the groups nest.

    python3 rollup.py

The server is http://localhost:8080/fhir, or the FHIR base URL in TEACHING_FHIR.
"""
from collections import Counter

import tx
from teaching_codes import SERVER, URL

GROUPS = {
    "Any example disorder A": "T-1211",       # Example disorder A
    "Severe form of A (any kind)": "T-1213",  # Severe form of example disorder A
    "Example disorder B": "T-1230",           # Example disorder B
}

# Diagnosis codes as they arrived from three facilities (invented teaching codes).
RECORDS = ["T-1213", "T-1214", "T-1212", "T-1211", "T-1213", "T-1230", "T-1200"]


def members(code):
    valueset = {"resourceType": "ValueSet", "compose": {"include": [
        {"system": URL, "filter": [{"property": "concept", "op": "is-a", "value": code}]}]}}
    return {c["code"] for c in tx.expand(valueset, server=SERVER).get("expansion", {}).get("contains", [])}


def main():
    groups = {name: members(code) for name, code in GROUPS.items()}
    counts = Counter()
    for code in RECORDS:
        hits = [name for name, codes in groups.items() if code in codes]
        for name in hits:
            counts[name] += 1
        print(f"{code:<8} {', '.join(hits) or '(no group)'}")
    print()
    for name in GROUPS:
        print(f"{name:<32} {counts[name]}")


if __name__ == "__main__":
    main()

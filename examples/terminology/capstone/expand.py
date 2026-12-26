"""Step 1: expand the four value sets on a terminology server.

    python3 expand.py                    # expand, save to out/, print a summary
    python3 expand.py --update-expected  # also rewrite expected/codes.json

Each expansion is saved to out/<id>.json. out/ is not kept in git, because its SNOMED CT lists
come from SNOMED CT's hierarchy, which is outside the free Global Patient Set (guide, Part 4).
expected/codes.json keeps the codes of the other code systems (each ICD-11 entry with its code,
entity id, title and URI) and, for SNOMED CT, only the size of each list.
"""
import sys
from collections import Counter

from common import EXPECTED, code_list, published, save, short, valuesets
import tx


def main():
    print(f"server: {tx.TX}\n")
    all_codes = {}
    for vs_id, vs in valuesets().items():
        expansion = tx.expand(vs, excludeNested=True)
        save(f"out/{vs_id}.json", expansion)
        codes = code_list(expansion)
        all_codes[vs_id] = codes
        used = [p.get("valueUri") or p.get("valueString") for p in expansion["expansion"].get("parameter", [])
                if p["name"] == "used-codesystem"]
        total = expansion["expansion"].get("total", len(expansion["expansion"].get("contains", [])))
        print(f"{vs_id}: {total} codes")
        per_system = Counter(c["system"] for c in expansion["expansion"].get("contains", []))
        for system, count in sorted(per_system.items(), key=lambda kv: short(kv[0])):
            print(f"  {short(system):9} {count:3}")
        for u in used:
            system, _, version = u.partition("|")
            print(f"  {short(system):9} version {version}")
        print()
    if "--update-expected" in sys.argv:
        save("expected/codes.json", published(all_codes))
        print(f"wrote {EXPECTED / 'codes.json'}")


if __name__ == "__main__":
    try:
        main()
    except tx.TerminologyError as e:  # the server could not do it: say so in one line
        sys.exit(f"expand.py: {e}")

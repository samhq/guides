"""Check your own work for the capstone's practice tasks (guide, Part 13).

    python3 practice.py valueset my-preeclampsia.json   # your value set against the capstone's
    python3 practice.py map my-map.json                 # your map for practice/codes.csv

Both ask the terminology server (tx.fhir.org unless TX says otherwise) and exit 1 if something
is wrong. Keep your files outside valuesets/ and local/, for example in a folder of your own.
"""
import csv
import json
import sys

from common import HERE, code_list, members, short, valuesets
import tx


def check_valueset(path):
    mine = json.loads(open(path).read())
    target = valuesets()["preeclampsia-conditions"]
    got, want = code_list(tx.expand(mine, excludeNested=True)), code_list(tx.expand(target, excludeNested=True))
    got = {system: members(entries) for system, entries in got.items()}  # ICD-11: short code and entity id
    want = {system: members(entries) for system, entries in want.items()}
    same = True
    for system in sorted(set(got) | set(want), key=short):
        extra = sorted(got.get(system, set()) - want.get(system, set()))
        missing = sorted(want.get(system, set()) - got.get(system, set()))
        print(f"{short(system):9} yours {len(got.get(system, [])):3}  capstone {len(want.get(system, [])):3}")
        if extra:
            print(f"          only in yours: {', '.join(extra)}")
        if missing:
            print(f"          missing from yours: {', '.join(missing)}")
        same = same and not extra and not missing
    print("\nYour value set gives the same codes as the capstone's." if same else
          "\nYour value set differs. Each difference is a boundary decision: make it on purpose, and write it in the description.")
    return same


def check_map(path):
    cm = json.loads(open(path).read())
    with open(HERE / "practice" / "codes.csv", newline="") as f:
        codes = list(csv.DictReader(f))
    sets = valuesets()
    ok = True
    for local in codes:
        targets = [{"system": g.get("target"), **t} for g in cm.get("group", []) for e in g.get("element", [])
                   if e.get("code") == local["code"] for t in e.get("target", [])]
        if len(targets) != 1:
            print(f"{local['code']:10} FAIL  {len(targets)} entries in the map, expected exactly 1")
            ok = False
            continue
        t = targets[0]
        found = tx.lookup(t["system"], t["code"]).get("display", [None])[0]
        member = tx.validate_code(sets[local["needed_in"]], t["system"], t["code"]).get("result", [False])[0]
        problems = []
        if found is None:
            problems.append(f"{t['code']} is not a code in {short(t['system'])}")
        elif found != t.get("display"):
            problems.append(f"the display should be '{found}'")
        if not member:
            problems.append(f"{t['code']} is not in {local['needed_in']}")
        if t.get("equivalence") != "equivalent":
            problems.append(f"equivalence is '{t.get('equivalence')}'; these two have an exact match")
        print(f"{local['code']:10} {'ok   ' if not problems else 'FAIL '} {short(t['system'])} {t['code']}"
              + ("" if not problems else "  (" + "; ".join(problems) + ")"))
        ok = ok and not problems
    print("\nYour map is right." if ok else "\nFix the entries marked FAIL and run it again.")
    return ok


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("valueset", "map"):
        sys.exit(__doc__)
    sys.exit(0 if (check_valueset if sys.argv[1] == "valueset" else check_map)(sys.argv[2]) else 1)

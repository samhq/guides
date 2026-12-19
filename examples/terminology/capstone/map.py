"""Step 3: map the clinic's local codes to standard codes, and check the map.

    python3 map.py            # translate every clinic code, then check each target on the server
    python3 map.py --offline  # translate and check against expected/codes.json only

Checks: every local code is in the map exactly once; every target code exists, with the right
display; and targets land in the value set the clinic needs them for.
"""
import sys

from common import clinic_codes, load, short
import tx

# Which value set each kind of local code has to end up in, if it is in scope.
NEEDED_IN = {
    "MR": "measles-vaccines", "MMR": "measles-vaccines", "MEAS": "measles-vaccines", "MCV-UNK": "measles-vaccines",
    "LAB-MIGM": "measles-confirmation-tests", "LAB-MPCR": "measles-confirmation-tests",
    "BP-SYS": "preeclampsia-observations", "BP-DIA": "preeclampsia-observations", "UPROT": "preeclampsia-observations",
    "DX-PE": "preeclampsia-conditions", "DX-PE-SEV": "preeclampsia-conditions",
}


def translate(conceptmap, code):
    """What ConceptMap/$translate does, for one source code: every target, from every group."""
    found = []
    for group in conceptmap["group"]:
        for element in group["element"]:
            if element["code"] == code:
                for target in element.get("target", []):
                    found.append({"system": group.get("target"), **target})
    return found


def main():
    use_server = "--offline" not in sys.argv
    cm = load("local/conceptmap.json")
    expected = load("expected/codes.json")
    problems = []
    rows = []
    for local in clinic_codes():
        targets = translate(cm, local["code"])
        if len(targets) != 1:
            problems.append(f"{local['code']}: {len(targets)} entries in the map, expected exactly 1")
            continue
        t = targets[0]
        check = ""
        if t["equivalence"] == "unmatched":
            check = "no target (out of scope)"
        else:
            if use_server:
                p = tx.lookup(t["system"], t["code"])
                display = p.get("display", [None])[0]
                if display is None:
                    problems.append(f"{local['code']}: target {t['code']} not found in {short(t['system'])}")
                elif display != t.get("display"):
                    problems.append(f"{local['code']}: display for {t['code']} is '{display}', map says '{t.get('display')}'")
            vs = NEEDED_IN.get(local["code"])
            if vs:
                ok = t["code"] in expected[vs].get(t["system"], [])
                check = f"in {vs}" if ok else f"NOT in {vs}"
                if not ok:
                    problems.append(f"{local['code']}: target {t['code']} is not in {vs}")
            else:
                check = "valid code; not needed in a value set"
        rows.append((local["code"], local["display"], t["equivalence"], short(t["system"]), t.get("code", "-"), check))

    for code, display, equivalence, system, target, check in rows:
        print(f"{code:10} {display:36} {equivalence:10} {system:9} {target:14} {check}")
    print()
    if problems:
        print("Problems:")
        for p in problems:
            print(f"  {p}")
        sys.exit(1)
    print(f"All {len(rows)} local codes are mapped or marked unmatched, and every target checks out"
          + (" on the server." if use_server else " against expected/codes.json."))


if __name__ == "__main__":
    main()

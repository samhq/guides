"""Step 3: map the clinic's local codes to standard codes, and check the map.

    python3 map.py            # translate every clinic code, then check each target on the server
    python3 map.py --offline  # translate and check against expected/codes.json only

Checks: every local code is in the map exactly once; every target code exists, with the right
display; and targets land in the value set the clinic needs them for. Online, the server answers
membership ($validate-code, with the value set sent in the request). Offline, expected/codes.json
answers it, except for SNOMED CT targets, which are "not checked": the file holds no SNOMED CT lists.
Online differences from the server's current release (a target not found, another display, not in
its value set) are listed, and make the exit status 1 only with LIVE_CHECKS=1.
"""
import os
import sys

from common import NOT_CHECKED, SNOMED, clinic_codes, load, members, short, valuesets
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
    sets = valuesets()
    problems = []
    # Differences from the server's current releases: a target that is not found, has another display, or is
    # not in its value set. A new release can cause any of them; the map should then be updated, but only a
    # run with LIVE_CHECKS=1 treats them as failures, so that a release on a public server does not fail CI.
    drift = []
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
                    drift.append(f"{local['code']}: target {t['code']} not found in {short(t['system'])}")
                elif display != t.get("display"):
                    drift.append(f"{local['code']}: display for {t['code']} is '{display}', map says '{t.get('display')}'")
            vs = NEEDED_IN.get(local["code"])
            if vs and not use_server and t["system"] == SNOMED:
                check = NOT_CHECKED
            elif vs:
                if use_server:
                    ok = tx.validate_code(sets[vs], t["system"], t["code"]).get("result", [False])[0]
                else:
                    ok = t["code"] in members(expected[vs].get(t["system"], []))
                check = f"in {vs}" if ok else f"NOT in {vs}"
                if not ok:
                    # Offline, the stored list is the repository's own: a miss is a mistake in the map.
                    (drift if use_server else problems).append(f"{local['code']}: target {t['code']} is not in {vs}")
            else:
                check = "valid code; not needed in a value set"
        rows.append((local["code"], local["display"], t["equivalence"], short(t["system"]), t.get("code", "-"), check))

    for code, display, equivalence, system, target, check in rows:
        print(f"{code:10} {display:36} {equivalence:10} {system:9} {target:14} {check}")
    print()
    if drift:
        print("Differences from the server's current release (update the map):")
        for d in drift:
            print(f"  {d}")
        print()
        if os.environ.get("LIVE_CHECKS") == "1":
            problems += drift
    if problems:
        print("Problems:")
        for p in problems:
            print(f"  {p}")
        sys.exit(1)
    if use_server and drift:
        print(f"All {len(rows)} local codes are mapped or marked unmatched; {len(drift)} difference(s) from the "
              "server's current release (above), which fail the run only with LIVE_CHECKS=1.")
    elif use_server:
        print(f"All {len(rows)} local codes are mapped or marked unmatched, and every target checks out on the server.")
    else:
        unchecked = sum(row[-1] == NOT_CHECKED for row in rows)
        print(f"All {len(rows)} local codes are mapped or marked unmatched; every target checked against "
              f"expected/codes.json is in its value set, and {unchecked} SNOMED CT targets are not checked offline.")


if __name__ == "__main__":
    main()

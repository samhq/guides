"""Step 2: check coded records against the value sets.

    python3 validate.py            # ask the terminology server ($validate-code), one call per record
    python3 validate.py --offline  # use the code lists in expected/codes.json, no network

The server checks the display too; the offline check can only check membership. Offline, a SNOMED CT
code is "not checked": expected/codes.json holds no SNOMED CT lists (they come from SNOMED CT's
hierarchy, outside the free Global Patient Set), and a check that cannot tell must not answer.
"""
import sys

from common import SNOMED, load, members, short, valuesets
import tx


def online(record, vs):
    p = tx.validate_code(vs, record["system"], record["code"], record.get("display"))
    result = p.get("result", [False])[0]
    message = " ".join(m for m in p.get("message", []) if m)
    normalized = p.get("normalized-code", [None])[0]
    if result:
        return "valid", normalized and f"normalised to {normalized}" or ""
    if "Wrong Display Name" in message or "display" in message.lower() and "not in the value set" not in message:
        right = p.get("display", [None])[0]
        return "wrong display", f"record says '{record.get('display')}'" + (f", code system says '{right}'" if right else "")
    if "not in the value set" in message or "is not in the value set" in message:
        return "not in value set", ""
    return "not valid", message[:90]


def offline(record, codes):
    if record["system"] == SNOMED:
        return "not checked", "SNOMED CT: run online"
    in_set = record["code"] in members(codes.get(record["system"], []))
    return ("valid" if in_set else "not in value set"), ""


def main():
    use_server = "--offline" not in sys.argv
    sets = valuesets()
    expected_codes = load("expected/codes.json")
    print(f"checking against {'the server ' + tx.TX if use_server else 'expected/codes.json'}\n")
    results = {}
    for r in load("records.json"):
        if use_server:
            outcome, detail = online(r, sets[r["valueSet"]])
        else:
            outcome, detail = offline(r, expected_codes[r["valueSet"]])
        results[r["id"]] = outcome
        # One line per record, whatever the server answers, with any detail in brackets at the end.
        print(f"{r['id']:6} {short(r['system']):9} {r['code']:14} {outcome:17} {r['note']}" + (f"  ({detail})" if detail else ""))
    return results


if __name__ == "__main__":
    main()

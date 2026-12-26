"""Offline checks for CI: no terminology server needed.

    python3 verify.py            # offline checks only
    python3 verify.py --online   # also re-expand on the server and compare with expected/codes.json
                                 # (codes, titles and counts only with LIVE_CHECKS=1; otherwise the shape)

1. Every value set is well formed and has a canonical URL and version.
2. Offline validation of records.json gives the results in expected/validation.json.
3. The clinic map covers every local code once, and its targets land in the right value sets
   (offline, SNOMED CT targets are not checked: expected/codes.json holds no SNOMED CT lists).
4. (--online) Expanding the value sets today gives the codes in expected/codes.json: every code,
   with its title and URI for ICD-11, for the other code systems; for SNOMED CT, the same number.
"""
import contextlib
import io
import subprocess
import sys

from common import HERE, SNOMED, clinic_codes, code_list, load, valuesets

failures = 0


def check(ok, message):
    global failures
    print(("ok   " if ok else "FAIL ") + message)
    failures += 0 if ok else 1


def quietly(fn):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn()


def main():
    sets = valuesets()
    for vs_id, vs in sets.items():
        check(vs.get("url", "").endswith(f"/ValueSet/{vs_id}") and vs.get("version") and vs["compose"]["include"],
              f"value set {vs_id} has a url, a version and a compose")

    import validate
    argv, sys.argv = sys.argv, ["validate.py", "--offline"]
    results = quietly(validate.main)
    sys.argv = argv
    expected = load("expected/validation.json")
    check(results == expected, f"offline validation of {len(results)} records matches expected/validation.json")

    run = subprocess.run([sys.executable, str(HERE / "map.py"), "--offline"], capture_output=True, text=True)
    check(run.returncode == 0, "every clinic code is mapped once, and every target that can be checked offline is in its value set")
    mapped = {e["code"] for g in load("local/conceptmap.json")["group"] for e in g["element"]}
    check(mapped == {c["code"] for c in clinic_codes()}, "the map and the clinic code list have the same codes")

    if "--online" in sys.argv:
        import os
        import tx
        live = os.environ.get("LIVE_CHECKS") == "1"
        codes = load("expected/codes.json")
        for vs_id, vs in sets.items():
            now = code_list(tx.expand(vs, excludeNested=True))
            want = codes[vs_id]
            others = {s: c for s, c in now.items() if s != SNOMED}
            wanted = {s: c for s, c in want.items() if s != SNOMED}
            if live:
                # Codes, ICD-11 titles and SNOMED CT counts come from the server's current releases.
                check(others == wanted, f"expanding {vs_id} today gives the same non-SNOMED CT codes as expected/codes.json")
                if vs_id in codes["_snomed_counts"] or SNOMED in now:
                    count, got = codes["_snomed_counts"].get(vs_id, 0), len(now.get(SNOMED, []))
                    check(got == count, f"expanding {vs_id} today gives {count} SNOMED CT codes, as expected/codes.json says"
                          + ("" if got == count else f" (today: {got})"))
            else:
                # Without LIVE_CHECKS=1, a new release on the server must not fail this check: compare the shape
                # of the answer only (the same code systems, codes in each, ICD-11 entries with title and URI).
                shaped = (set(others) == set(wanted) and all(others.values())
                          and all(e.get("title") and e.get("uri") for e in others.get("http://id.who.int/icd/release/11/mms", [])))
                check(shaped, f"expanding {vs_id} today works, with codes from the same other code systems as "
                              "expected/codes.json (compared code by code with LIVE_CHECKS=1)")
                if vs_id in codes["_snomed_counts"] or SNOMED in now:
                    check(bool(now.get(SNOMED)) and vs_id in codes["_snomed_counts"],
                          f"expanding {vs_id} today gives SNOMED CT codes (their number compared with LIVE_CHECKS=1)")

    print()
    if failures:
        print(f"{failures} check(s) failed")
        sys.exit(1)
    print("All checks pass.")


if __name__ == "__main__":
    main()

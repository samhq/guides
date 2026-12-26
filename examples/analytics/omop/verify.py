"""Compare the OMOP example outputs with omop/expected/.

    python3 omop/verify.py            # exits with an error if any output differs
    python3 omop/verify.py --update   # accept the current outputs as expected
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "omop" / "out"
EXPECTED = HERE / "expected"
# Generated at run time and not committed to expected/: the query walks SNOMED CT's hierarchy, so
# the site keeps only its counts (AUTHORING.md, "Licences"). They are checked here, and on the page.
RUN_TIME = {"vocab_03_descendants.csv": "records_for_concept,records_with_descendants\n1001,20033\n"}

if __name__ == "__main__":
    outputs = sorted(OUT.glob("*.csv"))
    if not outputs:
        sys.exit("no outputs: run python3 omop/run.py first")
    if "--update" in sys.argv:
        EXPECTED.mkdir(exist_ok=True)
        for f in EXPECTED.glob("*.csv"):
            f.unlink()
        kept = [f for f in outputs if f.name not in RUN_TIME]
        for f in kept:
            shutil.copy(f, EXPECTED / f.name)
        print(f"updated {len(kept)} expected files ({', '.join(RUN_TIME)} is checked in this script instead)")
        sys.exit()
    bad = 0
    names = {f.name for f in outputs} | {f.name for f in EXPECTED.glob("*.csv")} | set(RUN_TIME)
    for name in sorted(names):
        got, want = OUT / name, EXPECTED / name
        if not got.exists() or not (want.exists() or name in RUN_TIME):
            print(f"MISSING {name}")
            bad += 1
        elif got.read_text() != (RUN_TIME[name] if name in RUN_TIME else want.read_text()):
            print(f"DIFFERS {name}")
            bad += 1
        else:
            print(f"ok      {name}")
    sys.exit(f"{bad} output(s) differ" if bad else 0)

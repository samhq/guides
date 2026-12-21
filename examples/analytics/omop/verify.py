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

if __name__ == "__main__":
    outputs = sorted(OUT.glob("*.csv"))
    if not outputs:
        sys.exit("no outputs: run python3 omop/run.py first")
    if "--update" in sys.argv:
        EXPECTED.mkdir(exist_ok=True)
        for f in EXPECTED.glob("*.csv"):
            f.unlink()
        for f in outputs:
            shutil.copy(f, EXPECTED / f.name)
        print(f"updated {len(outputs)} expected files")
        sys.exit()
    bad = 0
    names = {f.name for f in outputs} | {f.name for f in EXPECTED.glob("*.csv")}
    for name in sorted(names):
        got, want = OUT / name, EXPECTED / name
        if not got.exists() or not want.exists():
            print(f"MISSING {name}")
            bad += 1
        elif got.read_text() != want.read_text():
            print(f"DIFFERS {name}")
            bad += 1
        else:
            print(f"ok      {name}")
    sys.exit(f"{bad} output(s) differ" if bad else 0)

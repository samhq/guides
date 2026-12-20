"""Check the pipeline's outputs against the expected results in expected/.

    python3 verify.py                 # after run.py
    python3 verify.py --update        # copy the current outputs to expected/ (after checking them!)

The pipeline is deterministic: Synthea runs with fixed seeds and a fixed end date, every
table is sorted, and the demonstration key is used for pseudonyms. So the outputs must
match exactly. CI runs run.py and then this script.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "out"
EXPECTED = HERE / "expected"
FILES = [
    "indicator_mcv1.csv", "indicator_hypertension.csv",
    "quality_views.csv", "quality_views_faulty.csv",
    "publish/extract_generalised.csv",
    "publish/release_mcv1.csv", "publish/release_hypertension.csv",
    "bad_example_rounded_mcv1.csv",
]


def main():
    if "--update" in sys.argv:
        EXPECTED.mkdir(exist_ok=True)
        for f in FILES:
            (EXPECTED / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(OUT / f, EXPECTED / f)
        print(f"copied {len(FILES)} files to expected/")
        return 0
    bad = 0
    for f in FILES:
        got, want = (OUT / f).read_text(), (EXPECTED / f).read_text()
        if got == want:
            print(f"ok   {f} ({len(want.splitlines()) - 1} rows)")
        else:
            bad += 1
            g, w = got.splitlines(), want.splitlines()
            first = next((i for i, (a, b) in enumerate(zip(g, w)) if a != b), min(len(g), len(w)))
            print(f"FAIL {f}: first difference at line {first + 1}")
            print(f"     expected: {w[first] if first < len(w) else '(end of file)'}")
            print(f"     got:      {g[first] if first < len(g) else '(end of file)'}")
    print(f"\n{bad} of {len(FILES)} outputs differ." if bad else f"\nAll {len(FILES)} outputs match.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

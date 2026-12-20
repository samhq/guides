"""Run the whole pipeline, step by step.

    python3 run.py            # everything, from generating the data to the released tables
    python3 run.py --skip-generate   # reuse data/synthea from an earlier run

Steps: generate.py, load.py, quality.py (stops the pipeline on a stopping fault, before
any model runs), build.py, make_faulty.py and quality.py on the faulty copy (expected to stop: that is the
point), deidentify.py, release.py.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def step(*args, expect_fail=False):
    print(f"\n$ python3 {' '.join(args)}", flush=True)
    code = subprocess.run([sys.executable, *args], cwd=HERE).returncode
    if code != 0 and not expect_fail:
        sys.exit(f"step failed: {' '.join(args)}")
    if code == 0 and expect_fail:
        sys.exit(f"expected the quality checks to stop on the faulty data: {' '.join(args)}")


if __name__ == "__main__":
    if "--skip-generate" not in sys.argv:
        step("generate.py")
    step("load.py")
    step("quality.py")   # checks the views; stops the pipeline before any model runs
    step("build.py")
    step("make_faulty.py")
    step("load.py", "--source", "data/faulty", "--out", "data/views_faulty")
    step("quality.py", "--views", "data/views_faulty", expect_fail=True)
    step("deidentify.py", "--demo-key")
    step("release.py")

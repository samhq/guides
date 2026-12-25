"""Run the machine learning part's commands and check every output block on its page.

    python3 ml/check.py

Runs ml/train.py, ml/subgroups.py and ml/exercises.py, then checks that each line of every
```text block in the guide's machine-learning.md is printed by one of them, and that the
answers quoted in "Things to try" are what exercises.py prints. Run in CI after run.py.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PAGE = HERE.parent.parent / "src/content/docs/analytics/machine-learning.md"

out = ""
for script in ("ml/train.py", "ml/subgroups.py", "ml/exercises.py"):
    run = subprocess.run([sys.executable, script], cwd=HERE, capture_output=True, text=True)
    if run.returncode != 0:
        print(f"FAIL {script}: exit {run.returncode}\n{run.stderr[-2000:]}")
        sys.exit(1)
    print(f"ok   {script} ran")
    out += run.stdout

failed = 0
blocks = re.findall(r"```text\n(.*?)```", PAGE.read_text(), re.S)
for block in blocks:
    for line in block.rstrip().split("\n"):
        if line.strip() and line.rstrip() not in out:
            failed += 1
            print(f"FAIL page line not in the output: {line}")
print(f"{'ok  ' if not failed else 'FAIL'} {len(blocks)} output blocks on the page")

answers = ["147 flagged, sensitivity 62.8%, PPV 78.2%", "predicted 49.9%, observed 52.3%, AUROC 0.931",
           "AUROC 0.663", "500 trees: confidence 0.938 on members, 0.844 on others; attack advantage 0.169",
           "confidence 0.798 on members, 0.794 on others; attack advantage 0.032"]
for a in answers:
    if a not in out:
        failed += 1
        print(f"FAIL exercise answer not printed: {a}")
print(f"{'ok  ' if not failed else 'FAIL'} {len(answers)} exercise answers")
sys.exit(1 if failed else 0)

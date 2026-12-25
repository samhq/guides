"""Run the machine learning part's commands and check every output block on its page.

    python3 ml/check.py

Runs ml/train.py, ml/subgroups.py and ml/exercises.py, then checks that each line of every
```text block in the guide's machine-learning.md is printed by one of them, that the
answers quoted in "Things to try" are what exercises.py prints, and that the page's
RiskAssessment is the file train.py wrote, with its probability as a percentage. Run in CI
after run.py.
"""
import json
import re
import subprocess
import sys
from decimal import Decimal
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

# The RiskAssessment: the page shows the file train.py wrote, and its probability is on R4's scale.
# R4 defines probabilityDecimal as a percentage (max 100), so a risk of 0.999 must be written 99.9.
written = json.loads((HERE / "data/out/ml/risk-assessment.json").read_text(), parse_float=Decimal)
shown = [b for b in (json.loads(j, parse_float=Decimal) for j in re.findall(r"```json\n(.*?)```", PAGE.read_text(), re.S))
         if b.get("resourceType") == "RiskAssessment"]
if shown != [written]:
    failed += 1
    print("FAIL the page's RiskAssessment is not the risk-assessment.json train.py wrote")
else:
    print("ok   the page's RiskAssessment is the risk-assessment.json train.py wrote")
risk = Decimal(re.search(r"highest predicted risk in \d{4}: (\d\.\d+)", out).group(1))
value = written["prediction"][0]["probabilityDecimal"]
if value != risk * 100 or not 0 <= value <= 100:
    failed += 1
    print(f"FAIL probabilityDecimal {value} is not the risk {risk} as a percentage (R4: 0 to 100)")
else:
    print(f"ok   probabilityDecimal {value} is the risk {risk} as a percentage (R4: 0 to 100)")
sys.exit(1 if failed else 0)

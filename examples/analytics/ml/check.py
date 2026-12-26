"""Run the machine learning part's commands and check every output block on its page.

    python3 ml/check.py

First runs ml/train.py and ml/exercises.py in two time zones far from UTC and checks that they
print the same as in UTC: the scripts take dates in UTC, so the numbers must not depend on where
the reader is. Then runs ml/train.py, ml/subgroups.py and ml/exercises.py, and checks that each
line of every ```text block in the guide's machine-learning.md is printed by one of them, that
the answers quoted in "Things to try" are what exercises.py prints, and that the page's
RiskAssessment is the file train.py wrote, with its probability as a percentage. Run in CI
after run.py.
"""
import json
import os
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PAGE = HERE.parent.parent / "src/content/docs/analytics/machine-learning.md"
# Zones on both sides of UTC, 25 hours apart, so a reading near midnight UTC falls on another day
# in at least one of them.
ZONES = ("Pacific/Kiritimati", "Pacific/Pago_Pago")


def run(script: str, tz: str) -> str:
    done = subprocess.run([sys.executable, script], cwd=HERE, capture_output=True, text=True,
                          env=dict(os.environ, TZ=tz))
    if done.returncode != 0:
        print(f"FAIL {script} (TZ={tz}): exit {done.returncode}\n{done.stderr[-2000:]}")
        sys.exit(1)
    return done.stdout


failed = 0
for tz in ZONES:
    # Fail closed: the comparison proves nothing unless DuckDB really starts in that zone.
    probe = "import duckdb; print(duckdb.sql(\"SELECT current_setting('TimeZone')\").fetchall()[0][0])"
    seen = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True,
                          env=dict(os.environ, TZ=tz)).stdout.strip()
    if seen != tz:
        failed += 1
        print(f"FAIL TZ={tz} did not reach DuckDB (its time zone was {seen!r})")
        continue
    for script in ("ml/train.py", "ml/exercises.py"):
        same = run(script, tz) == run(script, "UTC")
        failed += not same
        print(f"{'ok  ' if same else 'FAIL'} {script} prints the same with TZ={tz} as with TZ=UTC")

out = ""
for script in ("ml/train.py", "ml/subgroups.py", "ml/exercises.py"):
    out += run(script, os.environ.get("TZ", "UTC"))
    print(f"ok   {script} ran")

page_failed = 0
blocks = re.findall(r"```text\n(.*?)```", PAGE.read_text(), re.S)
for block in blocks:
    for line in block.rstrip().split("\n"):
        # "..." marks a visible trim, as in scripts/check-outputs.py
        if line.strip() not in ("", "...") and line.rstrip() not in out:
            page_failed += 1
            print(f"FAIL page line not in the output: {line}")
print(f"{'ok  ' if not page_failed else 'FAIL'} {len(blocks)} output blocks on the page")
failed += page_failed

answers = ["146 flagged, sensitivity 63.5%, PPV 77.4%", "predicted 49.8%, observed 52.1%, AUROC 0.932",
           "AUROC 0.665", "500 trees: confidence 0.939 on members, 0.847 on others; attack advantage 0.171",
           "confidence 0.794 on members, 0.789 on others; attack advantage 0.033"]
missing = [a for a in answers if a not in out]
for a in missing:
    print(f"FAIL exercise answer not printed: {a}")
print(f"{'ok  ' if not missing else 'FAIL'} {len(answers)} exercise answers")
failed += len(missing)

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

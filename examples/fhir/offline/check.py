"""Run the offline-first part's commands and check every output block on its page.

    python3 offline/check.py [FHIR base URL, default http://localhost:8080/fhir]

Runs offline/run.py, offline/test_merge.py and offline/exercises.py from examples/fhir, then
checks that every line of each ```text block in the guide's offline-first-apps.md is printed by
one of them, and that the answers quoted in "Things to try" are printed. Run in CI.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PAGE = HERE.parent.parent / "src/content/docs/fhir/offline-first-apps.md"
args = sys.argv[1:]

out = ""
for script in ("offline/run.py", "offline/test_merge.py", "offline/exercises.py"):
    run = subprocess.run([sys.executable, script, *([] if "test_merge" in script else args)],
                         cwd=HERE, capture_output=True, text=True)
    if run.returncode != 0:
        print(f"FAIL {script}: exit {run.returncode}\n{run.stdout[-2000:]}\n{run.stderr[-2000:]}")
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

answers = ["1. resend after a lost answer: {'sent': 0, 'updated': 0, 'merged': 1, 'conflicts': 0}",
           "new versions on the server: 1;",
           "'conflicts': 1}; for a person: ['deleted on the server']; still on the device: False"]
for a in answers:
    if a not in out:
        failed += 1
        print(f"FAIL exercise answer not printed: {a}")
print(f"{'ok  ' if not failed else 'FAIL'} {len(answers)} exercise answers")
sys.exit(1 if failed else 0)

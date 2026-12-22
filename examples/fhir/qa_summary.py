"""Prints the counts from the IG Publisher's QA report, and its messages about the IG's
resources (not about rendered pages), and fails if the report has errors.

    python3 qa_summary.py ig/output
"""
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
qa = json.loads((out / "qa.json").read_text())
counts = {k: qa.get(k) for k in ("errs", "warnings", "hints") if k in qa}
print("IG Publisher QA:", ", ".join(f"{v} {k}" for k, v in counts.items()) or qa)
print(f"  tool: {qa.get('tool')}")
txt = out / "qa.txt"
if txt.exists():
    for line in txt.read_text(errors="ignore").splitlines():
        if line.startswith(("ERROR", "WARNING", "INFORMATION")) and ".html" not in line:
            print("  " + line[:300])
sys.exit(1 if counts.get("errs") else 0)

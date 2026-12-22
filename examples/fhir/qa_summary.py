"""Prints the counts from the IG Publisher's QA report and fails if it found errors.

    python3 qa_summary.py ig/output/qa.json
"""
import json
import sys

qa = json.load(open(sys.argv[1]))
counts = {k: qa.get(k) for k in ("errs", "warnings", "hints") if k in qa}
print("IG Publisher QA:", ", ".join(f"{v} {k}" for k, v in counts.items()) or qa)
for key in ("tool", "version", "date"):
    if key in qa:
        print(f"  {key}: {qa[key]}")
sys.exit(1 if counts.get("errs") else 0)

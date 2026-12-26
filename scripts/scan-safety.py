#!/usr/bin/env python3
"""Scan the example code for two patterns that break AUTHORING.md's "Example code" rules.

- Decimals through binary floats: `float(`, `parseFloat(` and `Number(` turn a FHIR decimal such as
  1.10 into 1.1. Use Decimal (Python) or keep the string (JavaScript).
- FHIR searches for clinical results with no status filter: an `Observation?` search whose line has
  no `status=` (or `status:not=`) also returns `entered-in-error` records; a search that asks for
  `status=entered-in-error` itself is flagged too.

What it cannot see: floats made by a JSON parser (`json.loads`, `response.json()`, `JSON.parse`
without a decimal hook), and searches whose parameters are passed separately (`params={...}`).
Passing this scan is not proof that the rules hold.

A line that is safe for a reason the scan cannot see says why, in a comment on the same line or in
a comment-only line just above it:

    total = float(len(rows))  # safety-ok: a count, not a decimal from health data

    python3 scripts/scan-safety.py

Findings fail (exit 1) only for guides listed in scripts/strict-guides.txt; for the others they
are reported.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checks_common import REPO, guide_of_example, strict_guides  # noqa: E402

FLOAT = re.compile(r"\b(?:float|parseFloat|Number)\(")
SEARCH = re.compile(r"Observation\?")
STATUS = re.compile(r"[?&]status(?::not)?=")
BAD_STATUS = re.compile(r"[?&]status=[^&\s\"'`]*entered-in-error")
COMMENT_ONLY = re.compile(r"^\s*(?:#|//)")
OK_SAME = re.compile(r"(?:#|//)\s*safety-ok:\s*\S")
OK_ABOVE = re.compile(r"^\s*(?:#|//)\s*safety-ok:\s*\S")
SKIP_DIRS = {"node_modules", "out", ".venv", "__pycache__", "dist", "build"}
# Third-party files shipped with the IG Publisher templates, not teaching code.
SKIP_PARTS = (os.path.join("template", "content", "assets"),)
CODE = (".py", ".mjs", ".js", ".cjs", ".ts")
SHELL = (".sh",)


def files():
    """Example files git would track: committed ones, and new ones not ignored (downloads are)."""
    import subprocess
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "examples"],
                         cwd=REPO, stdout=subprocess.PIPE, text=True, check=True).stdout
    for rel in out.splitlines():
        parts = rel.split("/")
        if any(p in SKIP_DIRS or p.startswith(".") for p in parts[:-1]):
            continue
        if any(p in rel for p in SKIP_PARTS) or not rel.endswith(CODE + SHELL):
            continue
        path = os.path.join(REPO, rel)
        if os.path.exists(path):
            yield path


def findings(path: str):
    lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
    shell = path.endswith(SHELL)
    for n, line in enumerate(lines):
        if COMMENT_ONLY.match(line):
            continue
        if OK_SAME.search(line) or (n and OK_ABOVE.match(lines[n - 1])):
            continue
        if not shell and FLOAT.search(line):
            yield n + 1, "decimal through a float"
        if SEARCH.search(line):
            if BAD_STATUS.search(line):
                yield n + 1, "Observation search that asks for entered-in-error records"
            elif not STATUS.search(line):
                yield n + 1, "Observation search with no status filter"


def main() -> int:
    strict = strict_guides()
    hard = soft = 0
    for path in sorted(files()):
        rel = os.path.relpath(path, REPO)
        for n, name in findings(path):
            if guide_of_example(path) in strict:
                hard += 1
                print(f"FAIL  {rel}:{n}: {name}")
            else:
                soft += 1
                print(f"note  {rel}:{n}: {name}")
    print(f"{hard} failing, {soft} in guides not yet strict")
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())

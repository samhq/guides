#!/usr/bin/env python3
"""Lint the guides' Markdown for faults that break a page silently.

- Text after a closing fence on the same line (```` ``` `` followed by a space and a sentence):
  CommonMark does not accept that as a closing fence, so the block swallows the following prose
  and headings.
- A code fence that never closes.
- A check-output marker (see check-outputs.py) that check-outputs.py would skip or reject: a
  misspelt or malformed comment, options it cannot use, or no code block after it.
- A front-matter description longer than 160 characters (search results cut it off) or ending in
  "..." (AUTHORING.md: no truncation).

    python3 scripts/lint-pages.py

Findings fail (exit 1) only for guides listed in scripts/strict-guides.txt; for the others they
are reported.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checks_common import (MARK, MARK_LIKE, REPO, closes, guide_of_page, is_fence_open,  # noqa: E402
                           pages, parse_options, prose_after_fence, strict_guides)


def lint(path: str) -> list[str]:
    lines = open(path, encoding="utf-8").read().split("\n")
    problems, i = [], 0
    if lines and lines[0] == "---":
        for k, line in enumerate(lines[1:], 2):
            if line == "---":
                break
            if line.startswith("description:"):
                d = line[len("description:"):].strip().strip('"').strip("'")
                if len(d) > 160:
                    problems.append(f"{k}: description is {len(d)} characters; keep it to 160 or fewer")
                if d.endswith("...") or d.endswith("…"):
                    problems.append(f"{k}: description ends in an ellipsis; write it in full")
    while i < len(lines):
        line = lines[i]
        if MARK_LIKE.search(line):
            m = MARK.match(line)
            if not m:
                problems.append(f"{i + 1}: a check-output comment must be <!-- check-output OPTIONS --> "
                                "alone on one line; this one would be skipped")
            else:
                try:
                    parse_options(m.group(1))
                except ValueError as e:
                    problems.append(f"{i + 1}: check-output marker: {e}")
                nxt = next((k for k in range(i + 1, len(lines)) if lines[k].strip()), None)
                if nxt is None or not is_fence_open(lines[nxt]):
                    problems.append(f"{i + 1}: check-output comment with no code block after it")
        opened = is_fence_open(line)
        if not opened:
            i += 1
            continue
        _, marker = opened
        start, j = i, i + 1
        while j < len(lines) and not closes(lines[j], marker):
            if prose_after_fence(lines[j], marker):
                problems.append(f"{j + 1}: text after a closing fence; the block opened on line "
                                f"{start + 1} does not close here")
            j += 1
        if j == len(lines):
            problems.append(f"{start + 1}: code block never closes")
            break
        i = j + 1
    return problems


def main() -> int:
    strict = strict_guides()
    hard = soft = 0
    for path in pages():
        if not path.endswith(".md"):
            continue
        rel = os.path.relpath(path, REPO)
        for p in lint(path):
            if guide_of_page(path) in strict:
                hard += 1
                print(f"FAIL  {rel}:{p}")
            else:
                soft += 1
                print(f"note  {rel}:{p}")
    print(f"{hard} failing, {soft} in guides not yet strict")
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())

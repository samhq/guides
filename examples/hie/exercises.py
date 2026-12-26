"""Run the answer to one of the HIE guide's "Things to try", exactly as the page shows it.

    python3 exercises.py <page> <number> [--in <folder>]

<page> is the page's file name in src/content/docs/hie, without .md; <number> is the item in
its "Things to try". The script takes the item's code blocks, in the question and in the answer,
in the order the page shows them, and runs them from this folder (or from <folder> inside it, for
an answer the page says to run there): ```python blocks together as one script, ```bash blocks
with bash. Nothing is added to them.

scripts/check-outputs.py runs this for each answer whose output block the page marks as checked,
after the labs, and compares what it prints with the page. So CI runs the guide's answers as
written. Answers that need a step by hand (stopping a server, editing a file) or that have no
output to compare are not run this way; the pages say what to expect.
"""
from __future__ import annotations

import re
import subprocess
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = HERE.parent.parent / "src" / "content" / "docs" / "hie"
FENCE = re.compile(r"^(\s*)```(python|bash)\s*$")


def blocks(page: str, number: int) -> list[tuple[str, str]]:
    """The (language, code) blocks of item <number> in the page's "Things to try"."""
    text = (PAGES / f"{page}.md").read_text()
    section = text.split("\n## Things to try\n", 1)[1].split("\n## ", 1)[0]
    items = re.split(r"(?m)^(\d+)\. ", section)
    found = {int(items[i]): items[i + 1] for i in range(1, len(items) - 1, 2)}
    if number not in found:
        raise SystemExit(f"{page} has no item {number} under Things to try")
    lines, out, i = found[number].splitlines(), [], 0
    while i < len(lines):
        start = FENCE.match(lines[i])
        if start:
            indent, language, code = start.group(1), start.group(2), []
            i += 1
            while not re.match(r"^\s*```\s*$", lines[i]):
                code.append(lines[i][len(indent):] if lines[i].startswith(indent) else lines[i])
                i += 1
            out.append((language, textwrap.dedent("\n".join(code)) + "\n"))
        i += 1
    if not out:
        raise SystemExit(f"{page} item {number} has no python or bash block to run")
    return out


def main(page: str, number: int, folder: str) -> int:
    where = HERE / folder
    status = 0
    python: list[str] = []

    def flush() -> int:
        if not python:
            return 0
        code = "".join(python)
        python.clear()
        return subprocess.run([sys.executable, "-c", code], cwd=where).returncode

    for language, code in blocks(page, number):
        if language == "python":
            python.append(code)
            continue
        status = status or flush()
        sys.stdout.flush()
        status = status or subprocess.run(["bash", "-c", code], cwd=where).returncode
    return status or flush()


if __name__ == "__main__":
    args = sys.argv[1:]
    folder = "."
    if "--in" in args:
        folder = args[args.index("--in") + 1]
        args = args[:args.index("--in")] + args[args.index("--in") + 2:]
    if len(args) != 2 or not args[1].isdigit():
        raise SystemExit(__doc__)
    raise SystemExit(main(args[0], int(args[1]), folder))

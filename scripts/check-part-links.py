#!/usr/bin/env python3
"""Check that "Part N" link text in the guides' Markdown matches the target page's number.

The site is right either way: plugins/link-marks.mjs renumbers such links when it builds. This
check keeps the Markdown right too, for people reading it on GitHub.

  python3 scripts/check-part-links.py         # list mismatches; exit 1 if there are any
  python3 scripts/check-part-links.py --fix   # correct them in place

It also reads plain "Part N" in the files under examples/, workbench/ and .devcontainer/, where no
link says which page is meant, and reports a number the guide does not have. The guide is the one
the line names ("the CQL guide, Part 15"), or else the folder's (examples/<guide>/). It cannot tell
that a number points to the wrong part, so write the part's name next to it where you can.
"""
import glob
import os
import posixpath
import re
import sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.path.join(REPO, "src", "content", "docs")
PLAIN = re.compile(r"\bParts?\s+(\d+)((?:\s*(?:,|and|to|-|–)\s*\d+)*)")
NAMED = [("cds-hooks", r"CDS Hooks guide"), ("smart", r"SMART Guidelines guide"), ("terminology", r"[Tt]erminolog(?:y|ies) guide"),
         ("analytics", r"analytics guide"), ("fhir", r"FHIR guide"), ("cql", r"CQL guide"), ("dhis2", r"DHIS2 guide"),
         ("dicom", r"DICOM guide"), ("hie", r"HIE guide")]
FOLDER = {"cds": "cds-hooks"}


def plain_numbers(numbers: dict) -> int:
    """Report plain "Part N" in examples/, workbench/ and .devcontainer/ that the guide does not have."""
    parts = {}
    for page, n in numbers.items():
        parts.setdefault(page.split("/")[1], set()).add(n)
    found = 0
    for top in ("examples", "workbench", ".devcontainer"):
        for f in sorted(glob.glob(os.path.join(REPO, top, "**", "*"), recursive=True)):
            rel = os.path.relpath(f, REPO)
            if not os.path.isfile(f) or "node_modules" in rel or "/out/" in rel:
                continue
            try:
                lines = open(f, encoding="utf-8").read().split("\n")
            except (UnicodeDecodeError, OSError):
                continue
            bits = rel.split(os.sep)
            folder = FOLDER.get(bits[1], bits[1]) if top != "workbench" and len(bits) > 2 else None
            for i, line in enumerate(lines, 1):
                named = [g for g, pat in NAMED if re.search(pat, line)]
                guide = named[0] if len(named) == 1 else (folder if not named else None)
                if guide not in parts:
                    continue
                for m in PLAIN.finditer(line):
                    nums = [int(m.group(1))] + [int(x) for x in re.findall(r"\d+", m.group(2) or "")]
                    missing = [x for x in nums if x not in parts[guide]]
                    if missing:
                        found += 1
                        print(f"{rel}:{i}: {m.group(0)!r}: the {guide} guide has no Part {missing[0]}")
    return found
LINK = re.compile(r"\[([^\]]*?\bPart\s+)(\d+)\]\(([^)#\s]+)(#[^)]*)?\)")


def main() -> int:
    os.chdir(ROOT)
    numbers = {}
    for f in glob.glob("*/*.md*"):
        m = re.search(r'^\s*label:\s*"?(\d+)\.', open(f, encoding="utf-8").read(), re.M)
        if m:
            numbers["/" + re.sub(r"\.mdx?$", "", f) + "/"] = int(m.group(1))
    fix = "--fix" in sys.argv
    found = 0
    for f in sorted(glob.glob("**/*.md*", recursive=True)):
        base = "/" + re.sub(r"(index)?\.mdx?$", "", f)
        base += "" if base.endswith("/") else "/"
        text = open(f, encoding="utf-8").read()

        def check(m: re.Match) -> str:
            nonlocal found
            target = m.group(3)
            if target.startswith(("http:", "https:")):
                return m.group(0)
            n = numbers.get(posixpath.normpath(posixpath.join(base, target)) + "/")
            if n is None or n == int(m.group(2)):
                return m.group(0)
            found += 1
            print(f"{f}: {m.group(0)} should say Part {n}")
            return f"[{m.group(1)}{n}]({target}{m.group(4) or ''})"

        new = LINK.sub(check, text)
        if fix and new != text:
            open(f, "w", encoding="utf-8").write(new)
    if found and not fix:
        print(f"{found} link(s) with a stale part number; run with --fix to correct them.")
    plain = plain_numbers(numbers)
    if plain:
        print(f"{plain} plain part number(s) the guide does not have; correct them by hand.")
    return 1 if (found and not fix) or plain else 0


if __name__ == "__main__":
    raise SystemExit(main())

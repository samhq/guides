#!/usr/bin/env python3
"""Check that "Part N" link text in the guides' Markdown matches the target page's number.

The site is right either way: plugins/link-marks.mjs renumbers such links when it builds. This
check keeps the Markdown right too, for people reading it on GitHub.

  python3 scripts/check-part-links.py         # list mismatches; exit 1 if there are any
  python3 scripts/check-part-links.py --fix   # correct them in place
"""
import glob
import os
import posixpath
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "content", "docs")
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
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

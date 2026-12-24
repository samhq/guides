"""Rebuilds the FHIR guide's Part 12 IG from the page itself, as a reader would.

    python3 ig_from_page.py

Every code block in writing-an-ig.md whose first line is a comment `file: <path>` is part
of the IG; blocks for the same file are joined in page order. The script checks that each
file matches examples/fhir/ig (so the page and the repository cannot drift apart), then
compiles the files from the page with SUSHI in an empty folder and requires 0 errors and
0 warnings. The two Markdown pages are copied from the repository, as the page says.
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE.parents[1] / "src" / "content" / "docs" / "fhir" / "writing-an-ig.md"
IG = HERE / "ig"
MARK = re.compile(r"^\s*(?://|#)\s*file:\s*(\S+)\s*$")


def normal(text):
    lines = [l.rstrip() for l in text.strip().splitlines()]
    out = []
    for l in lines:
        if l or (out and out[-1]):
            out.append(l)
    return "\n".join(out)


files = {}
for block in re.findall(r"^```[a-z]*\n(.*?)^```", PAGE.read_text(), re.S | re.M):
    first, _, rest = block.partition("\n")
    m = MARK.match(first)
    if m:
        files.setdefault(m.group(1), []).append(rest)

failures = 0
work = pathlib.Path(tempfile.mkdtemp()) / "ig"
for path, parts in files.items():
    text = "\n".join(parts)
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text(text)
    same = (IG / path).exists() and normal(text) == normal((IG / path).read_text())
    failures += not same
    print(f"{'ok  ' if same else 'FAIL'} {path}: {len(parts)} block(s) on the page" + ("" if same else ", different from examples/fhir/ig"))
missing = [p.relative_to(IG).as_posix() for p in (IG / "input" / "fsh").glob("*.fsh") if p.relative_to(IG).as_posix() not in files]
if missing:
    failures += 1
    print(f"FAIL not on the page: {', '.join(missing)}")
shutil.copytree(IG / "input" / "pagecontent", work / "input" / "pagecontent")
out = subprocess.run(["sushi", str(work)], capture_output=True, text=True).stdout
summary = re.search(r"(\d+) Errors?\s+(\d+) Warnings?", out)
ok = bool(summary) and summary.groups() == ("0", "0")
failures += not ok
print(f"{'ok  ' if ok else 'FAIL'} SUSHI on the files from the page: {summary.group(0) if summary else out[-500:]}")
shutil.rmtree(work.parent)
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

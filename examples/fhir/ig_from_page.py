"""Rebuilds the IG of the FHIR guide's "Writing an IG from scratch" from the page itself, as a reader would.

    python3 ig_from_page.py

Every code block in writing-an-ig.md whose first line is a comment `file: <path>` is part
of the IG; so is a block just after a line `<!-- file: <path> -->` (for ig.ini, which may not
start with a comment). Blocks for the same file are joined in page order. The script checks
that each file matches examples/fhir/ig (so the page and the repository cannot drift apart),
then writes the files as a reader copies them, comment lines included, into an empty folder,
compiles them with SUSHI (0 errors and 0 warnings required), and checks that ig.ini's first
line is `[IG]`, as the IG Publisher needs. The two Markdown pages are copied from the
repository, as the page says.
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
OUTSIDE = re.compile(r"^<!-- file: (\S+) -->\n")


def normal(text):
    lines = [l.rstrip() for l in text.strip().splitlines()]
    out = []
    for l in lines:
        if l or (out and out[-1]):
            out.append(l)
    return "\n".join(out)


files, copied = {}, {}
for before, block in re.findall(r"((?:^<!-- file: \S+ -->\n)?)^```[a-z]*\n(.*?)^```", PAGE.read_text(), re.S | re.M):
    first, _, rest = block.partition("\n")
    m, outside = MARK.match(first), OUTSIDE.match(before)
    if m:
        files.setdefault(m.group(1), []).append(rest)
        copied.setdefault(m.group(1), []).append(block)      # a reader copies the comment line too
    elif outside:
        files.setdefault(outside.group(1), []).append(block)
        copied.setdefault(outside.group(1), []).append(block)

failures = 0
work = pathlib.Path(tempfile.mkdtemp()) / "ig"
for path, parts in files.items():
    text = "\n".join(parts)
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text("\n".join(copied[path]))
    same = (IG / path).exists() and normal(text) == normal((IG / path).read_text())
    failures += not same
    print(f"{'ok  ' if same else 'FAIL'} {path}: {len(parts)} block(s) on the page" + ("" if same else ", different from examples/fhir/ig"))
missing = [p.relative_to(IG).as_posix() for p in (IG / "input" / "fsh").glob("*.fsh") if p.relative_to(IG).as_posix() not in files]
if missing:
    failures += 1
    print(f"FAIL not on the page: {', '.join(missing)}")
ini = (work / "ig.ini").read_text().lstrip() if (work / "ig.ini").exists() else ""
ini_ok = ini.startswith("[IG]")
failures += not ini_ok
print(f"{'ok  ' if ini_ok else 'FAIL'} ig.ini, as copied from the page, starts with [IG]")
shutil.copytree(IG / "input" / "pagecontent", work / "input" / "pagecontent")
out = subprocess.run(["sushi", str(work)], capture_output=True, text=True).stdout
summary = re.search(r"(\d+) Errors?\s+(\d+) Warnings?", out)
ok = bool(summary) and summary.groups() == ("0", "0")
failures += not ok
print(f"{'ok  ' if ok else 'FAIL'} SUSHI on the files from the page: {summary.group(0) if summary else out[-500:]}")
shutil.rmtree(work.parent)
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

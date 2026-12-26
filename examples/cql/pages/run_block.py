"""Run a command block from a page of the CQL guide, exactly as the page prints it.

    python3 examples/cql/pages/run_block.py PAGE TEXT [TEXT ...]

PAGE is a file in src/content/docs/cql (such as worked-example.md). Each TEXT picks the first
```bash block on that page that contains it; the blocks run one after another in one bash
process, from the current folder, so a variable set in one block is seen by the next, as it
is for a reader who types them in order. stderr is merged into stdout. The exit status is
bash's.

scripts/check-outputs.py uses this in the check-output markers of the CQL pages, so that CI runs
the page's own commands and compares what they print with the page.
"""
import pathlib
import re
import subprocess
import sys

DOCS = pathlib.Path(__file__).resolve().parents[3] / "src" / "content" / "docs" / "cql"


def blocks(page: str) -> list[str]:
    text = (DOCS / page).read_text(encoding="utf-8")
    return [m.group(1) for m in re.finditer(r"^```bash\n(.*?)^```", text, re.M | re.S)]


def main() -> int:
    if len(sys.argv) < 3:
        sys.exit(__doc__.strip().split("\n\n")[1])
    page, wanted = sys.argv[1], sys.argv[2:]
    found = blocks(page)
    script = []
    for text in wanted:
        block = next((b for b in found if text in b), None)
        if block is None:
            sys.exit(f"run_block.py: no bash block in {page} contains {text!r}")
        script.append(block)
    sys.stdout.flush()
    return subprocess.run(["bash", "-c", "\n".join(script)], stderr=subprocess.STDOUT).returncode


if __name__ == "__main__":
    sys.exit(main())

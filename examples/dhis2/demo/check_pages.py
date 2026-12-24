"""Run the DHIS2 guide's read requests, as the pages print them, against a DHIS2 and compare.

    python3 demo/check_pages.py [base URL, default http://localhost:8080]

For each `curl ... $DHIS2 ...` command in Parts 2 to 13 that only reads, it runs the command
with DHIS2 and AUTH set, and checks that every value the page shows in the output block that
follows (names, codes, ids, numbers) appears in the real answer. Pages trim outputs, so a value
the page leaves out is never a failure; a value the page shows that the server does not give is.

CI runs it against the workbench's copy of the Sierra Leone demo (the dhis2-demo profile), the
same 2.43.3 database as the public demo, so the pages and the demo cannot drift apart unnoticed.
Standard library only, plus curl.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")
PAGES = Path(__file__).resolve().parents[3] / "src/content/docs/dhis2"
ORDER = ["talking-to-dhis2", "org-units", "data-elements-data-sets-and-periods", "category-model",
         "category-model-in-practice", "indicators", "aggregate-data-exchange", "tracker-basics",
         "analytics", "data-quality", "dhis2-and-fhir", "designing-an-integration"]
PUBLIC_DEMO = "https://play.im.dhis2.org/stable-2-43-3"
# Requests whose shown output is not expected to match a copy of the demo, and why.
NOT_COMPARED = {
    "/api/me\"": "redirect and status codes depend on how the server is set up",
    "intervalSinceLastAnalyticsTableSuccess": "times of the last analytics run differ on every server",
    "dataValueSets?dataSet=BfMAe6Itzgt&period=202612": "reads back the values Part 8 sends first",
}


def requests_on(page: str):
    text = (PAGES / f"{page}.md").read_text()
    found = list(re.finditer(r"```(\w*)\n(.*?)```", text, re.S))
    blocks = [(m.group(1), m.group(2)) for m in found]
    for i, (_, body) in enumerate(blocks):
        if "$DHIS2" not in body or "curl" not in body:
            continue
        command = " ".join(line.rstrip("\\").strip() for line in body.strip().splitlines() if line.strip()
                           and not line.strip().startswith("#"))
        if re.search(r"\s-(X|d|F)\s|--data|-T\s", command):
            continue                                   # writes: Part 15 tests those on a local DHIS2
        # The output is the next block only if nothing but blank space separates the two.
        adjacent = i + 1 < len(found) and not text[found[i].end():found[i + 1].start()].strip()
        shown = blocks[i + 1][1] if adjacent and "curl" not in blocks[i + 1][1] else ""
        yield command, shown


def expected_values(shown: str) -> list[str]:
    """The concrete values a page shows: quoted strings and numbers, not field names or '...'."""
    shown = shown.replace(PUBLIC_DEMO, BASE)
    values = re.findall(r':\s*"([^"]+)"', shown) + re.findall(r'\[\s*"([^"]+)"', shown)
    values += re.findall(r':\s*(-?\d+(?:\.\d+)?)\b', shown)
    return [v for v in values if "..." not in v]


def main() -> int:
    env = {**os.environ, "DHIS2": BASE, "AUTH": "admin:district", "NO_PROXY": "*", "no_proxy": "*"}
    checked = failed = skipped = 0
    for page in ORDER:
        for command, shown in requests_on(page):
            reason = next((why for key, why in NOT_COMPARED.items() if key in command), None)
            values = expected_values(shown)
            if reason or not values:
                skipped += 1
                print(f"--   {page}: {command[:110]}\n     not compared: {reason or 'the page shows no output for it'}")
                continue
            result = subprocess.run(["bash", "-c", command], env=env, capture_output=True, text=True, timeout=120)
            answer = result.stdout
            try:                                      # compare against compact and pretty JSON alike
                answer += json.dumps(json.loads(result.stdout))
            except ValueError:
                pass
            missing = [v for v in values if v not in answer]
            checked += 1
            if missing:
                failed += 1
                print(f"FAIL {page}: {command[:110]}\n     not in the answer: {missing[:6]}")
            else:
                print(f"ok   {page}: {command[:110]}")
    print(f"\n{checked} requests compared, {failed} failed, {skipped} not compared")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

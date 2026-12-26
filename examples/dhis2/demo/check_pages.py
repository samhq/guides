"""Run the DHIS2 guide's read requests, as the pages print them, against a DHIS2 and compare.

    python3 demo/check_pages.py [base URL, default http://localhost:8080]

For each `curl ... $DHIS2 ...` command in Parts 2 to 13 that only reads, it runs the command
with DHIS2 and AUTH set, and compares the answer with the output block that follows:

- A JSON block is parsed (a `...` the page uses to trim is dropped) and every value it shows must
  be in the answer under the same key, at the same place: objects match key by key, a shown list
  item must match a different item of the answer's list, and a short list of plain values (an analytics
  row, say) must match exactly, in order. Numbers compare as numbers (0.0 equals 0).
- A block that is not JSON, or a JSON block too trimmed to parse, falls back to its `"key": value`
  pairs, each looked for in the answer, and its other numbers, each looked for as a whole number
  (on word boundaries, so 12 is not found inside 125).
- Numbers the page gives in prose or in a table after a request (PROSE below): the phrase that
  holds them must still be on the page, and each number must be in the answer, as the value of
  the JSON key PROSE names (a pager's total, say) or else as a whole number (timestamps aside).

Pages trim outputs, so a value the page leaves out is never a failure; a value the page shows
that the server does not give is. A shown [] or {} must be empty in the answer too, each shown list
item must match a different answer item, and a string trimmed with `...` must match the text on
both sides of it.

What it still cannot catch: a list the page trims without a `...` (it is read as a trim, so
missing items are not noticed); the order of items in a list of objects (DHIS2 does not promise one,
so analytics rows may come in any order); a value the page states only in prose and not in PROSE;
prose numbers matched as whole numbers anywhere in the answer when no JSON key is given, so a
small number such as 4 is easily found by chance; the meaning of a number (that 125 is the count
of facilities and not of something else in the same field); outputs of requests that write, which
Part 8's and Part 15's scripts check instead; and the output of a block that holds several
requests, whose requests run one by one, checked only against PROSE.

CI runs it against the workbench's copy of the Sierra Leone demo (the dhis2-demo profile), the
same 2.43.3 database as the public demo, so the pages and the demo cannot drift apart unnoticed. Standard library only, plus curl.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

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
# Numbers a page states in prose or in a table about the answer to a request: (part of the
# command, the numbers as the page writes them).
PROSE = [
    # (part of the command, phrases as the page writes them, numbers from those phrases, and the
    # JSON key they must be the value of, or None to find them as whole numbers in the answer)
    ("filter=name:ilike:measles&fields=id&pageSize=1", ["`total` is the answer: 13"], ["13"], "total"),
    ("filter=path:like:O6uvpzGd5pu&filter=level:eq:4", ["The pager reports 125 facilities"], ["125"], "total"),
    ("filter=categoryCombo.id:eq:dzjKKQq0cSO&fields=id&pageSize=1", ["`total` is 31"], ["31"], "total"),
    ("dataValueSets?dataSet=BfMAe6Itzgt&period=202609&orgUnit=DiszpKrYNg8",
     ["hold 4 (`Prlt0C1RF0s`), 12 (`V6L425pT3A0`), 2 and 23"], ["4", "12", "2", "23"], None),
    ("filter=programType:eq:WITH_REGISTRATION", ["In December 2026, 7 and 7"], ["7"], "total"),
    ("filter=programType:eq:WITHOUT_REGISTRATION", ["In December 2026, 7 and 7"], ["7"], "total"),
    ("dimension=ou:ImspTQPwCqd;LEVEL-2&filter=pe:2026Q3",
     ["Western Area at 60.38 and Bo at 39.07 down to Kono at 8.96"], ["60.38", "39.07", "8.96"], None),
    ("validation/dataSet/BfMAe6Itzgt.json?pe=202609",
     ["| PCV 3 <= PCV 2 | 114 | 70 |", "| PCV 2 <= PCV 1 | 70 | 52 |"], ["114", "70", "52"], None),
    ("analytics/outlierDetection?dx=YtbsuPPo010",
     ["| Yemoh Town CHC | Sep 2026 | Fixed, <1y | 466 | 14 | 50.81 |",
      "| Paramedical CHC | Aug 2026 | Fixed, <1y | 457 | 12.5 | 49.97 |",
      "| Ngelehun CHC | May 2026 | Outreach, >1y | 34 | 4 | 20.24 |"],
     ["466", "14", "50.81", "457", "12.5", "49.97", "34", "20.24"], None),
    ("/api/outlierDetection?dx=YtbsuPPo010",
     ["| Yemoh Town CHC | Sep 2026 | Fixed, <1y | 466 |", "| Paramedical CHC | Aug 2026 | Fixed, <1y | 457 |"],
     ["466", "457"], None),
    ("BfMAe6Itzgt.REPORTING_RATE;",
     ["| ACTUAL_REPORTS | 108 |", "| EXPECTED_REPORTS | 126 |", "| REPORTING_RATE | 85.71 |"], ["108", "126", "85.71"], None),
]
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w]|\.\d)")


def requests_on(page: str):
    text = (PAGES / f"{page}.md").read_text()
    found = list(re.finditer(r"```(\w*)\n(.*?)```", text, re.S))
    blocks = [(m.group(1), m.group(2)) for m in found]
    for i, (_, body) in enumerate(blocks):
        if "$DHIS2" not in body or "curl" not in body:
            continue
        # One command per line, with backslash continuations joined.
        lines = re.sub(r"\\\n\s*", " ", "\n".join(
            line.strip() for line in body.strip().splitlines() if line.strip() and not line.strip().startswith("#"))
        ).split("\n")
        command = "\n".join(lines)
        if re.search(r"\s-(X|d|F)\s|--data|-T\s", command):
            continue                                   # writes: Part 8's and Part 15's scripts test those
        # The output is the next block only if nothing but blank space separates the two.
        adjacent = i + 1 < len(found) and not text[found[i].end():found[i + 1].start()].strip()
        shown = blocks[i + 1][1] if adjacent and "curl" not in blocks[i + 1][1] else ""
        if len(lines) > 1 and all(line.startswith("curl ") for line in lines):
            # Several requests in one block: each runs on its own, so a prose number is checked
            # against the request it is about. A shown output cannot be told apart, so none is.
            for line in lines:
                yield text, line, ""
        else:
            yield text, command, shown


TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?")


def numbers(text: str) -> set[Decimal]:
    out = set()
    for n in NUMBER.findall(TIMESTAMP.sub(" ", text)):
        try:
            out.add(Decimal(n))
        except InvalidOperation:
            pass
    return out


def parse_shown(shown: str):
    """The shown block as JSON, with the page's `...` trims removed; None if it is not JSON."""
    cleaned = re.sub(r",\s*\.\.\.\s*(?=[\]}])", "", shown)
    cleaned = re.sub(r"(?<=[\[{])\s*\.\.\.\s*,?", "", cleaned)
    try:
        return json.loads(cleaned)
    except ValueError:
        return None


def same_scalar(answer, shown) -> bool:
    if isinstance(shown, str):
        if not isinstance(answer, str):
            return False
        if "..." in shown:                            # a trimmed string: the text around the ... must match
            head, _, tail = shown.partition("...")
            return answer.startswith(head) and answer.endswith(tail.split("...")[-1])
        return answer == shown
    if isinstance(shown, bool) or isinstance(answer, bool):
        return answer is shown
    if isinstance(shown, (int, float)) and isinstance(answer, (int, float)):
        return Decimal(str(answer)) == Decimal(str(shown))
    return answer == shown


def contains(answer, shown) -> bool:
    """Every value shown is in the answer, under the same keys."""
    if isinstance(shown, dict):
        if not shown:                                 # a shown {} means an empty object
            return answer == {}
        return isinstance(answer, dict) and all(
            k in answer and contains(answer[k], v) for k, v in shown.items() if k != "...")
    if isinstance(shown, list):
        if not isinstance(answer, list):
            return False
        if not shown:                                 # a shown [] means an empty list
            return answer == []
        items = [x for x in shown if x != "..."]
        plain = all(not isinstance(x, (dict, list)) for x in shown + answer)
        if plain and len(items) == len(shown) and len(shown) <= 8:
            return len(answer) == len(shown) and all(same_scalar(a, s) for a, s in zip(answer, shown))
        return distinct_match(answer, items)
    return same_scalar(answer, shown)


def distinct_match(answer: list, items: list) -> bool:
    """Each shown item matches a different answer item (in any order: DHIS2 does not promise one)."""
    candidates = [[j for j, a in enumerate(answer) if contains(a, s)] for s in items]
    used: set[int] = set()

    def place(i: int) -> bool:
        if i == len(candidates):
            return True
        for j in candidates[i]:
            if j not in used:
                used.add(j)
                if place(i + 1):
                    return True
                used.discard(j)
        return False
    return place(0)


def has_pair(answer, key, value) -> bool:
    """Is there, anywhere in the answer, this key with this value?"""
    if isinstance(answer, dict):
        if key in answer and not isinstance(answer[key], (dict, list)) and same_scalar(answer[key], value):
            return True
        return any(has_pair(v, key, value) for v in answer.values())
    if isinstance(answer, list):
        return any(has_pair(v, key, value) for v in answer)
    return False


def compare(shown: str, raw: str) -> list[str]:
    """What the page shows that the answer does not have."""
    shown = shown.replace(PUBLIC_DEMO, BASE)
    try:
        answer = json.loads(raw)
    except ValueError:
        answer = None
    expected = parse_shown(shown)
    if expected is not None and answer is not None:
        return [] if contains(answer, expected) else ["the shown JSON (key by key)"]
    missing = []
    pairs = re.findall(r'"([^"]+)"\s*:\s*("(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?|true|false)', shown)
    for key, value in pairs:
        value = json.loads(value)
        if isinstance(value, str) and "..." in value:
            continue
        if answer is not None and not has_pair(answer, key, value):
            missing.append(f"{key}: {value}")
        elif answer is None and str(value) not in raw:
            missing.append(f"{key}: {value}")
    rest = re.sub(r'"([^"]+)"\s*:\s*("(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?|true|false)', "", shown)
    have = numbers(raw)
    missing += [n for n in NUMBER.findall(rest) if Decimal(n) not in have]
    quoted = [q for q in re.findall(r'"([^"]+)"', rest) if "..." not in q]
    missing += [q for q in quoted if q not in raw]
    return missing


def main() -> int:
    env = {**os.environ, "DHIS2": BASE, "AUTH": "admin:district"}
    if urlparse(BASE).hostname in ("localhost", "127.0.0.1"):
        env.update(NO_PROXY="*", no_proxy="*")       # a local DHIS2: never through a proxy
    checked = failed = skipped = 0
    used = set()
    for page in ORDER:
        for text, command, shown in requests_on(page):
            reason = next((why for key, why in NOT_COMPARED.items() if key in command), None)
            prose = [entry for entry in PROSE if entry[0] in command]
            if reason or (not shown.strip() and not prose):
                skipped += 1
                print(f"--   {page}: {command[:110]}\n     not compared: {reason or 'the page shows no output for it'}")
                continue
            result = subprocess.run(["bash", "-c", command], env=env, capture_output=True, text=True, timeout=120)
            missing = compare(shown, result.stdout) if shown.strip() else []
            have = numbers(result.stdout)
            try:
                answer = json.loads(result.stdout)
            except ValueError:
                answer = None
            for key, phrases, nums, field in prose:
                used.add(key)
                for phrase in phrases:
                    if phrase not in text:
                        missing.append(f"'{phrase}' (in PROSE, but no longer on the page)")
                for n in nums:
                    if not any(re.search(rf"(?<![\w.]){re.escape(n)}(?![\w]|\.\d)", ph) for ph in phrases):
                        missing.append(f"{n} (in PROSE, but in none of its phrases)")
                    elif field and not has_pair(answer, field, json.loads(n)):
                        missing.append(f"{field}: {n} (stated on the page)")
                    elif not field and Decimal(n) not in have:
                        missing.append(f"{n} (stated on the page)")
            checked += 1
            if missing:
                failed += 1
                print(f"FAIL {page}: {command[:110]}\n     not in the answer: {missing[:8]}")
            else:
                print(f"ok   {page}: {command[:110]}")
    for key, *_ in PROSE:
        if key not in used:
            failed += 1
            print(f"FAIL PROSE names a request that no page shows any more: {key}")
    print(f"\n{checked} requests compared, {failed} failed, {skipped} not compared")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

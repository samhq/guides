#!/usr/bin/env python3
"""Run the command behind every checked output block on the guides' pages and compare the result.

A page marks an output block as checked with an HTML comment on the line just before its fence:

    <!-- check-output dir=examples/analytics/ml run="python3 train.py" -->
    ```text
    accuracy 0.81
    ...
    ```

The command runs with bash from `dir` (relative to the repository root), with stderr merged into
stdout. The block must match the output line for line, except that:

- a line holding only `...` matches any number of lines, including none (a visible trim), so a
  real output line that is just `...` cannot be checked;
- trailing spaces, and blank lines at the start and end, are ignored;
- every `mask="REGEX"` (repeatable, quoted) is replaced by `<masked>` in both, for values that
  change between runs (ids, times); the page says so next to the output;
- every `live="REGEX"` (repeatable, quoted) is masked the same way, for values that come from a
  public server's current release (counts, displays, edition dates on tx.fhir.org) and change when
  it loads a new one. With `--live` they are compared as printed instead: a scheduled run uses it to
  report pages whose numbers have aged, without blocking deploys. Set LIVE_CHECKS=1 with it, so the
  guides' own scripts that the blocks run also print their live comparisons.

Other options: `exit=N` (the exit status expected, default 0; `exit=any` accepts any),
`timeout=SECONDS` (default 600). Blocks with the same `dir` and `run` share one run. Pages are
taken in reading order (sidebar order), after the guide's labs have already run in CI, so a block
must show what a rerun prints, or mask the values that differ.

    python3 scripts/check-outputs.py --guide fhir --guide site    # one guide's pages, and shared pages
    python3 scripts/check-outputs.py --guide dhis2 --dir examples/dhis2/capstone
    python3 scripts/check-outputs.py --guide dhis2 --not-dir examples/dhis2/capstone
    python3 scripts/check-outputs.py --list            # count checked and unchecked blocks per page
    LIVE_CHECKS=1 python3 scripts/check-outputs.py --guide terminology --live   # live values unmasked

A failing block (different output, wrong exit status, timeout, or a marker with bad options) fails
the run (exit 1) only for guides listed in scripts/strict-guides.txt; for the others it is
reported. Run it inside the workbench, after the guide's servers are up, as the guide's CI job does.
"""
import argparse
import os
import signal
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checks_common import (GUIDES, MARK, REPO, closes, guide_of_page, is_fence_open,  # noqa: E402
                           pages, parse_options, strict_guides, under)


def blocks(path: str):
    """Yield (line number, options or an error message or None, info string, block lines)."""
    lines = open(path, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(lines):
        opened = is_fence_open(lines[i])
        if not opened:
            i += 1
            continue
        indent, marker = opened
        info = lines[i].strip()[len(marker):].strip()
        prev = next((lines[j] for j in range(i - 1, -1, -1) if lines[j].strip()), "")
        mark = MARK.match(prev)
        opts = None
        if mark:
            try:
                opts = parse_options(mark.group(1))
            except ValueError as e:
                opts = str(e)
        body, j = [], i + 1
        while j < len(lines) and not closes(lines[j], marker):
            # Lines inside a list item carry the item's indentation; strip as much as the fence has.
            line = lines[j]
            body.append(line[len(indent):] if line.startswith(indent) else line.lstrip())
            j += 1
        yield i + 1, opts, info, body
        i = j + 1


def normalise(lines: list[str], masks: list) -> list[str]:
    out = []
    for line in lines:
        line = line.rstrip()
        for mask in masks:
            line = mask.sub("<masked>", line)
        out.append(line)
    while out and not out[-1]:
        out.pop()
    while out and not out[0]:
        out.pop(0)
    return out


def matches(expected: list[str], actual: list[str]) -> bool:
    """Line-by-line match where a line holding only `...` stands for any number of lines.

    Segment by segment, left to right, so the time grows with the length of the output, never
    explosively (a regular expression here can backtrack for minutes on a mismatch)."""
    segments, current = [], []
    for line in expected:
        if line.strip() == "...":
            segments.append(current)
            current = []
        else:
            current.append(line)
    segments.append(current)
    if len(segments) == 1:
        return expected == actual
    first, last, middle = segments[0], segments[-1], segments[1:-1]
    if actual[:len(first)] != first:
        return False
    pos, end = len(first), len(actual) - len(last)
    if end < pos or (last and actual[end:] != last):
        return False
    for seg in middle:
        if not seg:
            continue
        found = next((k for k in range(pos, end - len(seg) + 1) if actual[k:k + len(seg)] == seg), None)
        if found is None:
            return False
        pos = found + len(seg)
    return True


def run(opts: dict, cache: dict) -> tuple[int | None, list[str]]:
    key = (opts["dir"], opts["run"])
    if key not in cache:
        p = subprocess.Popen(["bash", "-c", opts["run"]], cwd=os.path.join(REPO, opts["dir"]),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             start_new_session=True)
        try:
            out, _ = p.communicate(timeout=opts.get("timeout", 600))
            cache[key] = (p.returncode, out.split("\n"))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)  # the command's children too, not only bash
            p.communicate()
            cache[key] = (None, ["(timed out)"])
    return cache[key]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--guide", action="append", choices=GUIDES + ["site"],
                    help="a guide folder, or 'site' for the shared pages (repeatable; default all)")
    ap.add_argument("--dir", action="append", default=[],
                    help="only blocks whose dir= is this folder or inside it (repeatable)")
    ap.add_argument("--not-dir", action="append", default=[],
                    help="skip blocks whose dir= is this folder or inside it (repeatable)")
    ap.add_argument("--list", action="store_true", help="count checked and unchecked text blocks")
    ap.add_argument("--live", action="store_true",
                    help="compare live= values as printed instead of masking them")
    ap.add_argument("--only-live", action="store_true", help="only blocks that have a live= option")
    args = ap.parse_args()
    strict = strict_guides()
    chosen = []
    for g in args.guide or [None]:
        chosen += pages(g)
    cache, failed_strict, failed_report, checked = {}, 0, 0, 0
    for path in chosen:
        rel = os.path.relpath(path, REPO)
        guide = guide_of_page(path)
        if args.list:
            found = list(blocks(path))
            done = sum(1 for _, o, _, _ in found if o)
            text = sum(1 for _, o, info, _ in found if not o and info in ("", "text", "output", "console"))
            if done or text:
                print(f"{rel}: {done} checked, {text} text blocks without a check", flush=True)
            continue
        for line, opts, _, body in blocks(path):
            if opts is None:
                continue
            problems, exp, act = [], [], []
            if isinstance(opts, str):
                problems.append(f"the check-output marker is wrong: {opts}")
            else:
                if (args.dir and not any(under(opts["dir"], d) for d in args.dir)) or \
                        any(under(opts["dir"], d) for d in args.not_dir) or \
                        (args.only_live and not opts["live"]):
                    continue
                status, actual = run(opts, cache)
                want_exit = opts.get("exit", "0")
                masks = opts["mask"] + ([] if args.live else opts["live"])
                exp, act = normalise(body, masks), normalise(actual, masks)
                if status is None:
                    problems.append("the command timed out")
                elif want_exit != "any" and status != int(want_exit):
                    problems.append(f"the command exited with {status}, expected {want_exit}")
                if not matches(exp, act):
                    problems.append("the output differs from the page")
            checked += 1
            if not problems:
                print(f"ok    {rel}:{line}", flush=True)
                continue
            hard = guide in strict
            failed_strict += hard
            failed_report += not hard
            print(f"{'FAIL' if hard else 'DIFF'}  {rel}:{line}  ({'; '.join(problems)})")
            if not isinstance(opts, str):
                print(f"      run in {opts['dir']}: {opts['run']}")
                print("      --- page")
                print("\n".join("      " + x for x in exp))
                print("      --- run")
                print("\n".join("      " + x for x in act), flush=True)
    if not args.list:
        print(f"{checked} checked blocks: {failed_strict} failing, {failed_report} differing in guides not yet strict")
    return 1 if failed_strict else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:  # piped into head
        sys.stderr.close()

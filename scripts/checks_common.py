"""Helpers shared by the page checks in scripts/ (check-outputs.py, lint-pages.py, scan-safety.py)."""
import os
import re
import shlex

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DOCS = os.path.join(REPO, "src", "content", "docs")
GUIDES = ["fhir", "cql", "dhis2", "smart", "terminology", "analytics", "cds-hooks", "dicom", "hie"]
# Example folders named differently from their guide's docs folder.
EXAMPLE_FOLDERS = {"cds": "cds-hooks"}

# A check-output marker: the whole HTML comment on one line, nothing after it.
MARK = re.compile(r"^\s*<!--\s*check-output\s+(.*?)\s*-->\s*$")
# Anything that looks like an attempt at one, to catch misspelt or malformed markers.
MARK_LIKE = re.compile(r"<!--.*check[-_ ]?outputs?\b", re.I)
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
OPTIONS = ("dir", "run", "mask", "live", "exit", "timeout")


def strict_guides() -> set[str]:
    """The guides listed in scripts/strict-guides.txt, whose findings fail CI."""
    names = set()
    with open(os.path.join(REPO, "scripts", "strict-guides.txt"), encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                names.add(line)
    unknown = names - set(GUIDES) - {"site"}
    if unknown:
        raise SystemExit(f"scripts/strict-guides.txt names unknown guides: {', '.join(sorted(unknown))}")
    return names


def guide_of_page(path: str) -> str:
    """The guide folder a page under src/content/docs belongs to, or "site" for shared pages."""
    rel = os.path.relpath(path, DOCS).split(os.sep)
    return rel[0] if len(rel) > 1 and rel[0] in GUIDES else "site"


def guide_of_example(path: str) -> str:
    """The guide an example file under examples/ belongs to ("site" for anything else)."""
    rel = os.path.relpath(path, os.path.join(REPO, "examples")).split(os.sep)
    name = EXAMPLE_FOLDERS.get(rel[0], rel[0])
    return name if len(rel) > 1 and name in GUIDES else "site"


def _reading_order(path: str):
    """Sort key: index first, then sidebar.order, then file name."""
    text = open(path, encoding="utf-8").read(4000)
    m = re.search(r"^\s*order:\s*(\d+)", text, re.M)
    index = os.path.basename(path).startswith("index.")
    return (os.path.dirname(path), 0 if index else 1, int(m.group(1)) if m else 10_000, path)


def pages(guide: str | None = None) -> list[str]:
    """Every Markdown page in reading order, or only one guide's ("site" = shared pages)."""
    found = []
    for root, _, files in os.walk(DOCS):
        for name in files:
            if name.endswith((".md", ".mdx")):
                path = os.path.join(root, name)
                if guide is None or guide_of_page(path) == guide:
                    found.append(path)
    return sorted(found, key=_reading_order)


def is_fence_open(line: str):
    """(indent, marker) if the line opens a fenced code block, else None.

    A backtick fence's info string cannot hold a backtick (CommonMark), so a line that starts with
    an inline code span of three backticks is not a fence."""
    m = FENCE.match(line)
    if not m:
        return None
    if m.group(2)[0] == "`" and "`" in m.group(3):
        return None
    return m.group(1), m.group(2)


def closes(line: str, marker: str) -> bool:
    m = FENCE.match(line)
    return bool(m and m.group(2)[0] == marker[0] and len(m.group(2)) >= len(marker) and not m.group(3).strip())


def prose_after_fence(line: str, marker: str) -> bool:
    """A would-be closing fence followed by a space and text: CommonMark does not close the block."""
    m = FENCE.match(line)
    return bool(m and m.group(2)[0] == marker[0] and len(m.group(2)) >= len(marker)
                and re.match(r"\s+\S", m.group(3)))


def parse_options(text: str) -> dict:
    """The options of a check-output marker. Raises ValueError with a message if they are wrong."""
    try:
        items = shlex.split(text)
    except ValueError as e:
        raise ValueError(f"cannot read the options ({e})")
    opts = {"mask": [], "live": []}
    raw_masks = re.findall(r'\b(?:mask|live)=(\S)', text)
    if any(q not in "\"'" for q in raw_masks):
        raise ValueError("mask= and live= values must be quoted: mask=\"REGEX\"")
    for item in items:
        key, sep, value = item.partition("=")
        if not sep:
            raise ValueError(f"option {item!r} has no value")
        if key not in OPTIONS:
            raise ValueError(f"unknown option {key!r} (use {', '.join(OPTIONS)})")
        if key in ("mask", "live"):
            try:
                opts[key].append(re.compile(value))
            except re.error as e:
                raise ValueError(f"{key} {value!r} is not a valid regular expression ({e})")
        elif key == "exit":
            if value != "any" and not value.isdigit():
                raise ValueError(f"exit={value!r} must be a number or 'any'")
            opts[key] = value
        elif key == "timeout":
            if not value.isdigit() or int(value) == 0:
                raise ValueError(f"timeout={value!r} must be a whole number of seconds")
            opts[key] = int(value)
        else:
            opts[key] = value
    for key in ("dir", "run"):
        if not opts.get(key):
            raise ValueError(f"check-output needs {key}=")
    opts["dir"] = os.path.normpath(opts["dir"])
    if opts["dir"].startswith("..") or os.path.isabs(opts["dir"]):
        raise ValueError(f"dir={opts['dir']!r} must be a folder inside the repository")
    if not os.path.isdir(os.path.join(REPO, opts["dir"])):
        raise ValueError(f"dir={opts['dir']!r} does not exist")
    return opts


def under(path: str, folder: str) -> bool:
    """True if `path` is `folder` or inside it, comparing whole path components."""
    path, folder = os.path.normpath(path), os.path.normpath(folder)
    return path == folder or path.startswith(folder + os.sep)

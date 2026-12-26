"""PS3.15 Table E.1-1, built at run time from NEMA's published copy of the DICOM standard.

    python3 annex_e1.py          download (once) and read the table, and say how many rows it has

The DICOM Standard is copyright NEMA. It is free to download and to implement, but reproducing it
needs NEMA's permission, so this repository no longer holds a copy of the table. Instead, the
first run downloads the DocBook XML source of PS3.15 that NEMA publishes (about 3.5 MB) into
out/standard/, and every run reads the table from that file. A damaged or incomplete copy stops the
run with a message saying to delete it.

The edition is pinned, so every run uses the same table. NEMA serves past editions at an address
with the edition in it, and the newest one only under "current" until the next edition comes out,
so the download tries the edition's own address first, then "current". Either way the file must
say it is that edition, and the table must have the columns and the kinds of values this code
expects; if not, it stops and says why, rather than guess.
"""
from __future__ import annotations

import os
import re
import sys
import time
import xml.etree.ElementTree as ET

import requests

from common import OUT, shown

EDITION = "2026e"
SOURCES = [f"https://dicom.nema.org/medical/dicom/{EDITION}/source/docbook/part15/part15.xml",
           "https://dicom.nema.org/medical/dicom/current/source/docbook/part15/part15.xml"]
CACHE = OUT / "standard" / f"part15-{EDITION}.xml"
DOCBOOK = "{http://docbook.org/ns/docbook}"

# The table's header, exactly as the 2026e edition has it; the code reads columns 1, 4, 9 and 11.
COLUMNS = ["Attribute Name", "Tag", "Retd. (from )", "In Std. Comp. IOD (from )", "Basic Prof.",
           "Rtn. Safe Priv. Opt.", "Rtn. UIDs Opt.", "Rtn. Dev. Id. Opt.", "Rtn. Inst. Id. Opt.",
           "Rtn. Pat. Chars. Opt.", "Rtn. Long. Full Dates Opt.", "Rtn. Long. Modif. Dates Opt.",
           "Clean Desc. Opt.", "Clean Struct. Cont. Opt.", "Clean Graph. Opt."]
TAG = re.compile(r"\(([0-9A-Fx]{4}),([0-9A-Fx]{4})\)")
ACTION = re.compile(r"[DZXKCU]\*?(/[DZXKCU]\*?)*")      # D, X/Z, X/Z/U* and the like
PRIVATE_ROW = "(gggg,eeee) where gggg is odd"           # private attributes: the tool removes them all


class TableError(Exception):
    pass


def _download() -> None:
    failures = []
    for url in SOURCES:
        for attempt in range(3):
            try:
                r = requests.get(url, timeout=120)
            except requests.RequestException as error:
                failures.append(f"{url}: {error}")
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code == 404:
                failures.append(f"{url}: 404")
                break                          # not at this address: try the next one
            if not r.ok:
                failures.append(f"{url}: HTTP {r.status_code}")
                time.sleep(5 * (attempt + 1))
                continue
            if f"DICOM PS3.15 {EDITION} " not in r.text[:5000]:
                failures.append(f"{url}: not the {EDITION} edition")
                break                          # "current" has moved on to a newer edition
            # Write to a temporary file first, so that an interrupted run never leaves half a file.
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            partial = CACHE.with_suffix(".part")
            partial.write_bytes(r.content)
            os.replace(partial, CACHE)
            print(f"  downloaded PS3.15 {EDITION} from {url} to {shown(CACHE)}")
            return
    raise TableError(f"could not download PS3.15 {EDITION}:\n    " + "\n    ".join(failures))


def _text(element) -> str:
    return " ".join("".join(element.itertext()).split())


def load() -> tuple[dict, list]:
    """Read Table E.1-1: {tag: (Basic Profile action, Retain Patient Characteristics action,
    Retain Longitudinal Temporal Information with Modified Dates action)}, for exact tags such as
    "00100010", and a list of (pattern, actions) for tags with x in them, such as "60xx4000"."""
    if not CACHE.exists():
        _download()
    try:
        root = ET.parse(CACHE).getroot()
    except ET.ParseError as error:
        raise TableError(f"{shown(CACHE)} is not a complete XML file ({error}): delete it and run again")
    subtitle = _text(root.find(f"{DOCBOOK}subtitle"))
    if not subtitle.startswith(f"DICOM PS3.15 {EDITION} "):
        raise TableError(f"{shown(CACHE)} is {subtitle!r}, not PS3.15 {EDITION}: delete it and run again")
    table = next((t for t in root.iter(f"{DOCBOOK}table") if t.get("label") == "E.1-1"), None)
    if table is None:
        raise TableError(f"no Table E.1-1 in {shown(CACHE)}")
    header = [_text(th) for th in table.iter(f"{DOCBOOK}th")]
    if header != COLUMNS:
        raise TableError(f"Table E.1-1 has other columns than expected: {header}")
    exact, patterns = {}, []
    for tr in table.find(f"{DOCBOOK}tbody").findall(f"{DOCBOOK}tr"):
        cells = [_text(td) for td in tr.findall(f"{DOCBOOK}td")]
        if len(cells) != len(COLUMNS):
            raise TableError(f"a row of Table E.1-1 has {len(cells)} cells: {cells[:2]}")
        name, tag, basic, characteristics, modified_dates = cells[0], cells[1], cells[4], cells[9], cells[11]
        if tag == PRIVATE_ROW:
            continue
        match = TAG.fullmatch(tag)
        if not match or not ACTION.fullmatch(basic) or characteristics not in ("", "K", "C") \
                or modified_dates not in ("", "C"):
            raise TableError(f"unexpected row in Table E.1-1: {name} {tag} {basic!r} {characteristics!r} {modified_dates!r}")
        key = (match.group(1) + match.group(2)).lower()
        (patterns.append((key, (basic, characteristics, modified_dates))) if "x" in key
         else exact.__setitem__(key, (basic, characteristics, modified_dates)))
    if len(exact) + len(patterns) < 500 or exact.get("00100010", ("",))[0] != "Z":
        raise TableError(f"Table E.1-1 in {shown(CACHE)} does not look complete")
    return exact, patterns


if __name__ == "__main__":
    try:
        exact, patterns = load()
    except TableError as error:
        sys.exit(f"Table E.1-1: {error}")
    print(f"PS3.15 {EDITION} Table E.1-1: {len(exact) + len(patterns)} attributes, "
          f"{len(patterns)} of them tag patterns such as (60xx,4000)")

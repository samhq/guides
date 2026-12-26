"""Compare two releases of a FHIR package: what was added, removed and changed
(WHO SMART Guidelines guide, Part 10, "Moving to a new WHO release").

    python3 compare_packages.py <package id> <old version> <new version> [--all]
    python3 compare_packages.py smart.who.int.base 0.2.0 1.0.0

Each list shows its first 15 resources; --all shows every one.

Downloads both versions from packages.fhir.org into smart-work/packages/ (made if missing, in
the current folder) and compares the resources by type and canonical URL (or file name, for
resources without one). A resource counts as changed if anything differs other than its
version, date, narrative text and meta. Standard library only.
"""
import io
import json
import pathlib
import sys
import tarfile
import urllib.request

IGNORE = {"version", "date", "text", "meta"}


def package(pid, version):
    folder = pathlib.Path("smart-work/packages") / f"{pid}#{version}"
    if not folder.exists():
        url = f"https://packages.fhir.org/{pid}/{version}"
        with urllib.request.urlopen(url, timeout=120) as r:
            data = r.read()
        folder.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            t.extractall(folder, filter="data")
    pkg = folder / "package"
    out = {}
    for f in json.loads((pkg / ".index.json").read_text())["files"]:
        body = json.loads((pkg / f["filename"]).read_text())
        key = (f["resourceType"], f.get("url") or f["filename"])
        out[key] = {k: v for k, v in body.items() if k not in IGNORE}
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--all"]
    show_all = len(args) < len(sys.argv) - 1
    if len(args) != 3:
        sys.exit(__doc__)
    pid, old_v, new_v = args
    limit = None if show_all else 15
    old, new = package(pid, old_v), package(pid, new_v)
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
    same = len(set(old) & set(new)) - len(changed)
    print(f"{pid}: {old_v} has {len(old)} resources, {new_v} has {len(new)}")
    for title, keys in (("removed", removed), ("changed", changed), ("added", added)):
        print(f"\n{len(keys)} {title}")
        for kind, name in keys[:limit]:
            print(f"  {kind:22} {name}")
        if limit and len(keys) > limit:
            print(f"  ... and {len(keys) - limit} more")
    print(f"\n{same} unchanged apart from version and date")


main()

#!/usr/bin/env python3
"""Check that the whole site uses one HAPI FHIR image version.

AUTHORING.md: "One HAPI FHIR version across the site." Every `hapiproject/hapi:<tag>` (or
`@<digest>`, or a variable in place of the tag) in the workbench, the examples and the pages must
be the same, so an upgrade cannot leave one Compose file or one page behind. Versions written in
prose ("HAPI FHIR 9.0.0") are not compared.

    python3 scripts/check-pins.py
"""
import os
import re
import sys

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# A tag, a variable or a digest after the image name; the bare name in prose is not a pin.
IMAGE = re.compile(r"hapiproject/hapi(?::|@)([^\s\"'`),;]+)")
SKIP_DIRS = {"node_modules", "out", ".git", "dist", ".astro", "__pycache__", ".venv"}
TEXT = (".md", ".mdx", ".yaml", ".yml", ".py", ".mjs", ".js", ".sh", ".json", ".txt", "Dockerfile")


def main() -> int:
    tags: dict[str, list[str]] = {}
    for top in ("workbench", "examples", "src", ".github", ".devcontainer"):
        for root, dirs, names in os.walk(os.path.join(REPO, top)):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in names:
                if not name.endswith(TEXT):
                    continue
                path = os.path.join(root, name)
                for n, line in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
                    for tag in IMAGE.findall(line):
                        tags.setdefault(tag, []).append(f"{os.path.relpath(path, REPO)}:{n}")
    if not tags:
        print("FAIL  no hapiproject/hapi image tag found; the check is looking in the wrong places")
        return 1
    if len(tags) == 1:
        tag, where = next(iter(tags.items()))
        print(f"ok    one HAPI FHIR image tag, {tag}, in {len(where)} places")
        return 0
    print("FAIL  more than one HAPI FHIR image tag:")
    for tag, where in sorted(tags.items(), key=lambda t: -len(t[1])):
        print(f"      {tag}: {len(where)} places, for example {where[0]}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

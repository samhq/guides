"""Count the resources in an IG package by type (WHO SMART Guidelines guide, Part 6).

    python3 count.py [package folder]          # default: immz/package
    python3 count.py capstone/who/package --check

With --check, compares the counts with those of WHO's immunizations IG 1.0.0 that Part 6 prints,
and exits 1 if any differ. Standard library only.
"""
import collections
import json
import pathlib
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
folder = pathlib.Path(args[0] if args else "immz/package")
idx = json.loads((folder / ".index.json").read_text())
counts = collections.Counter()
for f in idx["files"]:
    kind = f["resourceType"]
    if kind == "StructureDefinition":
        sd = json.loads((folder / f["filename"]).read_text())
        kind += " (logical model)" if sd["kind"] == "logical" else (
            " (extension)" if sd["type"] == "Extension" else " (profile)")
    counts[kind] += 1
for kind, n in sorted(counts.items()):
    print(f"{n:5}  {kind}")

EXPECTED = {  # smart.who.int.immunizations#1.0.0, as Part 6 prints it
    "ActivityDefinition": 3, "CodeSystem": 6, "ConceptMap": 3, "ImplementationGuide": 1, "Library": 279,
    "Measure": 41, "PlanDefinition": 138, "Questionnaire": 10, "StructureDefinition (extension)": 8,
    "StructureDefinition (logical model)": 10, "StructureDefinition (profile)": 5, "StructureMap": 16,
    "ValueSet": 192,
}
if "--check" in sys.argv:
    ok = dict(counts) == EXPECTED
    print(("ok   " if ok else "FAIL ") + "the counts match the 1.0.0 package that Part 6 prints")
    sys.exit(0 if ok else 1)

"""Copy the guide's libraries, test patients and value sets into the folder layout that the
VS Code CQL extension and IG projects use (CQL guide, Part 16).

    python3 vscode_layout.py [output folder, default vscode]

    <out>/input/cql/<Library>.cql
    <out>/input/tests/library/<Library>/<patient id>/<Type>-<id>.json
    <out>/input/vocabulary/valueset/ValueSet-<id>.json

Open <out> as a folder in VS Code to run a library against its test patients there.
"""
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "vscode").resolve()

if OUT.exists():
    shutil.rmtree(OUT)
cql_dir = OUT / "input" / "cql"
cql_dir.mkdir(parents=True)
for f in sorted((HERE / "libraries").glob("*.cql")):
    shutil.copy(f, cql_dir / f.name)

# Value sets: the same codes the local runner uses, as ValueSet resources with an expansion.
vs_dir = OUT / "input" / "vocabulary" / "valueset"
vs_dir.mkdir(parents=True)
value_sets = json.loads((HERE / "data" / "valuesets.json").read_text())
for url, versions in value_sets.items():
    vid = url.rsplit("/", 1)[1]
    codes = [{"system": c["system"], "code": c["code"]} for c in versions[""]]
    (vs_dir / f"ValueSet-{vid}.json").write_text(json.dumps({
        "resourceType": "ValueSet", "id": vid, "url": url, "version": "1.0.0", "status": "active",
        "compose": {"include": [{"system": c["system"], "concept": [{"code": c["code"]}]} for c in codes]},
        "expansion": {"timestamp": "2026-12-24T00:00:00Z", "total": len(codes), "contains": codes},
    }, indent=2) + "\n")

# Test patients: one folder per library and patient, one file per resource.
patients = 0
for case in json.loads((HERE / "cases.json").read_text()):
    for data in case["data"]:
        bundle = json.loads((HERE / "data" / data).read_text())
        resources = [e["resource"] for e in bundle.get("entry", [])]
        ids = [r["id"] for r in resources if r["resourceType"] == "Patient"]
        if not ids:
            continue   # empty.json: libraries that need no patient
        folder = OUT / "input" / "tests" / "library" / case["library"] / ids[0]
        folder.mkdir(parents=True)
        for r in resources:
            (folder / f"{r['resourceType']}-{r['id']}.json").write_text(json.dumps(r, indent=2) + "\n")
        patients += 1

print(f"{len(list(cql_dir.iterdir()))} libraries, {len(value_sets)} value sets and "
      f"{patients} test patient folders in {OUT}")

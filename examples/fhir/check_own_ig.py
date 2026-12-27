"""Checks "Build your own IG" from the FHIR guide's "Writing an IG from scratch": a body weight profile.

    python3 check_own_ig.py my-ig        (your IG folder; own-ig holds one answer)

1. SUSHI must compile the folder with 0 errors.
2. It must define a profile of Observation whose code is LOINC 29463-7 (body weight).
3. Every example the IG defines for that profile must validate with 0 errors.
4. Each resource in own-ig-tests/ is validated against your profile: weight-ok.json must
   pass; each of the others must fail with at least one error from your profile.
Needs `sushi` and the HL7 validator as `validator` (as in the workbench), and internet
access for the FHIR packages.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
if len(sys.argv) < 2:
    sys.exit(__doc__)
ig = (pathlib.Path.cwd() / sys.argv[1]).resolve()
tests = HERE / "own-ig-tests"
failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))


out = subprocess.run(["sushi", str(ig)], capture_output=True, text=True).stdout
errors = re.search(r"(\d+) Errors?", out)
check("SUSHI compiles the IG with 0 errors", bool(errors) and errors.group(1) == "0", errors.group(0) if errors else out[-300:])
if failures:
    sys.exit(out[-2000:])
resources = ig / "fsh-generated" / "resources"


def is_weight_profile(sd):
    if sd.get("type") != "Observation" or sd.get("derivation") != "constraint":
        return False
    for el in sd.get("differential", {}).get("element", []):
        if el["path"] == "Observation.code":
            fixed = el.get("patternCodeableConcept") or el.get("fixedCodeableConcept") or {}
            if any(c.get("code") == "29463-7" for c in fixed.get("coding", [])):
                return True
    return False


profiles = [sd for f in resources.glob("StructureDefinition-*.json") if is_weight_profile(sd := json.loads(f.read_text()))]
check("a profile of Observation fixes the code to LOINC 29463-7", len(profiles) == 1,
      profiles[0]["url"] if len(profiles) == 1 else f"found {len(profiles)}")
if failures:
    sys.exit(1)
url = profiles[0]["url"]
examples = [f for f in resources.glob("Observation-*.json") if url in json.loads(f.read_text()).get("meta", {}).get("profile", [])]
check("the IG has at least one example of it", bool(examples), ", ".join(f.name for f in examples))

work = pathlib.Path(tempfile.mkdtemp())
expected = json.loads((tests / "expected.json").read_text())
for name in expected:
    r = json.loads((tests / name).read_text())
    r["meta"]["profile"] = [url]
    (work / name).write_text(json.dumps(r, indent=2))
for f in examples:
    shutil.copy(f, work / f"example-{f.name}")
    expected[f"example-{f.name}"] = "pass"
files = [str(work / name) for name in expected]
run = subprocess.run(["validator", *files, "-version", "4.0.1", "-ig", str(resources), "-tx", "n/a"],
                     capture_output=True, text=True).stdout
blocks = dict(re.findall(r"-- (\S+?) -+\n(.*?)(?=\n-- \S+? -+\n|\nDone\. Times)", run, re.S))
canonical = url.split("/StructureDefinition/")[0]
for name, want in expected.items():
    block = next((b for path, b in blocks.items() if path.endswith("/" + name)), "")
    errs = [line.strip() for line in block.splitlines() if line.strip().startswith("Error")]
    ours = [e for e in errs if canonical in e]
    if want == "pass":
        check(f"{name} passes", not errs, errs[0][:170] if errs else "0 errors")
    else:
        check(f"{name} fails on your profile", bool(ours), ours[0][:170] if ours else "no error from your profile")
shutil.rmtree(work)
print(f"\n{'All checks passed: the IG does what was asked' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

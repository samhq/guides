"""Checks the slicing exercise in the FHIR guide's "Writing an IG from scratch".

    python3 check_slicing.py [IG folder, default slicing]

Compiles the IG with SUSHI (0 errors required), then validates every resource in
slicing-tests/ against it in one validator run (terminology checks off, -tx n/a):
a resource listed with no slices in expected.json must have 0 errors; one listed with
slice names must have an error from the IG's own profile that names each of them.
Needs `sushi` and the HL7 validator as `validator` (as in the workbench), and internet
access for the FHIR packages.
"""
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ig = (HERE / (sys.argv[1] if len(sys.argv) > 1 else "slicing")).resolve()
tests = HERE / "slicing-tests"
expected = json.loads((tests / "expected.json").read_text())

out = subprocess.run(["sushi", str(ig)], capture_output=True, text=True).stdout
errors = re.search(r"(\d+) Errors?", out)
if not errors or errors.group(1) != "0":
    sys.exit(out[-2000:] + "\nSUSHI reported errors: fix them first.")
print("ok   SUSHI compiled the IG with 0 errors")
canonical = re.search(r"^canonical:\s*(\S+)", (ig / "sushi-config.yaml").read_text(), re.M).group(1)

files = [str(tests / name) for name in expected]
run = subprocess.run(["validator", *files, "-version", "4.0.1", "-ig", str(ig / "fsh-generated" / "resources"), "-tx", "n/a"],
                     capture_output=True, text=True).stdout
# The validator prints one block per file: "-- <path> ----" then its messages.
blocks = dict(re.findall(r"-- (\S+?) -+\n(.*?)(?=\n-- \S+? -+\n|\nDone\. Times)", run, re.S))
failures = 0
for name, slices in expected.items():
    block = next((b for path, b in blocks.items() if path.endswith(name)), run if len(files) == 1 else "")
    errs = [line.strip() for line in block.splitlines() if line.strip().startswith("Error")]
    ours = [e for e in errs if canonical in e]
    if not slices:
        ok, detail = not errs, (errs[0][:160] if errs else "0 errors")
    else:
        missing = [s for s in slices if not any(f":{s}" in e for e in ours)]
        naming = [e for e in ours if any(f":{s}" in e for s in slices)]
        ok, detail = not missing, (naming[0][:170] if not missing else f"no error from the IG's profile about {missing}")
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {'must pass' if not slices else 'must fail on ' + ', '.join(slices)}: {detail}")
print(f"\n{'All checks passed' if not failures else f'{failures} check(s) failed'}")
sys.exit(1 if failures else 0)

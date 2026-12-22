"""Checks an example IG from the FHIR guide.

    python3 check_ig.py ig          # Part 12, Writing an IG from scratch
    python3 check_ig.py ig-design   # Part 13, Designing an IG for a real setting

1. Runs SUSHI on the IG folder and requires 0 errors and 0 warnings.
2. Downloads a pinned FHIR validator (checked by SHA-256) unless it is cached.
3. Validates every instance SUSHI generated (examples and definitional instances
   such as a NamingSystem or CapabilityStatement): each must have 0 errors.
4. Validates each broken resource in the IG's tests folder: each must fail with
   exactly the errors listed in its expected.json.

Needs Node.js with fsh-sushi 3.21.1, Java 17 or later, and network access to
GitHub (the validator) and packages.fhir.org (the FHIR packages). ig-design also
uses the public terminology server tx.fhir.org, to check its SNOMED CT codes.
"""
import hashlib
import json
import pathlib
import os
import re
import subprocess
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
VALIDATOR_VERSION = "7.0.10"
VALIDATOR_SHA256 = "ffbde7e60e6a949a0bc6f73461732f06f47fad96e2df13bd95094c83e5143e37"
VALIDATOR_URL = (
    "https://github.com/hapifhir/org.hl7.fhir.core/releases/download/"
    f"{VALIDATOR_VERSION}/validator_cli.jar"
)
# The workbench image (workbench/ at the top of the repository) has the validator already;
# elsewhere it is downloaded once into tools/.
VALIDATOR = pathlib.Path(os.environ.get("FHIR_VALIDATOR_JAR") or HERE / "tools" / f"validator_cli-{VALIDATOR_VERSION}.jar")

# Per IG: its tests folder, the packages it depends on, and whether the validator
# uses a terminology server ("n/a" means none; None means the default, tx.fhir.org).
IGS = {
    "ig": {"tests": "ig-tests", "packages": [], "tx": "n/a"},
    "ig-design": {"tests": "ig-design-tests", "packages": ["hl7.fhir.uv.ips#2.0.1"], "tx": None},
}


def run_sushi(ig):
    out = subprocess.run(["sushi", "."], cwd=HERE / ig, capture_output=True, text=True)
    text = out.stdout + out.stderr
    m = re.search(r"(\d+) Errors?\s+(\d+) Warnings?", text)
    if out.returncode != 0 or not m or m.groups() != ("0", "0"):
        print(text)
        sys.exit("SUSHI reported errors or warnings")
    print("SUSHI: 0 errors, 0 warnings")


def get_validator():
    if not VALIDATOR.exists():
        VALIDATOR.parent.mkdir(exist_ok=True)
        print(f"Downloading validator {VALIDATOR_VERSION}")
        urllib.request.urlretrieve(VALIDATOR_URL, VALIDATOR)
    digest = hashlib.sha256(VALIDATOR.read_bytes()).hexdigest()
    if digest != VALIDATOR_SHA256:
        VALIDATOR.unlink()
        sys.exit(f"validator hash mismatch: {digest}")


def validate(paths, ig, cfg):
    """Runs the validator once over all paths; returns {path: [error messages]}."""
    cmd = ["java", "-jar", str(VALIDATOR), *paths, "-version", "4.0.1"]
    for package in cfg["packages"]:
        cmd += ["-ig", package]
    cmd += ["-ig", f"{ig}/fsh-generated/resources"]
    if cfg["tx"]:
        cmd += ["-tx", cfg["tx"]]
    out = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    results, current = {}, None
    for line in out.stdout.splitlines():
        head = re.match(r"^-- (\S+) -+$", line)
        if head:
            current = head.group(1)
            results[current] = []
        elif current and line.strip().startswith("Error @"):
            # Keep the message, without the location and the profile it was checked against.
            msg = line.split("): ", 1)[1].split(", validating against")[0]
            results[current].append(msg)
    missing = [p for p in paths if p not in results]
    if missing:
        print(out.stdout[-3000:], out.stderr[-3000:])
        sys.exit(f"no validator result for {missing}")
    return results


def main():
    ig = sys.argv[1] if len(sys.argv) > 1 else "ig"
    cfg = IGS[ig]
    run_sushi(ig)
    get_validator()
    examples = sorted(
        str(p.relative_to(HERE))
        for p in (HERE / ig / "fsh-generated/resources").glob("*.json")
        if not p.name.split("-")[0] in ("ImplementationGuide", "StructureDefinition", "CodeSystem", "ValueSet")
    )
    expected = json.loads((HERE / cfg["tests"] / "expected.json").read_text())
    tests = sorted(f"{cfg['tests']}/{name}" for name in expected)
    results = validate(examples + tests, ig, cfg)

    failed = False
    for path in examples:
        errors = results[path]
        print(f"{'ok  ' if not errors else 'FAIL'} {path}: {len(errors)} errors")
        failed |= bool(errors)
    for path in tests:
        want = expected[path.split("/", 1)[1]]
        got = results[path]
        ok = len(got) == len(want) and all(any(w in g for g in got) for w in want)
        print(f"{'ok  ' if ok else 'FAIL'} {path}: fails as expected" if ok else f"FAIL {path}: got {got}")
        failed |= not ok
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

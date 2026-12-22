"""Checks the example IG in ig/ (FHIR guide, Part 12).

1. Runs SUSHI on ig/ and requires 0 errors and 0 warnings.
2. Downloads a pinned FHIR validator (checked by SHA-256) unless it is cached.
3. Validates every example SUSHI generated: each must have 0 errors.
4. Validates each broken resource in ig-tests/: each must fail with exactly the
   errors listed in ig-tests/expected.json.

Needs Node.js with fsh-sushi 3.21.1, Java 17 or later, and network access to
GitHub (the validator) and packages.fhir.org (the FHIR packages).

    python3 check_ig.py
"""
import hashlib
import json
import pathlib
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
VALIDATOR = HERE / "tools" / f"validator_cli-{VALIDATOR_VERSION}.jar"


def run_sushi():
    out = subprocess.run(["sushi", "."], cwd=HERE / "ig", capture_output=True, text=True)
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


def validate(paths):
    """Runs the validator once over all paths; returns {path: [error messages]}."""
    cmd = ["java", "-jar", str(VALIDATOR), *paths, "-version", "4.0.1",
           "-ig", "ig/fsh-generated/resources", "-tx", "n/a"]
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
    run_sushi()
    get_validator()
    examples = sorted(
        str(p.relative_to(HERE))
        for p in (HERE / "ig/fsh-generated/resources").glob("*.json")
        if not p.name.split("-")[0] in ("ImplementationGuide", "StructureDefinition", "CodeSystem", "ValueSet")
    )
    expected = json.loads((HERE / "ig-tests/expected.json").read_text())
    tests = sorted(f"ig-tests/{name}" for name in expected)
    results = validate(examples + tests)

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

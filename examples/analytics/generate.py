"""Step 1: generate the synthetic data with Synthea.

    python3 generate.py

Downloads Synthea v4.0.0 (about 200 MB, once, into data/) and generates two populations
in Massachusetts, with fixed seeds and a fixed end date, so every run produces the same
records (Synthea writes them in a different order each time; the pipeline sorts them):

- data/synthea/children: 3,000 children aged 0 to 5, with their immunizations
- data/synthea/adults: 1,500 adults aged 18 to 85, with conditions and observations

Needs Java 17 or later. Takes a few minutes. All data is synthetic: no real person.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SYNTHEA_VERSION = "v4.0.0"
# The workbench image (workbench/ at the top of the repository) has Synthea already;
# elsewhere it is downloaded once into data/.
JAR = Path(os.environ.get("SYNTHEA_JAR") or DATA / f"synthea-{SYNTHEA_VERSION}.jar")
URL = f"https://github.com/synthetichealth/synthea/releases/download/{SYNTHEA_VERSION}/synthea-with-dependencies.jar"
# The same hash as SYNTHEA_SHA256 in workbench/Dockerfile: a download that does not match is rejected.
SHA256 = "ed43c20ad40ba5c3bc724503a5af032715fe3c491620b766148e7c2361e6ecc1"
END_DATE = "20261201"  # the simulation stops here: records run up to 30 November 2026

POPULATIONS = {
    "children": dict(seed=2026, size=3000, ages="0-5", resources="Patient,Immunization"),
    "adults": dict(seed=1800, size=1500, ages="18-85", resources="Patient,Condition,Observation", years=3),
}


def download():
    if JAR.exists():
        return
    DATA.mkdir(exist_ok=True)
    print(f"downloading Synthea {SYNTHEA_VERSION} …")
    tmp = JAR.with_suffix(".part")
    urllib.request.urlretrieve(URL, tmp)
    digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
    if digest != SHA256:
        tmp.unlink()
        sys.exit(f"Synthea download has SHA-256 {digest}, expected {SHA256}: not using it")
    tmp.rename(JAR)


def generate(name, seed, size, ages, resources, years=10):
    out = DATA / "synthea" / name
    if out.exists():
        shutil.rmtree(out)
    cmd = [
        "java", "-jar", str(JAR),
        "-s", str(seed), "-cs", str(seed), "-p", str(size), "-a", ages,
        "-r", END_DATE, "-e", END_DATE,
        "--exporter.baseDirectory", str(out),
        "--exporter.fhir.bulk_data", "true",
        "--exporter.fhir.included_resources", resources,
        "--exporter.years_of_history", str(years),
        "--exporter.hospital.fhir.export", "false",
        "--exporter.practitioner.fhir.export", "false",
        "Massachusetts",
    ]
    print(f"generating {name}: {size} people aged {ages} …")
    env = {**os.environ, "TZ": "UTC"}  # Synthea writes times in the local time zone
    subprocess.run(cmd, check=True, env=env, stdout=subprocess.DEVNULL)
    for f in sorted((out / "fhir").glob("*.ndjson")):
        lines = sum(1 for _ in open(f))
        print(f"  {f.name:<24} {lines:>8} resources")


if __name__ == "__main__":
    download()
    for name, opts in POPULATIONS.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        generate(name, **opts)

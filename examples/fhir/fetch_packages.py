"""Download FHIR packages as .tgz files, with retries and a second registry.

    python3 fetch_packages.py [--dir packages] hl7.fhir.uv.ips#2.0.1 hl7.fhir.uv.extensions.r4#5.3.0

A FHIR server can then install them from the files, with no registry at start-up
(the capstone's server in CI does this). Files already present and valid are kept.
Standard library only.
"""
import argparse
import io
import json
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

REGISTRIES = ["https://packages.fhir.org", "https://packages2.fhir.org/packages"]
ATTEMPTS = 4


def valid(data: bytes, name: str, version: str) -> bool:
    """A package is valid if it is a gzipped tar whose package/package.json names it."""
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            manifest = json.load(tar.extractfile("package/package.json"))
        return manifest.get("name") == name and manifest.get("version") == version
    except (tarfile.TarError, KeyError, ValueError, OSError):
        return False


def fetch(name: str, version: str) -> bytes:
    errors = []
    for attempt in range(1, ATTEMPTS + 1):
        for registry in REGISTRIES:
            url = f"{registry}/{name}/{version}"
            try:
                request = urllib.request.Request(url, headers={"Accept": "application/tar+gzip"})
                with urllib.request.urlopen(request, timeout=120) as response:
                    data = response.read()
                if valid(data, name, version):
                    return data
                errors.append(f"{url}: not a valid package")
            except OSError as error:
                errors.append(f"{url}: {error}")
        time.sleep(10 * attempt)
    raise SystemExit(f"could not download {name}#{version}:\n  " + "\n  ".join(errors[-4:]))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", default=str(Path(__file__).with_name("packages")))
    parser.add_argument("packages", nargs="+", help="name#version")
    args = parser.parse_args()
    folder = Path(args.dir)
    folder.mkdir(parents=True, exist_ok=True)
    for spec in args.packages:
        name, version = spec.split("#")
        target = folder / f"{name}-{version}.tgz"
        if target.exists() and valid(target.read_bytes(), name, version):
            print(f"ok   {spec} (already here)")
            continue
        target.write_bytes(fetch(name, version))
        print(f"ok   {spec} -> {target}")


if __name__ == "__main__":
    sys.exit(main())

"""Download the two OHDSI sample OMOP databases used in the OMOP parts of the guide.

    python3 omop/fetch.py

They are fetched from a fixed commit of OHDSI's EunomiaDatasets repository (Apache 2.0),
checked against known SHA-256 hashes, and unpacked into data/omop/. Nothing from them is
committed to this repository. Their vocabulary tables contain codes and terms from SNOMED CT,
LOINC, RxNorm and other vocabularies, which keep their own licences; see the guide's Sources page.

- GiBleed (CDM 5.5): 2,694 synthetic patients built from Synthea, with the concept hierarchy
  (concept_ancestor) and drug eras. Used for the tables, vocabulary and cohort examples.
- Synthea27NjParquet (CDM 5.4): a smaller sample whose vocabulary covers more of Synthea's
  codes, with "Maps to" relationships. Used as the vocabulary for the ETL example.
"""
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

COMMIT = "3d349dcdd79cc346b8e36eb837e49feffe7f7497"
BASE = f"https://raw.githubusercontent.com/OHDSI/EunomiaDatasets/{COMMIT}/datasets"
FILES = {
    "GiBleed_5.5": (f"{BASE}/GiBleed/GiBleed_5.5.zip",
                    "341fe73f27e8f3fb789034e2434b955060591a06fe42fc67c9da3e7cc90acd10"),
    "Synthea27NjParquet": (f"{BASE}/Synthea27NjParquet/Synthea27NjParquet_5.4.zip",
                           "456cbf60024dddab17a2ff68f4001872200cf3a24c32cb5ce2db79b52ef20a48"),
}
OUT = Path(__file__).resolve().parent.parent / "data" / "omop"


def fetch(name, url, sha256):
    folder = OUT / name
    if folder.is_dir() and any(folder.iterdir()):
        return folder
    OUT.mkdir(parents=True, exist_ok=True)
    zip_path = OUT / f"{name}.zip"
    if not zip_path.exists():
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, zip_path)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    if digest != sha256:
        zip_path.unlink()
        sys.exit(f"{name}: unexpected SHA-256 {digest}; the download was removed")
    with zipfile.ZipFile(zip_path) as z:
        for member in z.namelist():
            if member.startswith("__MACOSX") or member.endswith("/"):
                continue
            target = folder / Path(member).name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(member))
    return folder


if __name__ == "__main__":
    for name, (url, sha) in FILES.items():
        print(name, "->", fetch(name, url, sha))

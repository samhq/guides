"""Addresses, identifier systems and credentials shared by every HIE example.

Inside the workbench everything is on localhost. Without the workbench, run the servers with
docker-compose.yml in this folder: the addresses are the same.
"""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path

import requests
import urllib3

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SECRETS = HERE / ".secrets.json"

# The exchange's front door (OpenHIM's router) and its management API.
HIM = os.environ.get("HIE_HIM", "http://localhost:5001")
HIM_TLS = os.environ.get("HIE_HIM_TLS", "https://localhost:5443")
HIM_API = os.environ.get("HIE_HIM_API", "https://localhost:8085")
# The servers behind it. Facilities never call these directly; the examples do, to check results.
SHR = os.environ.get("HIE_SHR", "http://localhost:8080/fhir")
CR = os.environ.get("HIE_CR", "http://localhost:8084/fhir")
# Where OpenHIM finds the mediator and the facilities' notification receivers. In the workbench
# they share localhost with OpenHIM; with docker-compose.yml they run on your computer.
CALLBACK_HOST = os.environ.get("HIE_CALLBACK_HOST", "localhost")
MEDIATOR_PORT = 8500
# The address the mediator and the inboxes listen on. They believe whatever client ID OpenHIM's
# header says, so only OpenHIM should reach them: localhost in the workbench. Without the
# workbench, OpenHIM runs in Docker and reaches them from outside, so they listen everywhere and
# your computer's firewall must keep everyone else out (Part 15).
BIND = "127.0.0.1" if CALLBACK_HOST == "localhost" else "0.0.0.0"

ROOT_USER = "root@openhim.org"
OPENHIM_DEFAULT_PASSWORD = "openhim-password"   # OpenHIM's documented first-run password: setup.py replaces it

CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
DH_MRN = "https://northbrook-dh.example/sid/mrn"
SG_MRN = "https://southfield-gh.example/sid/mrn"
NATIONAL_ID = "https://nid.example/sid/national-id"
ORG_SYSTEM = "https://healthdataguides.com/ig/clinic/sid/organization"
FACILITY_CODE = "https://facilities.example/sid/facility-code"
EUID = "http://hapifhir.io/fhir/NamingSystem/mdm-golden-resource-enterprise-id"
GOLDEN_TAG = "http://hapifhir.io/fhir/NamingSystem/mdm-record-status|GOLDEN_RECORD"
# Marks the copy of a patient's name that the mediator adds for the matching rules (Part 5).
MATCHING_NAME = "https://healthdataguides.com/hie/StructureDefinition/name-for-matching"

# The systems that connect to the exchange, each an OpenHIM client with a role.
CLIENTS = {
    "riverside-clinic": ("Riverside Clinic", ["facility"]),
    "northbrook-dh": ("Northbrook District Hospital", ["facility"]),
    "southfield-gh": ("Southfield General Hospital", ["facility"]),
    "northbrook-lab": ("Northbrook District Laboratory", ["lab"]),
    "shr-notifier": ("The shared health record, sending notifications", ["notifier"]),
    "data-steward": ("The client registry's data steward", ["steward"]),
}
LOCAL_SYSTEM = {"riverside-clinic": CLINIC_NUMBER, "northbrook-dh": DH_MRN, "southfield-gh": SG_MRN}


def load_secrets() -> dict:
    """The passwords setup.py made for this copy of the exchange. Never committed (.gitignore)."""
    made = json.loads(SECRETS.read_text()) if SECRETS.exists() else {"root": secrets.token_urlsafe(18), "clients": {}}
    missing = [c for c in CLIENTS if c not in made["clients"]]
    if missing or not SECRETS.exists():
        for c in missing:                   # a client added to CLIENTS since: give it a password too
            made["clients"][c] = secrets.token_urlsafe(18)
        SECRETS.write_text(json.dumps(made, indent=2) + "\n")
        SECRETS.chmod(0o600)
    return made


def client(name: str) -> requests.Session:
    """A session that calls the exchange as one of its clients."""
    s = requests.Session()
    s.trust_env = False                     # the exchange is local: never go through a proxy
    s.auth = (name, load_secrets()["clients"][name])
    s.headers.update({"Accept": "application/fhir+json"})
    return s


# OpenHIM's API is HTTPS only. Until Part 15 gives OpenHIM the exchange's own certificate, it presents
# OpenHIM's default one, which nothing trusts; on this computer, the examples accept it without checking.
API_VERIFY = os.environ.get("HIE_HIM_API_CA", False)
if not API_VERIFY:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def admin() -> requests.Session:
    """A session on OpenHIM's management API, as its root user."""
    s = requests.Session()
    s.trust_env = False
    s.verify = API_VERIFY
    s.auth = (ROOT_USER, load_secrets()["root"])
    return s


def wait(url: str, name: str, tries: int = 90, **kwargs) -> None:
    import time
    kwargs.setdefault("verify", API_VERIFY if url.startswith(HIM_API) else True)
    session = requests.Session()
    session.trust_env = False                # local servers: never through a proxy
    for _ in range(tries):
        try:
            if session.get(url, timeout=5, **kwargs).status_code < 500:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    raise SystemExit(f"{name} is not answering at {url}")

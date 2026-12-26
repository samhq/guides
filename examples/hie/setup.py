"""Configure the Northbrook exchange in OpenHIM: one command, safe to run again.

    python3 setup.py

1. Waits for OpenHIM, the shared health record and the client registry.
2. Replaces OpenHIM's documented first-run root password with a random one.
3. Creates a client, with its own random password, for every system that connects.
4. Creates the channels: which paths go where, and which clients may use them.

The passwords are written to .secrets.json in this folder, readable only by you and never
committed. Log in to the console (http://localhost:9010) as root@openhim.org with the "root"
password from that file.
"""
from __future__ import annotations

import hashlib
import secrets

import requests

from common import (API_VERIFY, CALLBACK_HOST, CLIENTS, CR, HIM_API, MEDIATOR_PORT, OPENHIM_DEFAULT_PASSWORD, ROOT_USER,
                    SHR, load_secrets, wait)
from userauth import signing_key

MEDIATOR = {"host": CALLBACK_HOST, "port": MEDIATOR_PORT, "type": "http", "primary": True}
SHR_SERVER = {"host": "localhost", "port": 8080, "type": "http", "primary": True}
CR_SERVER = {"host": "localhost", "port": 8084, "type": "http", "primary": True}
REGISTRY_TYPES = "Organization|Location|HealthcareService|Practitioner|PractitionerRole|Endpoint|OrganizationAffiliation"
RECEIVERS = {"riverside-clinic": 8601, "northbrook-dh": 8602, "southfield-gh": 8603, "northbrook-lab": 8604}

CHANNELS = [
    {"name": "Client registry: patients", "priority": 1, "urlPattern": r"^/fhir/Patient(/[^/]+)?$",
     "methods": ["GET", "POST", "PUT"], "allow": ["facility", "lab", "steward"],
     "description": "Register and find patients. The mediator talks to the client registry.",
     "routes": [{"name": "Northbrook HIE mediator", **MEDIATOR}]},
    {"name": "Client registry: data steward", "priority": 1, "urlPattern": r"^/registry/.*$",
     "methods": ["GET", "POST"], "allow": ["steward"],
     "description": "MDM operations for the data steward, straight to the client registry.",
     "routes": [{"name": "Client registry (HAPI MDM)", **CR_SERVER, "pathTransform": r"s/\/registry/\/fhir/"}]},
    {"name": "Facility registry: read", "priority": 2, "urlPattern": rf"^/fhir/({REGISTRY_TYPES})(/.*)?$",
     "methods": ["GET"], "allow": ["facility", "lab", "steward"],
     "description": "mCSD: facilities, services and health workers. Through the mediator, which passes only searches "
                    "that stay inside the registry: it shares a server with the shared health record.",
     "routes": [{"name": "Northbrook HIE mediator", **MEDIATOR}]},
    # Type or Type/<id> only: HAPI also searches on POST Type/_search, which would skip the mediator.
    {"name": "Facility registry: changes", "priority": 2, "urlPattern": rf"^/fhir/({REGISTRY_TYPES})(/[A-Za-z0-9\-.]{{1,64}})?$",
     "methods": ["POST", "PUT", "DELETE"], "allow": ["steward"],
     "description": "Only the registry's steward changes the facility registry.",
     "routes": [{"name": "Facility registry", **SHR_SERVER}]},
    {"name": "Shared health record", "priority": 3, "urlPattern": r"^/fhir(/.*)?$",
     "methods": ["GET", "POST", "PUT", "DELETE"], "allow": ["facility", "lab"],
     "description": "Clinical records. The mediator resolves every patient to the person first.",
     # Eleven minutes, not OpenHIM's default of one: HAPI's first patient summary after it starts is slow,
     # and the mediator waits up to ten minutes for it (records.SUMMARY_TIMEOUT), then answers itself.
     "timeout": 660000,
     "routes": [{"name": "Northbrook HIE mediator", **MEDIATOR}]},
] + [
    {"name": f"Notifications: {name}", "priority": 1, "urlPattern": rf"^/notify/{name}(/.*)?$",
     "methods": ["POST", "PUT"], "allow": ["notifier"],
     "description": f"The shared health record's notifications for {name}.",
     "routes": [{"name": f"{name} receiver", "host": CALLBACK_HOST, "port": port, "type": "http", "primary": True}]}
    for name, port in RECEIVERS.items()
]


def root_session(secret: dict) -> requests.Session:
    """Log in as root with this exchange's password, setting it on first run."""
    s = requests.Session()
    s.trust_env, s.verify = False, API_VERIFY
    s.auth = (ROOT_USER, secret["root"])
    if s.get(f"{HIM_API}/users/{ROOT_USER}", timeout=10).status_code == 200:
        return s
    first = requests.Session()
    first.trust_env, first.verify = False, API_VERIFY
    first.auth = (ROOT_USER, OPENHIM_DEFAULT_PASSWORD)
    if first.get(f"{HIM_API}/users/{ROOT_USER}", timeout=10).status_code != 200:
        raise SystemExit("OpenHIM rejects both the password in .secrets.json and its first-run password. If you deleted "
                         ".secrets.json, delete OpenHIM's data too: docker compose --profile hie down -v")
    first.put(f"{HIM_API}/users/{ROOT_USER}", json={"password": secret["root"]}, timeout=10).raise_for_status()
    print("replaced OpenHIM's first-run root password (see .secrets.json)")
    return s


def upsert(s: requests.Session, kind: str, key: str, doc: dict) -> str:
    existing = {item[key]: item for item in s.get(f"{HIM_API}/{kind}", timeout=10).json()}
    if doc[key] in existing:
        s.put(f"{HIM_API}/{kind}/{existing[doc[key]]['_id']}", json=doc, timeout=10).raise_for_status()
        return "updated"
    s.post(f"{HIM_API}/{kind}", json=doc, timeout=10).raise_for_status()
    return "created"


def main() -> None:
    wait(f"{HIM_API}/heartbeat", "OpenHIM's API")
    wait(f"{SHR}/metadata", "the shared health record")
    wait(f"{CR}/metadata", "the client registry")
    secret = load_secrets()
    s = root_session(secret)

    for client_id, (name, roles) in CLIENTS.items():
        # OpenHIM stores a salted hash of each client's password, never the password.
        salt = secrets.token_hex(16)
        digest = hashlib.sha512((secret["clients"][client_id] + salt).encode()).hexdigest()
        doc = {"clientID": client_id, "name": name, "roles": roles,
               "passwordAlgorithm": "sha512", "passwordHash": digest, "passwordSalt": salt}
        print(f"client  {client_id:18} {upsert(s, 'clients', 'clientID', doc)}  roles {roles}")

    for channel in CHANNELS:
        doc = {"type": "http", "authType": "private", "status": "enabled", "requestBody": True, "responseBody": True,
               **channel}
        print(f"channel {channel['name']:38} {upsert(s, 'channels', 'name', doc)}")
    signing_key()     # the labs' stand-in for the district's identity provider (Part 16)
    print(f"\nidentity provider: signs user tokens with out/idp/signing-key.pem; the exchange trusts out/idp/public-key.pem")
    print("The exchange is at http://localhost:5001/fhir; the console at http://localhost:9010")


if __name__ == "__main__":
    main()

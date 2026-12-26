"""Security at the front door: our own TLS certificate, and a client that signs in with a certificate.

    python3 security.py

1. Makes a small certificate authority (CA) for the exchange, a server certificate for
   localhost, and a client certificate for the district laboratory, in out/tls/.
   (Every OpenHIM install ships with the same default certificate and key, which are public.)
2. Gives OpenHIM the server key and certificate, and trusts the CA for client certificates.
3. Registers the laboratory's certificate fingerprint on its OpenHIM client: mutual TLS.
4. Checks: the HTTPS port shows our certificate; the laboratory gets in with its certificate and
   no password; without either it is refused; Riverside still signs in with its password.
5. Reads OpenHIM's transaction log: who called what, when, with what result.
Safe to run again: it reuses the CA and certificates in out/tls/ if they are there.
"""
from __future__ import annotations

import datetime as dt
import ipaddress
import json
import socket
import ssl
import time

import requests
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from common import HIM, HIM_API, HIM_TLS, OUT, ORG_SYSTEM, admin, client

TLS = OUT / "tls"


def key_and_cert(name: str, subject: str, issuer=None, *, ca: bool = False, server: bool = False):
    key_file, cert_file = TLS / f"{name}-key.pem", TLS / f"{name}.pem"
    if key_file.exists() and cert_file.exists():
        key = serialization.load_pem_private_key(key_file.read_bytes(), None)
        return key, x509.load_pem_x509_certificate(cert_file.read_bytes())
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)   # OpenHIM accepts RSA keys only
    now = dt.datetime.now(dt.timezone.utc)
    name_ = x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Northbrook HIE"),
                       x509.NameAttribute(NameOID.COMMON_NAME, subject)])
    issuer_key, issuer_cert = issuer if issuer else (key, None)
    builder = (x509.CertificateBuilder().subject_name(name_)
               .issuer_name(issuer_cert.subject if issuer_cert else name_)
               .public_key(key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now - dt.timedelta(minutes=5)).not_valid_after(now + dt.timedelta(days=825 if not ca else 3650))
               .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
               # key identifiers and key usage: strict checkers (Python 3.13 and later) require them
               .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
               .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key()),
                              critical=False)
               .add_extension(x509.KeyUsage(digital_signature=not ca, key_encipherment=server,
                                            content_commitment=False, data_encipherment=False,
                                            key_agreement=False, key_cert_sign=ca, crl_sign=ca,
                                            encipher_only=False, decipher_only=False), critical=True))
    if server:
        builder = builder.add_extension(x509.SubjectAlternativeName(
            [x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
        builder = builder.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
    elif not ca:
        builder = builder.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False)
    cert = builder.sign(issuer_key, hashes.SHA256())
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    key_file.chmod(0o600)
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key, cert


def requests_ok(url: str) -> bool:
    """True once OpenHIM's HTTP front door answers at all (any status)."""
    try:
        session = requests.Session()
        session.trust_env = False
        session.get(url, timeout=5)
        return True
    except requests.RequestException:
        return False


def pem(path) -> str:
    return path.read_text()


def served_certificate() -> x509.Certificate:
    context = ssl.create_default_context()
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    host, port = HIM_TLS.split("//")[1].split(":")
    with socket.create_connection((host, int(port)), timeout=10) as raw, context.wrap_socket(raw, server_hostname=host) as s:
        return x509.load_der_x509_certificate(s.getpeercert(binary_form=True))


def main() -> None:
    TLS.mkdir(parents=True, exist_ok=True)
    ca = key_and_cert("ca", "Northbrook HIE test CA", ca=True)
    key_and_cert("server", "localhost", ca, server=True)
    _lab_key, lab_cert = key_and_cert("northbrook-lab", "northbrook-lab", ca)
    print(f"certificates in out/tls/: CA, server (localhost), client (northbrook-lab)")

    s = admin()
    ours = x509.load_pem_x509_certificate((TLS / "server.pem").read_bytes()).fingerprint(hashes.SHA256())
    changed = False
    if served_certificate().fingerprint(hashes.SHA256()) != ours:
        s.post(f"{HIM_API}/keystore/key", json={"key": pem(TLS / "server-key.pem")}).raise_for_status()
        s.post(f"{HIM_API}/keystore/cert", json={"cert": pem(TLS / "server.pem")}).raise_for_status()
        print("gave OpenHIM the server key and certificate")
        changed = True
    else:
        print("OpenHIM already has the server key and certificate")
    ca_fingerprint = ca[1].fingerprint(hashes.SHA1()).hex(":").upper()
    trusted = s.get(f"{HIM_API}/keystore/ca").json()
    for old in trusted:                      # an earlier CA of ours, from a deleted out/tls/
        if old.get("commonName") == "Northbrook HIE test CA" and old.get("fingerprint") != ca_fingerprint:
            s.delete(f"{HIM_API}/keystore/ca/{old['_id']}").raise_for_status()
    if not any(c.get("fingerprint") == ca_fingerprint for c in trusted):
        s.post(f"{HIM_API}/keystore/ca/cert", json={"cert": pem(TLS / "ca.pem")}).raise_for_status()
        print("OpenHIM now trusts the exchange's CA for client certificates")
        changed = True
    else:
        print("OpenHIM already trusts the exchange's CA for client certificates")

    fingerprint = lab_cert.fingerprint(hashes.SHA1()).hex(":").upper()
    lab = next(c for c in s.get(f"{HIM_API}/clients").json() if c["clientID"] == "northbrook-lab")
    if lab.get("certFingerprint") != fingerprint:
        s.put(f"{HIM_API}/clients/{lab['_id']}", json={"certFingerprint": fingerprint}).raise_for_status()
    print(f"northbrook-lab's certificate fingerprint (SHA-1): {fingerprint[:23]}...")

    if changed:
        # One restart for all the changes: OpenHIM restarts its servers with the new keystore.
        s.post(f"{HIM_API}/restart").raise_for_status()
        print("restarted OpenHIM's servers")
    else:
        print("nothing changed, so OpenHIM's servers keep running")
    served = None
    for _ in range(60):                      # the servers take a few seconds to come back
        try:
            served = served_certificate()
            if served.fingerprint(hashes.SHA256()) == ours and requests_ok(f"{HIM}/fhir/metadata"):
                break
        except OSError:
            pass
        time.sleep(2)
    print(f"\nthe HTTPS port now shows: subject {served.subject.rfc4514_string()}, "
          f"issuer {served.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value}")

    web = requests.Session()
    web.trust_env = False                    # straight to localhost, never through a proxy
    url = f"{HIM_TLS}/fhir/Organization"
    params = {"identifier": f"{ORG_SYSTEM}|NORTHBROOK-LAB"}
    ca_file = str(TLS / "ca.pem")
    for _ in range(15):                      # the restart takes a few seconds to pick up the CA
        r = web.get(url, params=params, verify=ca_file, timeout=10,
                    cert=(str(TLS / "northbrook-lab.pem"), str(TLS / "northbrook-lab-key.pem")))
        if r.status_code != 401:
            break
        time.sleep(2)
    print(f"the laboratory, with its certificate and no password:  HTTP {r.status_code}")
    if r.status_code == 401:
        print("  (if you made a new CA after an earlier one, OpenHIM may still hold the old one: "
              "restart it with docker compose restart openhim, then run this again)")
    r = web.get(url, params=params, verify=ca_file, timeout=10)
    print(f"no certificate, no password:                           HTTP {r.status_code}")
    clinic = client("riverside-clinic")
    r = clinic.get(url, params=params, verify=ca_file, timeout=10)
    print(f"Riverside, with its password over HTTPS:               HTTP {r.status_code}")
    try:
        web.get(url, params=params, timeout=10)
        print("a client that trusts only the public CAs: connected (unexpected)")
    except requests.exceptions.SSLError:
        print("a client that trusts only the public CAs: refuses the connection (it does not know our CA)")

    log = s.get(f"{HIM_API}/transactions", params={"filterLimit": 2}).json()    # this script's own two requests
    clients = {c["_id"]: c["clientID"] for c in s.get(f"{HIM_API}/clients").json()}
    channels = {c["_id"]: c["name"] for c in s.get(f"{HIM_API}/channels").json()}
    print("\nOpenHIM's transaction log, newest first:")
    for t in log:
        print(f"  {t['request']['timestamp'][:19]}  {clients.get(t.get('clientID'), 'unknown client'):17} "
              f"{t['request']['method']:4} {t['request']['path'][:34]:34} -> {t.get('response', {}).get('status', '-')} "
              f"[{channels.get(t.get('channelID'), 'no channel')}]")


if __name__ == "__main__":
    main()

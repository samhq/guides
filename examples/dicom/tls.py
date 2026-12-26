"""Part 15: classic DICOM over TLS, with both sides proving who they are.

    python3 tls.py

Makes a small certificate authority and two certificates (one for a PACS, one for a scanner),
starts a TLS-only DICOM service on port 11115, and tries four connections:
  1. TLS, with the scanner's certificate        -> accepted
  2. TLS, with no client certificate            -> refused: the PACS requires one
  3. TLS, with a certificate from another CA    -> refused
  4. plain TCP to the TLS port                  -> refused
Everything stays in this script; the certificates and their private keys (test keys, unencrypted)
go to out/tls/.
"""
from __future__ import annotations

import datetime
import logging
import ssl
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from pynetdicom import AE, debug_logger  # noqa: F401  (debug_logger() shows every PDU, if you want)
from pynetdicom.sop_class import Verification

from common import OUT

PORT = 11115
FOLDER = OUT / "tls"


def make_ca(name: str):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now).not_valid_after(now + datetime.timedelta(days=30))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=True, content_commitment=False,
                                         key_encipherment=False, data_encipherment=False, key_agreement=False,
                                         encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
            .sign(key, hashes.SHA256()))
    return key, cert


def make_cert(name: str, ca_key, ca_cert, server: bool) -> tuple[Path, Path]:
    key = ec.generate_private_key(ec.SECP256R1())
    now = datetime.datetime.now(datetime.timezone.utc)
    builder = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)]))
               .issuer_name(ca_cert.subject).public_key(key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=30))
               .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
               .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
               .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH if server else ExtendedKeyUsageOID.CLIENT_AUTH]),
                              critical=False))
    if server:
        builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
    cert = builder.sign(ca_key, hashes.SHA256())
    key_path, cert_path = FOLDER / f"{name}.key", FOLDER / f"{name}.crt"
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path


def save_ca(cert, name: str) -> Path:
    path = FOLDER / f"{name}.crt"
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return path


class Reasons(logging.Handler):
    """Keep pynetdicom's error messages, to say why a connection failed."""
    def __init__(self):
        super().__init__(logging.ERROR)
        self.messages: list[str] = []

    def emit(self, record):
        self.messages.append(record.getMessage())


REASONS = Reasons()
logging.getLogger("pynetdicom").addHandler(REASONS)
logging.getLogger("pynetdicom").propagate = False


def try_echo(client_context: ssl.SSLContext | None) -> str:
    REASONS.messages.clear()
    ae = AE(ae_title="CT01")
    ae.add_requested_context(Verification)
    ae.acse_timeout = ae.network_timeout = 5
    tls = (client_context, "localhost") if client_context else None
    try:
        assoc = ae.associate("localhost", PORT, ae_title="PACS", tls_args=tls)
    except (ssl.SSLError, OSError) as error:
        return f"refused ({type(error).__name__})"
    if not assoc.is_established:
        reason = next((m for m in REASONS.messages if "SSL" in m or "TLS" in m or "Error" in m), "the PACS closed the connection")
        return f"refused: {reason.split('] ', 1)[-1].split(' (_ssl')[0][:80]}"
    status = assoc.send_c_echo()
    assoc.release()
    return f"accepted, C-ECHO status 0x{status.Status:04X}"


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    ca_key, ca_cert = make_ca("Riverside Clinic imaging CA")
    ca_path = save_ca(ca_cert, "riverside-ca")
    pacs_cert, pacs_key = make_cert("pacs", ca_key, ca_cert, server=True)
    scanner_cert, scanner_key = make_cert("ct01", ca_key, ca_cert, server=False)
    other_key, other_ca = make_ca("Somebody else's CA")
    stranger_cert, stranger_key = make_cert("stranger", other_key, other_ca, server=False)

    # The PACS: TLS only, and it demands a client certificate signed by our CA.
    server_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=str(ca_path))
    server_context.verify_mode = ssl.CERT_REQUIRED
    server_context.minimum_version = ssl.TLSVersion.TLSv1_2
    server_context.load_cert_chain(pacs_cert, pacs_key)
    pacs = AE(ae_title="PACS")
    pacs.add_supported_context(Verification)
    server = pacs.start_server(("localhost", PORT), block=False, ssl_context=server_context)

    def client(cert=None, key=None) -> ssl.SSLContext:
        context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=str(ca_path))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        if cert:
            context.load_cert_chain(cert, key)
        return context

    try:
        print("1. TLS with the scanner's certificate:      ", try_echo(client(scanner_cert, scanner_key)))
        print("2. TLS with no client certificate:          ", try_echo(client()))
        print("3. TLS with another CA's certificate:       ", try_echo(client(stranger_cert, stranger_key)))
        print("4. Plain TCP to the TLS port:               ", try_echo(None))
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()

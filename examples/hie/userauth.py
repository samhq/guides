"""Signed user tokens: who, at a facility, is asking, in what role and for what purpose.

OpenHIM knows which facility is calling (its client ID), but not which person at that facility.
In a real exchange the person signs in to their facility's system, which gets a token from an
identity provider and sends it with each request: IHE's Internet User Authorization profile (IUA)
describes this with OAuth 2.0 access tokens. This module plays the identity provider for the
labs. It signs short-lived JSON Web Tokens (JWT, ES256) whose claims follow IUA's JWT extension
(`extensions.ihe_iua`): the user's name, role, organisation and purpose of use.

    from userauth import issue, verify
    token = issue("sg-dr-farhan", "Dr Farhan Kabir", "southfield-gh", "doctor", purpose="ETREAT")
    claims = verify(token, client_id="southfield-gh")      # raises TokenError if anything is wrong

The labs send the token in an X-User-Token header. IUA puts it in "Authorization: Bearer", but
here OpenHIM already uses Authorization for the facility's own password, so the user token needs
a header of its own. setup.py makes the signing key in out/idp/ (gitignored); the mediator reads
only its public half.

What this does not do: no sign-in (the labs ask for a token directly), no refresh, no revocation
list, no token introspection, no proof that the token is bound to the facility's connection.
"""
from __future__ import annotations

import base64
import json
import secrets
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature, encode_dss_signature

from common import OUT

ISSUER = "https://idp.northbrook.example"
AUDIENCE = "urn:northbrook-hie"                 # the exchange: a token for anything else is refused
ROLE_SYSTEM = "https://healthdataguides.com/hie/CodeSystem/user-role"
PURPOSE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ActReason"
KEY = OUT / "idp" / "signing-key.pem"          # the identity provider's: only it signs
PUBLIC = OUT / "idp" / "public-key.pem"         # what the exchange trusts: it can check, not sign
LEEWAY = 30                                     # seconds of clock difference tolerated


class TokenError(Exception):
    """The token is missing a part, signed by someone else, expired, or for someone else."""


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def signing_key() -> ec.EllipticCurvePrivateKey:
    if not KEY.exists():
        KEY.parent.mkdir(parents=True, exist_ok=True)
        key = ec.generate_private_key(ec.SECP256R1())
        KEY.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
        KEY.chmod(0o600)
        PUBLIC.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,
                                                          serialization.PublicFormat.SubjectPublicKeyInfo))
    return serialization.load_pem_private_key(KEY.read_bytes(), password=None)


def trusted_key() -> ec.EllipticCurvePublicKey:
    if not PUBLIC.exists():
        raise TokenError("The exchange has no identity provider to trust yet: run python3 setup.py.")
    return serialization.load_pem_public_key(PUBLIC.read_bytes())


def sign(claims: dict, key: ec.EllipticCurvePrivateKey | None = None) -> str:
    key = key or signing_key()
    header = b64(json.dumps({"alg": "ES256", "typ": "JWT"}).encode())
    body = b64(json.dumps(claims, separators=(",", ":")).encode())
    r, s = decode_dss_signature(key.sign(f"{header}.{body}".encode(), ec.ECDSA(hashes.SHA256())))
    return f"{header}.{body}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"


def issue(user: str, name: str, client_id: str, role: str, purpose: str = "TREAT", minutes: int = 5,
          key: ec.EllipticCurvePrivateKey | None = None, audience: str = AUDIENCE, org: str | None = None) -> str:
    now = int(time.time())
    return sign({
        "iss": ISSUER, "sub": user, "aud": audience, "client_id": client_id,
        "iat": now, "exp": now + minutes * 60, "jti": secrets.token_hex(8),
        "extensions": {"ihe_iua": {
            "subject_name": name,
            "subject_organization_id": org or client_id,
            "subject_role": {"system": ROLE_SYSTEM, "code": role},
            "purpose_of_use": {"system": PURPOSE_SYSTEM, "code": purpose},
        }},
    }, key)


def verify(token: str, client_id: str) -> dict:
    """The token's claims, if it is signed by the identity provider, current, for the exchange,
    and issued to the facility that sent it. Otherwise TokenError. Fails closed."""
    try:
        header_b64, body_b64, sig_b64 = token.split(".")
        header = json.loads(unb64(header_b64))
        claims = json.loads(unb64(body_b64))
        sig = unb64(sig_b64)
    except (ValueError, json.JSONDecodeError) as e:
        raise TokenError("The user token is not a JWT.") from e
    if header.get("alg") != "ES256" or len(sig) != 64:
        raise TokenError("The user token must be signed with ES256.")
    signature = encode_dss_signature(int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big"))
    try:
        trusted_key().verify(signature, f"{header_b64}.{body_b64}".encode(), ec.ECDSA(hashes.SHA256()))
    except InvalidSignature as e:
        raise TokenError("The user token is not signed by the district's identity provider.") from e
    now = time.time()
    if claims.get("iss") != ISSUER:
        raise TokenError("The user token comes from an issuer the exchange does not trust.")
    if claims.get("aud") != AUDIENCE:
        raise TokenError("The user token is for another service, not this exchange.")
    if not isinstance(claims.get("exp"), int) or claims["exp"] < now - LEEWAY:
        raise TokenError("The user token has expired.")
    if claims.get("iat", 0) > now + LEEWAY:
        raise TokenError("The user token was issued in the future.")
    if claims.get("client_id") != client_id:
        raise TokenError("The user token was issued to another facility's system.")
    iua = claims.get("extensions", {}).get("ihe_iua", {})
    if not iua.get("subject_name") or not iua.get("subject_role", {}).get("code"):
        raise TokenError("The user token does not say who the user is and in what role.")
    return claims

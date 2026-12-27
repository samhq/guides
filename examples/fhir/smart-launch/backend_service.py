"""SMART Backend Services, written out by hand, for the FHIR guide ("Launching an app with SMART").

A service with no user, such as a nightly report, gets a token with the OAuth
client credentials grant. It proves who it is by signing a short-lived JWT with
its private key; the server checks it against the public key registered for it.

    python3 backend_service.py <FHIR base URL> <client id> <private key PEM file>

Requires: pip install requests cryptography
"""
import json
import secrets
import sys
import time

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

import smart


def new_key():
    """A new RSA key pair, as the service would make once and keep in a secret store."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def public_jwks(private_key, kid: str) -> dict:
    """The public half, as a JWK Set: this is what you register with the server."""
    numbers = private_key.public_key().public_numbers()
    return {"keys": [{
        "kty": "RSA", "alg": "RS384", "use": "sig", "key_ops": ["verify"], "kid": kid,
        "n": smart.b64url(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")),
        "e": smart.b64url(numbers.e.to_bytes(3, "big")),
    }]}


def client_assertion(private_key, *, kid: str, client_id: str, token_url: str) -> str:
    """The signed JWT that authenticates the service at the token endpoint."""
    header = {"alg": "RS384", "typ": "JWT", "kid": kid}
    claims = {
        "iss": client_id,                     # the service itself
        "sub": client_id,
        "aud": token_url,                     # only this token endpoint may accept it
        "exp": int(time.time()) + 300,        # at most five minutes
        "jti": secrets.token_urlsafe(16),     # unique, so it cannot be replayed
    }
    signing_input = (smart.b64url(json.dumps(header).encode()) + "." +
                     smart.b64url(json.dumps(claims).encode()))
    signature = private_key.sign(signing_input.encode(), padding.PKCS1v15(), hashes.SHA384())
    return signing_input + "." + smart.b64url(signature)


def get_token(config: dict, *, private_key, kid: str, client_id: str, scope: str) -> dict:
    response = requests.post(config["token_endpoint"], data={
        "grant_type": "client_credentials",
        "scope": scope,
        "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
        "client_assertion": client_assertion(private_key, kid=kid, client_id=client_id,
                                             token_url=config["token_endpoint"]),
    }, headers={"Accept": "application/json"}, timeout=smart.TIMEOUT)
    if response.status_code != 200:
        raise smart.SmartError(f"token endpoint refused: HTTP {response.status_code} {response.text[:300]}")
    return response.json()


if __name__ == "__main__":
    base, client_id, key_file = sys.argv[1:4]
    with open(key_file, "rb") as f:
        key = serialization.load_pem_private_key(f.read(), password=None)
    config = smart.discover(base)
    token = get_token(config, private_key=key, kid=client_id, client_id=client_id,
                      scope="system/Observation.rs")
    fhir = smart.Fhir(base, token["access_token"])
    count = fhir.get("Observation", code="http://loinc.org|85354-9", status="final,amended,corrected", _summary="count").json()["total"]
    print(f"Blood pressure readings on the server: {count}")
